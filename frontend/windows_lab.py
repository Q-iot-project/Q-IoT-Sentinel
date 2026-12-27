"""Disposable native dashboard lab. Run from a fresh worktree as a normal user."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser

UI = Path(__file__).resolve().parent
ROOT = UI.parent
API = ROOT / "backend"
SIM = ROOT / "iot_simulation"
HOST = "127.0.0.1"
URL = f"http://{HOST}:5174"
SENSORS = {"device01": "mqtt_publisher.py", "device02": "pressure_mqtt_publisher.py",
           "device03": "water_flow_mqtt_publisher.py"}


def requirements():
    pf = Path(os.getenv("ProgramFiles", "C:/Program Files"))
    dirs = sorted((pf / "PostgreSQL").glob("*/bin"), reverse=True)
    dirs += [pf / "mosquitto", pf / "nodejs"]
    found = {}
    for name in ("node", "npm", "pg_ctl", "initdb", "mosquitto", "mosquitto_passwd"):
        path = shutil.which(name) or next((p for d in dirs if (p := shutil.which(name, path=str(d)))), None)
        print(name, "OK" if path else "MISSING")
        if path:
            found[name] = path
    if len(found) != 6:
        raise RuntimeError("Install missing tools, reopen PowerShell and retry.")
    if sys.version_info < (3, 12):
        raise RuntimeError("Use Python 3.12 or newer.")
    for port in (8000, 5174):
        with socket.socket() as sock:
            try:
                sock.bind((HOST, port))
            except OSError:
                raise RuntimeError(f"Port {port} is busy. Close the old lab first.") from None
    return found


def free_port():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def ready(rows):
    return (set(SENSORS) <= {r["device_id"] for r in rows if r["source"] == "sensor"}
            and any(r["source"] == "network" for r in rows))


def run(*args, cwd=ROOT, env=None, timeout=120):
    subprocess.run(args, env=env, cwd=cwd, check=True, timeout=timeout)


def lab(t, tmp, check):
    py = tmp / ("venv/Scripts/python.exe" if os.name == "nt" else "venv/bin/python")
    base = dict(os.environ, PYTHON_DOTENV_DISABLED="1", PYTHONUTF8="1",
                PYTHONUNBUFFERED="1", NO_PROXY="localhost,127.0.0.1")
    print("Preparing isolated Python environment and locked UI packages...", flush=True)
    run(sys.executable, "-m", "venv", tmp / "venv")
    run(py, "-m", "pip", "install", "-r", API / "requirements.txt",
        "-r", API / "requirements-ai.txt", "-r", SIM / "requirements.txt",
        "-r", ROOT / "pqc/requirements.txt", "psycopg[binary]==3.3.9", timeout=1200)
    ui = tmp / "frontend"
    ui.mkdir()
    for d in ("src", "public", "tests"):
        shutil.copytree(UI / d, ui / d)
    for f in ("index.html", "package.json", "package-lock.json", "vite.config.js"):
        shutil.copyfile(UI / f, ui / f)
    run(t["npm"], "ci", "--ignore-scripts", "--no-audit", "--no-fund", cwd=ui, timeout=600)
    run(py, "-m", "unittest", "pqc.test_pqc", "pqc.test_integration", "pqc.test_envelope", env=base)
    run(t["node"], "--test", "tests/dashboard.test.mjs", cwd=ui)
    pg = tmp / "pg"
    dbport = str(free_port())
    password = secrets.token_hex(32)
    pwfile = tmp / "dbpw"
    pwfile.write_text(password + "\n", encoding="ascii")
    run(t["initdb"], "-D", pg, "-U", "postgres", "-A", "scram-sha-256",
        "--encoding=UTF8", "--locale=C", "--pwfile", pwfile)
    pwfile.unlink()
    token = secrets.token_hex(32)
    admin = secrets.token_hex(32)
    keys = {d.upper()+"_HMAC_KEY": secrets.token_hex(32) for d in SENSORS}
    tokens = {d.upper()+"_API_TOKEN": secrets.token_hex(32) for d in SENSORS}
    apienv = dict(base, **keys, **tokens, DB_HOST=HOST, DB_NAME="postgres",
                  DB_PORT=dbport, DB_USER="postgres", DB_PASSWORD=password,
                  BACKEND_API_TOKEN=token, ADMIN_API_TOKEN=admin, STUDENT_API_TOKEN=secrets.token_hex(32))
    children = []
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def start(name, cwd, env, *args):
        print("Starting", name, flush=True)
        children.append((name, subprocess.Popen(args, cwd=cwd, env=env)))

    def healthy():
        for name, proc in children:
            if proc.poll() is not None:
                raise RuntimeError(f"{name} exited with {proc.returncode}")

    def wait(port):
        for _ in range(120):
            healthy()
            try:
                with socket.create_connection((HOST, port), 1):
                    return
            except OSError:
                time.sleep(0.5)
        raise RuntimeError(f"No listener on port {port}")

    def get(path):
        with client.open(URL + "/api/" + path, timeout=15) as response:
            return json.load(response)

    try:
        run(t["pg_ctl"], "-D", pg, "-l", tmp / "pg.log", "-o",
            f"-h {HOST} -p {dbport}", "-w", "start")
        run(py, "-m", "alembic", "upgrade", "head", env=apienv, cwd=API)
        run(py, "-m", "app.seed_devices", env=apienv, cwd=API)
        start("FastAPI", API, apienv, py, "-m", "uvicorn", "app.main:app",
              "--host", HOST, "--port", "8000", "--no-access-log")
        wait(8000)
        mqtt = str(free_port())
        passwords = {d: secrets.token_hex(24) for d in (*SENSORS, "backend")}
        pw = tmp / "passwd"
        pw.write_text("".join(f"{d}:{v}\n" for d, v in passwords.items()), encoding="ascii")
        run(t["mosquitto_passwd"], "-U", "passwd", cwd=tmp)
        shutil.copyfile(ROOT / "mqtt/config/acl", tmp / "acl")
        (tmp / "lab.conf").write_text(f"listener {mqtt} {HOST}\nallow_anonymous false\n"
                                      "password_file passwd\nacl_file acl\n", encoding="ascii")
        start("Mosquitto", tmp, base, t["mosquitto"], "-c", "lab.conf")
        wait(int(mqtt))
        start("MQTT bridge", API, dict(base, **tokens, MQTT_HOST=HOST, MQTT_PORT=mqtt,
              MQTT_USERNAME="backend", MQTT_PASSWORD=passwords["backend"],
              TELEMETRY_API_URL=f"http://{HOST}:8000/api/v1/telemetry/"),
              py, "-m", "app.services.mqtt_consumer")
        for device, script in SENSORS.items():
            prefix = device.upper()
            env = {**base, prefix+"_HMAC_KEY": keys[prefix+"_HMAC_KEY"],
                   prefix+"_MQTT_PASSWORD": passwords[device]}
            start(device, SIM, env, py, "-c", "import device_config,runpy,sys; "
                  "device_config.PORT=int(sys.argv[1]); runpy.run_path(sys.argv[2],run_name='__main__')",
                  mqtt, script)
        ui_env = {k: v for k, v in base.items() if not k.startswith("VITE_")}
        ui_env["BACKEND_API_TOKEN"] = token
        start("Dashboard", ui, ui_env, t["node"], "node_modules/vite/bin/vite.js",
              "--host", HOST, "--port", "5174", "--strictPort")
        wait(5174)
        samples = json.loads((ROOT / "network_simulation/samples/reference_inputs.json").read_text("utf-8"))
        for item in samples["samples"]:
            req = urllib.request.Request(f"http://{HOST}:8000/api/predictions/network",
                json.dumps(dict(device_id="device01", features=item["features"])).encode(),
                {"Authorization": "Bearer " + admin, "Content-Type": "application/json"})
            with client.open(req, timeout=90) as response:
                print("Offline network prediction:", json.load(response)["prediction"])
        print(URL, "Choose API and Auto refresh. Waiting for 20 consecutive readings per sensor.")
        if not check:
            webbrowser.open(URL)
        for _ in range(60):
            healthy()
            rows = get("detections?limit=500")["detections"]
            if ready(rows):
                for section in ("devices", "readings"):
                    if not set(SENSORS) <= {r["device_id"] for r in get(section)[section]}:
                        raise RuntimeError("Missing sensor data in " + section)
                print("PASS: devices, readings and both prediction sources through the dashboard proxy.")
                break
            time.sleep(2)
        else:
            raise RuntimeError("Missing predictions after 120s. Check bridge and sensor output.")
        if not check:
            print("Keep this window open. Ctrl+C stops the demo and discards the temporary database.")
            while True:
                healthy()
                time.sleep(2)
    finally:
        for _, proc in reversed(children):
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if (pg / "postmaster.pid").exists():
            run(t["pg_ctl"], "-D", pg, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    try:
        tools = requirements()
        if not opts.preflight:
            folder = Path(tempfile.mkdtemp(prefix="qiot-"))
            try:
                lab(tools, folder, opts.check)
            finally:
                if (folder / "pg/postmaster.pid").exists():
                    print("Database still present. Preserving temporary files in", folder)
                else:
                    shutil.rmtree(folder)
    except KeyboardInterrupt:
        print("Stopped.")
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
