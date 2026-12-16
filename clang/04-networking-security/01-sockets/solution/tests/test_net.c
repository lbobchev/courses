#include "../net.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static void fill(unsigned char *p, size_t n)
{
    for (size_t i = 0; i < n; i++)
        p[i] = (unsigned char)(i * 31 + i / 251);
}

static void test_send_recv_all(void)
{
    int sv[2];
    CHECK(socketpair(AF_UNIX, SOCK_STREAM, 0, sv) == 0);
    constexpr size_t N = 1u << 20;
    pid_t pid = fork();
    if (pid == 0) {
        close(sv[0]);
        unsigned char *data = malloc(N);
        fill(data, N);
        ssize_t r = net_send_all(sv[1], data, N);
        close(sv[1]);
        _exit(r == (ssize_t)N ? 0 : 1);
    }
    close(sv[1]);
    unsigned char *got = malloc(N);
    unsigned char *want = malloc(N);
    fill(want, N);
    CHECK(net_recv_all(sv[0], got, N) == (ssize_t)N);
    CHECK(memcmp(got, want, N) == 0);
    int status = 0;
    waitpid(pid, &status, 0);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);
    CHECK(net_recv_all(sv[0], got, 10) == 0);
    close(sv[0]);
    free(got);
    free(want);
}

static void test_short_read_on_eof(void)
{
    int sv[2];
    CHECK(socketpair(AF_UNIX, SOCK_STREAM, 0, sv) == 0);
    CHECK(net_send_all(sv[1], "hello", 5) == 5);
    close(sv[1]);
    char buf[64];
    CHECK(net_recv_all(sv[0], buf, sizeof buf) == 5);
    CHECK(memcmp(buf, "hello", 5) == 0);
    close(sv[0]);
}

static void test_send_to_closed_peer(void)
{
    int sv[2];
    CHECK(socketpair(AF_UNIX, SOCK_STREAM, 0, sv) == 0);
    close(sv[0]);
    char big[65536] = { 0 };
    CHECK(net_send_all(sv[1], big, sizeof big) == -1);
    CHECK(errno == EPIPE);
    close(sv[1]);
}

static void test_listen_connect_v4(void)
{
    int lfd = net_listen("127.0.0.1", "0", 4);
    CHECK(lfd >= 0);
    uint16_t port = net_local_port(lfd);
    CHECK(port != 0);
    char portstr[16];
    snprintf(portstr, sizeof portstr, "%u", port);

    int cfd = net_connect("127.0.0.1", portstr);
    CHECK(cfd >= 0);
    int afd = accept(lfd, nullptr, nullptr);
    CHECK(afd >= 0);

    char name[128];
    CHECK(net_peer_name(afd, name, sizeof name) == 0);
    CHECK(strncmp(name, "127.0.0.1:", 10) == 0);
    CHECK(net_peer_name(cfd, name, sizeof name) == 0);
    char want[64];
    snprintf(want, sizeof want, "127.0.0.1:%u", port);
    CHECK(strcmp(name, want) == 0);
    CHECK(net_peer_name(cfd, name, 5) == -1);
    CHECK(net_local_port(afd) == port);
    CHECK(net_local_port(cfd) != port);

    CHECK(net_send_all(cfd, "ping", 4) == 4);
    char buf[8];
    CHECK(net_recv_all(afd, buf, 4) == 4);
    CHECK(memcmp(buf, "ping", 4) == 0);

    close(cfd);
    close(afd);
    close(lfd);
}

static void test_connect_refused(void)
{
    int lfd = net_listen("127.0.0.1", "0", 1);
    CHECK(lfd >= 0);
    char portstr[16];
    snprintf(portstr, sizeof portstr, "%u", net_local_port(lfd));
    close(lfd);
    CHECK(net_connect("127.0.0.1", portstr) == -1);
    CHECK(errno == ECONNREFUSED);
}

static void test_bad_arguments(void)
{
    CHECK(net_listen("127.0.0.1", "notaport", 1) == -1);
    CHECK(net_connect("127.0.0.1", "notaport") == -1);
    CHECK(net_local_port(-1) == 0);
    char name[16];
    CHECK(net_peer_name(-1, name, sizeof name) == -1);
}

static void test_dual_stack(void)
{
    int lfd = net_listen(nullptr, "0", 4);
    CHECK(lfd >= 0);
    uint16_t port = net_local_port(lfd);
    CHECK(port != 0);
    char portstr[16];
    snprintf(portstr, sizeof portstr, "%u", port);

    int c4 = net_connect("127.0.0.1", portstr);
    CHECK(c4 >= 0);
    int a4 = accept(lfd, nullptr, nullptr);
    CHECK(a4 >= 0);
    close(c4);
    close(a4);

    int probe = net_listen("::1", "0", 1);
    if (probe >= 0) {
        close(probe);
        int c6 = net_connect("::1", portstr);
        CHECK(c6 >= 0);
        int a6 = accept(lfd, nullptr, nullptr);
        CHECK(a6 >= 0);
        char name[128];
        CHECK(net_peer_name(a6, name, sizeof name) == 0);
        CHECK(strncmp(name, "[::1]:", 6) == 0);
        close(c6);
        close(a6);
    } else {
        printf("SKIP: no IPv6 loopback\n");
    }
    close(lfd);
}

static void test_echo(size_t n)
{
    int lfd = net_listen("127.0.0.1", "0", 4);
    CHECK(lfd >= 0);
    char portstr[16];
    snprintf(portstr, sizeof portstr, "%u", net_local_port(lfd));

    pid_t pid = fork();
    if (pid == 0) {
        int afd = accept(lfd, nullptr, nullptr);
        int rc = afd < 0 ? 1 : net_serve_echo(afd);
        _exit(rc == 0 ? 0 : 1);
    }
    close(lfd);

    int cfd = net_connect("127.0.0.1", portstr);
    CHECK(cfd >= 0);
    char *msg = malloc(n + 1);
    char *out = malloc(n + 1);
    fill((unsigned char *)msg, n);
    CHECK(net_echo_exchange(cfd, msg, n, out) == (ssize_t)n);
    CHECK(memcmp(msg, out, n) == 0);
    close(cfd);
    int status = 0;
    waitpid(pid, &status, 0);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);
    free(msg);
    free(out);
}

int main(void)
{
    alarm(60);
    test_send_recv_all();
    test_short_read_on_eof();
    test_send_to_closed_peer();
    test_listen_connect_v4();
    test_connect_refused();
    test_bad_arguments();
    test_dual_stack();
    test_echo(11);
    test_echo(300000);
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
