#pragma once

#include <stdint.h>

struct SensorPacket {
    float temperature, voltage, current, soc;
    uint8_t fault;
    uint8_t aiAssessment;
};