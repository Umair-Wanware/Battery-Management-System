#include "ai_model.hpp"
#include "battery_model_int8.hpp"

#include "math.h"

AiAssessment AiModel::assess(const SensorPacket& packet){
    if(!isfinite(packet.temperature) || !isfinite(packet.voltage) ||
        !isfinite(packet.current) || !isfinite(packet.soc)){
        return AiAssessment::ANOMALY;
    }

    if(packet.temperature < -40.0f || packet.temperature > 125.0f ||
        packet.voltage < 0.0f || packet.voltage > 15.0f ||
        packet.current < -100.0f || packet.current > 100.0f ||
        packet.soc < 0.0f || packet.soc > 100.0f){
        return AiAssessment::ANOMALY;
    }

    int32_t temperature = static_cast<int32_t>(packet.temperature * 100.0f);
    int32_t voltage = static_cast<int32_t>(packet.voltage * 1000.0f);
    int32_t current = static_cast<int32_t>(packet.current * 1000.0f);
    int32_t soc = static_cast<int32_t>(packet.soc * 100.0f);

    const int result = BatteryModelInt8::infer(
        temperature,
        voltage,
        current,
        soc
    );

    if(result < static_cast<int>(AiAssessment::NORMAL) ||
        result > static_cast<int>(AiAssessment::POTENTIAL_OVERCURRENT)){
        return AiAssessment::ANOMALY;
    }

    return static_cast<AiAssessment>(result);
}
