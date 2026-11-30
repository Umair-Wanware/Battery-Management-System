#include "algorithms.hpp"
#include "sensor_packet.hpp"
#include "math.h"

uint16_t Algorithms::calculateCRC16(const uint8_t* data, uint16_t length){
    uint16_t crc = 0xFFFF;
    while(length--){
        crc ^= *data++;
        for(int i = 0; i < 8; i++){
            if(crc & 0x001){
                crc = (crc >> 1) ^ 0xA001;
            } else {
                crc >>= 1;
            }
        }
    }
    return crc;
}

float Algorithms::ADC_ToTemp(uint16_t adc){
    if(adc == 0xFFFF) return NAN;
    static constexpr float VREF = 3.3f;
    static constexpr float ADC_MAX = 4095.0f;
    float voltage = (adc * VREF) / ADC_MAX;
    return voltage * 100.0f;
}

float Algorithms::ADC_ToCurr(uint16_t adc){
    if(adc == 0xFFFF) return NAN;
    static constexpr float VREF = 3.3f;
    static constexpr float ADC_MAX = 4095.0f;
    static constexpr float OFFSET = 1.65f;
    static constexpr float SENSITIVITY = 0.185f;
    float voltage = (adc * VREF) / ADC_MAX;
    return (voltage - OFFSET) / SENSITIVITY;
}

float Algorithms::ADC_ToVolt(uint16_t adc){
    if(adc == 0xFFFF) return NAN;
    static constexpr float VREF = 3.3f;
    static constexpr float ADC_MAX = 4095.0f;
    static constexpr float divider = 11.0f;
    float pinVoltage = (adc * VREF) / ADC_MAX;
    return pinVoltage * divider;
}

float Algorithms::calculateSOC(float current, float dt){
    if(!isfinite(current) || !isfinite(dt) || dt <= 0.0f) return soc;

    float deltaSoc = 0.0f;
    if(current >= 0.0f){
        deltaSoc = efficiency * current * dt / (3600.0f * ratedCapacity) * 100.0f;
        soc += deltaSoc;
    } else {
        deltaSoc = current * dt / (3600.0f * ratedCapacity) * 100.0f;
        soc += deltaSoc;
    }

    if(soc > 100.0f) soc = 100.0f;
    if(soc < 0.0f) soc = 0.0f;

    return soc;
}

bool Algorithms::initializeSOC(float initialSoc){
    if(!isfinite(initialSoc) || initialSoc < 0.0f || initialSoc > 100.0f) return false;
    soc = initialSoc;
    return true;
}

bool Algorithms::setCapacity(float ampHours){
    if(!isfinite(ampHours) || ampHours <= 0.0f) return false;
    ratedCapacity = ampHours;
    return true;
}

bool Algorithms::setEfficiency(float efficiencyValue){
    if(!isfinite(efficiencyValue) || efficiencyValue <= 0.0f || efficiencyValue > 1.0f) return false;
    efficiency = efficiencyValue;
    return true;
}

uint8_t Algorithms::checkFault(const SensorPacket& packet){
    if(!isfinite(packet.temperature) || !isfinite(packet.voltage) ||
        !isfinite(packet.current) || !isfinite(packet.soc)){
        return 0x01;
    }
    if(packet.soc < 0.0f || packet.soc > 100.0f) return 0x01;
    if(packet.temperature > 60.0f) return 0x10;
    if(packet.temperature < -20.0f) return 0x10;
    if(packet.voltage > 14.4f) return 0x02;
    if(packet.voltage < 9.0f) return 0x04;
    if(packet.current > 5.0f || packet.current < -5.0f) return 0x08;
    return 0;
}