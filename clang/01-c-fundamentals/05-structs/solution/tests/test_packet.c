#include "../packet.h"

#include <stdio.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                         \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                   \
    } while (0)

static const uint8_t RAW[] = {
    0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF, 0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x08, 0x00,
    0x45, 0x00, 0x00, 0x3C, 0xAB, 0xCD, 0x40, 0x00, 0x40, 0x06, 0x0B, 0x9B,
    0xC0, 0xA8, 0x01, 0x01, 0xC0, 0xA8, 0x01, 0x02,
};

static void test_layout(void)
{
    static_assert(sizeof(struct padded_example) == 12);
    static_assert(sizeof(struct reordered_example) == 8);
    static_assert(offsetof(struct padded_example, i) == 4);
    static_assert(offsetof(struct padded_example, s) == 8);
    CHECK(alignof(struct padded_example) == alignof(int));
    CHECK(sizeof(eth_header) >= ETH_HEADER_SIZE);
}

static void test_endian(void)
{
    const uint8_t b[] = {0x12, 0x34, 0x56, 0x78};
    CHECK(read_be16(b) == 0x1234);
    CHECK(read_be32(b) == 0x12345678u);
    const uint8_t high[] = {0xFF, 0xFE, 0x80, 0x01};
    CHECK(read_be16(high) == 0xFFFE);
    CHECK(read_be32(high) == 0xFFFE8001u);

    uint8_t out[4] = {};
    write_be16(out, 0xABCD);
    CHECK(out[0] == 0xAB && out[1] == 0xCD);
    write_be32(out, 0x01020304u);
    CHECK(out[0] == 1 && out[1] == 2 && out[2] == 3 && out[3] == 4);
    write_be32(out, 0x80000000u);
    CHECK(read_be32(out) == 0x80000000u);
}

static void test_eth(void)
{
    eth_header h = {};
    CHECK(parse_eth(RAW, sizeof RAW, &h) == PARSE_OK);
    CHECK(h.dest[0] == 0xAA && h.dest[5] == 0xFF);
    CHECK(h.src[0] == 0x11 && h.src[5] == 0x66);
    CHECK(h.ethertype == 0x0800);
    CHECK(parse_eth(RAW, 13, &h) == PARSE_TOO_SHORT);
    CHECK(parse_eth(RAW, 0, &h) == PARSE_TOO_SHORT);
}

static void test_ipv4(void)
{
    ipv4_header ip = {};
    CHECK(parse_ipv4(RAW + 14, sizeof RAW - 14, &ip) == PARSE_OK);
    CHECK(ip.version == 4);
    CHECK(ip.ihl == 5);
    CHECK(ip.dscp == 0 && ip.ecn == 0);
    CHECK(ip.total_length == 60);
    CHECK(ip.identification == 0xABCD);
    CHECK(ip.flags == 2);
    CHECK(ip.fragment_offset == 0);
    CHECK(ip.ttl == 64);
    CHECK(ip.protocol == 6);
    CHECK(ip.checksum == 0x0B9B);
    CHECK(ip.src[0] == 192 && ip.src[3] == 1);
    CHECK(ip.dst[0] == 192 && ip.dst[3] == 2);
}

static void test_ipv4_errors(void)
{
    ipv4_header ip = {};
    uint8_t buf[24];
    memcpy(buf, RAW + 14, 20);
    memset(buf + 20, 0, 4);

    CHECK(parse_ipv4(buf, 19, &ip) == PARSE_TOO_SHORT);

    buf[0] = 0x65;
    CHECK(parse_ipv4(buf, 20, &ip) == PARSE_BAD_VERSION);

    buf[0] = 0x44;
    CHECK(parse_ipv4(buf, 20, &ip) == PARSE_BAD_IHL);

    buf[0] = 0x46;
    CHECK(parse_ipv4(buf, 20, &ip) == PARSE_BAD_IHL);
    CHECK(parse_ipv4(buf, 24, &ip) == PARSE_OK);
    CHECK(ip.ihl == 6);

    memcpy(buf, RAW + 14, 20);
    buf[1] = 0xB9;
    buf[6] = 0xE0 | 0x05;
    buf[7] = 0x10;
    CHECK(parse_ipv4(buf, 20, &ip) == PARSE_OK);
    CHECK(ip.dscp == 0x2E);
    CHECK(ip.ecn == 1);
    CHECK(ip.flags == 7);
    CHECK(ip.fragment_offset == 0x0510);
}

static void test_format(void)
{
    char buf[32];
    eth_header h;
    CHECK(parse_eth(RAW, sizeof RAW, &h) == PARSE_OK);
    size_t n = format_mac(buf, sizeof buf, h.dest);
    CHECK(strcmp(buf, "aa:bb:cc:dd:ee:ff") == 0);
    CHECK(n == 17);
    n = format_mac(buf, sizeof buf, h.src);
    CHECK(strcmp(buf, "11:22:33:44:55:66") == 0);

    const uint8_t ip[] = {192, 168, 1, 255};
    n = format_ip(buf, sizeof buf, ip);
    CHECK(strcmp(buf, "192.168.1.255") == 0);
    CHECK(n == 13);

    char small[6];
    n = format_ip(small, sizeof small, ip);
    CHECK(n == 13);
    CHECK(strlen(small) == 5);
}

static void test_checksum(void)
{
    CHECK(ipv4_checksum(RAW + 14, 20) == 0);

    uint8_t header[20];
    memcpy(header, RAW + 14, 20);
    header[10] = 0;
    header[11] = 0;
    CHECK(ipv4_checksum(header, 20) == 0x0B9B);

    const uint8_t odd[] = {0x01, 0x02, 0x03};
    CHECK(ipv4_checksum(odd, 3) == (uint16_t)~(0x0102 + 0x0300));

    const uint8_t carry[] = {0xFF, 0xFF, 0x00, 0x01};
    CHECK(ipv4_checksum(carry, 4) == 0xFFFE);
}

int main(void)
{
    test_layout();
    test_endian();
    test_eth();
    test_ipv4();
    test_ipv4_errors();
    test_format();
    test_checksum();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
