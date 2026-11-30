#include "battery_model_int8.h"

#include <limits.h>
#include <stdio.h>

int main(){
    int32_t temperature[] = {
        2500, 6100, 2500, 5000, -2000, 4500, 2500, 2500, 2500, 3000,
        INT32_MIN, INT32_MAX
    };
    int32_t voltage[] = {
        12000, 12000, 12000, 8500, 9000, 11000, 13000, 10000, 12000, 14000,
        INT32_MAX, INT32_MIN
    };
    int32_t current[] = {
        1000, 1000, 6000, 4000, -6000, 3000, -1000, 5000, 0, 7000,
        INT32_MIN, INT32_MAX
    };
    int32_t soc[] = {
        8000, 8000, 8000, 500, 5000, 9000, 1000, 5000, 10000, 2000,
        INT32_MIN, INT32_MAX
    };

    for(size_t i = 0; i < 12; ++i){
        int result = BatteryModelInt8::infer(
            temperature[i], voltage[i], current[i], soc[i]);
        printf("%d\n", result);
    }
    return 0;
}
