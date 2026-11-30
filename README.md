# AI-BMS — Intelligent Battery Management System

A modular embedded Battery Management System (BMS) developed for the **STM32F103RB** using **Modern C++17**, **STM32 HAL**, and **FreeRTOS**, with an integrated lightweight INT8 neural network for AI-assisted battery condition assessment.

The project combines traditional battery monitoring and deterministic fault detection with resource-efficient edge AI inference designed for a memory-constrained microcontroller.

> **Project status:** Software prototype. Firmware builds and reported software tests pass. Physical hardware and real-battery validation are pending.

---

## Features

### Core BMS Firmware
- Modern C++17 firmware architecture
- STM32 HAL integration
- FreeRTOS task scheduling
- Static task and queue allocation
- Battery voltage monitoring
- Battery current monitoring
- Temperature monitoring
- State of Charge (SOC) calculation
- Deterministic fault detection
- Sensor data processing and validation
- Modular driver architecture
- Packet-based communication protocol

### Bootloader and Firmware Management
- Custom STM32 bootloader modules
- Custom linker scripts and memory mapping
- Flash memory driver
- Firmware image header and validation framework
- CRC32 firmware verification
- CRC16 packet validation
- SPI firmware update framework
- ACK/NACK communication protocol
- Packet sequence checking
- Application validation and jump implementation

### Communication and Display
- SPI communication
- UART communication
- I2C driver
- SSD1306 OLED display
- Sensor packet serialization
- Hardware abstraction layer

### Edge AI
- Synthetic battery dataset generation
- PyTorch model training
- FP32 model evaluation
- INT8 model quantization
- Fixed-point C++ inference
- STM32-compatible neural network integration
- AI-assisted anomaly assessment
- Invalid and out-of-domain input handling

---

## Hardware Platform

| Component | Specification |
|---|---|
| Microcontroller | STM32F103RB |
| Architecture | ARM Cortex-M3 |
| Clock | 72 MHz |
| Flash | 128 KB |
| SRAM | 20 KB |
| Display | SSD1306 OLED |
| Voltage sensing | Voltage divider |
| Current sensing | ACS712 |
| Temperature sensing | LM35 |
| Communication controller | ESP32 (planned updater integration) |

The listed hardware represents the intended platform and sensor configuration. Physical integration and calibration have not yet been validated.

---

## Software Stack

| Technology | Purpose |
|---|---|
| C++17 | Application firmware |
| C | Low-level drivers and platform integration |
| STM32 HAL | Hardware abstraction |
| FreeRTOS | Real-time task scheduling |
| PlatformIO | Embedded build system |
| CMake | Host-side testing |
| PyTorch | Neural network training |
| Python | Dataset generation and evaluation |
| VS Code | Development environment |

---

## Project Structure

```text
Battery-Management-System/
│
├── src/
│   └── main.cpp
│
├── lib/
│   ├── application/
│   ├── algorithms/
│   ├── bootloader/
│   ├── drivers/
│   │   ├── adc/
│   │   ├── spi/
│   │   ├── uart/
│   │   └── i2c/
│   └── protocol/
│
├── ai/
│   ├── export/
│   ├── training/
│   ├── tests/
│   ├── MEMORY_BUDGET.md
│   └── QUANTIZATION_REPORT.md
│
├── include/
├── linker/
├── test/
├── tools/
│
├── CMakeLists.txt
├── platformio.ini
├── README.md
└── RELEASE.md
```

---

## Firmware Architecture

```text
                    APPLICATION LAYER
                            │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
      Sensor Task      Communication      Display Task
          │                 Task              │
          │                 │                 │
          └─────────────────┼─────────────────┘
                            │
                       QUEUE SYSTEM
                            │
                    ALGORITHMS MODULE
                            │
             ┌──────────────┼──────────────┐
             │              │              │
          ADC Driver     SPI Driver     UART Driver
             │
          STM32 HAL
```

The application separates sensor acquisition, communication, and display responsibilities through FreeRTOS tasks. Power-management functionality is also represented in the application architecture.

---

## FreeRTOS Tasks

| Task | Responsibility |
|---|---|
| Sensor Task | Acquires and processes sensor data |
| Communication Task | Handles communication and packet transmission |
| Power Task | Handles power-related management |
| Display Task | Updates OLED information |
| Idle Hook | Executes low-power instruction using WFI |

Static allocation is used for application task stacks and queues where implemented.

---

## Battery Monitoring Algorithms

Implemented algorithm components include:

- ADC-to-voltage conversion
- ADC-to-current conversion
- ADC-to-temperature conversion
- State of Charge estimation
- Deterministic fault detection
- CRC16 generation and validation
- Sensor input validation

The SOC algorithm and protection thresholds require calibration against the actual battery and sensing hardware before practical deployment.

---

## AI-Based Battery Assessment

The AI subsystem is developed independently under the `ai/` directory.

Its purpose is to supplement conventional battery monitoring with a compact neural network capable of assessing battery operating conditions.

### Neural Network Architecture

```text
        INPUT LAYER
          4 neurons
              │
              ▼
        HIDDEN LAYER
          8 neurons
              │
              ▼
        OUTPUT LAYER
          4 neurons
```

| Property | Value |
|---|---:|
| Architecture | 4-8-4 |
| Total parameters | 76 |
| Training framework | PyTorch |
| Deployment format | INT8 C++ |
| Inference operations | 64 multiply-accumulate operations |
| Model parameter and bias storage | 112 bytes |
| Activation buffers | 28 bytes |

### Synthetic Battery Dataset

The training dataset represents a 3S lithium-ion battery model with a maximum series voltage target of 12.6 V.

| Dataset property | Value |
|---|---:|
| Total sequences | 1,000 |
| Total records | 180,000 |
| Training sequences | 700 |
| Validation sequences | 150 |
| Test sequences | 150 |
| Samples per sequence | 180 |
| Random seed | 2026 |

The dataset includes synthetic operating scenarios and missing sensor samples. Splitting is performed by sequence to reduce data leakage between training, validation, and test sets.

### Model Evaluation

| Metric | FP32 | INT8 |
|---|---:|---:|
| Accuracy | 90.35% | 89.10% |
| Macro F1 | — | 0.9166 |

FP32/INT8 prediction agreement: **95.75%** across 26,464 held-out test records.

These results measure performance against synthetic dataset labels. They do not establish real-world battery fault-detection accuracy.

### Embedded Inference

The quantized model is integrated through the `AiModel::assess()` interface.

The inference subsystem:
- Uses integer-based neural network computation.
- Uses fixed-point preprocessing and requantization.
- Handles invalid and out-of-domain inputs.
- Includes integer overflow boundary testing.
- Provides advisory battery-condition assessment.

**Safety architecture:** AI inference does not replace deterministic fault detection and cannot override existing deterministic protection flags.

---

## Bootloader Architecture

```text
                 POWER ON
                     │
                     ▼
             INITIALIZE HARDWARE
                     │
                     ▼
              CHECK APPLICATION
                     │
              ┌──────┴──────┐
              │             │
           Invalid         Valid
              │             │
              ▼             ▼
        RECEIVE FIRMWARE  APPLICATION
              │           VALIDATION
              ▼             │
          ERASE FLASH       │
              │             │
              ▼             │
        RECEIVE IMAGE       │
              │             │
              ▼             │
          VERIFY CRC32      │
              │             │
              └──────┬──────┘
                     │
                     ▼
             JUMP TO APPLICATION
```

The repository contains bootloader-related modules, flash operations, image validation, and memory-layout support. End-to-end firmware update and recovery behavior still require physical validation.

---

## Communication Protocol

The project uses packet-based communication with CRC16 validation.

```text
+---------+----------------+---------+---------+
| Header  |    Payload     |  CRC16  | Footer  |
+---------+----------------+---------+---------+
```

The application uses packet serialization at the communication boundary. The exact wire format and field layout are defined by the current serializer implementation.

---

## Memory Layout

The application linker configuration reserves the initial Flash region for the bootloader.

```text
Flash Memory
0x08000000
    │
    │ Bootloader Region
    │
0x08004000
    │
    │ Application Region
    │
0x08020000
```

Application linker configuration:

- Application origin: `0x08004000`
- Application region length: `112 KB`

---

## Build Instructions

### Requirements

- PlatformIO Core
- ARM GCC embedded toolchain
- CMake
- Python
- PyTorch and project AI dependencies

### Build Bootloader

```bash
pio run -e bootloader
```

### Build Application

```bash
pio run -e application
```

### Upload Bootloader

```bash
pio run -e bootloader -t upload
```

### Upload Application

```bash
pio run -e application -t upload
```

Uploading requires a compatible programmer/debugger and correctly configured hardware.

### Build Host Tests

```bash
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

### Run AI Tests

Activate the project's Python virtual environment and run:

```bash
python -m pytest ai/tests -v
```

---

## Build and Validation Results

Latest reported normal application build:

| Resource | Used | Available | Usage |
|---|---:|---:|---:|
| Flash | 29,832 bytes | 131,072 bytes | 22.8% |
| Static RAM | 9,608 bytes | 20,480 bytes | 46.9% |

Reported software validation:

| Test | Result |
|---|---|
| PlatformIO application build | PASS |
| CMake/CTest | 3/3 PASS |
| AI Python tests | 9/9 PASS |
| Python/C++ inference parity | PASS |
| INT32 boundary tests | PASS |

Runtime stack headroom, inference latency, and physical sensor accuracy have not yet been measured.

---

## Future Improvements

- Physical STM32 hardware integration
- Sensor calibration
- Runtime FreeRTOS stack monitoring
- INT8 inference benchmarking
- Real battery dataset collection
- Battery State of Health estimation
- ESP32 firmware updater integration
- Bootloader update and recovery validation
- Controlled fault-injection testing
- Hardware safety validation

---

## Learning Objectives

This project demonstrates practical work in:

- Embedded C and Modern C++
- STM32 HAL
- FreeRTOS task scheduling
- Embedded firmware architecture
- Bootloader development
- Flash memory programming
- Custom linker scripts
- Embedded communication protocols
- ADC, SPI, UART, and I2C drivers
- CRC validation
- Fixed-point arithmetic
- INT8 neural network deployment
- Embedded memory optimization
- Host-side firmware testing

---

## Safety Notice

This project is an educational and engineering research prototype.

It is not a certified BMS and must not be used as the sole protection mechanism for lithium-ion batteries. AI predictions are advisory and are not a substitute for validated hardware protection circuits, independent monitoring, or manufacturer-approved battery limits.

---

## Author

**Umair Wanware**

Embedded Systems | Software Developer

GitHub: https://github.com/Umair-Wanware
