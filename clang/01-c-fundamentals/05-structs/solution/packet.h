#ifndef PACKET_H
#define PACKET_H

#include <stddef.h>
#include <stdint.h>

constexpr size_t ETH_HEADER_SIZE = 14;
constexpr size_t IPV4_MIN_HEADER_SIZE = 20;

typedef struct {
    uint8_t dest[6];
    uint8_t src[6];
    uint16_t ethertype;
} eth_header;

typedef struct {
    uint8_t version;
    uint8_t ihl;
    uint8_t dscp;
    uint8_t ecn;
    uint16_t total_length;
    uint16_t identification;
    uint8_t flags;
    uint16_t fragment_offset;
    uint8_t ttl;
    uint8_t protocol;
    uint16_t checksum;
    uint8_t src[4];
    uint8_t dst[4];
} ipv4_header;

typedef enum : int {
    PARSE_OK,
    PARSE_TOO_SHORT,
    PARSE_BAD_VERSION,
    PARSE_BAD_IHL,
} parse_status;

struct padded_example {
    char c;
    int i;
    short s;
};

struct reordered_example {
    int i;
    short s;
    char c;
};

uint16_t read_be16(const uint8_t *p);
uint32_t read_be32(const uint8_t *p);
void write_be16(uint8_t *p, uint16_t value);
void write_be32(uint8_t *p, uint32_t value);

[[nodiscard]] parse_status parse_eth(const uint8_t *data, size_t len, eth_header *out);
[[nodiscard]] parse_status parse_ipv4(const uint8_t *data, size_t len, ipv4_header *out);

size_t format_mac(char *buf, size_t size, const uint8_t mac[static 6]);
size_t format_ip(char *buf, size_t size, const uint8_t ip[static 4]);
uint16_t ipv4_checksum(const uint8_t *header, size_t len);

#endif
