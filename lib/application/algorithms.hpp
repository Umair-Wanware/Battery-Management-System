#pragma once

#include <stdint.h>
#include "sensor_packet.hpp"

class Algorithms {
    public:
    uint16_t calculateCRC16(const uint8_t* data, uint16_t length);
    uint8_t checkFault(const SensorPacket& packet);
    float calculateSOC(float current, float dt);
    float ADC_ToCurr(uint16_t adc);
    float ADC_ToVolt(uint16_t adc);
    float ADC_ToTemp(uint16_t adc);
    bool initializeSOC(float initialSoc);
    bool setCapacity(float ampHours);
    bool setEfficiency(float efficiency);

    private:
    float soc = 50.0f;
    float ratedCapacity = 10.0f;
    float efficiency = 0.95f;
};