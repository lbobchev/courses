#include "banner.h"

/* TODO(8): Make BANNER hold the bytes of data/banner.txt.
 * If the compiler has #embed (test with #ifdef __has_embed and then
 * #if __has_embed("data/banner.txt") == __STDC_EMBED_FOUND__), initialize the array with
 * #embed "data/banner.txt" between the braces and define BANNER_EMBEDDED as true.
 * Otherwise use the literal "C23 tour\n" (without the final zero byte in the reported length)
 * and define BANNER_EMBEDDED as false. banner_data must report the length of the text. */
static const unsigned char BANNER[] = "";

const unsigned char *banner_data(size_t *length)
{
    *length = 0;
    return BANNER;
}

bool banner_is_embedded(void)
{
    return false;
}
