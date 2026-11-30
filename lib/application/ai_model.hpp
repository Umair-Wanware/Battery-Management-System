#pragma once

#include "sensor_packet.hpp"

enum class AiAssessment : uint8_t {
    NORMAL = 0,
    ANOMALY = 1,
    POTENTIAL_OVERHEATING = 2,
    POTENTIAL_OVERCURRENT = 3
};

class AiModel {
    public:
    AiAssessment assess(const SensorPacket& packet);
};
