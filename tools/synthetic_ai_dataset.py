import csv
import random
from pathlib import Path

random.seed(2026)
output = Path("tools/synthetic_ai_dataset.csv")

rows = []
for _ in range(5000):
    temperature = random.uniform(-20.0, 75.0)
    voltage = random.uniform(7.5, 15.5)
    current = random.uniform(-6.0, 6.0)
    soc = random.uniform(0.0, 100.0)

    if temperature > 60.0:
        label = "potential_overheating"
    elif abs(current) > 5.0:
        label = "potential_overcurrent"
    else:
        score = max(0.0, temperature - 45.0) * 2.0
        score += max(0.0, 9.0 - voltage) * 10.0
        score += max(0.0, abs(current) - 3.0) * 1000.0
        score += max(0.0, 10.0 - soc)
        label = "anomaly" if score >= 1500.0 else "normal"

    rows.append((temperature, voltage, current, soc, label))

with output.open("w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["temperature_c", "voltage_v", "current_a", "soc_percent", "label"])
    writer.writerows(rows)

counts = {}
for _, _, _, _, label in rows:
    counts[label] = counts.get(label, 0) + 1

print(f"Generated {len(rows)} rows in {output}")
for label, count in sorted(counts.items()):
    print(f"{label}: {count}")
