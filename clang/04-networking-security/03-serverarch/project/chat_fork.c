#include "chat.h"

#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

static void on_sigchld([[maybe_unused]] int sig)
{
    // TODO(5): reap every finished child without blocking (waitpid with WNOHANG in a loop). Keep errno.
}

int main(int argc, char *argv[])
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <host|-> <port>\n", argv[0]);
        return 2;
    }
    const char *host = strcmp(argv[1], "-") == 0 ? nullptr : argv[1];

    struct sigaction sa = { .sa_handler = on_sigchld, .sa_flags = SA_RESTART | SA_NOCLDSTOP };
    sigemptyset(&sa.sa_mask);
    sigaction(SIGCHLD, &sa, nullptr);

    int listen_fd = chat_listen(host, argv[2]);
    if (listen_fd < 0) {
        perror("listen");
        return 1;
    }
    printf("listening on port %u\n", chat_port(listen_fd));
    fflush(stdout);

    // TODO(6): loop for ever: accept() (retry on EINTR), fork().
    // Child: close(listen_fd), chat_echo_session(fd), _exit(0). Parent: close(fd). If fork fails: close(fd).
    (void)listen_fd;
    return 1;
}
