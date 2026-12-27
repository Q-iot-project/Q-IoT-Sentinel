"""Select deterministic, labeled, numeric samples from Zaid's local raw Edge-IIoTset CSV.

These are existing dataset observations, not simulated packets or evaluation data.
The input stays local; output contains only the 42 model fields and label metadata.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from .contract import FEATURE_NAMES, validate_features


def select_samples(source, per_class=2):
    if type(per_class) is not int or not 1 <= per_class <= 100:
        raise ValueError("per_class must be in 1..100")
    source = Path(source)
    counts = {0: 0, 1: 0}
    selected = []
    seen = set()
    digest = hashlib.sha256()
    with source.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)
    with source.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        names = reader.fieldnames or []
        if len(names) != len(set(names)) or not set((*FEATURE_NAMES, "Attack_label")) <= set(names):
            raise ValueError("CSV missing exact features or has duplicate columns")
        for row_index, row in enumerate(reader, 1):
            if row.get("Attack_label") not in ("0", "1", "0.0", "1.0"):
                continue
            label = int(float(row["Attack_label"]))
            if counts[label] >= per_class:
                continue
            try:
                features = validate_features({name: float(row[name]) for name in FEATURE_NAMES})
            except (ValueError, TypeError, OverflowError):
                continue  # Missing and non-finite data are never silently filled.
            vector = tuple(features.values())
            if not any(vector) or vector in seen:
                continue  # Avoid ambiguous all-zero or repeated smoke examples.
            selected.append({"metadata": {"source": "Edge-IIoTset_local_csv",
                                          "source_row": row_index, "Attack_label": label,
                                          "Attack_type": row.get("Attack_type") or None},
                             "features": features})
            seen.add(vector)
            counts[label] += 1
            if all(count == per_class for count in counts.values()):
                break
    if any(count != per_class for count in counts.values()):
        raise ValueError(f"insufficient unique finite nonzero labeled rows: {counts}")
    return {"source_sha256": digest.hexdigest(), "samples": selected,
            "note": "Convenience samples from the source dataset; not independent validation."}


def predict_samples(samples, predictor):
    """Invoke the existing internal model with exactly 42 raw numeric features.

    Predictor is injected by caller; no API changes or model loading here.
    """
    return [{"metadata": item["metadata"],
             "prediction": predictor.predict(validate_features(item["features"]))}
            for item in samples]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--per-class", type=int, default=2)
    args = parser.parse_args()
    try:
        data = select_samples(args.source, args.per_class)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Sample selection failed: {exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Selected {len(data['samples'])} source-dataset samples (not model evaluation).")


if __name__ == "__main__":
    main()
