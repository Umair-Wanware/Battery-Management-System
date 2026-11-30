from dataclasses import dataclass
import math
import random
from typing import Dict, Iterator, Tuple

@dataclass
class BatteryConfig:
    series_cells: int = 3
    max_voltage: float = 12.6
    nominal_voltage: float = 11.1
    lower_voltage: float = 9.0
    capacity_ah: float = 10.0
    internal_resistance_ohm: float = 0.08
    initial_soc: float = 50.0
    ambient_temperature_c: float = 25.0
    thermal_resistance: float = 8.0
    thermal_capacitance: float = 900.0

class BatterySimulator:
    OCV_POINTS: Tuple[Tuple[float, float], ...] = (
        (0.0, 9.6),
        (5.0, 10.05),
        (10.0, 10.35),
        (20.0, 10.65),
        (30.0, 10.85),
        (40.0, 11.05),
        (50.0, 11.25),
        (60.0, 11.45),
        (70.0, 11.70),
        (80.0, 11.95),
        (90.0, 12.25),
        (100.0, 12.60),
    )

    def __init__(self, config: BatteryConfig = None, seed: int = 2026):
        self.config = config if config is not None else BatteryConfig()
        self.rng = random.Random(seed)
        self.soc = min(100.0, max(0.0, self.config.initial_soc))
        self.temperature = self.config.ambient_temperature_c

    def ocv_voltage(self, soc: float) -> float:
        soc = min(100.0, max(0.0, soc))
        if soc <= self.OCV_POINTS[0][0]:
            return self.OCV_POINTS[0][1]
        if soc >= self.OCV_POINTS[-1][0]:
            return self.OCV_POINTS[-1][1]
        for (soc_low, voltage_low), (soc_high, voltage_high) in zip(
            self.OCV_POINTS, self.OCV_POINTS[1:]
        ):
            if soc_low <= soc <= soc_high:
                fraction = (soc - soc_low) / (soc_high - soc_low)
                return voltage_low + fraction * (voltage_high - voltage_low)
        return self.config.nominal_voltage

    def update_soc(self, current_a: float, delta_s: float) -> float:
        delta_soc = (current_a * delta_s / 3600.0) / self.config.capacity_ah * 100.0
        self.soc = min(100.0, max(0.0, self.soc - delta_soc))
        return self.soc

    def calculate_voltage(self, soc: float, current_a: float) -> float:
        terminal_voltage = self.ocv_voltage(soc) - current_a * self.config.internal_resistance_ohm
        return min(self.config.max_voltage, max(7.5, terminal_voltage))

    def update_temperature(self, current_a: float, delta_s: float, ambient_c: float) -> float:
        loss_w = current_a * current_a * self.config.internal_resistance_ohm
        cooling = (ambient_c - self.temperature) / self.config.thermal_resistance
        delta_temp = (loss_w + cooling) * delta_s / self.config.thermal_capacitance
        self.temperature += delta_temp
        self.temperature += (ambient_c - self.temperature) * 0.00001 * delta_s
        return self.temperature

    def step(self, current_a: float, delta_s: float, ambient_c: float = None) -> Dict[str, float]:
        if ambient_c is None:
            ambient_c = self.config.ambient_temperature_c
        soc = self.update_soc(current_a, delta_s)
        voltage = self.calculate_voltage(soc, current_a)
        temperature = self.update_temperature(current_a, delta_s, ambient_c)
        temperature += self.rng.gauss(0.0, 0.02)
        voltage += self.rng.gauss(0.0, 0.008)
        measured_current = current_a + self.rng.gauss(0.0, 0.015)
        return {
            "temperature_c": temperature,
            "voltage_v": voltage,
            "current_a": measured_current,
            "soc_percent": soc,
        }

    def reset(self, soc: float = None):
        if soc is not None:
            self.soc = min(100.0, max(0.0, soc))
        else:
            self.soc = min(100.0, max(0.0, self.config.initial_soc))
        self.temperature = self.config.ambient_temperature_c
