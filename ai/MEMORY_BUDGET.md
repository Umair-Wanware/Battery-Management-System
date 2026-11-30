# Milestone 3 Embedded Inference Memory Budget

## Quantized Model Storage

| Component | Bytes |
|---|---:|
| Layer 1 weights | 32 |
| Layer 1 biases | 32 |
| Layer 2 weights | 32 |
| Layer 2 biases | 16 |
| Total model parameters | 112 |

The 76 parameter values fit in 112 bytes including INT32 biases.

## Runtime Working Data

| Component | Bytes |
|---|---:|
| Input activation | 4 |
| Hidden activations | 8 |
| Output logits | 16 |
| Inference function stack frame | 80 |
| AiModel caller stack frame | 24 |

The standalone C++ engine has no heap allocation and uses fixed arrays. The parameter arrays are compile-time constants and reside in Flash on the target build.

## STM32 Budget Context

STM32F103RB has 20 KB SRAM and 128 KB Flash. The 112-byte parameter payload is small, but the following additional costs are not measured:

- Firmware code for inference.
- Normalization constants and requantization factors.
- FreeRTOS task stack integration.
- Queue and packet structures.
- Existing application and bootloader memory usage.
- Compiler-generated int64 division support.
- CMSIS-NN runtime, if a runtime is later selected.

## Measured Firmware Build

Before integration, the application build used 29,204 bytes Flash and 9,608 bytes RAM. After integration, the build uses 29,832 bytes Flash and 9,608 bytes RAM: a 628-byte Flash increase and no reported static RAM increase.

The Cortex-M3 compiler's `-fstack-usage` report gives 80 bytes for `BatteryModelInt8::infer` and 24 bytes for `AiModel::assess`, a 104-byte direct call-chain frame total. The SensorTask is allocated 256 `StackType_t` entries (1,024 bytes with the current 32-bit port). This static calculation is not a FreeRTOS runtime high-water measurement. Interrupt nesting, the SensorTask::Run caller frame, and runtime stack margin remain unverified.

Inference execution cycles have not been measured on STM32 hardware. The Cortex-M3 build may use software support for 64-bit arithmetic; execution cost must be benchmarked on target.
