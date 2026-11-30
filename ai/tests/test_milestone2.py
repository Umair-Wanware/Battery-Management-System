import json
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "ai" / "export"


def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value


def round_integer(value):
    if value >= 0:
        return int(np.floor(value + 0.5))
    return int(np.ceil(value - 0.5))


class Milestone2Tests(unittest.TestCase):
    def setUp(self):
        with (MODEL_DIR / "battery_model_int8.json").open("r", encoding="utf-8") as file:
            self.model = json.load(file)

    def quantized_reference(self, raw):
        normalization = self.model["normalization"]
        mean_fixed = normalization["mean_fixed"]
        input_coefficients = normalization["input_coefficients"]
        input_q = np.asarray([
            clamp(
                round_integer(
                    (int(value) - int(mean_fixed[index])) *
                    int(input_coefficients[index]) / 65536.0
                ),
                -127,
                127,
            )
            for index, value in enumerate(raw)
        ], dtype=np.int32)

        weight1 = np.asarray(self.model["weight1"], dtype=np.int32)
        bias1 = np.asarray(self.model["bias1"], dtype=np.int32)
        hidden_acc = weight1 @ input_q + bias1
        hidden_q = np.asarray([
            clamp(round_integer(float(value) * self.model["factor1"]), 0, 127)
            for value in hidden_acc
        ], dtype=np.int32)

        weight2 = np.asarray(self.model["weight2"], dtype=np.int32)
        bias2 = np.asarray(self.model["bias2"], dtype=np.int32)
        logits_acc = weight2 @ hidden_q + bias2
        logits = np.asarray([
            round_integer(float(value) * self.model["factor2"])
            for value in logits_acc
        ], dtype=np.int32)
        return int(np.argmax(logits))

    def test_exported_cpp_matches_quantized_reference(self):
        cpp = ROOT / "ai" / "export" / "battery_model_int8.cpp"
        header = ROOT / "ai" / "export" / "battery_model_int8.h"
        test_source = ROOT / "ai" / "export" / "battery_model_int8_test.cpp"
        executable = "/tmp/battery_model_int8_test"
        subprocess.run([
            "g++", "-std=c++11", "-I" + str(MODEL_DIR),
            str(test_source), str(cpp), "-o", executable,
        ], check=True)
        output = subprocess.run([executable], check=True, capture_output=True, text=True)
        cpp_predictions = [int(value) for value in output.stdout.strip().splitlines()]

        raw_vectors = [
            [2500, 12000, 1000, 8000],
            [6100, 12000, 1000, 8000],
            [2500, 12000, 6000, 8000],
            [5000, 8500, 4000, 500],
            [-2000, 9000, -6000, 5000],
            [4500, 11000, 3000, 9000],
            [2500, 13000, -1000, 1000],
            [2500, 10000, 5000, 5000],
            [2500, 12000, 0, 10000],
            [3000, 14000, 7000, 2000],
            [-2147483648, 2147483647, -2147483648, -2147483648],
            [2147483647, -2147483648, 2147483647, 2147483647],
        ]
        reference_predictions = [
            self.quantized_reference(raw) for raw in raw_vectors
        ]
        self.assertEqual(cpp_predictions, reference_predictions)

    def test_quantized_report_accuracy(self):
        with (MODEL_DIR / "quantization_report.json").open("r", encoding="utf-8") as file:
            report = json.load(file)
        self.assertEqual(report["test_sequence_count"], 150)
        self.assertGreater(report["fp32_int8_agreement"], 0.95)
        self.assertGreater(report["int8_held_out_accuracy"], 0.88)

    def test_exported_parameters_fit_memory_budget(self):
        memory = self.model["memory"]
        self.assertEqual(memory["parameter_bytes"], 112)
        self.assertEqual(memory["input_activation_bytes"], 4)
        self.assertEqual(memory["hidden_activation_bytes"], 8)
        self.assertEqual(memory["output_activation_bytes"], 16)
        self.assertLessEqual(memory["parameter_bytes"], 1024)
        self.assertEqual(memory["stack_bytes_estimate"], 80)

    def test_fixed_point_q16_factors_are_bounded(self):
        self.assertGreater(self.model["factor1_q16"], 0)
        self.assertGreater(self.model["factor2_q16"], -2147483648)
        self.assertLess(self.model["factor2_q16"], 2147483647)


if __name__ == "__main__":
    unittest.main()
