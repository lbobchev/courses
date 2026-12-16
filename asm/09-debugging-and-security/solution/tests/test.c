#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

size_t copy_name(char *dst, size_t cap, const char *src);
uint32_t max_u32(const uint32_t *a, size_t n);
int64_t sum_logged(const int64_t *a, size_t n);
int64_t min_i64(const int64_t *a, size_t n);
extern int probe_misaligned, probe_calls;

static int passed, failed;

/* Each case runs in a child process, so a crash counts as one failure. */
#define CASE(name, expr)                                                \
    do {                                                                \
        fflush(stdout);                                                 \
        pid_t pid = fork();                                             \
        if (pid == 0)                                                   \
            _exit((expr) ? 0 : 1);                                      \
        int st = 0;                                                     \
        waitpid(pid, &st, 0);                                           \
        if (WIFEXITED(st) && WEXITSTATUS(st) == 0) passed++;            \
        else {                                                          \
            failed++;                                                   \
            if (WIFSIGNALED(st))                                        \
                printf("FAIL %s: signal %d\n", name, WTERMSIG(st));     \
            else                                                        \
                printf("FAIL %s\n", name);                              \
        }                                                               \
    } while (0)

static int copy_name_ok(size_t cap, const char *src)
{
    char mem[40];
    memset(mem, 0x7E, sizeof mem);
    char *dst = mem + 8;
    size_t n = copy_name(dst, cap, src);
    size_t want = strlen(src) < cap - (cap ? 1 : 0) ? strlen(src) : cap - (cap ? 1 : 0);
    if (cap == 0)
        want = 0;
    if (n != want)
        return 0;
    for (size_t i = 0; i < 8; i++)
        if (mem[i] != 0x7E)
            return 0;
    for (size_t i = 8 + cap; i < sizeof mem; i++)
        if (mem[i] != 0x7E)
            return 0;
    if (cap > 0 && (memcmp(dst, src, n) != 0 || dst[n] != 0))
        return 0;
    return 1;
}

int main(void)
{
    CASE("copy_name fits", copy_name_ok(16, "alice"));
    CASE("copy_name exact", copy_name_ok(6, "alice"));
    CASE("copy_name truncates", copy_name_ok(4, "alice and bob"));
    CASE("copy_name cap 1", copy_name_ok(1, "alice"));
    CASE("copy_name cap 0", copy_name_ok(0, "alice"));
    CASE("copy_name empty", copy_name_ok(8, ""));

    uint32_t small[4] = {5, 9, 3, 7};
    uint32_t high[4] = {5, 0x80000001u, 3, 0xFFFFFFF0u};
    uint32_t one[1] = {0xFFFFFFFFu};
    CASE("max_u32 small", max_u32(small, 4) == 9);
    CASE("max_u32 high bit", max_u32(high, 4) == 0xFFFFFFF0u);
    CASE("max_u32 one", max_u32(one, 1) == 0xFFFFFFFFu);
    CASE("max_u32 empty", max_u32(small, 0) == 0);

    int64_t v[4] = {10, -3, 7, 1000000000000LL};
    CASE("sum_logged value", sum_logged(v, 4) == 1000000000014LL);
    CASE("sum_logged calls probe once", (sum_logged(v, 4), probe_calls == 1));
    CASE("sum_logged keeps the stack aligned", (sum_logged(v, 2), !probe_misaligned));
    CASE("sum_logged empty", sum_logged(v, 0) == 0);

    CASE("min_i64 values", min_i64(v, 4) == -3);
    CASE("min_i64 one", min_i64(v + 3, 1) == 1000000000000LL);
    CASE("min_i64 empty", min_i64(v, 0) == INT64_MAX);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
