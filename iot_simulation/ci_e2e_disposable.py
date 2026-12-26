"""Opt-in CI-only IoT E2E smoke test using a disposable loopback lab.

No existing broker, external address, institutional data, or real credentials.
Run only via the dedicated workflow. All auth material is randomly generated
inside the runner and never printed or committed.
"""
import collections
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SPECS = {
    "device01": ("temp_sensor_01", "temperature", "C", 20, 35),
    "device02": ("pressure_sensor_01", "pressure", "bar", 2, 6),
    "device03": ("flow_sensor_01", "water-flow", "L/min", 10, 50),
}


def require_disposable_ci():
    required = {"GITHUB_ACTIONS": "true", "QIOT_RUN_DISPOSABLE_E2E": "1",
                "DB_HOST": "127.0.0.1", "DB_PORT": "5432", "DB_NAME": "qiot_iot_test",
                "DB_USER": "postgres"}
    if any(os.environ.get(key) != value for key, value in required.items()):
        raise RuntimeError("Refusing to run outside explicitly enabled disposable CI")


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def wait_for(check, seconds, processes=()):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if any(p.poll() is not None for p in processes):
            raise RuntimeError("A required local process exited early")
        try:
            result = check()
            if result:
                return result
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.25)
    raise RuntimeError("Timed out waiting for local service/telemetry")


def main():
    require_disposable_ci()
    import psycopg

    if listening(1883) or listening(8000):
        raise RuntimeError("Refusing to use an existing broker or API")
    env = dict(os.environ)
    env.update({"PYTHONPATH": str(ROOT / "backend") + os.pathsep + str(ROOT),
                "MQTT_HOST": "127.0.0.1", "MQTT_PORT": "1883", "MQTT_USERNAME": "backend",
                "MQTT_PASSWORD": secrets.token_hex(24), "BACKEND_API_TOKEN": secrets.token_hex(24),
                "TELEMETRY_API_URL": "http://127.0.0.1:8000/api/v1/telemetry/"})
    for device in SPECS:
        prefix = device.upper()
        env[prefix + "_MQTT_PASSWORD"] = secrets.token_hex(24)
        env[prefix + "_HMAC_KEY"] = secrets.token_hex(32)
        env[prefix + "_API_TOKEN"] = secrets.token_hex(24)

    def count_db():
        with psycopg.connect(host="127.0.0.1", port=5432, dbname="qiot_iot_test",
                             user="postgres", password=env["DB_PASSWORD"]) as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT device_id, COUNT(*) FROM telemetry GROUP BY device_id ORDER BY device_id")
                return dict(cursor.fetchall())

    if count_db():
        raise RuntimeError("Disposable telemetry table must be empty")

    def get_api(path, authenticated=True):
        headers = {"X-Backend-Token": env["BACKEND_API_TOKEN"]} if authenticated else {}
        request = urllib.request.Request("http://127.0.0.1:8000" + path, headers=headers)
        # No proxy, redirects, or external addresses from the local smoke test.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(request, timeout=2) as response:
            return json.load(response)

    processes = []
    with tempfile.TemporaryDirectory(prefix="qiot-iot-ci-") as temp:
        folder = Path(temp)
        passwd = folder / "passwd"
        names = {"backend": env["MQTT_PASSWORD"], **{d: env[d.upper() + "_MQTT_PASSWORD"] for d in SPECS}}
        for i, (account, password) in enumerate(names.items()):
            flags = ["-c", "-b"] if i == 0 else ["-b"]
            try:
                subprocess.run(["mosquitto_passwd", *flags, str(passwd), account, password],
                               check=True, capture_output=True)
            except subprocess.CalledProcessError:
                raise RuntimeError("Could not configure disposable MQTT account") from None
        config = folder / "mosquitto.conf"
        config.write_text("listener 1883 127.0.0.1\nallow_anonymous false\n"
                          f"password_file {passwd}\nacl_file {ROOT / 'mqtt/config/acl'}\n"
                          "persistence false\nlog_dest stdout\n", encoding="utf-8")

        def launch(name, args):
            with (folder / (name + ".log")).open("w", encoding="utf-8") as log:
                process = subprocess.Popen(args, cwd=ROOT, env=env, stdout=log,
                                           stderr=subprocess.STDOUT, start_new_session=True)
            processes.append(process)
            return process

        try:
            broker = launch("broker", ["mosquitto", "-c", str(config)])
            wait_for(lambda: listening(1883), 10, (broker,))
            print("Broker: PASS (authenticated loopback fixture)", flush=True)
            api = launch("api", [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
            wait_for(lambda: get_api("/health", False).get("status") == "ok", 20, (broker, api))
            print("Backend health: PASS", flush=True)
            bridge = launch("bridge", [sys.executable, "-m", "app.services.mqtt_consumer"])
            wait_for(lambda: "Connected to MQTT broker" in (folder / "bridge.log").read_text(), 15, (broker, api, bridge))
            time.sleep(1)
            simulator = launch("simulator", [sys.executable, "-u", str(ROOT / "iot_simulation/run_all_sensors.py")])

            def enough_readings():
                result = get_api("/api/readings?limit=500")
                counts = collections.Counter(row["device_id"] for row in result["readings"])
                return counts if all(counts[device] >= 3 for device in SPECS) else None

            wait_for(enough_readings, 35, (broker, api, bridge, simulator))
            simulator.send_signal(signal.SIGINT)
            if simulator.wait(timeout=10) != 0:
                raise RuntimeError("Simulator launcher did not stop cleanly")
            if "All sensor processes stopped." not in (folder / "simulator.log").read_text():
                raise RuntimeError("Simulator shutdown confirmation missing")
            time.sleep(2)  # Let the existing consumer drain queued telemetry.
            records = get_api("/api/readings?limit=500")["readings"]
            counts = collections.Counter(row["device_id"] for row in records)
            if counts != count_db() or set(counts) != set(SPECS) or min(counts.values()) < 3:
                raise RuntimeError("Dashboard API counts do not match persisted telemetry")
            for row in records:
                sid, kind, unit, low, high = SPECS[row["device_id"]]
                if (row["sensor_id"], row["sensor_type"], row["unit"]) != (sid, kind, unit):
                    raise RuntimeError("Telemetry mapping mismatch")
                if not low <= row["value"] <= high or abs(int(time.time()) - row["timestamp"]) > 60:
                    raise RuntimeError("Unexpected simulated value or timestamp")
                if "signature" in row:
                    raise RuntimeError("Signature should not appear in dashboard readings")
            devices = get_api("/api/devices")["devices"]
            if {row["device_id"] for row in devices if row["status"] == "online"} != set(SPECS):
                raise RuntimeError("Expected all three devices online")
            print("MQTT publishers -> authenticated consumer -> FastAPI -> PostgreSQL: PASS")
            print("Dashboard GET counts equal database counts: PASS")
            for device in sorted(counts):
                print(f"{device}: {counts[device]} accepted records")
            print(f"Total: {len(records)} persisted and retrieved records")
            print("Three-device online status and telemetry field mapping: PASS")
            print("Simulator launcher clean shutdown: PASS")
        finally:
            for process in reversed(processes):
                # Each process is in its own group, and only those groups are stopped.
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait()


if __name__ == "__main__":
    main()
