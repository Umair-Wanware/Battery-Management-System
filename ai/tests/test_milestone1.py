import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[2]
TRAINING_DIR = ROOT / "ai" / "training"
sys.path.insert(0, str(TRAINING_DIR))

from battery_simulator import BatteryConfig, BatterySimulator
from generate_dataset import generate_dataset
from model import TinyBatteryNetwork
from evaluate import split_sequences, validate_splits
from train import load_dataset, split_sequences as train_split_sequences


class BatterySimulatorTests(unittest.TestCase):
    def test_soc_direction_and_bounds(self):
        config = BatteryConfig(initial_soc=50.0)
        charging = BatterySimulator(config, seed=2026)
        charging_soc = charging.update_soc(-2.0, 10.0)
        discharging = BatterySimulator(config, seed=2026)
        discharging_soc = discharging.update_soc(2.0, 10.0)
        self.assertGreater(charging_soc, 50.0)
        self.assertLess(discharging_soc, 50.0)
        self.assertGreaterEqual(discharging_soc, 0.0)
        self.assertLessEqual(charging_soc, 100.0)

    def test_voltage_response_and_temperature(self):
        simulator = BatterySimulator(BatteryConfig(initial_soc=50.0), seed=2026)
        idle = simulator.calculate_voltage(50.0, 0.0)
        discharge = simulator.calculate_voltage(50.0, 3.0)
        charge = simulator.calculate_voltage(50.0, -3.0)
        self.assertLess(discharge, idle)
        self.assertGreater(charge, idle)

        temperatures = []
        for _ in range(20):
            temperatures.append(simulator.update_temperature(5.0, 10.0, 25.0))
        self.assertTrue(all(np.isfinite(temperatures)))
        self.assertLess(max(temperatures) - min(temperatures), 100.0)

    def test_reproducibility(self):
        first = BatterySimulator(BatteryConfig(initial_soc=50.0), seed=2026)
        second = BatterySimulator(BatteryConfig(initial_soc=50.0), seed=2026)
        for _ in range(100):
            first_step = first.step(2.0, 10.0, 25.0)
            second_step = second.step(2.0, 10.0, 25.0)
            self.assertEqual(first_step, second_step)


class DatasetTests(unittest.TestCase):
    def test_generated_sequences_and_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, summary_path = generate_dataset(
                directory, sequence_count=80, samples_per_sequence=180,
                seed=2026, fault_probability=0.02
            )
            frame = pd.read_csv(csv_path)
            self.assertEqual(frame["sequence_id"].nunique(), 80)
            lengths = frame.groupby("sequence_id").size()
            self.assertTrue((lengths == 180).all())
            self.assertFalse(frame.duplicated(["sequence_id", "timestamp_s"]).any())
            self.assertIn("data_quality", frame.columns)
            self.assertTrue(frame["data_quality"].astype(str).str.startswith("missing_").any())

            train_ids, validation_ids, test_ids = train_split_sequences(frame, 2026)
            train_set = set(train_ids.tolist())
            validation_set = set(validation_ids.tolist())
            test_set = set(test_ids.tolist())
            self.assertEqual(len(train_set & validation_set), 0)
            self.assertEqual(len(train_set & test_set), 0)
            self.assertEqual(len(validation_set & test_set), 0)
            self.assertEqual(
                train_set | validation_set | test_set,
                set(frame["sequence_id"].unique().tolist()),
            )

    def test_model_dimensions_and_label_mapping(self):
        model = TinyBatteryNetwork(input_size=4, hidden_size=8, output_size=4)
        output = model(torch.zeros((32, 4), dtype=torch.float32))
        self.assertEqual(output.shape, (32, 4))
        mapping_path = ROOT / "ai" / "models" / "class_mapping.json"
        if mapping_path.exists():
            mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
            self.assertEqual(set(mapping), {"0", "1", "2", "3"})


if __name__ == "__main__":
    unittest.main()
