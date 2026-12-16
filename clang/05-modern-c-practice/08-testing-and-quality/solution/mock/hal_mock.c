#include "hal_mock.h"

#include "hal.h"

static struct {
    int status[HAL_MOCK_CAPACITY];
    int value[HAL_MOCK_CAPACITY];
    size_t count;
    size_t next;
    size_t calls;
    int last_channel;
} mock;

void hal_mock_reset(void)
{
    mock = (typeof(mock)){.last_channel = -1};
}

void hal_mock_push(int status, int value)
{
    if (mock.count < HAL_MOCK_CAPACITY) {
        mock.status[mock.count] = status;
        mock.value[mock.count] = value;
        mock.count++;
    }
}

size_t hal_mock_calls(void)
{
    return mock.calls;
}

int hal_mock_last_channel(void)
{
    return mock.last_channel;
}

int hal_read_sample(int channel, int *out)
{
    mock.calls++;
    mock.last_channel = channel;
    if (mock.next >= mock.count) {
        return -1;
    }
    size_t i = mock.next++;
    if (mock.status[i] != 0) {
        return -1;
    }
    *out = mock.value[i];
    return 0;
}
