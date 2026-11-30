#include "packet_serializer.hpp"
#include "math.h"

namespace {
    constexpr uint16_t FRAME_MAGIC = 0xAA55;
    constexpr uint8_t PROTOCOL_VERSION = 1;
    constexpr uint8_t FRAME_FLAGS = 0;

    bool convertToInt16(float value, float scale, int16_t& result){
        if(!isfinite(value)) return false;
        const float scaled = value * scale;
        const float rounded = (scaled >= 0.0f) ? scaled + 0.5f : scaled - 0.5f;
        if(rounded < -32768.0f || rounded > 32767.0f) return false;
        result = static_cast<int16_t>(rounded);
        return true;
    }

    bool convertToUInt16(float value, float scale, uint16_t& result){
        if(!isfinite(value) || value < 0.0f) return false;
        const float scaled = value * scale;
        const float rounded = scaled + 0.5f;
        if(rounded > 65535.0f) return false;
        result = static_cast<uint16_t>(rounded);
        return true;
    }

    uint16_t readU16LE(const uint8_t* input){
        return static_cast<uint16_t>(input[0]) |
            (static_cast<uint16_t>(input[1]) << 8);
    }

    int16_t readI16LE(const uint8_t* input){
        return static_cast<int16_t>(readU16LE(input));
    }
}

void PacketSerializer::writeU16LE(uint8_t* output, uint16_t value){
    output[0] = static_cast<uint8_t>(value & 0xFF);
    output[1] = static_cast<uint8_t>((value >> 8) & 0xFF);
}

void PacketSerializer::writeI16LE(uint8_t* output, int16_t value){
    writeU16LE(output, static_cast<uint16_t>(value));
}

uint16_t PacketSerializer::calculateCRC16(const uint8_t* data, size_t length){
    if(data == nullptr) return 0;
    uint16_t crc = 0xFFFF;
    for(size_t i = 0; i < length; ++i){
        crc ^= data[i];
        for(uint8_t bit = 0; bit < 8; ++bit){
            if(crc & 0x0001){
                crc = (crc >> 1) ^ 0xA001;
            } else {
                crc >>= 1;
            }
        }
    }
    return crc;
}

bool PacketSerializer::encode(const SensorPacket& data, uint8_t sequence, uint8_t* output, size_t capacity){
    if(output == nullptr || capacity < FRAME_SIZE) return false;

    int16_t temperature;
    int16_t current;
    uint16_t voltage;
    uint16_t soc;

    if(!convertToInt16(data.temperature, 100.0f, temperature)) return false;
    if(!convertToUInt16(data.voltage, 1000.0f, voltage)) return false;
    if(!convertToInt16(data.current, 1000.0f, current)) return false;
    if(!isfinite(data.soc) || data.soc < 0.0f || data.soc > 100.0f) return false;
    if(!convertToUInt16(data.soc, 100.0f, soc)) return false;

    writeU16LE(&output[0], FRAME_MAGIC);
    output[2] = PROTOCOL_VERSION;
    output[3] = FRAME_FLAGS;
    writeI16LE(&output[4], temperature);
    writeU16LE(&output[6], voltage);
    writeI16LE(&output[8], current);
    writeU16LE(&output[10], soc);
    output[12] = data.fault;
    output[13] = sequence;

    const uint16_t crc = calculateCRC16(output, 14);
    writeU16LE(&output[14], crc);

    return true;
}

bool PacketSerializer::decode(const uint8_t* input, size_t length, DecodedPacket& packet){
    if(input == nullptr || length != FRAME_SIZE) return false;
    if(readU16LE(&input[0]) != FRAME_MAGIC) return false;
    if(input[2] != PROTOCOL_VERSION) return false;

    const uint16_t storedCrc = readU16LE(&input[14]);
    const uint16_t calculatedCrc = calculateCRC16(input, 14);
    if(storedCrc != calculatedCrc) return false;

    const int16_t temperature = readI16LE(&input[4]);
    const uint16_t voltage = readU16LE(&input[6]);
    const int16_t current = readI16LE(&input[8]);
    const uint16_t soc = readU16LE(&input[10]);

    if(soc > 10000) return false;

    packet.data.temperature = temperature / 100.0f;
    packet.data.voltage = voltage / 1000.0f;
    packet.data.current = current / 1000.0f;
    packet.data.soc = soc / 100.0f;
    packet.data.fault = input[12];
    packet.sequence = input[13];
    return true;
}