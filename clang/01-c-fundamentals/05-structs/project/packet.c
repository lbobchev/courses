#include "packet.h"

#include <stdio.h>
#include <string.h>

/* TODO(1): Read a 16-bit big-endian number from two bytes: p[0] is the high byte.
 * Use shifts and OR. Do not cast the pointer to uint16_t *. */
uint16_t read_be16(const uint8_t *p)
{
    (void)p;
    return 0;
}

/* TODO(1): Read a 32-bit big-endian number from four bytes. Cast each byte to uint32_t before the shift. */
uint32_t read_be32(const uint8_t *p)
{
    (void)p;
    return 0;
}

/* TODO(1): Write value as 2 big-endian bytes. */
void write_be16(uint8_t *p, uint16_t value)
{
    (void)p;
    (void)value;
}

/* TODO(1): Write value as 4 big-endian bytes. */
void write_be32(uint8_t *p, uint32_t value)
{
    (void)p;
    (void)value;
}

/* TODO(2): Fill *out from an Ethernet frame: bytes 0-5 dest, 6-11 src, 12-13 ethertype (big-endian).
 * Return PARSE_TOO_SHORT when len < ETH_HEADER_SIZE. Use memcpy for the byte arrays. */
parse_status parse_eth(const uint8_t *data, size_t len, eth_header *out)
{
    (void)data;
    (void)len;
    (void)out;
    return PARSE_TOO_SHORT;
}

/* TODO(3): Fill *out from an IPv4 header.
 * byte 0: version (high 4 bits), ihl (low 4 bits); byte 1: dscp (high 6 bits), ecn (low 2 bits);
 * bytes 2-3 total length; 4-5 identification; 6-7: flags (high 3 bits), fragment offset (low 13 bits);
 * byte 8 ttl; 9 protocol; 10-11 checksum; 12-15 source; 16-19 destination.
 * Errors: PARSE_TOO_SHORT if len < 20; PARSE_BAD_VERSION if version != 4;
 * PARSE_BAD_IHL if ihl < 5 or ihl * 4 > len. Check them in this order. */
parse_status parse_ipv4(const uint8_t *data, size_t len, ipv4_header *out)
{
    (void)data;
    (void)len;
    (void)out;
    return PARSE_TOO_SHORT;
}

/* TODO(4): Write "aa:bb:cc:dd:ee:ff" (lower case hex) with snprintf. Return the length snprintf reports. */
size_t format_mac(char *buf, size_t size, const uint8_t mac[static 6])
{
    (void)buf;
    (void)size;
    (void)mac;
    return 0;
}

/* TODO(4): Write "192.168.1.1" with snprintf. Return the length snprintf reports. */
size_t format_ip(char *buf, size_t size, const uint8_t ip[static 4])
{
    (void)buf;
    (void)size;
    (void)ip;
    return 0;
}

/* TODO(5): Internet checksum (RFC 1071): add all 16-bit big-endian words in a 32-bit sum,
 * pad an odd last byte as the high byte of a word, fold the carries into the low 16 bits
 * (repeat while sum >> 16 is not zero), and return the bitwise complement.
 * For a header whose checksum field is correct, the result is 0. */
uint16_t ipv4_checksum(const uint8_t *header, size_t len)
{
    (void)header;
    (void)len;
    return 0xFFFF;
}
