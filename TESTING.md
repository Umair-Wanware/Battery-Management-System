# Testing

## Host tests

```bash
cmake -S . -B build-host
cmake --build build-host
ctest --test-dir build-host --output-on-failure
```

The suites cover exact protocol encoding, decoding, CRC corruption, invalid inputs, SOC behavior, fault detection, and AI classifications.

## Firmware build

```bash
pio run -e application
```

## Synthetic AI dataset

```bash
python3 tools/synthetic_ai_dataset.py
```

The dataset is generated in tools/ and is for development only.

## Hardware validation still required

- ADC calibration
- Battery thresholds and chemistry configuration
- SPI master and receiver interoperability
- Communication timeout behavior
- Stack and timing measurements
