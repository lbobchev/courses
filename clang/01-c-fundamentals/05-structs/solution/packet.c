#include "packet.h"

#include <stdio.h>
#include <string.h>

uint16_t read_be16(const uint8_t *p)
{
    return (uint16_t)((p[0] << 8) | p[1]);
}

uint32_t read_be32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

void write_be16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)(value >> 8);
    p[1] = (uint8_t)value;
}

void write_be32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)(value >> 24);
    p[1] = (uint8_t)(value >> 16);
    p[2] = (uint8_t)(value >> 8);
    p[3] = (uint8_t)value;
}

parse_status parse_eth(const uint8_t *data, size_t len, eth_header *out)
{
    if (len < ETH_HEADER_SIZE) {
        return PARSE_TOO_SHORT;
    }
    memcpy(out->dest, data, 6);
    memcpy(out->src, data + 6, 6);
    out->ethertype = read_be16(data + 12);
    return PARSE_OK;
}

parse_status parse_ipv4(const uint8_t *data, size_t len, ipv4_header *out)
{
    if (len < IPV4_MIN_HEADER_SIZE) {
        return PARSE_TOO_SHORT;
    }
    uint8_t version = data[0] >> 4;
    uint8_t ihl = data[0] & 0x0F;
    if (version != 4) {
        return PARSE_BAD_VERSION;
    }
    if (ihl < 5 || (size_t)ihl * 4 > len) {
        return PARSE_BAD_IHL;
    }
    uint16_t flags_fragment = read_be16(data + 6);
    out->version = version;
    out->ihl = ihl;
    out->dscp = data[1] >> 2;
    out->ecn = data[1] & 0x03;
    out->total_length = read_be16(data + 2);
    out->identification = read_be16(data + 4);
    out->flags = (uint8_t)(flags_fragment >> 13);
    out->fragment_offset = flags_fragment & 0x1FFF;
    out->ttl = data[8];
    out->protocol = data[9];
    out->checksum = read_be16(data + 10);
    memcpy(out->src, data + 12, 4);
    memcpy(out->dst, data + 16, 4);
    return PARSE_OK;
}

size_t format_mac(char *buf, size_t size, const uint8_t mac[static 6])
{
    int n = snprintf(buf, size, "%02x:%02x:%02x:%02x:%02x:%02x",
                     mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
    return n < 0 ? 0 : (size_t)n;
}

size_t format_ip(char *buf, size_t size, const uint8_t ip[static 4])
{
    int n = snprintf(buf, size, "%u.%u.%u.%u", ip[0], ip[1], ip[2], ip[3]);
    return n < 0 ? 0 : (size_t)n;
}

uint16_t ipv4_checksum(const uint8_t *header, size_t len)
{
    uint32_t sum = 0;
    size_t i = 0;
    for (; i + 1 < len; i += 2) {
        sum += read_be16(header + i);
    }
    if (i < len) {
        sum += (uint32_t)header[i] << 8;
    }
    while ((sum >> 16) != 0) {
        sum = (sum & 0xFFFF) + (sum >> 16);
    }
    return (uint16_t)~sum;
}
