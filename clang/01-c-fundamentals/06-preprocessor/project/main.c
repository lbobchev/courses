#include "logger.h"

int main(void)
{
    LOG_ERROR("This is an error message");
    LOG_WARN("Disk is %d%% full", 91);
    LOG_INFO("Started with %d threads", 4);
    LOG_DEBUG("Debug detail: %s", "x");
    return 0;
}
