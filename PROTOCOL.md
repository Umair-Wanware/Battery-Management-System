# SPI Protocol

The protocol frame is 16 bytes.

| Offset | Size | Field | Format |
|---|---:|---|---|
| 0 | 2 | Magic | Little-endian 0xAA55 |
| 2 | 1 | Version | 1 |
| 3 | 1 | Flags | 0 |
| 4 | 2 | Temperature | Signed degrees Celsius multiplied by 100 |
| 6 | 2 | Voltage | Millivolts |
| 8 | 2 | Current | Signed milliamps |
| 10 | 2 | SOC | Percentage multiplied by 100 |
| 12 | 1 | Fault | Bit flags |
| 13 | 1 | Sequence | Wrapped 8-bit sequence |
| 14 | 2 | CRC | CRC-16/MODBUS |

CRC-16/MODBUS uses initial value 0xFFFF and polynomial 0xA001. It covers bytes 0 through 13. The CRC is stored least-significant byte first.

PacketSerializer provides independent encoding and decoding. Decoder validation covers frame length, magic, version, CRC, and SOC range.
