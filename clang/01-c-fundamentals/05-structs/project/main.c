#include "packet.h"

#include <stdio.h>

int main(void)
{
    const uint8_t raw[] = {
        0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF, 0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x08, 0x00,
        0x45, 0x00, 0x00, 0x3C, 0xAB, 0xCD, 0x40, 0x00, 0x40, 0x06, 0x0B, 0x9B,
        0xC0, 0xA8, 0x01, 0x01, 0xC0, 0xA8, 0x01, 0x02,
    };

    eth_header eth;
    if (parse_eth(raw, sizeof raw, &eth) != PARSE_OK) {
        fprintf(stderr, "bad Ethernet header\n");
        return 1;
    }
    char text[32];
    (void)format_mac(text, sizeof text, eth.dest);
    printf("dest MAC:  %s\n", text);
    (void)format_mac(text, sizeof text, eth.src);
    printf("src MAC:   %s\n", text);
    printf("type:      0x%04x\n", eth.ethertype);

    ipv4_header ip;
    if (parse_ipv4(raw + ETH_HEADER_SIZE, sizeof raw - ETH_HEADER_SIZE, &ip) != PARSE_OK) {
        fprintf(stderr, "bad IPv4 header\n");
        return 1;
    }
    printf("length:    %u\n", ip.total_length);
    printf("protocol:  %u\n", ip.protocol);
    printf("ttl:       %u\n", ip.ttl);
    (void)format_ip(text, sizeof text, ip.src);
    printf("src IP:    %s\n", text);
    (void)format_ip(text, sizeof text, ip.dst);
    printf("dst IP:    %s\n", text);
    printf("checksum:  %s\n", ipv4_checksum(raw + ETH_HEADER_SIZE, IPV4_MIN_HEADER_SIZE) == 0 ? "ok" : "bad");
    return 0;
}
