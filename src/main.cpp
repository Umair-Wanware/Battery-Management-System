#include <stm32f1xx_hal.h>
#include "SystemClockConfig.h"
#include "app.hpp"
#include "bootloader.hpp"
#include "FreeRTOS.h"
#include "task.h"

#if ( configSUPPORT_STATIC_ALLOCATION == 1 )
static StaticTask_t idleTaskTCB;
static StackType_t idleTaskStack[configMINIMAL_STACK_SIZE];
static StaticTask_t timerTaskTCB;
static StackType_t timerTaskStack[configTIMER_TASK_STACK_DEPTH];

extern "C" void vApplicationGetIdleTaskMemory(
    StaticTask_t **tcb, StackType_t **stack, configSTACK_DEPTH_TYPE *stackSize)
{
    *tcb = &idleTaskTCB;
    *stack = idleTaskStack;
    *stackSize = configMINIMAL_STACK_SIZE;
}

extern "C" void vApplicationGetTimerTaskMemory(
    StaticTask_t **tcb, StackType_t **stack, configSTACK_DEPTH_TYPE *stackSize)
{
    *tcb = &timerTaskTCB;
    *stack = timerTaskStack;
    *stackSize = configTIMER_TASK_STACK_DEPTH;
}
#endif
 
int main(void){
    SCB->VTOR = 0x8004000UL;

    HAL_Init();
    SystemClock_Config();
    App_Init();

    while(1);
}