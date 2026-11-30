# Architecture

The firmware retains the existing SensorTask, CommunicationTask, PowerTask, and DisplayTask architecture.

SensorTask reads ADC channels, rejects invalid readings, filters measurements, estimates SOC, evaluates deterministic faults, and executes AI assessment. SensorPacket remains the internal float-valued structure.

CommunicationTask receives SensorPacket values from a static FreeRTOS queue and serializes them at the SPI boundary. Invalid measurements are not transmitted.

DisplayTask receives the latest packet through a static FreeRTOS queue and displays measurements.

PowerTask preserves the existing power-state behavior.

AI assessment is advisory and never changes SensorPacket fault bits or battery protection behavior.
