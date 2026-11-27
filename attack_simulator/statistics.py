
from collections import Counter


def generate_statistics(simulation_data):
    """
    Generate statistical summary from simulation results.
    """

    results = simulation_data.get("results", [])

    total_scenarios = len(results)

    labels = []
    attack_types = []

    for item in results:
        result = item.get("result", {})
        event = result.get("security_event", {})

        label = event.get("ground_truth_label")

        if label:
            labels.append(label)

        attack_type = event.get("attack_type")

        if attack_type:
            attack_types.append(attack_type)

    label_counts = Counter(labels)
    attack_counts = Counter(attack_types)

    normal_events = label_counts.get("normal", 0)
    attack_events = label_counts.get("attack", 0)

    attack_percentage = (
        (attack_events / total_scenarios) * 100
        if total_scenarios > 0
        else 0
    )

    return {
        "total_scenarios": total_scenarios,
        "normal_events": normal_events,
        "attack_events": attack_events,
        "attack_percentage": round(attack_percentage, 2),
        "attack_distribution": dict(attack_counts),
    }
