#pragma once
#include <stddef.h>
#include <stdint.h>
class BatteryModelInt8 {
public:
    static int infer(int32_t temperature_x100, int32_t voltage_x1000,
        int32_t current_x1000, int32_t soc_x100);
};
