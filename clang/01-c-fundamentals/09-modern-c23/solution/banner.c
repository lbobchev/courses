#include "banner.h"

#ifdef __has_embed
#if __has_embed("data/banner.txt") == __STDC_EMBED_FOUND__
#define BANNER_EMBEDDED true
static const unsigned char BANNER[] = {
#embed "data/banner.txt"
};
#endif
#endif

#ifndef BANNER_EMBEDDED
#define BANNER_EMBEDDED false
static const unsigned char BANNER[] = "C23 tour\n";
#endif

const unsigned char *banner_data(size_t *length)
{
    *length = sizeof BANNER;
    if (!BANNER_EMBEDDED) {
        *length -= 1;
    }
    return BANNER;
}

bool banner_is_embedded(void)
{
    return BANNER_EMBEDDED;
}
