#include "fake_bus.h"
#include "sensor.h"

#include <stdio.h>

int main(void)
{
    fake_sensor fake;
    fake_sensor_init(&fake);
    i2c_bus_t bus = fake_sensor_bus(&fake);

    sensor_ctx_t ctx;
    sensor_status st = sensor_init(&ctx, &bus);
    if (st != SENSOR_OK) {
        printf("Sensor init failed: %s\n", sensor_status_str(st));
        return 1;
    }

    for (int i = 0; i < 5; i++) {
        if (sensor_read_temp(&ctx) != SENSOR_OK)
            continue;
        uint8_t frame[FRAME_SIZE];
        if (sensor_build_frame(&ctx, frame, sizeof frame) != SENSOR_OK)
            continue;
        printf("Frame %d:", i);
        for (size_t j = 0; j < sizeof frame; j++)
            printf(" %02X", frame[j]);
        uint16_t raw;
        if (sensor_parse_frame(frame, sizeof frame, &raw) == SENSOR_OK)
            printf("  = %d milli-C", (int)sensor_raw_to_milli_c(raw));
        printf("\n");
    }
    return 0;
}
