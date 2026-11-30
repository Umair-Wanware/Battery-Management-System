# AI Model

The firmware `AiModel` now invokes the trained 4-8-4 INT8 network exported from the synthetic PyTorch model. Model classes are `NORMAL`, `ANOMALY`, `POTENTIAL_OVERHEATING`, and `POTENTIAL_OVERCURRENT`, with IDs matching the exported class mapping.

The network layers, normalization, activation, and argmax use integer arithmetic. The existing `SensorPacket` carries floats, so `AiModel` performs a boundary conversion to scaled integers before inference. Invalid, non-finite, or out-of-domain values return `ANOMALY`. The network itself does not use floating-point inference, dynamic allocation, STL containers, an external runtime, or an FPU.

The result remains advisory. `Algorithms::checkFault` continues to determine deterministic fault bits independently. AI does not change or clear those bits.

## Synthetic evaluation

The FP32 model achieved 90.35% held-out accuracy and 0.927 macro F1 on synthetic development sequences. The exported integer path achieved 89.10% accuracy, 0.9166 macro F1, and 95.75% prediction agreement with FP32 across 26,464 held-out records.

The data uses scenario-derived labels. High performance on generated overheating and overcurrent classes may reflect the synthetic scenario design. These metrics do not establish real-world battery performance, protection correctness, or safety.

## Target implementation

The standalone engine is [battery_model_int8.cpp](./ai/export/battery_model_int8.cpp). The application compiles it through a thin source wrapper in `lib/application/`, avoiding duplicated parameter data.

The engine uses 112 bytes of INT8 weights and INT32 biases, 28 bytes of input/hidden/output activation storage, and 64 multiply-add operations. Cortex-M3 compiler `-fstack-usage` reports 80 bytes for `infer` and 24 bytes for its `AiModel::assess` caller. Actual FreeRTOS stack high-water usage and inference timing remain unmeasured on hardware.