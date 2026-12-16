#ifndef HAL_MOCK_H
#define HAL_MOCK_H

#include <stddef.h>

#define HAL_MOCK_CAPACITY 256

void hal_mock_reset(void);
void hal_mock_push(int status, int value);
size_t hal_mock_calls(void);
int hal_mock_last_channel(void);

#endif
