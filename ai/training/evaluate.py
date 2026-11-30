import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.metrics import precision_recall_fscore_support

from model import TinyBatteryNetwork

FEATURES = ["temperature_c", "voltage_v", "current_a", "soc_percent"]

def load_dataset(csv_path):
    frame = pd.read_csv(csv_path)
    valid = frame["data_quality"].eq("valid")
    frame = frame.loc[valid].copy()
    frame = frame.dropna(subset=FEATURES)
    numeric = frame[FEATURES].apply(pd.to_numeric, errors="coerce")
    frame = frame.loc[numeric.notna().all(axis=1)]
    return frame


def split_sequences(frame, seed=2026):
    sequence_ids = np.array(sorted(frame["sequence_id"].unique()), dtype=np.int64)
    rng = np.random.default_rng(seed)
    rng.shuffle(sequence_ids)
    train_count = int(len(sequence_ids) * 0.70)
    validation_count = int(len(sequence_ids) * 0.15)
    train_ids = sequence_ids[:train_count]
    validation_ids = sequence_ids[train_count:train_count + validation_count]
    test_ids = sequence_ids[train_count + validation_count:]
    return train_ids, validation_ids, test_ids


def validate_dataset(frame):
    errors = []
    numeric = frame[FEATURES].apply(pd.to_numeric, errors="coerce")
    valid_rows = frame["data_quality"].eq("valid")
    if not np.isfinite(numeric.loc[valid_rows].to_numpy()).all():
        errors.append("Non-finite values exist in valid sensor records.")
    if not frame["label_id"].isin([0, 1, 2, 3]).all():
        errors.append("Invalid label IDs exist.")
    if frame["soc_percent"].lt(0.0).any() or frame["soc_percent"].gt(100.0).any():
        errors.append("SOC is outside 0-100 percent.")
    if frame["voltage_v"].lt(7.5).any() or frame["voltage_v"].gt(13.5).any():
        errors.append("Voltage is outside the configured simulation boundary.")
    duplicate_count = frame.duplicated(["sequence_id", "timestamp_s"]).sum()
    if duplicate_count:
        errors.append(f"{duplicate_count} duplicate sequence/timestamp combinations exist.")

    lengths = frame.groupby("sequence_id").size()
    if lengths.nunique() != 1:
        errors.append("Sequence lengths are inconsistent.")
    return errors


def validate_splits(frame, train_ids, validation_ids, test_ids):
    train_set = set(train_ids.tolist())
    validation_set = set(validation_ids.tolist())
    test_set = set(test_ids.tolist())
    if train_set & validation_set or train_set & test_set or validation_set & test_set:
        return ["Sequence contamination exists between splits."]
    if train_set | validation_set | test_set != set(frame["sequence_id"].unique().tolist()):
        return ["A sequence is missing from the train/validation/test split."]
    return []


def evaluate_model(csv_path, model_dir, output_dir):
    model_dir = Path(model_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_frame = pd.read_csv(csv_path)
    errors = validate_dataset(raw_frame)
    if errors:
        raise ValueError("; ".join(errors))

    frame = load_dataset(csv_path)
    train_ids, validation_ids, test_ids = split_sequences(frame)
    split_errors = validate_splits(frame, train_ids, validation_ids, test_ids)
    if split_errors:
        raise ValueError("; ".join(split_errors))

    normalization_path = model_dir / "normalization.json"
    with normalization_path.open("r", encoding="utf-8") as file:
        normalization = json.load(file)

    test_frame = frame[frame["sequence_id"].isin(test_ids)].copy()
    values = test_frame[FEATURES].to_numpy(dtype=np.float32)
    mean = np.asarray(normalization["mean"], dtype=np.float32)
    scale = np.asarray(normalization["scale"], dtype=np.float32)
    normalized = (values - mean) / scale

    model = TinyBatteryNetwork(input_size=4, hidden_size=8, output_size=4)
    model.load_state_dict(torch.load(model_dir / "best_model.pt", map_location="cpu", weights_only=True))
    model.eval()

    start = time.perf_counter()
    with torch.no_grad():
        logits = model(torch.from_numpy(normalized))
        predictions = torch.argmax(logits, dim=1).cpu().numpy()
    elapsed = time.perf_counter() - start
    latency_per_record_us = elapsed * 1_000_000 / max(1, len(predictions))

    targets = test_frame["label_id"].to_numpy(dtype=np.int64)
    accuracy = accuracy_score(targets, predictions)
    precision, recall, f1, support = precision_recall_fscore_support(
        targets, predictions, labels=[0, 1, 2, 3], zero_division=0
    )
    macro_f1 = f1_score(targets, predictions, average="macro", zero_division=0)
    matrix = confusion_matrix(targets, predictions, labels=[0, 1, 2, 3])
    report = classification_report(
        targets, predictions, labels=[0, 1, 2, 3],
        target_names=["normal", "anomaly", "potential_overheating", "potential_overcurrent"],
        zero_division=0,
    )

    parameter_count = sum(parameter.numel() for parameter in model.parameters())
    model_file = model_dir / "best_model.pt"
    model_size_bytes = model_file.stat().st_size

    report_data = {
        "dataset": str(csv_path),
        "dataset_status": "synthetic development data, not real battery measurements",
        "test_sequence_count": len(test_ids),
        "test_record_count": len(targets),
        "accuracy": float(accuracy),
        "macro_f1": float(macro_f1),
        "per_class": {
            "normal": {"precision": float(precision[0]), "recall": float(recall[0]), "f1": float(f1[0]), "support": int(support[0])},
            "anomaly": {"precision": float(precision[1]), "recall": float(recall[1]), "f1": float(f1[1]), "support": int(support[1])},
            "potential_overheating": {"precision": float(precision[2]), "recall": float(recall[2]), "f1": float(f1[2]), "support": int(support[2])},
            "potential_overcurrent": {"precision": float(precision[3]), "recall": float(recall[3]), "f1": float(f1[3]), "support": int(support[3])},
        },
        "confusion_matrix": matrix.tolist(),
        "classification_report": report,
        "parameter_count": parameter_count,
        "model_file_bytes": model_size_bytes,
        "floating_point_parameter_bytes": parameter_count * 4,
        "int8_parameter_bytes": parameter_count,
        "host_inference_latency_us_per_record": float(latency_per_record_us),
        "unseen_combination_test": "Not physically validated; synthetic combinations evaluated by held-out sequences.",
    }
    report_path = output_dir / "evaluation.json"
    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report_data, file, indent=2)

    text_path = output_dir / "evaluation.txt"
    with text_path.open("w", encoding="utf-8") as file:
        file.write("Synthetic development model evaluation\n")
        file.write("This result does not represent real battery performance or safety.\n\n")
        file.write(report)
        file.write(f"\nAccuracy: {accuracy:.6f}\n")
        file.write(f"Macro F1: {macro_f1:.6f}\n")
        file.write(f"Parameters: {parameter_count}\n")
        file.write(f"Model file bytes: {model_size_bytes}\n")
        file.write(f"Host latency: {latency_per_record_us:.3f} us per record\n")
    return report_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="ai/dataset/generated/battery_sequences.csv")
    parser.add_argument("--model-dir", default="ai/models")
    parser.add_argument("--output-dir", default="ai/models")
    arguments = parser.parse_args()
    report = evaluate_model(arguments.dataset, arguments.model_dir, arguments.output_dir)
    print(json.dumps(report, indent=2))
