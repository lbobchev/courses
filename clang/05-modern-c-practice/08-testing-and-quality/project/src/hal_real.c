#include "hal.h"
#include "parse.h"

#include <stdio.h>
#include <stdlib.h>

int hal_read_sample(int channel, int *out)
{
    static FILE *f;
    if (f == nullptr) {
        const char *path = getenv("SENSOR_FILE");
        f = fopen(path != nullptr ? path : "sensor.txt", "r");
        if (f == nullptr) {
            return -1;
        }
    }
    char line[128];
    while (fgets(line, sizeof line, f) != nullptr) {
        int ch;
        int value;
        if (parse_sample_line(line, &ch, &value) == 0 && ch == channel) {
            *out = value;
            return 0;
        }
    }
    return -1;
}
