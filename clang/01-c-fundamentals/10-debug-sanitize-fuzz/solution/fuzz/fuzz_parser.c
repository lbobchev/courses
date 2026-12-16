#include "../parser.h"

#include <stddef.h>
#include <stdint.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    kv_message message;
    if (kv_parse(data, size, &message) == KV_OK) {
        (void)kv_find(&message, "a");
        kv_destroy(&message);
    }
    return 0;
}
