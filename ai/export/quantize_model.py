import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

TRAINING_DIR = Path(__file__).resolve().parents[1] / "training"
sys.path.insert(0, str(TRAINING_DIR))

from model import TinyBatteryNetwork


FEATURES = ["temperature_c", "voltage_v", "current_a", "soc_percent"]
SENSOR_SCALES = np.asarray([100.0, 1000.0, 1000.0, 100.0], dtype=np.float64)
Q16 = 65536


def round_symmetric(value):
    if value >= 0:
        return int(np.floor(value + 0.5))
    return int(np.ceil(value - 0.5))


def quantize_symmetric(values, scale):
    if scale <= 0:
        scale = 1.0
    quantized = np.asarray([
        max(-127, min(127, round_symmetric(float(value) / scale)))
        for value in values.reshape(-1)
    ], dtype=np.int32)
    return quantized


def symmetric_scale(values):
    maximum = float(np.max(np.abs(values)))
    return maximum / 127.0 if maximum > 0 else 1.0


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


def load_inputs(dataset_path):
    frame = pd.read_csv(dataset_path)
    frame = frame.loc[frame["data_quality"].eq("valid")].copy()
    frame = frame.dropna(subset=FEATURES)
    numeric = frame[FEATURES].apply(pd.to_numeric, errors="coerce")
    frame = frame.loc[numeric.notna().all(axis=1)]
    return frame


def quantize_model(dataset_path, model_dir, export_dir):
    dataset_path = Path(dataset_path)
    model_dir = Path(model_dir)
    export_dir = Path(export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    frame = load_inputs(dataset_path)
    train_ids, validation_ids, test_ids = split_sequences(frame)
    train_frame = frame[frame["sequence_id"].isin(train_ids)]
    test_frame = frame[frame["sequence_id"].isin(test_ids)]

    with (model_dir / "normalization.json").open("r", encoding="utf-8") as file:
        normalization = json.load(file)
    mean = np.asarray(normalization["mean"], dtype=np.float32)
    scale = np.asarray(normalization["scale"], dtype=np.float32)

    model = TinyBatteryNetwork(input_size=4, hidden_size=8, output_size=4)
    model.load_state_dict(torch.load(model_dir / "best_model.pt", map_location="cpu", weights_only=True))
    model.eval()

    train_values = train_frame[FEATURES].to_numpy(dtype=np.float32)
    train_normalized = (train_values - mean) / scale
    test_values = test_frame[FEATURES].to_numpy(dtype=np.float32)
    test_normalized = (test_values - mean) / scale

    weight1 = model.network[0].weight.detach().cpu().numpy()
    bias1 = model.network[0].bias.detach().cpu().numpy()
    weight2 = model.network[2].weight.detach().cpu().numpy()
    bias2 = model.network[2].bias.detach().cpu().numpy()

    input_scale = symmetric_scale(train_normalized)
    weight1_scale = symmetric_scale(weight1)
    weight2_scale = symmetric_scale(weight2)

    q_weight1 = quantize_symmetric(weight1, weight1_scale).reshape(weight1.shape)
    q_weight2 = quantize_symmetric(weight2, weight2_scale).reshape(weight2.shape)

    train_input_q = np.asarray([
        max(-127, min(127, round_symmetric(float(value) / input_scale)))
        for value in train_normalized.reshape(-1)
    ], dtype=np.int32).reshape(train_normalized.shape)

    q_bias1 = np.asarray([
        max(-2147483648, min(2147483647,
            round_symmetric(float(value) / (input_scale * weight1_scale))))
        for value in bias1
    ], dtype=np.int32)

    hidden_acc = train_input_q @ q_weight1.T + q_bias1
    factor1 = (input_scale * weight1_scale) / symmetric_scale(np.maximum(hidden_acc, 0))
    with torch.no_grad():
        hidden_float = torch.relu(model.network[0](torch.from_numpy(train_normalized.copy())))
    hidden_scale = symmetric_scale(hidden_float.cpu().numpy())
    factor1 = (input_scale * weight1_scale) / hidden_scale

    hidden_q_reference = np.asarray([
        max(0, min(127, round_symmetric(float(value) * factor1)))
        for value in (train_input_q @ q_weight1.T + q_bias1).reshape(-1)
    ], dtype=np.int32).reshape(-1, 8)

    q_bias2 = np.asarray([
        max(-2147483648, min(2147483647,
            round_symmetric(float(value) / (hidden_scale * weight2_scale))))
        for value in bias2
    ], dtype=np.int32)

    logits_acc = hidden_q_reference @ q_weight2.T + q_bias2
    with torch.no_grad():
        logits_float = model(torch.from_numpy(train_normalized.copy())).cpu().numpy()
    output_scale = symmetric_scale(logits_float)
    factor2 = (hidden_scale * weight2_scale) / output_scale
    logits_q_reference = np.asarray([
        round_symmetric(float(value) * factor2)
        for value in logits_acc.reshape(-1)
    ], dtype=np.int32).reshape(-1, 4)

    factor1_q16 = max(-2147483648, min(2147483647, round_symmetric(factor1 * Q16)))
    mean_fixed = np.rint(mean * SENSOR_SCALES).astype(np.int32)
    scale_fixed = np.rint(scale * SENSOR_SCALES).astype(np.int32)
    input_coefficients = np.asarray([
        round_symmetric(Q16 / (float(scale_fixed[index]) * input_scale))
        for index in range(4)
    ], dtype=np.int32)

    factor2_q16 = max(-2147483648, min(2147483647, round_symmetric(factor2 * Q16)))

    def requantize(value):
        if value >= 0:
            return (int(value) + 32768) // 65536
        return -((-int(value) + 32768) // 65536)

    def quantized_predictions(raw_values):
        raw_fixed = np.asarray([
            [
                int(np.float32(value) * np.float32(SENSOR_SCALES[index]))
                for index, value in enumerate(row)
            ]
            for row in raw_values
        ], dtype=np.int64)
        input_q = np.asarray([
            [
                max(-127, min(127, requantize(
                    (int(raw_fixed[row, index]) - int(mean_fixed[index])) *
                    int(input_coefficients[index])
                )))
                for index in range(4)
            ]
            for row in range(len(raw_fixed))
        ], dtype=np.int32)
        hidden_acc = input_q @ q_weight1.T + q_bias1
        hidden_q = np.asarray([
            [max(0, min(127, requantize(int(value) * factor1_q16))) for value in row]
            for row in hidden_acc
        ], dtype=np.int32)
        logits_acc = hidden_q @ q_weight2.T + q_bias2
        logits_q = np.asarray([
            [requantize(int(value) * factor2_q16) for value in row]
            for row in logits_acc
        ], dtype=np.int32)
        return np.argmax(logits_q, axis=1)

    with torch.no_grad():
        fp32_predictions = torch.argmax(
            model(torch.from_numpy(test_normalized.copy())),
            dim=1,
        ).cpu().numpy()
    int8_predictions = quantized_predictions(test_values)
    test_labels = test_frame["label_id"].to_numpy(dtype=np.int64)

    agreement = np.mean(fp32_predictions == int8_predictions)
    fp32_accuracy = np.mean(fp32_predictions == test_labels)
    int8_accuracy = np.mean(int8_predictions == test_labels)
    mismatches = int(np.count_nonzero(fp32_predictions != int8_predictions))
    precision, recall, f1, support = precision_recall_fscore_support(
        test_labels, int8_predictions, labels=[0, 1, 2, 3], zero_division=0
    )
    int8_confusion = confusion_matrix(test_labels, int8_predictions, labels=[0, 1, 2, 3])
    fp32_confusion = confusion_matrix(test_labels, fp32_predictions, labels=[0, 1, 2, 3])
    int8_macro_f1 = f1_score(test_labels, int8_predictions, average="macro", zero_division=0)

    model_data = {
        "format": "symmetric-int8-post-training",
        "architecture": [4, 8, 4],
        "seed": 2026,
        "input_scale": float(input_scale),
        "hidden_scale": float(hidden_scale),
        "output_scale": float(output_scale),
        "weight1_scale": float(weight1_scale),
        "weight2_scale": float(weight2_scale),
        "factor1": float(factor1),
        "factor2": float(factor2),
        "factor1_q16": int(factor1_q16),
        "factor2_q16": int(factor2_q16),
        "normalization": {
            "mean": [float(value) for value in mean],
            "scale": [float(value) for value in scale],
            "features": FEATURES,
            "sensor_scales": [float(value) for value in SENSOR_SCALES],
            "mean_fixed": [int(value) for value in mean_fixed],
            "scale_fixed": [int(value) for value in scale_fixed],
            "input_coefficients": [int(value) for value in input_coefficients],
        },
        "weight1": q_weight1.tolist(),
        "bias1": q_bias1.tolist(),
        "weight2": q_weight2.tolist(),
        "bias2": q_bias2.tolist(),
        "operation_count": {
            "hidden_multiply_adds": 32,
            "hidden_bias_adds": 8,
            "hidden_relu_operations": 8,
            "output_multiply_adds": 32,
            "output_bias_adds": 4,
            "argmax_comparisons": 3,
            "total_multiply_add_operations": 64,
        },
        "memory": {
            "weight1_bytes": int(q_weight1.size),
            "bias1_bytes": int(q_bias1.nbytes),
            "weight2_bytes": int(q_weight2.size),
            "bias2_bytes": int(q_bias2.nbytes),
            "parameter_bytes": int(q_weight1.size + q_bias1.nbytes + q_weight2.size + q_bias2.nbytes),
            "input_activation_bytes": 4,
            "hidden_activation_bytes": 8,
            "output_activation_bytes": 16,
            "stack_bytes_estimate": 80,
        },
    }

    with (export_dir / "battery_model_int8.json").open("w", encoding="utf-8") as file:
        json.dump(model_data, file, indent=2)

    header_path = export_dir / "battery_model_int8.h"
    with header_path.open("w", encoding="utf-8") as file:
        file.write("#pragma once\n")
        file.write("#include <stddef.h>\n")
        file.write("#include <stdint.h>\n")
        file.write("class BatteryModelInt8 {\n")
        file.write("public:\n")
        file.write("    static int infer(int32_t temperature_x100, int32_t voltage_x1000,\n")
        file.write("        int32_t current_x1000, int32_t soc_x100);\n")
        file.write("};\n")

    source_path = export_dir / "battery_model_int8.cpp"
    q_weight1_flat = q_weight1.reshape(-1)
    q_weight2_flat = q_weight2.reshape(-1)
    with source_path.open("w", encoding="utf-8") as file:
        file.write("#include \"battery_model_int8.h\"\n")
        file.write("namespace {\n")
        file.write("constexpr int32_t MEAN_FIXED[4] = {")
        file.write(", ".join(str(int(value)) for value in mean_fixed))
        file.write("};\n")
        file.write("constexpr int32_t SCALE_FIXED[4] = {")
        file.write(", ".join(str(int(value)) for value in scale_fixed))
        file.write("};\n")
        file.write("constexpr int32_t INPUT_COEFFICIENTS[4] = {")
        file.write(", ".join(str(int(value)) for value in input_coefficients))
        file.write("};\n")
        file.write("constexpr int8_t WEIGHT1[32] = {")
        file.write(", ".join(str(int(value)) for value in q_weight1_flat))
        file.write("};\n")
        file.write("constexpr int32_t BIAS1[8] = {")
        file.write(", ".join(str(int(value)) for value in q_bias1))
        file.write("};\n")
        file.write("constexpr int8_t WEIGHT2[32] = {")
        file.write(", ".join(str(int(value)) for value in q_weight2_flat))
        file.write("};\n")
        file.write("constexpr int32_t BIAS2[4] = {")
        file.write(", ".join(str(int(value)) for value in q_bias2))
        file.write("};\n")
        file.write(f"constexpr int32_t FACTOR1_Q16 = {int(factor1_q16)};\n")
        file.write(f"constexpr int32_t FACTOR2_Q16 = {int(factor2_q16)};\n")
        file.write("int32_t clampInt32(int64_t value, int32_t low, int32_t high) {\n")
        file.write("    if(value < low) return low;\n")
        file.write("    if(value > high) return high;\n")
        file.write("    return static_cast<int32_t>(value);\n")
        file.write("}\n")
        file.write("int32_t requantize(int64_t value) {\n")
        file.write("    if(value >= 0) return static_cast<int32_t>((value + 32768) / 65536);\n")
        file.write("    return static_cast<int32_t>((value - 32768) / 65536);\n")
        file.write("}\n")
        file.write("}\n")
        file.write("int BatteryModelInt8::infer(int32_t temperature_x100, int32_t voltage_x1000,\n")
        file.write("    int32_t current_x1000, int32_t soc_x100) {\n")
        file.write("    int32_t raw[4] = {temperature_x100, voltage_x1000, current_x1000, soc_x100};\n")
        file.write("    int8_t input[4];\n")
        file.write("    for(int32_t i = 0; i < 4; ++i) {\n")
        file.write("        int64_t delta = static_cast<int64_t>(raw[i]) - MEAN_FIXED[i];\n")
        file.write("        int64_t quantized = requantize(delta * INPUT_COEFFICIENTS[i]);\n")
        file.write("        input[i] = static_cast<int8_t>(clampInt32(quantized, -127, 127));\n")
        file.write("    }\n")
        file.write("    int8_t hidden[8];\n")
        file.write("    for(int32_t i = 0; i < 8; ++i) {\n")
        file.write("        int32_t accumulator = BIAS1[i];\n")
        file.write("        for(int32_t j = 0; j < 4; ++j) accumulator += WEIGHT1[i * 4 + j] * input[j];\n")
        file.write("        int64_t scaled = static_cast<int64_t>(accumulator) * FACTOR1_Q16;\n")
        file.write("        int64_t requantized = requantize(scaled);\n")
        file.write("        hidden[i] = static_cast<int8_t>(clampInt32(requantized, 0, 127));\n")
        file.write("    }\n")
        file.write("    int32_t logits[4];\n")
        file.write("    for(int32_t i = 0; i < 4; ++i) {\n")
        file.write("        int32_t accumulator = BIAS2[i];\n")
        file.write("        for(int32_t j = 0; j < 8; ++j) accumulator += WEIGHT2[i * 8 + j] * hidden[j];\n")
        file.write("        int64_t scaled = static_cast<int64_t>(accumulator) * FACTOR2_Q16;\n")
        file.write("        logits[i] = requantize(scaled);\n")
        file.write("    }\n")
        file.write("    int32_t best = 0;\n")
        file.write("    for(int32_t i = 1; i < 4; ++i) if(logits[i] > logits[best]) best = i;\n")
        file.write("    return best;\n")
        file.write("}\n")

    report = {
        "fp32_held_out_accuracy": float(fp32_accuracy),
        "int8_held_out_accuracy": float(int8_accuracy),
        "fp32_int8_agreement": float(agreement),
        "int8_macro_f1": float(int8_macro_f1),
        "fp32_confusion_matrix": fp32_confusion.tolist(),
        "int8_confusion_matrix": int8_confusion.tolist(),
        "int8_per_class": {
            "normal": {"precision": float(precision[0]), "recall": float(recall[0]), "f1": float(f1[0]), "support": int(support[0])},
            "anomaly": {"precision": float(precision[1]), "recall": float(recall[1]), "f1": float(f1[1]), "support": int(support[1])},
            "potential_overheating": {"precision": float(precision[2]), "recall": float(recall[2]), "f1": float(f1[2]), "support": int(support[2])},
            "potential_overcurrent": {"precision": float(precision[3]), "recall": float(recall[3]), "f1": float(f1[3]), "support": int(support[3])},
        },
        "prediction_mismatches": mismatches,
        "test_record_count": int(len(test_labels)),
        "test_sequence_count": int(len(test_ids)),
        "parameter_bytes": model_data["memory"]["parameter_bytes"],
        "activation_bytes": 28,
        "stack_bytes_estimate": model_data["memory"]["stack_bytes_estimate"],
    }
    with (export_dir / "quantization_report.json").open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    print(json.dumps(report, indent=2))
    return model_data, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="ai/dataset/generated/battery_sequences.csv")
    parser.add_argument("--model-dir", default="ai/models")
    parser.add_argument("--export-dir", default="ai/export")
    arguments = parser.parse_args()
    quantize_model(arguments.dataset, arguments.model_dir, arguments.export_dir)
