"""Isolated local lab. Only Python's standard library and Docker are required."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import shutil
import time

ROOT = Path(__file__).resolve().parents[1]
DEVICES = ("device01", "device02", "device03")
PREFIX = "qiot-lab-" + secrets.token_hex(5)
containers = []


def docker(*args, env=None, stdin=None, quiet=False):
    result = subprocess.run(
        ["docker", *args], cwd=ROOT, input=stdin.encode('utf-8') if stdin is not None else None,
        env={**os.environ, **(env or {})}, check=True,
        stdout=subprocess.PIPE if quiet else None)
    return result.stdout.decode('utf-8') if quiet else None


def run(role, image, *args, env=None, options=()):
    name = PREFIX + "-" + role
    flags = [flag for key in env or {} for flag in ("-e", key)]
    docker("run", "-d", "--name", name, *options, *flags, image, *args, env=env)
    containers.append(name)
    return name


def wait(name, *cmd):
    for _ in range(35):
        try:
            docker("exec", name, *cmd, quiet=True)
            return
        except subprocess.CalledProcessError:
            if any(docker("inspect", "-f", "{{.State.Running}}", c, quiet=True).strip() != "true" for c in containers):
                raise
            time.sleep(1)
    raise RuntimeError(f"Startup timed out for {name}")


def main(sim):
    for file in (ROOT / "iot_simulation").glob("*.py"):
        if not file.name.startswith("test_"):
            shutil.copyfile(file, sim / file.name)
    sim.chmod(0o755)
    docker("build", "-f", "backend/Dockerfile.api", "-t", "qiot-api:lab", "backend")
    docker("build", "-f", "frontend/Dockerfile.lab", "-t", "qiot-ui:lab", "frontend")
    # The services share loopback. Only the UI is exposed to the host.
    password = secrets.token_hex(32)
    db = run("db", "postgres:16", "postgres", "-c", "listen_addresses=127.0.0.1",
             env={"POSTGRES_PASSWORD": password, "POSTGRES_DB": "lab"},
             options=("-p", "127.0.0.1:5174:5173"))
    shared = ("--network", "container:" + db)
    wait(db, "pg_isready", "-h", "127.0.0.1", "-U", "postgres", "-d", "lab")
    tokens = {d.upper()+"_API_TOKEN": secrets.token_hex(32) for d in DEVICES}
    keys = {d.upper()+"_HMAC_KEY": secrets.token_hex(32) for d in DEVICES}
    passwords = {d: secrets.token_hex(24) for d in (*DEVICES, "backend")}
    dashboard = {"BACKEND_API_TOKEN": secrets.token_hex(32)}
    api = run("api", "qiot-api:lab", "sh", "-ec",
              "python -m alembic upgrade head && python -m app.seed_devices && "
              "exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
              env={**tokens, **keys, **dashboard, "DB_HOST": "127.0.0.1", "DB_PORT": "5432",
                   "DB_NAME": "lab", "DB_USER": "postgres", "DB_PASSWORD": password,
                   "ADMIN_API_TOKEN": secrets.token_hex(32), "STUDENT_API_TOKEN": secrets.token_hex(32)},
              options=shared)
    wait(api, "python", "-c", "import socket; socket.create_connection(('127.0.0.1',8000),2)")
    # Build an ephemeral broker password file, never touching the user's config.
    broker = run("mqtt", "eclipse-mosquitto:2.0.22", "-ec",
                 "until test -e /tmp/ready; do sleep 1; done; exec mosquitto -c /tmp/lab.conf",
                 options=(*shared, "--user", "mosquitto", "--entrypoint", "/bin/sh"))
    docker("exec", "-i", broker, "sh", "-ec",
           "umask 077; cat > /tmp/passwd; mosquitto_passwd -U /tmp/passwd",
           stdin="".join(f"{k}:{v}\n" for k, v in passwords.items()))
    docker("exec", "-i", broker, "sh", "-ec", "umask 077; cat > /tmp/acl",
           stdin=(ROOT / "mqtt/config/acl").read_text())
    docker("exec", "-i", broker, "sh", "-ec", "umask 077; cat > /tmp/lab.conf; touch /tmp/ready",
           stdin="listener 1883 127.0.0.1\nallow_anonymous false\npassword_file /tmp/passwd\nacl_file /tmp/acl\n")
    wait(api, "python", "-c", "import socket; socket.create_connection(('127.0.0.1',1883),2)")
    run("bridge", "qiot-api:lab", "python", "-m", "app.services.mqtt_consumer",
        env={**tokens, "MQTT_USERNAME": "backend", "MQTT_PASSWORD": passwords["backend"]},
        options=shared)
    run("sensors", "qiot-api:lab", "python", "/sim/run_all_sensors.py",
        env={**keys, **{d.upper()+"_MQTT_PASSWORD": passwords[d] for d in DEVICES}},
        options=(*shared, "--mount", f"type=bind,src={sim},dst=/sim,readonly"))
    run("ui", "qiot-ui:lab", options=shared, env={**dashboard, "VITE_LAB": "1"})
    samples = json.loads((ROOT / "network_simulation/samples/reference_inputs.json").read_text())
    # Only the validated inputs cross the predictor boundary. No labels are sent.
    docker("exec", "-i", api, "python", "-c", """
import httpx, sys, os, json, time
from datetime import datetime, timezone
with httpx.Client(base_url='http://127.0.0.1:8000', timeout=60, trust_env=False) as client:
    admin = {"Authorization": "Bearer " + os.environ["ADMIN_API_TOKEN"]}
    scenario = dict(event_id="lab-integrity-01", device_id="device01", event_type="attack",
                    attack_type="Sensor Manipulation", ground_truth_label="attack",
                    timestamp=datetime.now(timezone.utc).isoformat(), source="simulation")
    client.post("/api/security-events", json=scenario, headers=admin).raise_for_status()
    # One intentional negative test confined to the disposable loopback service.
    fixture = dict(device_id="device01", sensor_id="temp_sensor_01", sensor_type="temperature",
                   unit="C", value=27.0, timestamp=int(time.time()), signature="0"*64)
    rejected = client.post("/api/v1/telemetry/", json=fixture,
                           headers={"X-Device-Token": os.environ["DEVICE01_API_TOKEN"]})
    if rejected.status_code != 401:
        raise RuntimeError("Expected rejection of synthetic integrity fixture")
    for features in json.load(sys.stdin):
        response = client.post('/api/predictions/network', json=dict(device_id='device01', features=features),
                               headers={'Authorization': 'Bearer ' + os.environ['ADMIN_API_TOKEN']})
        response.raise_for_status()
        print('Offline network reference:', response.json()['prediction'])
""", stdin=json.dumps([s["features"] for s in samples["samples"]]))
    print("Open http://127.0.0.1:5174 in API mode. Checking all three sensors...", flush=True)
    wait(api, "python", "-c", "import socket; socket.create_connection(('127.0.0.1',5173),2)")
    docker("exec", api, "python", "-c", """
import httpx, time
with httpx.Client(base_url='http://127.0.0.1:5173', trust_env=False) as client:
    for _ in range(60):
        r = client.get('/api/detections?limit=500')
        r.raise_for_status()
        rows = r.json()['detections']
        if ({r['device_id'] for r in rows if r['source']=='sensor'} == {'device01','device02','device03'}
                and any(r['source']=='network' for r in rows)):
            for path, key in [('security-events', 'events'), ('alerts', 'alerts'),
                              ('ml-metrics', 'mlMetrics'), ('pqc-benchmarks', 'pqcBenchmarks'),
                              ('devices', 'devices'), ('readings', 'readings')]:
                payload = client.get('/api/' + path).raise_for_status().json()
                if not payload.get(key):
                    raise RuntimeError('Missing dashboard data for ' + path)
            print('PASS: all seven dashboard feeds returned records')
            print('PASS: both prediction sources and all three devices through the UI proxy')
            break
        time.sleep(2)
    else:
        raise RuntimeError('Incomplete predictions after 120 seconds')
""")
    print("Press Ctrl+C to dispose of this demo database and containers.", flush=True)
    if '--check' in sys.argv:
        return
    if "--open" in sys.argv:
        import webbrowser
        webbrowser.open("http://127.0.0.1:5174")
    while True:
        time.sleep(5)
        for name in containers:
            if docker("inspect", "-f", "{{.State.Running}}", name, quiet=True).strip() != "true":
                raise RuntimeError(f"{name} stopped")


if __name__ == "__main__":
    try:
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            main(Path(directory))
    except KeyboardInterrupt:
        pass
    except Exception:
        for name in containers:
            if name.endswith(("-api", "-mqtt", "-bridge", "-ui")):
                subprocess.run(["docker", "logs", "--tail", "15", name], check=False)
        print("Demo failed. Check Docker, port 5174 and the build output.", file=sys.stderr)
        raise
    finally:
        for name in reversed(containers):
            subprocess.run(["docker", "rm", "-fv", name], check=False)
