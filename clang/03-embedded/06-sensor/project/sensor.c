#include "sensor.h"

[[maybe_unused]] constexpr uint8_t CRC8_POLY = 0x07;
[[maybe_unused]] constexpr unsigned RESET_DELAY_MS = 2;
[[maybe_unused]] constexpr unsigned CONFIG_DELAY_MS = 1;

uint8_t sensor_crc8(const uint8_t *data, size_t len)
{
    // TODO(1): CRC-8 with polynomial CRC8_POLY (0x07), start value 0, no reflection, no final XOR.
    // For each byte: crc ^= byte, then 8 times: if the top bit is set, crc = (crc << 1) ^ poly, else crc <<= 1.
    // The CRC of the text "123456789" is 0xF4.
    (void)data;
    (void)len;
    return 0xFF;
}

int32_t sensor_raw_to_milli_c(uint16_t raw)
{
    // TODO(2): the sensor sends a 12-bit two's complement value in the top 12 bits. One step is 0.0625 degrees C.
    // Mask off the low 4 bits, sign-extend the 16-bit value into an int32_t, divide by 16, multiply by 625, divide by 10.
    (void)raw;
    return 0;
}

[[maybe_unused]] static sensor_status from_bus(int rc)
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
    // TODO(3): return SENSOR_ERR_ARG if ctx, bus, or one of its three functions is nullptr.
    // Store the bus, clear head and tail, set initialized to false.
    // Read WHO_AM_I (1 byte): a bus error gives from_bus(rc), a wrong value gives SENSOR_ERR_ID.
    // Write CONFIG_RESET to REG_CONFIG, call delay_ms(RESET_DELAY_MS).
    // Write CONFIG_CONTINUOUS | CONFIG_RES_12BIT to REG_CONFIG, call delay_ms(CONFIG_DELAY_MS).
    // Stop at the first error and return it. At the end set initialized to true.
    (void)ctx;
    (void)bus;
    return SENSOR_ERR_ARG;
}

sensor_status sensor_read_temp(sensor_ctx_t *ctx)
{
    // TODO(4): SENSOR_ERR_ARG for nullptr, SENSOR_ERR_NOT_INIT if not initialized.
    // If the ring buffer is full return SENSOR_ERR_FULL before you touch the bus.
    // Read 2 bytes from REG_TEMP (big-endian), push the raw value at tail, advance tail modulo SAMPLE_BUF_SIZE.
    (void)ctx;
    return SENSOR_ERR_ARG;
}

size_t sensor_sample_count(const sensor_ctx_t *ctx)
{
    // TODO(4): the number of samples in the ring buffer: (tail + SIZE - head) % SIZE.
    (void)ctx;
    return 99;
}

sensor_status sensor_average_milli_c(const sensor_ctx_t *ctx, int32_t *out)
{
    // TODO(7): SENSOR_ERR_ARG for nullptr, SENSOR_ERR_EMPTY if there is no sample.
    // Sum sensor_raw_to_milli_c of every stored sample in an int64_t, divide by the count. Do not remove samples.
    (void)ctx;
    (void)out;
    return SENSOR_ERR_ARG;
}

sensor_status sensor_build_frame(sensor_ctx_t *ctx, uint8_t *frame, size_t frame_size)
{
    // TODO(5): SENSOR_ERR_ARG for nullptr or frame_size < FRAME_SIZE, SENSOR_ERR_NOT_INIT, SENSOR_ERR_EMPTY.
    // Pop the oldest sample. Frame: SYNC1, SYNC2, payload size (2), MSB, LSB, CRC-8 over the 3 bytes from index 2.
    (void)ctx;
    (void)frame;
    (void)frame_size;
    return SENSOR_ERR_ARG;
}

sensor_status sensor_parse_frame(const uint8_t *frame, size_t len, uint16_t *raw)
{
    // TODO(6): SENSOR_ERR_ARG for nullptr. SENSOR_ERR_FRAME if len != FRAME_SIZE or a sync byte or the size is wrong.
    // SENSOR_ERR_CRC if the CRC does not match. Otherwise store (MSB << 8 | LSB) in *raw.
    (void)frame;
    (void)len;
    (void)raw;
    return SENSOR_ERR_ARG;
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
