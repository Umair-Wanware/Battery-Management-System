# Project Status

The application and host software components are implemented and buildable.

## Implemented

- FreeRTOS application task architecture
- ADC sensor reads with invalid 0xFFFF rejection
- Exponential sensor filtering
- Fixed-point 16-byte packet encoding
- Independent 16-byte packet decoding
- CRC-16/MODBUS encoding and verification
- Coulomb-counting SOC with configurable capacity and efficiency
- Deterministic battery fault flags
- Queue timeout communication fault flag
- Fixed-point integer AI anomaly assessment
- Trained INT8 neural network integrated into AiModel
- CMake host test build
- PlatformIO application build

## Verified

- PlatformIO application build succeeds
- Three host-side CTest suites pass
- Flash usage: 29832 bytes
- SRAM usage: 9608 bytes
- Milestone 2 integer export passes 4/4 host tests
- FP32 held-out accuracy: 90.35%
- INT8 held-out accuracy: 89.10%
- INT8 macro F1: 0.9166
- FP32/INT8 held-out prediction agreement: 95.75%
- INT8 parameter and bias storage: 112 bytes
- Inference function stack frame: 80 bytes; direct AiModel caller: 24 bytes
- Milestone 3 integrated build adds 628 bytes Flash and no reported static SRAM increase
- INT8 model integer inference works through the existing SensorTask AiModel object
- Existing deterministic battery fault flags remain independent

## Milestones 2 and 3

- Synthetic FP32 model remains the reference.
- Per-tensor symmetric INT8 weights and biases are exported under ai/export/.
- A standalone C++ fixed-point inference engine is generated.
- C++ predictions match the quantized Python reference on fixed-vector host tests.
- Sequence splits remain contamination-free.
- The trained network is integrated in AiModel without changing task architecture or SensorPacket.
- Invalid and out-of-domain model inputs map to advisory ANOMALY.
- Existing deterministic fault flags are not overridden.

## Hardware-dependent and external limitations

- Real ADC calibration values have not been established
- Physical battery thresholds require pack-specific approval
- SPI transmission has not been validated with hardware
- SPI decoding is host-tested, but no receiver hardware integration is confirmed
- Real battery SOC data is not included
- Synthetic results do not establish real-world battery performance or safety.
- The sensor interface still uses floating-point SensorPacket values; boundary conversion to scaled integers occurs before the integer network.
- FreeRTOS stack high-water usage and inference execution time require target runtime measurement.
