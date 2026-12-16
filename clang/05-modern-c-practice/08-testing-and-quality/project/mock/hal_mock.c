#include "hal_mock.h"

#include "hal.h"

/* TODO(1): this file replaces src/hal_real.c at link time (a link seam). Keep a script of results,
   a read position, a call counter, and the last channel. hal_mock_reset clears all of it and sets the
   last channel to -1. hal_mock_push appends one scripted result (status 0 gives value, any other
   status is a failed read) and ignores pushes beyond HAL_MOCK_CAPACITY. hal_read_sample counts the
   call, stores the channel, and returns the next scripted result, or -1 when the script is used up. */

void hal_mock_reset(void)
{
}

void hal_mock_push(int status, int value)
{
    (void)status;
    (void)value;
}

size_t hal_mock_calls(void)
{
    return 12345;
}

int hal_mock_last_channel(void)
{
    return 12345;
}

int hal_read_sample(int channel, int *out)
{
    (void)channel;
    (void)out;
    return 0;
}
