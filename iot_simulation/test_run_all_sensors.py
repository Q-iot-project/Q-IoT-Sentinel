import sys
from unittest.mock import patch, MagicMock

from run_all_sensors import main, BASE_DIR, SENSORS

processes = [MagicMock() for _ in range(3)]

for process in processes:
    process.poll.return_value = None

with patch(
    "run_all_sensors.get_device_config"
) as mock_config:

    with patch(
        "run_all_sensors.subprocess.Popen",
        side_effect=processes
    ) as mock_popen:

        with patch(
            "run_all_sensors.time.sleep",
            side_effect=KeyboardInterrupt
        ):
            main()

        assert mock_config.call_count == 3
        print("PASS: All device configurations checked")

        assert mock_popen.call_count == 3
        print("PASS: Three sensor processes started")

        for index, script in enumerate(SENSORS.values()):

            args = mock_popen.call_args_list[index].args[0]

            assert args == [
                sys.executable,
                "-u",
                str(BASE_DIR / script)
            ]

        print("PASS: Correct sensor scripts launched")

        for process in processes:
            process.terminate.assert_called_once()
            process.wait.assert_called_once_with(timeout=5)

        print("PASS: All sensor processes stopped")

print("\nAll simulator launcher tests passed.")