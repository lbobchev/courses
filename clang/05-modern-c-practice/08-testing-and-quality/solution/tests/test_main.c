#include "check.h"
#include "hal.h"
#include "hal_mock.h"
#include "monitor.h"
#include "parse.h"

#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static void test_parse_valid(void)
{
    int ch = -1;
    int v = 0;
    CHECK(parse_sample_line("ch=3,val=42", &ch, &v) == 0 && ch == 3 && v == 42);
    CHECK(parse_sample_line("ch=0,val=-7\n", &ch, &v) == 0 && ch == 0 && v == -7);
    CHECK(parse_sample_line("ch=255,val=2147483647  \r\n", &ch, &v) == 0 && ch == 255 && v == INT_MAX);
    CHECK(parse_sample_line("ch=1,val=-2147483648", &ch, &v) == 0 && v == INT_MIN);
    CHECK(parse_sample_line("ch=007,val=0", &ch, &v) == 0 && ch == 7);
}

static void test_parse_invalid(void)
{
    static const char *const bad[] = {
        "", "ch=", "ch=,val=1", "ch=1,val=", "ch=1val=2", "ch=256,val=1", "ch=-1,val=1",
        "ch=1,val=2147483648", "ch=1,val=-2147483649", "ch=1,val=99999999999999999999999",
        "ch=1,val=+5", "ch=1,val=--5", "ch=1,val=5x", "ch=1, val=5", " ch=1,val=5", "CH=1,val=5",
        "ch=1,val=5,", "ch=1,val=-", "ch=0x1,val=2",
    };
    int ch;
    int v;
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        CHECK(parse_sample_line(bad[i], &ch, &v) == -1);
    }
    CHECK(parse_sample_line(nullptr, &ch, &v) == -1);
    CHECK(parse_sample_line("ch=1,val=1", nullptr, &v) == -1);
    CHECK(parse_sample_line("ch=1,val=1", &ch, nullptr) == -1);
}

static uint64_t rng_state = UINT64_C(88172645463325252);

static uint64_t rng(void)
{
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 7;
    rng_state ^= rng_state << 17;
    return rng_state;
}

static void test_parse_roundtrip_property(void)
{
    static const int edge[] = {0, 1, -1, INT_MAX, INT_MIN, 10, -10, 255};
    for (size_t i = 0; i < 20000; i++) {
        int ch = (int)(rng() % 256);
        int v = i < sizeof edge / sizeof edge[0] ? edge[i] : (int)(uint32_t)rng();
        char buf[64];
        int n = format_sample_line(buf, sizeof buf, ch, v);
        CHECK(n > 0);
        int ch2 = -1;
        int v2 = 0;
        CHECK(parse_sample_line(buf, &ch2, &v2) == 0);
        CHECK(ch2 == ch && v2 == v);
    }
    char tiny[4];
    CHECK(format_sample_line(tiny, sizeof tiny, 1, 1) == -1);
}

static void test_parse_random_text_property(void)
{
    static const char alphabet[] = "ch=,val-0123456789 \n";
    for (size_t i = 0; i < 50000; i++) {
        char buf[48];
        size_t n = (size_t)(rng() % (sizeof buf - 1));
        for (size_t k = 0; k < n; k++) {
            buf[k] = alphabet[rng() % (sizeof alphabet - 1)];
        }
        buf[n] = '\0';
        int ch;
        int v;
        if (parse_sample_line(buf, &ch, &v) == 0) {
            char out[64];
            CHECK(format_sample_line(out, sizeof out, ch, v) > 0);
            int ch2;
            int v2;
            CHECK(parse_sample_line(out, &ch2, &v2) == 0 && ch2 == ch && v2 == v);
        }
    }
}

static void test_mock_itself(void)
{
    hal_mock_reset();
    CHECK(hal_mock_calls() == 0 && hal_mock_last_channel() == -1);
    hal_mock_push(0, 11);
    hal_mock_push(-1, 0);
    hal_mock_push(0, 22);
    int v = 0;
    CHECK(hal_read_sample(5, &v) == 0 && v == 11);
    CHECK(hal_read_sample(6, &v) == -1 && v == 11);
    CHECK(hal_read_sample(7, &v) == 0 && v == 22);
    CHECK(hal_read_sample(8, &v) == -1);
    CHECK(hal_mock_calls() == 4 && hal_mock_last_channel() == 8);
    hal_mock_reset();
    CHECK(hal_mock_calls() == 0 && hal_read_sample(1, &v) == -1);
    for (int i = 0; i < HAL_MOCK_CAPACITY + 10; i++) {
        hal_mock_push(0, i);
    }
    hal_mock_reset();
}

static void test_monitor_stats(void)
{
    hal_mock_reset();
    int vals[] = {10, 30, 20, -5};
    for (size_t i = 0; i < 4; i++) {
        hal_mock_push(0, vals[i]);
    }
    monitor_cfg cfg = {.channel = 4, .samples = 4, .max_retries = 0, .alarm_threshold = 100};
    monitor_report rep;
    CHECK(monitor_run(&cfg, &rep) == MON_OK);
    CHECK(rep.ok == 4 && rep.failed == 0);
    CHECK(rep.min == -5 && rep.max == 30 && rep.sum == 55 && !rep.alarm);
    CHECK(hal_mock_calls() == 4 && hal_mock_last_channel() == 4);
}

static void test_monitor_retries(void)
{
    hal_mock_reset();
    hal_mock_push(-1, 0);
    hal_mock_push(-1, 0);
    hal_mock_push(0, 50);
    hal_mock_push(-1, 0);
    hal_mock_push(-1, 0);
    hal_mock_push(-1, 0);
    hal_mock_push(0, 70);
    monitor_cfg cfg = {.channel = 1, .samples = 3, .max_retries = 2, .alarm_threshold = 10};
    monitor_report rep;
    CHECK(monitor_run(&cfg, &rep) == MON_OK);
    CHECK(rep.ok == 2 && rep.failed == 1);
    CHECK(rep.min == 50 && rep.max == 70 && rep.sum == 120);
    CHECK(rep.alarm);
    CHECK(hal_mock_calls() == 7);
}

static void test_monitor_errors(void)
{
    hal_mock_reset();
    monitor_cfg cfg = {.channel = 1, .samples = 3, .max_retries = 1, .alarm_threshold = 0};
    monitor_report rep;
    CHECK(monitor_run(&cfg, &rep) == MON_ERR_NO_DATA);
    CHECK(rep.ok == 0 && rep.failed == 3);
    CHECK(hal_mock_calls() == 6);
    cfg.samples = 0;
    CHECK(monitor_run(&cfg, &rep) == MON_ERR_INVALID);
    CHECK(monitor_run(nullptr, &rep) == MON_ERR_INVALID);
    cfg.samples = 1;
    CHECK(monitor_run(&cfg, nullptr) == MON_ERR_INVALID);
}

static void test_monitor_alarm_boundary(void)
{
    hal_mock_reset();
    hal_mock_push(0, 100);
    hal_mock_push(0, 100);
    monitor_cfg cfg = {.channel = 0, .samples = 2, .max_retries = 0, .alarm_threshold = 100};
    monitor_report rep;
    CHECK(monitor_run(&cfg, &rep) == MON_OK && !rep.alarm);
    hal_mock_reset();
    hal_mock_push(0, 101);
    hal_mock_push(0, 100);
    CHECK(monitor_run(&cfg, &rep) == MON_OK && rep.alarm);
    hal_mock_reset();
    hal_mock_push(0, INT_MAX);
    hal_mock_push(0, INT_MAX);
    cfg.alarm_threshold = INT_MAX;
    CHECK(monitor_run(&cfg, &rep) == MON_OK && !rep.alarm && rep.sum == 2LL * INT_MAX);
}

typedef struct {
    char lines[8][64];
    int count;
    int fail_at;
} capture;

static int capture_sink(void *ctx, const char *line)
{
    capture *c = ctx;
    if (c->count == c->fail_at) {
        return 7;
    }
    snprintf(c->lines[c->count++], sizeof c->lines[0], "%s", line);
    return 0;
}

static void test_report_format(void)
{
    monitor_report rep = {.ok = 3, .failed = 1, .min = -2, .max = 9, .sum = 10, .alarm = true};
    capture c = {.fail_at = -1};
    CHECK(monitor_format_report(&rep, capture_sink, &c) == 0);
    CHECK(c.count == 6);
    CHECK(strcmp(c.lines[0], "ok=3") == 0);
    CHECK(strcmp(c.lines[1], "failed=1") == 0);
    CHECK(strcmp(c.lines[2], "min=-2") == 0);
    CHECK(strcmp(c.lines[3], "max=9") == 0);
    CHECK(strcmp(c.lines[4], "avg=3.33") == 0);
    CHECK(strcmp(c.lines[5], "alarm=yes") == 0);

    capture f = {.fail_at = 2};
    CHECK(monitor_format_report(&rep, capture_sink, &f) == 7);
    CHECK(f.count == 2);
}

int main(void)
{
    RUN(test_parse_valid);
    RUN(test_parse_invalid);
    RUN(test_parse_roundtrip_property);
    RUN(test_parse_random_text_property);
    RUN(test_mock_itself);
    RUN(test_monitor_stats);
    RUN(test_monitor_retries);
    RUN(test_monitor_errors);
    RUN(test_monitor_alarm_boundary);
    RUN(test_report_format);
    return check_summary();
}
