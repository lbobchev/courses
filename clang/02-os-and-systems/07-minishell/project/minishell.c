#define _POSIX_C_SOURCE 200809L

#include "shell.h"

#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

constexpr size_t MAX_LINE = 1024;

static void on_sigint(int signo)
{
    (void)signo;
    (void)!write(STDOUT_FILENO, "\n", 1);
}

static int install_signal_handlers(void)
{
    struct sigaction action = {.sa_handler = on_sigint};
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGINT, &action, nullptr) == -1) {
        return -1;
    }
    struct sigaction ignore = {.sa_handler = SIG_IGN};
    sigemptyset(&ignore.sa_mask);
    return sigaction(SIGQUIT, &ignore, nullptr);
}

static bool read_line(char *line, size_t size, bool interactive)
{
    for (;;) {
        if (interactive) {
            fputs("$ ", stdout);
            fflush(stdout);
        }
        if (fgets(line, (int)size, stdin) != nullptr) {
            line[strcspn(line, "\n")] = '\0';
            return true;
        }
        if (errno == EINTR && ferror(stdin)) {
            clearerr(stdin);
            continue;
        }
        return false;
    }
}

int main(void)
{
    if (install_signal_handlers() == -1) {
        perror("minishell: sigaction");
        return 1;
    }
    bool interactive = isatty(STDIN_FILENO);
    char line[MAX_LINE];
    int status = 0;

    while (read_line(line, sizeof line, interactive)) {
        sh_token tokens[SH_MAX_TOKENS];
        size_t token_count;
        sh_pipeline pipeline;

        sh_error error = sh_tokenize(line, tokens, SH_MAX_TOKENS, &token_count);
        if (error == SH_OK) {
            error = sh_parse(tokens, token_count, &pipeline);
        }
        if (error != SH_OK) {
            fprintf(stderr, "minishell: %s\n", sh_error_text(error));
            status = 2;
            continue;
        }
        if (pipeline.count == 0) {
            continue;
        }

        char *const *argv = pipeline.commands[0].argv;
        if (pipeline.count == 1 && strcmp(argv[0], "exit") == 0) {
            if (argv[1] != nullptr) {
                status = atoi(argv[1]) & 0xff;
            }
            return status;
        }
        if (pipeline.count == 1 && strcmp(argv[0], "cd") == 0) {
            if (sh_builtin_cd(argv) == -1) {
                fprintf(stderr, "minishell: cd: %s\n", strerror(errno));
                status = 1;
            } else {
                status = 0;
            }
            continue;
        }

        int result = sh_run_pipeline(&pipeline);
        if (result == -1) {
            fprintf(stderr, "minishell: %s\n", strerror(errno));
            status = 1;
        } else {
            status = result;
        }
    }
    if (interactive) {
        putchar('\n');
    }
    return status;
}
