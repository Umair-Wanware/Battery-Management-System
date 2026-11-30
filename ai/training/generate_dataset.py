import csv
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

from battery_simulator import BatteryConfig, BatterySimulator

RANDOM_SEED = 2026
SEQUENCE_COUNT = 1000
SAMPLES_PER_SEQUENCE = 180
SAMPLING_INTERVAL_S = 10

LABEL_MAP = {
    "normal": 0,
    "anomaly": 1,
    "potential_overheating": 2,
    "potential_overcurrent": 3,
}


def clamp(value, low, high):
    return max(low, min(high, value))


def scenario_profile(scenario, step, rng):
    phase = step / SAMPLES_PER_SEQUENCE
    if scenario == "normal_charging":
        return -rng.uniform(1.0, 2.5), "charging"
    if scenario == "normal_discharging":
        return rng.uniform(0.8, 3.0), "discharging"
    if scenario == "idle":
        return rng.uniform(-0.05, 0.05), "idle"
    if scenario == "potential_overheating":
        return rng.uniform(2.0, 4.5), "discharging"
    if scenario == "potential_overcurrent":
        return rng.choice([-1.0, 1.0]) * rng.uniform(5.2, 7.0), "discharging" if phase >= 0 else "charging"
    if scenario == "undervoltage":
        return rng.uniform(3.5, 5.5), "discharging"
    if scenario == "abnormal_soc":
        return rng.choice([-2.5, 2.5, 0.0]), "idle"
    return rng.choice([-3.0, -1.0, 0.0, 1.0, 3.0, 5.5]), "mixed"


def scenario_label(scenario):
    if scenario == "potential_overheating":
        return "potential_overheating"
    if scenario == "potential_overcurrent":
        return "potential_overcurrent"
    if scenario in ("undervoltage", "abnormal_soc", "combined_abnormalities"):
        return "anomaly"
    return "normal"


def inject_data_quality(row, scenario, step, rng, fault_probability):
    if rng.random() >= fault_probability:
        return row, "valid"
    fault_type = rng.choice(["missing_temperature", "missing_voltage", "missing_current", "stuck_sensor"])
    if fault_type == "stuck_sensor":
        row["temperature_c"] = 25.0
        row["voltage_v"] = 11.1
        row["current_a"] = 0.0
    elif fault_type == "missing_temperature":
        row["temperature_c"] = np.nan
    elif fault_type == "missing_voltage":
        row["voltage_v"] = np.nan
    elif fault_type == "missing_current":
        row["current_a"] = np.nan
    return row, fault_type


def generate_dataset(output_dir, sequence_count=SEQUENCE_COUNT, samples_per_sequence=SAMPLES_PER_SEQUENCE,
                    sampling_interval=SAMPLING_INTERVAL_S, seed=RANDOM_SEED, fault_probability=0.02):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    np.random.seed(seed)
    scenarios = [
        "normal_charging",
        "normal_discharging",
        "idle",
        "potential_overheating",
        "potential_overcurrent",
        "undervoltage",
        "abnormal_soc",
        "combined_abnormalities",
    ]
    csv_path = output_dir / "battery_sequences.csv"
    fieldnames = [
        "sequence_id", "timestamp_s", "temperature_c", "voltage_v", "current_a",
        "soc_percent", "operating_mode", "scenario", "label", "label_id", "data_quality",
    ]
    total = 0
    class_counts = {name: 0 for name in LABEL_MAP}
    mode_counts = {}

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for sequence_index in range(sequence_count):
            scenario = scenarios[sequence_index % len(scenarios)]
            initial_soc = rng.uniform(20.0, 90.0)
            if scenario == "normal_charging":
                initial_soc = rng.uniform(15.0, 70.0)
            elif scenario == "normal_discharging":
                initial_soc = rng.uniform(55.0, 95.0)
            elif scenario == "undervoltage":
                initial_soc = rng.uniform(5.0, 15.0)
            elif scenario == "abnormal_soc":
                initial_soc = rng.uniform(25.0, 75.0)

            config = BatteryConfig(initial_soc=initial_soc)
            simulator = BatterySimulator(config, seed + sequence_index)
            ambient = rng.uniform(20.0, 27.0)
            base_temperature = rng.uniform(24.0, 28.0)
            simulator.temperature = base_temperature

            for step in range(samples_per_sequence):
                current, operating_mode = scenario_profile(scenario, step, rng)
                if scenario == "potential_overheating":
                    ambient = 30.0 + 8.0 * (step / samples_per_sequence)
                    simulator.update_temperature(current, sampling_interval, ambient)
                elif scenario == "combined_abnormalities" and step > samples_per_sequence // 2:
                    current = rng.uniform(5.5, 7.0)

                sample = simulator.step(current, sampling_interval, ambient)
                temperature = sample["temperature_c"]
                if scenario == "potential_overheating":
                    temperature = 48.0 + 20.0 * (step / samples_per_sequence) + rng.gauss(0.0, 0.35)
                if scenario == "undervoltage":
                    temperature = clamp(temperature, 20.0, 45.0)
                if scenario == "abnormal_soc" and step > samples_per_sequence // 2:
                    simulator.soc = clamp(simulator.soc + rng.uniform(-4.0, 4.0), 0.0, 100.0)
                    sample["soc_percent"] = simulator.soc
                if scenario == "combined_abnormalities":
                    if step > samples_per_sequence // 2:
                        temperature = 58.0 + 8.0 * (step / samples_per_sequence) + rng.gauss(0.0, 0.25)

                row = {
                    "sequence_id": sequence_index,
                    "timestamp_s": step * sampling_interval,
                    "temperature_c": temperature,
                    "voltage_v": sample["voltage_v"],
                    "current_a": sample["current_a"],
                    "soc_percent": sample["soc_percent"],
                    "operating_mode": operating_mode,
                    "scenario": scenario,
                    "label": scenario_label(scenario),
                    "label_id": LABEL_MAP[scenario_label(scenario)],
                    "data_quality": "valid",
                }
                row, data_quality = inject_data_quality(
                    row, scenario, step, rng, fault_probability
                )
                row["data_quality"] = data_quality
                writer.writerow(row)
                class_counts[row["label"]] += 1
                mode_counts[row["operating_mode"]] = mode_counts.get(row["operating_mode"], 0) + 1
                total += 1

    feature_names = ["temperature_c", "voltage_v", "current_a", "soc_percent"]
    feature_ranges = {name: [float("inf"), float("-inf")] for name in feature_names}
    missing_value_count = 0
    with csv_path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            for name in feature_names:
                value = row[name].strip()
                if value == "":
                    missing_value_count += 1
                    continue
                numeric_value = float(value)
                if not math.isfinite(numeric_value):
                    missing_value_count += 1
                    continue
                feature_ranges[name][0] = min(feature_ranges[name][0], numeric_value)
                feature_ranges[name][1] = max(feature_ranges[name][1], numeric_value)

    summary = {
        "sequence_count": sequence_count,
        "record_count": total,
        "samples_per_sequence": samples_per_sequence,
        "sampling_interval_s": sampling_interval,
        "random_seed": seed,
        "class_distribution": class_counts,
        "operating_mode_distribution": mode_counts,
        "feature_ranges": feature_ranges,
        "missing_value_count": missing_value_count,
        "sequence_lengths": {
            "minimum": samples_per_sequence,
            "maximum": samples_per_sequence,
        },
        "generator": "ai/training/generate_dataset.py",
    }
    summary_path = output_dir / "dataset_summary.json"
    with summary_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)
    return csv_path, summary_path


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parents[1] / "dataset" / "generated"
    csv_path, summary_path = generate_dataset(base_dir)
    print(csv_path)
    print(summary_path)
