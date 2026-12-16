#include "kettle.h"

#include <stdio.h>

int main(void)
{
    kettle_t k;
    kettle_init(&k);
    kettle_set_lid(&k, false);
    (void)kettle_post(&k, EV_BUTTON);

    enum kettle_state last = ST_COUNT;
    for (unsigned t = 0; t <= 100'000; t += 100) {
        kettle_step(&k, t == 0 ? 0 : 100);
        if (kettle_state(&k) != last) {
            last = kettle_state(&k);
            printf("t=%6u ms  state=%-9s power=%3d%%  temp=%d.%d C  beeps=%u\n", t,
                   kettle_state_name(last), k.power_pct, k.temp_dc / 10, k.temp_dc % 10, k.beeps);
        }
    }
    return 0;
}
