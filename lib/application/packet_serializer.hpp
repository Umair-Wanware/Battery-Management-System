#pragma once

#include <stdint.h>
#include <stddef.h>
#include "sensor_packet.hpp"

struct DecodedPacket {
    SensorPacket data;
    uint8_t sequence;
};

class PacketSerializer{
    public:
    static constexpr size_t FRAME_SIZE = 16;
    static bool encode(const SensorPacket& data, uint8_t sequence, uint8_t* output, size_t capacity);
    static bool decode(const uint8_t* input, size_t length, DecodedPacket& packet);
    static uint16_t calculateCRC16(const uint8_t* data, size_t length);

    private:
    static void writeU16LE(uint8_t* output, uint16_t value);
    static void writeI16LE(uint8_t* output, int16_t value);
};