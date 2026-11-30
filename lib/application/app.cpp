#include "app.hpp"

#include "stm32f1xx_hal.h"

#include "FreeRTOS.h"
#include "task.h"
#include "queue.h"
#include "timers.h"
#include "portable.h"

#include "adc/adc_drivers.h"
#include "i2c/i2c_drivers.h"
#include "uart/uart_drivers.h"
#include "spi/spi_drivers.h"
#include "ssd1306.h"
#include "ssd1306_fonts.h"
#include "algorithms.hpp"
#include "sensor_packet.hpp"
#include "packet_serializer.hpp"
#include "ai_model.hpp"
#include "boot_screen.hpp"
#include "power_manager.hpp"

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

volatile uint32_t idleCounter = 0;
volatile size_t heapBeforeTasks = 0;
volatile size_t heapAfterTasks = 0;
volatile size_t heapMinimumEver = 0;
volatile UBaseType_t sensorStackHighWater = 0;
volatile UBaseType_t communicationStackHighWater = 0;
volatile UBaseType_t powerStackHighWater = 0;
volatile UBaseType_t displayStackHighWater = 0;
volatile uint8_t communicationFault = 0;

extern "C" {
    void vApplicationIdleHook(){
        idleCounter++;
        __WFI();
    }

    void vApplicationMallocFailedHook(void){
        taskDISABLE_INTERRUPTS();
        while(1);
    }

    void vApplicationStackOverflowHook(TaskHandle_t xTask, char *pcTaskName){
        (void)xTask;
        (void)pcTaskName;
        taskDISABLE_INTERRUPTS();
        while(1);
    }
}

class SensorTask {
    public:
    SensorTask(QueueHandle_t sQ, QueueHandle_t dQ) : sensorQueue(sQ), displayQueue(dQ) {}
    TaskHandle_t Start(){
        static StaticTask_t taskTCB;
        static StackType_t taskStack[256];
        return xTaskCreateStatic(task_entry, "SENSOR", 256, this, 5, taskStack, &taskTCB);
    }

    private:
    QueueHandle_t sensorQueue, displayQueue;
    static void task_entry(void *pvPara){
        static_cast<SensorTask*>(pvPara)->Run();
    }
    
    void Run(){
        SensorPacket packet;
        Algorithms algorithms;
        AiModel aiModel;
        float filteredTemperature = 25.0f;
        float filteredVoltage = 12.0f;
        float filteredCurrent = 0.0f;
        bool measurementInitialized = false;
        algorithms.initializeSOC(50.0f);
        algorithms.setCapacity(10.0f);
        algorithms.setEfficiency(0.95f);

        while(true){
            uint16_t rawTemp = ADC_Read(ADC_CHANNEL_0);
            uint16_t rawVolt = ADC_Read(ADC_CHANNEL_1);
            uint16_t rawCurr = ADC_Read(ADC_CHANNEL_2);

            float temperature = algorithms.ADC_ToTemp(rawTemp);
            float voltage = algorithms.ADC_ToVolt(rawVolt);
            float current = algorithms.ADC_ToCurr(rawCurr);
            bool validMeasurements = rawTemp != 0xFFFF &&
                rawVolt != 0xFFFF && rawCurr != 0xFFFF &&
                isfinite(temperature) && isfinite(voltage) && isfinite(current);

            if(validMeasurements){
                if(!measurementInitialized){
                    filteredTemperature = temperature;
                    filteredVoltage = voltage;
                    filteredCurrent = current;
                    measurementInitialized = true;
                } else {
                    filteredTemperature += (temperature - filteredTemperature) * 0.25f;
                    filteredVoltage += (voltage - filteredVoltage) * 0.25f;
                    filteredCurrent += (current - filteredCurrent) * 0.25f;
                }

                packet.temperature = filteredTemperature;
                packet.voltage = filteredVoltage;
                packet.current = filteredCurrent;
                packet.soc = algorithms.calculateSOC(filteredCurrent, 1.0f);
            } else {
                packet.temperature = NAN;
                packet.voltage = NAN;
                packet.current = NAN;
                packet.soc = NAN;
            }

            packet.fault = algorithms.checkFault(packet);
            if(communicationFault != 0){
                packet.fault |= 0x20;
            }
            packet.aiAssessment = static_cast<uint8_t>(aiModel.assess(packet));

            sensorStackHighWater = uxTaskGetStackHighWaterMark(nullptr);

            xQueueOverwrite(sensorQueue, &packet);
            xQueueOverwrite(displayQueue, &packet);
            vTaskDelay(pdMS_TO_TICKS(1000));
        }
    }
};

class CommunicationTask {
    public:
    CommunicationTask(QueueHandle_t sQ) : sensorQueue(sQ) {}
    TaskHandle_t Start(){
        static StaticTask_t taskTCB;
        static StackType_t taskStack[256];
        return xTaskCreateStatic(task_entry, "COMM", 256, this, 4, taskStack, &taskTCB);
    }

    private:
    QueueHandle_t sensorQueue;
    static void task_entry(void *pvPara){
        static_cast<CommunicationTask*>(pvPara)->Run();
    }

    void Run(){
        SensorPacket packet;
        uint8_t sequence = 0;
        uint8_t frame[PacketSerializer::FRAME_SIZE];
        while(true){
            if(xQueueReceive(sensorQueue, &packet, pdMS_TO_TICKS(5000)) == pdPASS){
                communicationFault = 0;
                if(PacketSerializer::encode(packet, sequence, frame, sizeof(frame))){
                    HAL_SPI_Transmit(&hspi, frame, sizeof(frame), 1000);
                    ++sequence;
                }
            } else {
                communicationFault = 0x20;
            }
            communicationStackHighWater = uxTaskGetStackHighWaterMark(nullptr);
        }
    }
};

class PowerTask {
    public:
    TaskHandle_t Start(){
        static StaticTask_t taskTCB;
        static StackType_t taskStack[256];
        return xTaskCreateStatic(task_entry, "POWER", 256, this, 2, taskStack, &taskTCB);
    }

    private:
    static void task_entry(void *pvPara){
        static_cast<PowerTask*>(pvPara)->Run();
    }

    void Run(){
        while(true){
            switch(PowerManager::GetState()){
                case PowerState::RUN:
                    break;
                case PowerState::IDLE:
                    __WFI();
                    break;
                case PowerState::LOW_POWER:
                    HAL_SuspendTick();
                    HAL_PWR_EnterSLEEPMode(PWR_MAINREGULATOR_ON, PWR_SLEEPENTRY_WFI);
                    HAL_ResumeTick();
                    break;
                default:
                    break;
            }
            powerStackHighWater = uxTaskGetStackHighWaterMark(nullptr);
            vTaskDelay(pdMS_TO_TICKS(200));
        }
    }
};

class DisplayTask {
    public:
    DisplayTask(QueueHandle_t dQ) : displayQueue(dQ) {}
    TaskHandle_t Start(){
        static StaticTask_t taskTCB;
        static StackType_t taskStack[512];
        return xTaskCreateStatic(task_entry, "DISPLAY", 512, this, 3, taskStack, &taskTCB);
    }

    private:
    QueueHandle_t displayQueue;
    static void task_entry(void *pvPara){
        static_cast<DisplayTask*>(pvPara)->Run();
    }

    void Run(){
        SensorPacket packet;
        char buffer[32];

        while(true){
            if(xQueuePeek(displayQueue, &packet, portMAX_DELAY) == pdPASS){
                ssd1306_Fill(Black);

                ssd1306_SetCursor(80, 48);
                ssd1306_WriteString((char*)PowerManager::toString(), Font_6x8, White);

                snprintf(buffer, sizeof(buffer), "Temp: %.1f C", packet.temperature);
                ssd1306_SetCursor(0, 0);
                ssd1306_WriteString(buffer, Font_7x10, White);

                snprintf(buffer, sizeof(buffer), "Volt: %.2f V", packet.voltage);
                ssd1306_SetCursor(0, 16);
                ssd1306_WriteString(buffer, Font_7x10, White);

                snprintf(buffer, sizeof(buffer), "Curr: %.2f A", packet.current);
                ssd1306_SetCursor(0, 32);
                ssd1306_WriteString(buffer, Font_7x10, White);

                snprintf(buffer, sizeof(buffer), "SOC: %.1f %%", packet.soc);
                ssd1306_SetCursor(0, 48);
                ssd1306_WriteString(buffer, Font_7x10, White);

                ssd1306_UpdateScreen();
            }
            displayStackHighWater = uxTaskGetStackHighWaterMark(nullptr);
            vTaskDelay(pdMS_TO_TICKS(1000));
        }
    }
};

void App_Init(){
    UART_Init();
    SPI_Init();
    ADC_Init();
    I2C_Init();
    ssd1306_Init();
    PowerManager::Init();
    
    BootScreen::Version();
    HAL_Delay(500);
    BootScreen::Init();
    HAL_Delay(500);
    BootScreen::Ready();
    HAL_Delay(1000);

    static StaticQueue_t sensorQueueControl;
    static StaticQueue_t displayQueueControl;
    alignas(portBYTE_ALIGNMENT) static uint8_t sensorQueueStorage[sizeof(SensorPacket)];
    alignas(portBYTE_ALIGNMENT) static uint8_t displayQueueStorage[sizeof(SensorPacket)];

    static QueueHandle_t sensorQueue = xQueueCreateStatic(1, sizeof(SensorPacket), sensorQueueStorage, &sensorQueueControl);
    static QueueHandle_t displayQueue = xQueueCreateStatic(1, sizeof(SensorPacket), displayQueueStorage, &displayQueueControl);

    if(sensorQueue == nullptr || displayQueue == nullptr){
        while(true);
    }
    heapBeforeTasks = xPortGetFreeHeapSize();

    static SensorTask sensorTask(sensorQueue, displayQueue);
    static CommunicationTask communicationTask(sensorQueue);
    static PowerTask powerTask;
    static DisplayTask displayTask(displayQueue);

    TaskHandle_t sensorHandle = sensorTask.Start();
    TaskHandle_t communicationHandle = communicationTask.Start();
    TaskHandle_t powerHandle = powerTask.Start();
    TaskHandle_t displayHandle = displayTask.Start();

    if(sensorHandle == nullptr || communicationHandle == nullptr || powerHandle == nullptr || displayHandle == nullptr){
        while(true);
    }

    heapAfterTasks = xPortGetFreeHeapSize();
    heapMinimumEver = xPortGetMinimumEverFreeHeapSize();

    vTaskStartScheduler();

    while(true);
}