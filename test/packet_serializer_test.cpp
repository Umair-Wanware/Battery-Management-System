#include <assert.h>
#include <math.h>
#include <stdint.h>

#include "sensor_packet.hpp"
#include "packet_serializer.hpp"

int main(){
    SensorPacket packet;
    packet.temperature = 25.34f;
    packet.voltage = 12.345f;
    packet.current = -1.234f;
    packet.soc = 87.65f;
    packet.fault = 2;

    uint8_t frame[PacketSerializer::FRAME_SIZE];
    assert(PacketSerializer::encode(packet, 7, frame, sizeof(frame)));

    const uint8_t expected[] = {
        0x55, 0xAA, 0x01, 0x00, 0xE6, 0x09, 0x39, 0x30,
        0x2E, 0xFB, 0x3D, 0x22, 0x02, 0x07, 0xE8, 0xC6
    };

    for(size_t i = 0; i < PacketSerializer::FRAME_SIZE; ++i){
        assert(frame[i] == expected[i]);
    }

    DecodedPacket decoded;
    assert(PacketSerializer::decode(expected, PacketSerializer::FRAME_SIZE, decoded));
    assert(decoded.data.temperature > 25.33f && decoded.data.temperature < 25.35f);
    assert(decoded.data.voltage > 12.344f && decoded.data.voltage < 12.346f);
    assert(decoded.data.current > -1.235f && decoded.data.current < -1.233f);
    assert(decoded.data.soc > 87.64f && decoded.data.soc < 87.66f);
    assert(decoded.sequence == 7);
    assert(decoded.data.fault == 2);

    uint8_t corrupted[PacketSerializer::FRAME_SIZE];
    for(size_t i = 0; i < PacketSerializer::FRAME_SIZE; ++i){
        corrupted[i] = expected[i];
    }
    corrupted[14] ^= 0x01;
    assert(!PacketSerializer::decode(corrupted, sizeof(corrupted), decoded));

    corrupted[14] = expected[14];
    corrupted[0] = 0;
    assert(!PacketSerializer::decode(corrupted, sizeof(corrupted), decoded));

    packet.temperature = -25.34f;
    packet.current = 1.234f;
    assert(PacketSerializer::encode(packet, 8, frame, sizeof(frame)));
    assert(frame[4] == 0x1A);
    assert(frame[5] == 0xF6);
    assert(frame[8] == 0xD2);
    assert(frame[9] == 0x04);
    assert(frame[13] == 8);

    assert(!PacketSerializer::encode(packet, 7, nullptr, 16));

    uint8_t smallFrame[15];
    assert(!PacketSerializer::encode(packet, 7, smallFrame, sizeof(smallFrame)));

    packet.temperature = NAN;
    assert(!PacketSerializer::encode(packet, 7, frame, sizeof(frame)));

    packet.temperature = 25.34f;
    packet.voltage = -1.0f;
    assert(!PacketSerializer::encode(packet, 7, frame, sizeof(frame)));

    packet.voltage = 12.345f;
    packet.current = 40.0f;
    assert(!PacketSerializer::encode(packet, 7, frame, sizeof(frame)));

    packet.current = -1.234f;
    packet.soc = 100.01f;
    assert(!PacketSerializer::encode(packet, 7, frame, sizeof(frame)));

    return 0;
}
