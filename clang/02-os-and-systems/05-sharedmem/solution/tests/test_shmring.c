#define _GNU_SOURCE

#include "../shmring.h"

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

static int passed;
static int failed;

#define CHECK(cond)                                                         \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                   \
    } while (0)

#define REQUIRE(cond)                                                       \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            return;                                                         \
        }                                                                   \
    } while (0)

static char region_name[64];

static bool exited_ok(pid_t pid)
{
    int status;
    return waitpid(pid, &status, 0) == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0;
}

static void test_region_named(void)
{
    void *a = nullptr;
    void *b = nullptr;
    REQUIRE(region_create(region_name, 4096, &a) == 0 && a != nullptr);

    errno = 0;
    void *again = nullptr;
    CHECK(region_create(region_name, 4096, &again) == -1);
    CHECK(errno == EEXIST);

    int fd = shm_open(region_name, O_RDONLY, 0);
    CHECK(fd >= 0);
    struct stat info;
    CHECK(fstat(fd, &info) == 0);
    CHECK(info.st_size == 4096);
    CHECK((info.st_mode & 0077) == 0);
    close(fd);

    REQUIRE(region_open(region_name, 4096, &b) == 0 && b != nullptr && b != a);
    strcpy(a, "written through a");
    CHECK(strcmp(b, "written through a") == 0);
    strcpy((char *)b + 100, "written through b");
    CHECK(strcmp((char *)a + 100, "written through b") == 0);

    void *too_big = nullptr;
    errno = 0;
    CHECK(region_open(region_name, 8192, &too_big) == -1);
    CHECK(errno == EINVAL);

    CHECK(region_destroy(nullptr, b, 4096) == 0);
    CHECK(strcmp(a, "written through a") == 0);
    CHECK(region_destroy(region_name, a, 4096) == 0);

    errno = 0;
    CHECK(region_open(region_name, 4096, &b) == -1);
    CHECK(errno == ENOENT);
    errno = 0;
    CHECK(shm_unlink(region_name) == -1 && errno == ENOENT);
}

static void test_region_anonymous(void)
{
    void *addr = nullptr;
    REQUIRE(region_create_anonymous(4096, &addr) == 0 && addr != nullptr);
    CHECK(((char *)addr)[0] == 0 && ((char *)addr)[4095] == 0);
    strcpy(addr, "parent");
    pid_t pid = fork();
    if (pid == 0) {
        strcpy((char *)addr + 64, "from child");
        _exit(strcmp(addr, "parent") == 0 ? 0 : 1);
    }
    CHECK(exited_ok(pid));
    CHECK(strcmp((char *)addr + 64, "from child") == 0);
    CHECK(region_destroy(nullptr, addr, 4096) == 0);
}

static void test_ring_layout(void)
{
    CHECK(sizeof(ring) <= 4096 * 2);
    CHECK(alignof(ring) == 64);
    CHECK(offsetof(ring, tail) % 64 == 0);
    CHECK(offsetof(ring, closed) % 64 == 0);
    CHECK(ATOMIC_LONG_LOCK_FREE == 2);
}

static void test_ring_single_process(void)
{
    void *addr;
    REQUIRE(region_create_anonymous(sizeof(ring), &addr) == 0 && addr != nullptr);
    ring *r = addr;
    ring_init(r);
    char buf[RING_MSG_MAX];

    CHECK(ring_is_empty(r) && !ring_is_closed(r));
    errno = 0;
    CHECK(ring_pop(r, buf, sizeof buf) == -1);
    CHECK(errno == EAGAIN);

    CHECK(ring_push(r, "hello", 5) == 0);
    CHECK(!ring_is_empty(r));
    CHECK(ring_pop(r, buf, sizeof buf) == 5);
    CHECK(memcmp(buf, "hello", 5) == 0);
    CHECK(ring_is_empty(r));

    for (size_t i = 0; i < RING_SLOTS; i++) {
        char text[16];
        int n = snprintf(text, sizeof text, "m%zu", i);
        CHECK(ring_push(r, text, (size_t)n) == 0);
    }
    errno = 0;
    CHECK(ring_push(r, "overflow", 8) == -1);
    CHECK(errno == EAGAIN);
    for (size_t i = 0; i < RING_SLOTS; i++) {
        char want[16];
        int n = snprintf(want, sizeof want, "m%zu", i);
        CHECK(ring_pop(r, buf, sizeof buf) == n);
        CHECK(memcmp(buf, want, (size_t)n) == 0);
    }

    for (int i = 0; i < 100; i++) {
        char text[16];
        int n = snprintf(text, sizeof text, "wrap%d", i);
        CHECK(ring_push(r, text, (size_t)n) == 0);
        CHECK(ring_pop(r, buf, sizeof buf) == n);
        CHECK(memcmp(buf, text, (size_t)n) == 0);
    }

    char big[RING_MSG_MAX + 1];
    memset(big, 'x', sizeof big);
    errno = 0;
    CHECK(ring_push(r, big, sizeof big) == -1);
    CHECK(errno == EMSGSIZE);
    CHECK(ring_push(r, big, RING_MSG_MAX) == 0);
    char small[8];
    errno = 0;
    CHECK(ring_pop(r, small, sizeof small) == -1);
    CHECK(errno == EMSGSIZE);
    CHECK(ring_pop(r, buf, sizeof buf) == (ssize_t)RING_MSG_MAX);

    CHECK(ring_push(r, "", 0) == 0);
    CHECK(ring_pop(r, buf, sizeof buf) == 0);

    CHECK(ring_push(r, "last", 4) == 0);
    ring_close(r);
    CHECK(ring_is_closed(r));
    errno = 0;
    CHECK(ring_push(r, "late", 4) == -1);
    CHECK(errno == EPIPE);
    CHECK(ring_pop(r, buf, sizeof buf) == 4);
    errno = 0;
    CHECK(ring_pop(r, buf, sizeof buf) == -1);
    CHECK(errno == EPIPE);

    ring_init(r);
    CHECK(!ring_is_closed(r) && ring_is_empty(r));
    CHECK(region_destroy(nullptr, r, sizeof *r) == 0);
}

static int consume_numbers(ring *r, int expected)
{
    char buf[RING_MSG_MAX];
    int next = 0;
    ssize_t n;
    while ((n = ring_pop_wait(r, buf, sizeof buf)) >= 0) {
        char want[32];
        int len = snprintf(want, sizeof want, "message %d", next);
        if (n != len || memcmp(buf, want, (size_t)len) != 0) {
            return 1;
        }
        next++;
    }
    return errno == EPIPE && next == expected ? 0 : 2;
}

static void test_ring_two_processes_named(void)
{
    constexpr int COUNT = 20'000;
    void *addr;
    REQUIRE(region_create(region_name, sizeof(ring), &addr) == 0 && addr != nullptr);
    ring *r = addr;
    ring_init(r);

    alarm(60);
    pid_t pid = fork();
    if (pid == 0) {
        void *child_addr;
        if (region_open(region_name, sizeof(ring), &child_addr) == -1) {
            _exit(10);
        }
        _exit(consume_numbers(child_addr, COUNT));
    }
    bool pushed_all = true;
    for (int i = 0; i < COUNT; i++) {
        char text[32];
        int len = snprintf(text, sizeof text, "message %d", i);
        if (ring_push_wait(r, text, (size_t)len) == -1) {
            pushed_all = false;
            break;
        }
    }
    ring_close(r);
    CHECK(pushed_all);
    CHECK(exited_ok(pid));
    alarm(0);
    CHECK(region_destroy(region_name, r, sizeof *r) == 0);
}

static void test_ring_close_does_not_lose_last_message(void)
{
    void *addr;
    REQUIRE(region_create_anonymous(sizeof(ring), &addr) == 0 && addr != nullptr);
    ring *r = addr;
    int lost = 0;
    alarm(60);
    for (int round = 0; round < 300; round++) {
        ring_init(r);
        pid_t pid = fork();
        if (pid == 0) {
            char buf[RING_MSG_MAX];
            int count = 0;
            while (ring_pop_wait(r, buf, sizeof buf) >= 0) {
                count++;
            }
            _exit(count == 2 ? 0 : 1);
        }
        CHECK(ring_push(r, "a", 1) == 0);
        CHECK(ring_push(r, "b", 1) == 0);
        ring_close(r);
        int status;
        CHECK(waitpid(pid, &status, 0) == pid);
        if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) {
            lost++;
        }
    }
    alarm(0);
    CHECK(lost == 0);
    CHECK(region_destroy(nullptr, r, sizeof *r) == 0);
}

int main(void)
{
    snprintf(region_name, sizeof region_name, "/clang-course-test-%d", (int)getpid());
    test_region_named();
    test_region_anonymous();
    test_ring_layout();
    test_ring_single_process();
    test_ring_two_processes_named();
    test_ring_close_does_not_lose_last_message();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
