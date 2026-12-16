#include "../fake_bus.h"
#include "../sensor.h"

#include <stdio.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static void test_crc8(void)
{
    CHECK(sensor_crc8((const uint8_t *)"123456789", 9) == 0xF4);
    CHECK(sensor_crc8((const uint8_t *)"", 0) == 0x00);
    const uint8_t one[] = { 0x01 };
    CHECK(sensor_crc8(one, 1) == 0x07);
    const uint8_t zeros[4] = { 0 };
    CHECK(sensor_crc8(zeros, 4) == 0x00);
}

static void test_convert(void)
{
    CHECK(sensor_raw_to_milli_c(0x1900) == 25000);
    CHECK(sensor_raw_to_milli_c(0x0000) == 0);
    CHECK(sensor_raw_to_milli_c(0x0100) == 1000);
    CHECK(sensor_raw_to_milli_c(0xE700) == -25000);
    CHECK(sensor_raw_to_milli_c(0xFFF0) == -62);
    CHECK(sensor_raw_to_milli_c(0x0010) == 62);
    CHECK(sensor_raw_to_milli_c(0x7FF0) == 127937);
    CHECK(sensor_raw_to_milli_c(0x800F) == -128000);
    CHECK(sensor_raw_to_milli_c(0x8000) == -128000);
}

static void test_init(void)
{
    fake_sensor f;
    fake_sensor_init(&f);
    i2c_bus_t bus = fake_sensor_bus(&f);
    sensor_ctx_t ctx;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_OK);
    CHECK(f.config_writes == 2);
    CHECK(f.config_log[0] == CONFIG_RESET);
    CHECK(f.config_log[1] == (CONFIG_CONTINUOUS | CONFIG_RES_12BIT));
    CHECK(f.total_delay_ms >= 2);
    CHECK(sensor_sample_count(&ctx) == 0);

    CHECK(sensor_init(nullptr, &bus) == SENSOR_ERR_ARG);
    CHECK(sensor_init(&ctx, nullptr) == SENSOR_ERR_ARG);

    fake_sensor_init(&f);
    f.who_am_i = 0x12;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_ERR_ID);
    CHECK(f.config_writes == 0);
    CHECK(sensor_read_temp(&ctx) == SENSOR_ERR_NOT_INIT);

    fake_sensor_init(&f);
    f.fail_read = I2C_NACK;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_ERR_NACK);

    fake_sensor_init(&f);
    f.fail_read = I2C_TIMEOUT;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_ERR_TIMEOUT);

    fake_sensor_init(&f);
    f.fail_write = I2C_NACK;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_ERR_NACK);
    CHECK(sensor_read_temp(&ctx) == SENSOR_ERR_NOT_INIT);
}

static void test_read_and_buffer(void)
{
    fake_sensor f;
    fake_sensor_init(&f);
    i2c_bus_t bus = fake_sensor_bus(&f);
    sensor_ctx_t ctx;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_OK);

    for (size_t i = 0; i < SAMPLE_BUF_SIZE - 1; i++)
        CHECK(sensor_read_temp(&ctx) == SENSOR_OK);
    CHECK(sensor_sample_count(&ctx) == SAMPLE_BUF_SIZE - 1);
    uint16_t before = f.temp_raw;
    CHECK(sensor_read_temp(&ctx) == SENSOR_ERR_FULL);
    CHECK(f.temp_raw == before);

    uint8_t frame[FRAME_SIZE];
    CHECK(sensor_build_frame(&ctx, frame, sizeof frame) == SENSOR_OK);
    CHECK(sensor_sample_count(&ctx) == SAMPLE_BUF_SIZE - 2);
    CHECK(sensor_read_temp(&ctx) == SENSOR_OK);

    f.fail_read = I2C_TIMEOUT;
    CHECK(sensor_read_temp(&ctx) == SENSOR_ERR_FULL);
    while (sensor_build_frame(&ctx, frame, sizeof frame) == SENSOR_OK)
        ;
    CHECK(sensor_read_temp(&ctx) == SENSOR_ERR_TIMEOUT);
    f.fail_read = I2C_NACK;
    CHECK(sensor_read_temp(&ctx) == SENSOR_ERR_NACK);
    CHECK(sensor_sample_count(&ctx) == 0);
    CHECK(sensor_read_temp(nullptr) == SENSOR_ERR_ARG);
}

static void test_average(void)
{
    fake_sensor f;
    fake_sensor_init(&f);
    f.temp_raw = 0x1900;
    f.temp_step = 0x0100;
    i2c_bus_t bus = fake_sensor_bus(&f);
    sensor_ctx_t ctx;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_OK);

    int32_t avg = 0;
    CHECK(sensor_average_milli_c(&ctx, &avg) == SENSOR_ERR_EMPTY);
    for (int i = 0; i < 3; i++)
        CHECK(sensor_read_temp(&ctx) == SENSOR_OK);
    CHECK(sensor_average_milli_c(&ctx, &avg) == SENSOR_OK);
    CHECK(avg == 26000);
    CHECK(sensor_sample_count(&ctx) == 3);
    CHECK(sensor_average_milli_c(&ctx, nullptr) == SENSOR_ERR_ARG);
}

static void test_average_negative(void)
{
    fake_sensor f;
    fake_sensor_init(&f);
    f.temp_raw = 0xE700;
    f.temp_step = 0;
    i2c_bus_t bus = fake_sensor_bus(&f);
    sensor_ctx_t ctx;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_OK);
    CHECK(sensor_read_temp(&ctx) == SENSOR_OK);
    CHECK(sensor_read_temp(&ctx) == SENSOR_OK);
    int32_t avg = 0;
    CHECK(sensor_average_milli_c(&ctx, &avg) == SENSOR_OK);
    CHECK(avg == -25000);
}

static void test_frame(void)
{
    fake_sensor f;
    fake_sensor_init(&f);
    i2c_bus_t bus = fake_sensor_bus(&f);
    sensor_ctx_t ctx;
    CHECK(sensor_init(&ctx, &bus) == SENSOR_OK);

    uint8_t frame[FRAME_SIZE];
    CHECK(sensor_build_frame(&ctx, frame, sizeof frame) == SENSOR_ERR_EMPTY);
    CHECK(sensor_read_temp(&ctx) == SENSOR_OK);
    CHECK(sensor_build_frame(&ctx, frame, FRAME_SIZE - 1) == SENSOR_ERR_ARG);
    CHECK(sensor_sample_count(&ctx) == 1);
    CHECK(sensor_build_frame(&ctx, frame, sizeof frame) == SENSOR_OK);
    CHECK(frame[0] == 0xAA && frame[1] == 0x55 && frame[2] == 2);
    CHECK(frame[3] == 0x19 && frame[4] == 0x00);
    const uint8_t body[] = { 2, 0x19, 0x00 };
    CHECK(frame[5] == sensor_crc8(body, 3));
    CHECK(sensor_crc8(body, 3) == 0x3C);

    uint16_t raw = 0;
    CHECK(sensor_parse_frame(frame, FRAME_SIZE, &raw) == SENSOR_OK);
    CHECK(raw == 0x1900);
}

static void test_parse_errors(void)
{
    uint8_t good[FRAME_SIZE] = { 0xAA, 0x55, 2, 0x12, 0x34, 0 };
    good[5] = sensor_crc8(good + 2, 3);
    uint16_t raw = 0;
    CHECK(sensor_parse_frame(good, FRAME_SIZE, &raw) == SENSOR_OK);
    CHECK(raw == 0x1234);

    uint8_t bad[FRAME_SIZE];
    memcpy(bad, good, sizeof bad);
    bad[0] = 0xAB;
    CHECK(sensor_parse_frame(bad, FRAME_SIZE, &raw) == SENSOR_ERR_FRAME);
    memcpy(bad, good, sizeof bad);
    bad[2] = 3;
    CHECK(sensor_parse_frame(bad, FRAME_SIZE, &raw) == SENSOR_ERR_FRAME);
    memcpy(bad, good, sizeof bad);
    bad[4] ^= 0x01;
    CHECK(sensor_parse_frame(bad, FRAME_SIZE, &raw) == SENSOR_ERR_CRC);
    CHECK(sensor_parse_frame(good, FRAME_SIZE - 1, &raw) == SENSOR_ERR_FRAME);
    CHECK(sensor_parse_frame(good, FRAME_SIZE + 1, &raw) == SENSOR_ERR_FRAME);
    CHECK(sensor_parse_frame(nullptr, FRAME_SIZE, &raw) == SENSOR_ERR_ARG);
    CHECK(sensor_parse_frame(good, FRAME_SIZE, nullptr) == SENSOR_ERR_ARG);
}

static void test_status_strings(void)
{
    CHECK(strcmp(sensor_status_str(SENSOR_OK), "ok") == 0);
    CHECK(strcmp(sensor_status_str(SENSOR_ERR_CRC), "bad checksum") == 0);
    CHECK(strlen(sensor_status_str(SENSOR_ERR_TIMEOUT)) > 0);
}

int main(void)
{
    test_crc8();
    test_convert();
    test_init();
    test_read_and_buffer();
    test_average();
    test_average_negative();
    test_frame();
    test_parse_errors();
    test_status_strings();
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
