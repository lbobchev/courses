#include "fake_bus.h"

static int fake_write(void *ctx, uint8_t addr, uint8_t reg, uint8_t val)
{
    fake_sensor *f = ctx;
    if (addr != SENSOR_I2C_ADDR)
        return I2C_NACK;
    if (f->fail_write)
        return f->fail_write;
    if (reg == REG_CONFIG && f->config_writes < sizeof f->config_log)
        f->config_log[f->config_writes++] = val;
    return I2C_OK;
}

static int fake_read(void *ctx, uint8_t addr, uint8_t reg, uint8_t *buf, size_t len)
{
    fake_sensor *f = ctx;
    if (addr != SENSOR_I2C_ADDR)
        return I2C_NACK;
    if (f->fail_read)
        return f->fail_read;
    if (reg == REG_WHO_AM_I && len == 1) {
        buf[0] = f->who_am_i;
        return I2C_OK;
    }
    if (reg == REG_TEMP && len == 2) {
        buf[0] = (uint8_t)(f->temp_raw >> 8);
        buf[1] = (uint8_t)(f->temp_raw & 0xFF);
        f->temp_raw = (uint16_t)(f->temp_raw + f->temp_step);
        return I2C_OK;
    }
    return I2C_NACK;
}

static void fake_delay(void *ctx, unsigned ms)
{
    fake_sensor *f = ctx;
    f->total_delay_ms += ms;
}

void fake_sensor_init(fake_sensor *f)
{
    *f = (fake_sensor){ .who_am_i = WHO_AM_I_VAL, .temp_raw = 0x1900, .temp_step = 0x0010 };
}

i2c_bus_t fake_sensor_bus(fake_sensor *f)
{
    return (i2c_bus_t){ .write_reg = fake_write, .read_regs = fake_read,
                        .delay_ms = fake_delay, .ctx = f };
}
