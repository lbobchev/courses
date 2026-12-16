#ifndef SENSOR_H
#define SENSOR_H

#include <stddef.h>
#include <stdint.h>

constexpr uint8_t SENSOR_I2C_ADDR = 0x48;

constexpr uint8_t REG_TEMP = 0x00;
constexpr uint8_t REG_CONFIG = 0x01;
constexpr uint8_t REG_WHO_AM_I = 0x0F;

constexpr uint8_t WHO_AM_I_VAL = 0xBC;

constexpr uint8_t CONFIG_RESET = 1u << 7;
constexpr uint8_t CONFIG_CONTINUOUS = 1u << 6;
constexpr uint8_t CONFIG_RES_12BIT = 0x60;

constexpr uint8_t FRAME_SYNC1 = 0xAA;
constexpr uint8_t FRAME_SYNC2 = 0x55;
constexpr uint8_t FRAME_PAYLOAD_SIZE = 2;
constexpr size_t FRAME_SIZE = 4 + FRAME_PAYLOAD_SIZE;

constexpr size_t SAMPLE_BUF_SIZE = 16;

constexpr int I2C_OK = 0;
constexpr int I2C_NACK = -1;
constexpr int I2C_TIMEOUT = -2;

typedef struct i2c_bus {
    int (*write_reg)(void *ctx, uint8_t addr, uint8_t reg, uint8_t val);
    int (*read_regs)(void *ctx, uint8_t addr, uint8_t reg, uint8_t *buf, size_t len);
    void (*delay_ms)(void *ctx, unsigned ms);
    void *ctx;
} i2c_bus_t;

typedef enum {
    SENSOR_OK = 0,
    SENSOR_ERR_ARG,
    SENSOR_ERR_NACK,
    SENSOR_ERR_TIMEOUT,
    SENSOR_ERR_ID,
    SENSOR_ERR_NOT_INIT,
    SENSOR_ERR_FULL,
    SENSOR_ERR_EMPTY,
    SENSOR_ERR_FRAME,
    SENSOR_ERR_CRC,
} sensor_status;

typedef struct {
    const i2c_bus_t *bus;
    uint16_t samples[SAMPLE_BUF_SIZE];
    size_t head;
    size_t tail;
    bool initialized;
} sensor_ctx_t;

uint8_t sensor_crc8(const uint8_t *data, size_t len);
int32_t sensor_raw_to_milli_c(uint16_t raw);

sensor_status sensor_init(sensor_ctx_t *ctx, const i2c_bus_t *bus);
sensor_status sensor_read_temp(sensor_ctx_t *ctx);
size_t sensor_sample_count(const sensor_ctx_t *ctx);
sensor_status sensor_average_milli_c(const sensor_ctx_t *ctx, int32_t *out);
sensor_status sensor_build_frame(sensor_ctx_t *ctx, uint8_t *frame, size_t frame_size);
sensor_status sensor_parse_frame(const uint8_t *frame, size_t len, uint16_t *raw);
const char *sensor_status_str(sensor_status status);

#endif
