# Dataset Specification

## Synthetic battery assumptions

- 3-series Li-ion pack.
- 12.6 V maximum assumed voltage.
- 11.1 V nominal assumed voltage.
- 9.0 V illustrative lower pack voltage.
- 10 Ah configurable capacity.
- 10-second sampling interval.
- 180 samples per sequence.
- 1,000 initial sequences.
- Random seed 2026.

These parameters are synthetic-development assumptions, not validated protection settings.

## Sequence fields

- sequence_id
- timestamp_s
- temperature_c
- voltage_v
- current_a
- soc_percent
- operating_mode
- scenario
- label
- label_id
- data_quality

Positive current represents discharge. Negative current represents charge. Zero current represents idle.

The data-quality field identifies missing or stuck sensor faults. Missing and stuck records are excluded from neural-network features.

## Scenarios

- normal_charging
- normal_discharging
- idle
- potential_overheating
- potential_overcurrent
- undervoltage
- abnormal_soc
- combined_abnormalities

## Split

Sequence IDs are shuffled with seed 2026 and divided by complete sequences: 70% training, 15% validation, 15% testing.
