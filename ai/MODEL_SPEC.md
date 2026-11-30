# Model Specification

## Model

The model is a 4-8-4 fully connected PyTorch network:

- Linear 4 to 8
- ReLU
- Linear 8 to 4

Features are temperature, voltage, current, and SOC. Sequence metadata and labels are never model features.

Normalization is calculated only from training sequences. Parameters are stored in ai/models/normalization.json.

## Classes

- 0 normal
- 1 anomaly
- 2 potential_overheating
- 3 potential_overcurrent

The model uses cross-entropy loss and Adam.

## Measured artifact

The latest synthetic test run produced:

- 76 floating-point parameters
- 304 bytes of floating-point parameter storage
- 76 bytes of INT8 parameter storage
- 2,811-byte saved state-dictionary file
- 90.35% held-out sequence accuracy
- 0.927 macro F1
- 0.089 microseconds per record host inference latency

Overfitting was not detected by the configured validation-loss check.

## Deployment feasibility

The 76 parameters fit comfortably by parameter count. A full TFLite runtime is not yet integrated and may impose substantial overhead on STM32F103RB. CMSIS-NN and custom fixed-point C++ implementations remain candidate deployment paths.

Estimated 76-byte INT8 weight storage excludes activation buffers, normalization constants, runtime state, and framework overhead. Runtime RAM and stack remain unmeasured on target hardware.
