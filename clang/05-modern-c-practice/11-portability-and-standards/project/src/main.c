#include "port.h"

#include <stdio.h>

int main(void)
{
    char buf[256];
    port_features(buf, sizeof buf);
    puts(buf);
    printf("__STDC_VERSION__=%ldL\n", (long)PORT_STDC_VERSION);
    return 0;
}
