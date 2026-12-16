#include "sensor.h"

constexpr uint8_t CRC8_POLY = 0x07;
constexpr unsigned RESET_DELAY_MS = 2;
constexpr unsigned CONFIG_DELAY_MS = 1;

uint8_t sensor_crc8(const uint8_t *data, size_t len)
{
    uint8_t crc = 0;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++)
            crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ CRC8_POLY) : (uint8_t)(crc << 1);
    }
    return crc;
}

int32_t sensor_raw_to_milli_c(uint16_t raw)
{
    int32_t v = raw & 0xFFF0u;
    if (v & 0x8000)
        v -= 0x10000;
    return v / 16 * 625 / 10;
}

static sensor_status from_bus(int rc)
{
    switch (rc) {
    case I2C_OK:
        return SENSOR_OK;
    case I2C_TIMEOUT:
        return SENSOR_ERR_TIMEOUT;
    default:
        return SENSOR_ERR_NACK;
    }
}

sensor_status sensor_init(sensor_ctx_t *ctx, const i2c_bus_t *bus)
{
    if (!ctx || !bus || !bus->read_regs || !bus->write_reg || !bus->delay_ms)
        return SENSOR_ERR_ARG;

    ctx->initialized = false;
    ctx->bus = bus;
    ctx->head = 0;
    ctx->tail = 0;

    uint8_t id = 0;
    sensor_status st = from_bus(bus->read_regs(bus->ctx, SENSOR_I2C_ADDR, REG_WHO_AM_I, &id, 1));
    if (st != SENSOR_OK)
        return st;
    if (id != WHO_AM_I_VAL)
        return SENSOR_ERR_ID;

    st = from_bus(bus->write_reg(bus->ctx, SENSOR_I2C_ADDR, REG_CONFIG, CONFIG_RESET));
    if (st != SENSOR_OK)
        return st;
    bus->delay_ms(bus->ctx, RESET_DELAY_MS);

    st = from_bus(bus->write_reg(bus->ctx, SENSOR_I2C_ADDR, REG_CONFIG,
                                 CONFIG_CONTINUOUS | CONFIG_RES_12BIT));
    if (st != SENSOR_OK)
        return st;
    bus->delay_ms(bus->ctx, CONFIG_DELAY_MS);

    ctx->initialized = true;
    return SENSOR_OK;
}

sensor_status sensor_read_temp(sensor_ctx_t *ctx)
{
    if (!ctx)
        return SENSOR_ERR_ARG;
    if (!ctx->initialized)
        return SENSOR_ERR_NOT_INIT;

    size_t next = (ctx->tail + 1) % SAMPLE_BUF_SIZE;
    if (next == ctx->head)
        return SENSOR_ERR_FULL;

    uint8_t buf[2];
    sensor_status st = from_bus(ctx->bus->read_regs(ctx->bus->ctx, SENSOR_I2C_ADDR, REG_TEMP, buf, 2));
    if (st != SENSOR_OK)
        return st;

    ctx->samples[ctx->tail] = (uint16_t)((uint16_t)buf[0] << 8 | buf[1]);
    ctx->tail = next;
    return SENSOR_OK;
}

size_t sensor_sample_count(const sensor_ctx_t *ctx)
{
    return (ctx->tail + SAMPLE_BUF_SIZE - ctx->head) % SAMPLE_BUF_SIZE;
}

sensor_status sensor_average_milli_c(const sensor_ctx_t *ctx, int32_t *out)
{
    if (!ctx || !out)
        return SENSOR_ERR_ARG;
    size_t n = sensor_sample_count(ctx);
    if (n == 0)
        return SENSOR_ERR_EMPTY;

    int64_t sum = 0;
    for (size_t i = 0; i < n; i++)
        sum += sensor_raw_to_milli_c(ctx->samples[(ctx->head + i) % SAMPLE_BUF_SIZE]);
    *out = (int32_t)(sum / (int64_t)n);
    return SENSOR_OK;
}

sensor_status sensor_build_frame(sensor_ctx_t *ctx, uint8_t *frame, size_t frame_size)
{
    if (!ctx || !frame || frame_size < FRAME_SIZE)
        return SENSOR_ERR_ARG;
    if (!ctx->initialized)
        return SENSOR_ERR_NOT_INIT;
    if (ctx->head == ctx->tail)
        return SENSOR_ERR_EMPTY;

    uint16_t raw = ctx->samples[ctx->head];
    ctx->head = (ctx->head + 1) % SAMPLE_BUF_SIZE;

    frame[0] = FRAME_SYNC1;
    frame[1] = FRAME_SYNC2;
    frame[2] = FRAME_PAYLOAD_SIZE;
    frame[3] = (uint8_t)(raw >> 8);
    frame[4] = (uint8_t)(raw & 0xFF);
    frame[5] = sensor_crc8(frame + 2, 1u + FRAME_PAYLOAD_SIZE);
    return SENSOR_OK;
}

sensor_status sensor_parse_frame(const uint8_t *frame, size_t len, uint16_t *raw)
{
    if (!frame || !raw)
        return SENSOR_ERR_ARG;
    if (len != FRAME_SIZE)
        return SENSOR_ERR_FRAME;
    if (frame[0] != FRAME_SYNC1 || frame[1] != FRAME_SYNC2 || frame[2] != FRAME_PAYLOAD_SIZE)
        return SENSOR_ERR_FRAME;
    if (sensor_crc8(frame + 2, 1u + FRAME_PAYLOAD_SIZE) != frame[5])
        return SENSOR_ERR_CRC;
    *raw = (uint16_t)((uint16_t)frame[3] << 8 | frame[4]);
    return SENSOR_OK;
}

const char *sensor_status_str(sensor_status status)
{
    switch (status) {
    case SENSOR_OK:
        return "ok";
    case SENSOR_ERR_ARG:
        return "bad argument";
    case SENSOR_ERR_NACK:
        return "device did not acknowledge";
    case SENSOR_ERR_TIMEOUT:
        return "bus timeout";
    case SENSOR_ERR_ID:
        return "wrong device id";
    case SENSOR_ERR_NOT_INIT:
        return "sensor not initialized";
    case SENSOR_ERR_FULL:
        return "sample buffer full";
    case SENSOR_ERR_EMPTY:
        return "no sample";
    case SENSOR_ERR_FRAME:
        return "bad frame";
    case SENSOR_ERR_CRC:
        return "bad checksum";
    }
    return "unknown";
}
