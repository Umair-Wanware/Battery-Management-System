#include <assert.h>
#include <math.h>

#include "algorithms.hpp"
#include "sensor_packet.hpp"

int main(){
    Algorithms algorithms;
    assert(algorithms.initializeSOC(50.0f));
    assert(!algorithms.initializeSOC(NAN));
    assert(algorithms.setCapacity(10.0f));
    assert(!algorithms.setCapacity(0.0f));
    assert(algorithms.setEfficiency(0.95f));
    assert(!algorithms.setEfficiency(1.1f));

    assert(algorithms.calculateSOC(-1.0f, 3600.0f) < 50.0f);

    algorithms.initializeSOC(50.0f);
    assert(algorithms.calculateSOC(1.0f, 3600.0f) > 50.0f);
    assert(algorithms.calculateSOC(100.0f, 3600.0f) == 100.0f);

    algorithms.initializeSOC(0.0f);
    assert(algorithms.calculateSOC(-100.0f, 3600.0f) == 0.0f);
    assert(algorithms.calculateSOC(1.0f, 0.0f) == 0.0f);

    SensorPacket packet = {25.0f, 12.0f, 0.0f, 50.0f, 0, 0};
    assert(algorithms.checkFault(packet) == 0);

    packet.voltage = 8.0f;
    assert((algorithms.checkFault(packet) & 0x04) != 0);
    packet.voltage = 12.0f;
    packet.temperature = 61.0f;
    assert((algorithms.checkFault(packet) & 0x10) != 0);
    packet.temperature = 25.0f;
    packet.current = 6.0f;
    assert((algorithms.checkFault(packet) & 0x08) != 0);

    packet.voltage = NAN;
    assert((algorithms.checkFault(packet) & 0x01) != 0);
    return 0;
}
