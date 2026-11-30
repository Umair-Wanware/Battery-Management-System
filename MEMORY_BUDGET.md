# Memory and Resource Budget

The latest verified application build reports:

- Flash: 29204 bytes used of 131072 bytes
- RAM: 9608 bytes used of 20480 bytes

The build was performed with PlatformIO for the genericSTM32F103RB application environment.

The AI implementation adds target-compatible integer inference code and performs no heap allocation.

The following values remain pending hardware or runtime measurement:

- FreeRTOS task stack high-water marks
- Heap minimum
- AI inference execution cycles
- Sensor task execution time
- Communication task timing
- SPI physical timing
