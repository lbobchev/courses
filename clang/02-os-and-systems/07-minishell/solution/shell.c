#define _POSIX_C_SOURCE 200809L

#include "shell.h"

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

static bool is_blank(char c)
{
    return c == ' ' || c == '\t';
}

static sh_error add_token(sh_token tokens[], size_t max, size_t *count, sh_token_kind kind,
                          char *text)
{
    if (*count == max) {
        return SH_ERR_TOO_LONG;
    }
    tokens[(*count)++] = (sh_token){.kind = kind, .text = text};
    return SH_OK;
}

static bool is_operator(char c)
{
    return c == '|' || c == '<' || c == '>';
}

sh_error sh_tokenize(char *line, sh_token tokens[], size_t max, size_t *count)
{
    *count = 0;
    const char *read = line;
    char *write = line;
    for (;;) {
        while (is_blank(*read)) {
            read++;
        }
        if (*read == '\0') {
            return SH_OK;
        }

        char delimiter;
        if (is_operator(*read)) {
            delimiter = *read++;
        } else {
            char *word = write;
            while (*read != '\0' && !is_blank(*read) && !is_operator(*read)) {
                if (*read == '\'' || *read == '"') {
                    char quote = *read++;
                    while (*read != '\0' && *read != quote) {
                        *write++ = *read++;
                    }
                    if (*read == '\0') {
                        return SH_ERR_QUOTE;
                    }
                    read++;
                } else {
                    *write++ = *read++;
                }
            }
            delimiter = *read;
            *write++ = '\0';
            sh_error error = add_token(tokens, max, count, SH_TOK_WORD, word);
            if (error != SH_OK) {
                return error;
            }
            if (delimiter == '\0') {
                return SH_OK;
            }
            read++;
            if (!is_operator(delimiter)) {
                continue;
            }
        }

        sh_token_kind kind = delimiter == '|' ? SH_TOK_PIPE : delimiter == '<' ? SH_TOK_IN : SH_TOK_OUT;
        if (delimiter == '>' && *read == '>') {
            kind = SH_TOK_APPEND;
            read++;
        }
        sh_error error = add_token(tokens, max, count, kind, nullptr);
        if (error != SH_OK) {
            return error;
        }
    }
}

sh_error sh_parse(const sh_token tokens[], size_t count, sh_pipeline *out)
{
    memset(out, 0, sizeof *out);
    if (count == 0) {
        return SH_OK;
    }
    sh_command *command = &out->commands[0];
    size_t argc = 0;
    out->count = 1;

    for (size_t i = 0; i < count; i++) {
        const sh_token *token = &tokens[i];
        switch (token->kind) {
        case SH_TOK_WORD:
            if (argc == SH_MAX_ARGS - 1) {
                return SH_ERR_TOO_LONG;
            }
            command->argv[argc++] = token->text;
            break;
        case SH_TOK_PIPE:
            if (argc == 0 || i + 1 == count) {
                return SH_ERR_SYNTAX;
            }
            if (out->count == SH_MAX_COMMANDS) {
                return SH_ERR_TOO_LONG;
            }
            command = &out->commands[out->count++];
            argc = 0;
            break;
        case SH_TOK_IN:
        case SH_TOK_OUT:
        case SH_TOK_APPEND:
            if (i + 1 == count || tokens[i + 1].kind != SH_TOK_WORD) {
                return SH_ERR_SYNTAX;
            }
            i++;
            if (token->kind == SH_TOK_IN) {
                command->infile = tokens[i].text;
            } else {
                command->outfile = tokens[i].text;
                command->append = token->kind == SH_TOK_APPEND;
            }
            break;
        }
    }
    if (argc == 0) {
        return SH_ERR_SYNTAX;
    }
    return SH_OK;
}

const char *sh_error_text(sh_error error)
{
    switch (error) {
    case SH_OK:
        return "no error";
    case SH_ERR_QUOTE:
        return "unterminated quote";
    case SH_ERR_SYNTAX:
        return "syntax error";
    case SH_ERR_TOO_LONG:
        return "line has too many words or commands";
    }
    return "unknown error";
}

int sh_exit_status(int wait_status)
{
    if (WIFEXITED(wait_status)) {
        return WEXITSTATUS(wait_status);
    }
    if (WIFSIGNALED(wait_status)) {
        return 128 + WTERMSIG(wait_status);
    }
    return 1;
}

int sh_apply_redirections(const sh_command *command, const char **failed_path)
{
    if (command->infile != nullptr) {
        int fd = open(command->infile, O_RDONLY);
        if (fd == -1) {
            if (failed_path != nullptr) {
                *failed_path = command->infile;
            }
            return -1;
        }
        if (dup2(fd, STDIN_FILENO) == -1) {
            int saved = errno;
            close(fd);
            errno = saved;
            return -1;
        }
        close(fd);
    }
    if (command->outfile != nullptr) {
        int flags = O_WRONLY | O_CREAT | (command->append ? O_APPEND : O_TRUNC);
        int fd = open(command->outfile, flags, 0644);
        if (fd == -1) {
            if (failed_path != nullptr) {
                *failed_path = command->outfile;
            }
            return -1;
        }
        if (dup2(fd, STDOUT_FILENO) == -1) {
            int saved = errno;
            close(fd);
            errno = saved;
            return -1;
        }
        close(fd);
    }
    return 0;
}

static pid_t spawn_command(const sh_command *command, int in_fd, int out_fd, int unused_fd)
{
    pid_t pid = fork();
    if (pid != 0) {
        return pid;
    }
    struct sigaction dfl = {.sa_handler = SIG_DFL};
    sigemptyset(&dfl.sa_mask);
    sigaction(SIGINT, &dfl, nullptr);
    sigaction(SIGQUIT, &dfl, nullptr);

    if (in_fd >= 0) {
        dup2(in_fd, STDIN_FILENO);
        close(in_fd);
    }
    if (out_fd >= 0) {
        dup2(out_fd, STDOUT_FILENO);
        close(out_fd);
    }
    if (unused_fd >= 0) {
        close(unused_fd);
    }
    const char *failed_path = command->argv[0];
    if (sh_apply_redirections(command, &failed_path) == -1) {
        perror(failed_path);
        _exit(1);
    }
    execvp(command->argv[0], command->argv);
    int exec_errno = errno;
    perror(command->argv[0]);
    _exit(exec_errno == ENOENT ? 127 : 126);
}

static int wait_for(pid_t pid, int *wait_status)
{
    for (;;) {
        pid_t result = waitpid(pid, wait_status, 0);
        if (result == pid) {
            return 0;
        }
        if (result == -1 && errno != EINTR) {
            return -1;
        }
    }
}

int sh_run_pipeline(const sh_pipeline *pipeline)
{
    pid_t pids[SH_MAX_COMMANDS];
    size_t started = 0;
    int previous_read = -1;
    int error = 0;

    for (size_t i = 0; i < pipeline->count; i++) {
        int fds[2] = {-1, -1};
        if (i + 1 < pipeline->count && pipe(fds) == -1) {
            error = errno;
            break;
        }
        pid_t pid = spawn_command(&pipeline->commands[i], previous_read, fds[1], fds[0]);
        if (pid == -1) {
            error = errno;
            if (fds[0] >= 0) {
                close(fds[0]);
                close(fds[1]);
            }
            break;
        }
        pids[started++] = pid;
        if (previous_read >= 0) {
            close(previous_read);
        }
        if (fds[1] >= 0) {
            close(fds[1]);
        }
        previous_read = fds[0];
    }
    if (previous_read >= 0) {
        close(previous_read);
    }

    int status = 0;
    for (size_t i = 0; i < started; i++) {
        int wait_status;
        if (wait_for(pids[i], &wait_status) == 0 && i + 1 == pipeline->count) {
            status = sh_exit_status(wait_status);
        }
    }
    if (error != 0) {
        errno = error;
        return -1;
    }
    return status;
}

int sh_builtin_cd(char *const argv[])
{
    const char *target;
    if (argv[1] == nullptr) {
        target = getenv("HOME");
        if (target == nullptr || target[0] == '\0') {
            errno = EINVAL;
            return -1;
        }
    } else if (argv[2] != nullptr) {
        errno = E2BIG;
        return -1;
    } else {
        target = argv[1];
    }
    return chdir(target);
}
