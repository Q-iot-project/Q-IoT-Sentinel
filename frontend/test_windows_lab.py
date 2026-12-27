"""Offline checks for the native launcher, with no software installations."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import windows_lab as lab


class NativeLabTests(unittest.TestCase):
    def test_missing_program_stops_before_start(self):
        with patch("shutil.which", return_value=None), self.assertRaises(RuntimeError):
            lab.requirements()

    def test_both_sources_required(self):
        rows = [dict(device_id=d, source="sensor") for d in lab.SENSORS]
        self.assertFalse(lab.ready(rows))
        rows.append(dict(device_id="device01", source="network"))
        self.assertTrue(lab.ready(rows))
        self.assertFalse(lab.ready(rows[1:]))

    def test_isolated_configuration_and_cleanup_on_failure(self):
        tools = {k:k for k in ("node", "npm", "initdb", "pg_ctl", "mosquitto_passwd", "mosquitto")}
        calls = []
        def fake_start(*args, **kwargs):
            child = Mock()
            child.poll.return_value = None
            calls.append((args[0], kwargs["env"], child))
            return child

        with tempfile.TemporaryDirectory() as folder, patch.object(lab, "run"), \
                patch("subprocess.Popen", side_effect=fake_start), \
                patch("socket.create_connection"), patch.object(lab, "free_port", return_value=24432), \
                patch("urllib.request.build_opener") as client:
            client.return_value.open.side_effect = OSError("test stop")
            with self.assertRaisesRegex(OSError, "test stop"):
                lab.lab(tools, Path(folder), True)
            self.assertEqual(len(calls), 7)
            api = calls[0][1]
            self.assertEqual(api["DB_HOST"], "127.0.0.1")
            self.assertEqual(calls[-1][1]["BACKEND_API_TOKEN"], api["BACKEND_API_TOKEN"])
            self.assertNotIn(api["DB_PASSWORD"], calls[-1][1].values())
            for _, _, proc in calls:
                proc.terminate.assert_called_once()


if __name__ == "__main__":
    unittest.main()
