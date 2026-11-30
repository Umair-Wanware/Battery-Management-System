Import("env")

from os.path import join

kernel = "/Users/umairwanware/Desktop/FreeRTOS-Kernel"
build_dir = env.subst("$BUILD_DIR")

# Build only the kernel, the Cortex-M3 GCC port, and heap_4 from the
# external FreeRTOS checkout. This avoids PlatformIO's recursive auto-scan
# compiling ports for unrelated architectures.
env.BuildSources(
    join(build_dir, "freertos_kernel"),
    kernel,
    src_filter=[
        "+<croutine.c>",
        "+<event_groups.c>",
        "+<list.c>",
        "+<queue.c>",
        "+<stream_buffer.c>",
        "+<tasks.c>",
        "+<timers.c>",
    ],
)
env.BuildSources(
    join(build_dir, "freertos_arm_cm3"),
    join(kernel, "portable/GCC/ARM_CM3"),
    src_filter=["+<port.c>"],
)
env.BuildSources(
    join(build_dir, "freertos_heap"),
    join(kernel, "portable/MemMang"),
    src_filter=["+<heap_4.c>"],
)
