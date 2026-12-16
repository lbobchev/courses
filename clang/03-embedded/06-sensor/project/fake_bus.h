#ifndef FAKE_BUS_H
#define FAKE_BUS_H

#include "sensor.h"

typedef struct {
    uint8_t who_am_i;
    uint16_t temp_raw;
    uint16_t temp_step;
    int fail_read;
    int fail_write;
    unsigned total_delay_ms;
    unsigned config_writes;
    uint8_t config_log[4];
} fake_sensor;

void fake_sensor_init(fake_sensor *f);
i2c_bus_t fake_sensor_bus(fake_sensor *f);

#endif
