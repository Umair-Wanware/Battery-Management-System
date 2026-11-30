#include <stdint.h>
#include "algorithms.hpp"
#include "sensor_packet.hpp"

volatile float simulatedSOC = 0.0f;
volatile uint8_t simulatedFault = 0;
volatile uint32_t simulationCycles = 0;

int main()
{
    Algorithms algorithms;

    SensorPacket battery = {};

    battery.temperature = 25.0f;
    battery.voltage = 12.6f;
    battery.current = 1.0f;

    while (1)
    {
        float socValue = algorithms.calculateSOC(battery.current, 1.0f);
        battery.soc = static_cast<uint8_t>(socValue);
        simulatedSOC = socValue;

        battery.fault = algorithms.checkFault(battery);

        simulatedSOC = battery.soc;
        simulatedFault = battery.fault;

        simulationCycles++;
    }
}