# INT8 Quantization Report

## Audit Summary

The existing FP32 model has 76 parameters and is a Linear(4,8), ReLU, Linear(8,4) network. The held-out synthetic evaluation is 90.35% accurate with 0.927 macro F1.

The existing result was based on 700 training sequences, 150 validation sequences, and 150 test sequences. Sequence IDs do not overlap between splits. Missing and stuck sensor rows are excluded from model inputs. Sequence metadata, timestamps, operating mode, scenario, and labels are not used as features.

The scenario field is used only to derive synthetic labels. Overheating and overcurrent classes are strongly separated by generated operating conditions, which can inflate class performance. Combined abnormalities and low-SOC anomaly cases are less clearly separated. These results do not establish real battery accuracy or safety performance.

## Quantization Method

Post-training symmetric per-tensor INT8 quantization was used.

- FP32 weights remain the reference.
- Normalized inputs use a symmetric INT8 scale.
- Layer-one weights use INT8.
- Layer-one bias values use INT32 and are scaled by input and weight scales.
- Hidden activations use symmetric INT8 with ReLU.
- Layer-two weights use INT8.
- Layer-two bias values use INT32.
- Output logits use symmetric INT32 requantized values for argmax.

Normalization values are exported with fixed native sensor scales:

- Temperature: 100 units per degree Celsius.
- Voltage: 1000 units per volt.
- Current: 1000 units per amp.
- SOC: 100 units per percent.

The C++ engine uses Q16 requantization factors and int32/int64 integer arithmetic. It contains no dynamic allocation, STL containers, floating-point inference, or framework runtime.

For INT8 activations limited to [-127, 127], a hidden-layer dot product is bounded by 4 × 127 × 127 = 64,516 before its INT32 bias; the largest absolute hidden bias is 4,560. An output-layer dot product is bounded by 8 × 127 × 127 = 129,032 before its bias; the largest absolute output bias is 307. Both fit safely in signed INT32. The Q16 products also fit comfortably in INT64. Input subtraction promotes to INT64 before subtraction; even full INT32 input extremes multiplied by the largest exported input coefficient remain within INT64, and the quantized result is clamped before casting to INT8.

## Held-Out Comparison

The FP32 held-out accuracy is 90.35%.

The INT8 held-out accuracy is 89.10%.

FP32/INT8 prediction agreement is 95.75%.

There are 1,126 prediction mismatches across 26,464 valid test records. These measurements use the same fixed-point input conversion and requantization path as the embedded C++ implementation.

## Target Memory Estimate

- Layer-one weights: 32 bytes.
- Layer-one biases: 32 bytes.
- Layer-two weights: 32 bytes.
- Layer-two biases: 16 bytes.
- Total parameter and bias storage: 112 bytes.
- Hidden activation storage: 8 bytes.
- Output activation storage: 16 bytes.
- Raw and working local storage estimate: 64 bytes.

These values exclude normalization constants, code size, external framework code, and FreeRTOS integration overhead.

## Operation Count

One inference performs:

- 32 hidden-layer multiply-add operations.
- 8 hidden-bias additions.
- 8 ReLU operations.
- 32 output-layer multiply-add operations.
- 4 output-bias additions.
- 3 argmax comparisons.
- 64 total multiply-add operations.

Host timing and STM32 target timing are not interchangeable. Target execution timing remains unmeasured.
