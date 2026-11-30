#include <assert.h>
#include <math.h>

#include "ai_model.hpp"
#include "sensor_packet.hpp"

int main(){
    AiModel model;

    SensorPacket normal = {25.0f, 12.0f, 1.0f, 80.0f, 0, 0};
    assert(model.assess(normal) == AiAssessment::NORMAL);

    SensorPacket overheating = {61.0f, 12.0f, 1.0f, 80.0f, 0, 0};
    assert(model.assess(overheating) == AiAssessment::POTENTIAL_OVERHEATING);

    SensorPacket overcurrent = {25.0f, 12.0f, 6.0f, 80.0f, 0, 0};
    assert(model.assess(overcurrent) == AiAssessment::POTENTIAL_OVERCURRENT);

    SensorPacket abnormal = {50.0f, 8.5f, 4.0f, 5.0f, 0, 0};
    assert(model.assess(abnormal) == AiAssessment::ANOMALY);

    SensorPacket undervoltage = {25.0f, 8.5f, 1.0f, 50.0f, 0, 0};
    assert(model.assess(undervoltage) == AiAssessment::ANOMALY);

    SensorPacket combined = {65.0f, 8.5f, 6.0f, 5.0f, 0, 0};
    assert(model.assess(combined) == AiAssessment::ANOMALY);

    SensorPacket minimum = {-40.0f, 0.0f, -100.0f, 0.0f, 0, 0};
    AiAssessment minimumAssessment = model.assess(minimum);
    assert(static_cast<uint8_t>(minimumAssessment) <=
        static_cast<uint8_t>(AiAssessment::POTENTIAL_OVERCURRENT));

    SensorPacket maximum = {125.0f, 15.0f, 100.0f, 100.0f, 0, 0};
    AiAssessment maximumAssessment = model.assess(maximum);
    assert(static_cast<uint8_t>(maximumAssessment) <=
        static_cast<uint8_t>(AiAssessment::POTENTIAL_OVERCURRENT));

    SensorPacket invalid = {NAN, 12.0f, 1.0f, 80.0f, 0, 0};
    assert(model.assess(invalid) == AiAssessment::ANOMALY);

    invalid.temperature = INFINITY;
    assert(model.assess(invalid) == AiAssessment::ANOMALY);

    invalid.temperature = 25.0f;
    invalid.voltage = 100.0f;
    assert(model.assess(invalid) == AiAssessment::ANOMALY);

    invalid.voltage = 12.0f;
    invalid.current = 101.0f;
    assert(model.assess(invalid) == AiAssessment::ANOMALY);

    invalid.current = 1.0f;
    invalid.temperature = 126.0f;
    assert(model.assess(invalid) == AiAssessment::ANOMALY);

    invalid.temperature = 25.0f;
    invalid.soc = 101.0f;
    assert(model.assess(invalid) == AiAssessment::ANOMALY);

    SensorPacket deterministicFault = {25.0f, 12.0f, 1.0f, 80.0f, 0x10, 0};
    assert(model.assess(deterministicFault) == AiAssessment::NORMAL);

    return 0;
}
