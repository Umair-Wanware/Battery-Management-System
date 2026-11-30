cmake_minimum_required(VERSION 3.16)
project(BatteryManagementSystem LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 11)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include_directories(lib/application)

add_executable(packet_serializer_test
    test/packet_serializer_test.cpp
    lib/application/packet_serializer.cpp
)

add_executable(algorithms_test
    test/algorithms_test.cpp
    lib/application/algorithms.cpp
)

add_executable(ai_model_test
    test/ai_model_test.cpp
    lib/application/ai_model.cpp
    lib/application/battery_model_int8.cpp
)

enable_testing()
add_test(NAME packet_serializer_test COMMAND packet_serializer_test)
add_test(NAME algorithms_test COMMAND algorithms_test)
add_test(NAME ai_model_test COMMAND ai_model_test)
