
import json
from pathlib import Path
from datetime import datetime, timezone

from attack_simulator.scenarios.attack_scenarios import (
    simulate_sensor_manipulation,
    simulate_replay_attack,
    simulate_abnormal_message_rate,
    simulate_unauthorized_publishing,
    simulate_normal_traffic,
)

from attack_simulator.statistics import generate_statistics


RESULTS_DIR = Path(__file__).resolve().parent / "results"


def save_results(data):
    """Save simulation results to a JSON file."""

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    filename = f"simulation_{timestamp}.json"
    file_path = RESULTS_DIR / filename

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    print(f"\nResults saved successfully: {file_path}")


def display_result(title, result):
    print("\n" + "=" * 55)
    print(f"  {title}")
    print("=" * 55)

    print(json.dumps(result, indent=4, ensure_ascii=False))


def run_all_scenarios():
    scenarios = [
        ("Normal Traffic", simulate_normal_traffic),
        ("Sensor Manipulation", simulate_sensor_manipulation),
        ("Replay Attack", simulate_replay_attack),
        ("Abnormal Message Rate", simulate_abnormal_message_rate),
        ("Unauthorized Publishing", simulate_unauthorized_publishing),
    ]

    all_results = []

    for title, scenario in scenarios:
        result = scenario()

        display_result(title, result)

        all_results.append({
            "scenario": title,
            "result": result,
        })

    simulation_data = {
        "simulation_type": "all_scenarios",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_scenarios": len(all_results),
        "results": all_results,
    }

    statistics = generate_statistics(simulation_data)

    print("\n" + "=" * 55)
    print("             SIMULATION STATISTICS")
    print("=" * 55)

    print(json.dumps(statistics, indent=4, ensure_ascii=False))

    simulation_data["statistics"] = statistics

    save_results(simulation_data)


def main():
    scenarios = {
        "1": ("Normal Traffic", simulate_normal_traffic),
        "2": ("Sensor Manipulation", simulate_sensor_manipulation),
        "3": ("Replay Attack", simulate_replay_attack),
        "4": ("Abnormal Message Rate", simulate_abnormal_message_rate),
        "5": ("Unauthorized Publishing", simulate_unauthorized_publishing),
    }

    while True:
        print("\n" + "=" * 55)
        print("              Q-IoT SENTINEL")
        print("             Security Simulator")
        print("=" * 55)

        print("[1] Normal Traffic")
        print("[2] Sensor Manipulation")
        print("[3] Replay Attack")
        print("[4] Abnormal Message Rate")
        print("[5] Unauthorized Publishing")
        print("[6] Run All Scenarios")
        print("[0] Exit")

        choice = input("\nSelect a scenario: ").strip()

        if choice in scenarios:
            title, scenario = scenarios[choice]
            result = scenario()

            display_result(title, result)

            save_results({
                "simulation_type": title,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "result": result,
            })

        elif choice == "6":
            run_all_scenarios()

        elif choice == "0":
            print("\nExiting Q-IoT Sentinel. Goodbye!")
            break

        else:
            print("\nInvalid choice. Please select 0-6.")


if __name__ == "__main__":
    main()
