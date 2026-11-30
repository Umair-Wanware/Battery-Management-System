#include "battery_model_int8.h"
namespace {
constexpr int32_t MEAN_FIXED[4] = {3271, 11047, 1406, 4724};
constexpr int32_t SCALE_FIXED[4] = {1341, 772, 3285, 2503};
constexpr int32_t INPUT_COEFFICIENTS[4] = {2310, 4013, 943, 1238};
constexpr int8_t WEIGHT1[32] = {-51, -23, 47, 19, -114, 10, -25, 3, 39, -71, 82, -35, 67, -65, -25, 10, -42, 38, -103, -20, -24, -7, 95, 30, -6, -9, 93, 8, -7, -44, 127, 40};
constexpr int32_t BIAS1[8] = {4560, 2348, -815, -135, -862, 1011, 4403, -3633};
constexpr int8_t WEIGHT2[32] = {48, 16, -79, -43, -30, 7, -82, -127, -16, 16, 7, 24, 10, -30, 23, 32, -27, -103, -9, 29, -23, -18, 70, -112, -39, -43, 24, -91, 56, 53, -10, 42};
constexpr int32_t BIAS2[4] = {246, -307, 165, -189};
constexpr int32_t FACTOR1_Q16 = 399;
constexpr int32_t FACTOR2_Q16 = 363;
int32_t clampInt32(int64_t value, int32_t low, int32_t high) {
    if(value < low) return low;
    if(value > high) return high;
    return static_cast<int32_t>(value);
}
int32_t requantize(int64_t value) {
    if(value >= 0) return static_cast<int32_t>((value + 32768) / 65536);
    return static_cast<int32_t>((value - 32768) / 65536);
}
}
int BatteryModelInt8::infer(int32_t temperature_x100, int32_t voltage_x1000,
    int32_t current_x1000, int32_t soc_x100) {
    int32_t raw[4] = {temperature_x100, voltage_x1000, current_x1000, soc_x100};
    int8_t input[4];
    for(int32_t i = 0; i < 4; ++i) {
        int64_t delta = static_cast<int64_t>(raw[i]) - MEAN_FIXED[i];
        int64_t quantized = requantize(delta * INPUT_COEFFICIENTS[i]);
        input[i] = static_cast<int8_t>(clampInt32(quantized, -127, 127));
    }
    int8_t hidden[8];
    for(int32_t i = 0; i < 8; ++i) {
        int32_t accumulator = BIAS1[i];
        for(int32_t j = 0; j < 4; ++j) accumulator += WEIGHT1[i * 4 + j] * input[j];
        int64_t scaled = static_cast<int64_t>(accumulator) * FACTOR1_Q16;
        int64_t requantized = requantize(scaled);
        hidden[i] = static_cast<int8_t>(clampInt32(requantized, 0, 127));
    }
    int32_t logits[4];
    for(int32_t i = 0; i < 4; ++i) {
        int32_t accumulator = BIAS2[i];
        for(int32_t j = 0; j < 8; ++j) accumulator += WEIGHT2[i * 8 + j] * hidden[j];
        int64_t scaled = static_cast<int64_t>(accumulator) * FACTOR2_Q16;
        logits[i] = requantize(scaled);
    }
    int32_t best = 0;
    for(int32_t i = 1; i < 4; ++i) if(logits[i] > logits[best]) best = i;
    return best;
}
