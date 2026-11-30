# AI-BMS — Intelligent Battery Management System

A modular embedded Battery Management System (BMS) developed for the **STM32F103RB** using **Modern C++17**, **STM32 HAL**, and **FreeRTOS**, with an integrated lightweight INT8 neural network for AI-assisted battery condition assessment.

The project combines traditional battery monitoring and deterministic fault detection with resource-efficient edge AI inference designed for a memory-constrained microcontroller.

The project demonstrates production-style embedded firmware architecture including a custom bootloader, RTOS-based task scheduling, battery monitoring algorithms, SPI communication, OLED display, firmware update support, and modular driver development.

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

---

# Bootloader Architecture

```
Power On
    │
    ▼
Initialize Hardware
    │
    ▼
Check Application
    │
    ├──────────────┐
    │              │
 Invalid        Valid
    │              │
Receive FW     Wait For Update
    │              │
Erase Flash     Timeout
    │              │
Receive Image    │
    │             │
Verify CRC ◄─────┘
    │
    ▼
Jump To Application
```

---

# Bootloader Features

- Custom Memory Map
- Custom Linker Script
- Flash Programming
- Firmware Header
- Firmware Validation
- CRC32 Verification
- SPI Firmware Update
- ACK/NACK Protocol
- Packet Sequence Checking
- Safe Jump to Application

---

# FreeRTOS Tasks

| Task | Description |
|------|-------------|
| Sensor Task | Reads ADC values and creates sensor packets |
| Communication Task | Sends packets over SPI |
| Display Task | Updates SSD1306 OLED |
| Idle Hook | Low-power mode using WFI |

---

# Sensor Packet

```cpp
struct SensorPacket
{
    float voltage;
    float temperature;
    float current;

    uint16_t header;
    uint16_t crc;

    uint8_t fault;
    uint8_t soc;
};
```

---

# Battery Algorithms

Implemented algorithms include:

- ADC to Voltage Conversion
- ADC to Current Conversion
- ADC to Temperature Conversion
- State of Charge (SOC)
- Fault Detection
- CRC16 Generation

---

# Drivers

- ADC
- SPI
- UART
- I2C
- SSD1306 OLED
- Flash Driver

---

# Communication Protocol

```
+---------+---------+---------+---------+
| Header  | Payload | CRC16   | Footer  |
+---------+---------+---------+---------+
```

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
