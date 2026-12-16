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

/* Given helpers: character tests and a bounds-checked token append. */
[[maybe_unused]] static bool is_blank(char c)
{
    return c == ' ' || c == '\t';
}

[[maybe_unused]] static sh_error add_token(sh_token tokens[], size_t max, size_t *count, sh_token_kind kind,
                          char *text)
{
    if (*count == max) {
        return SH_ERR_TOO_LONG;
    }
    tokens[(*count)++] = (sh_token){.kind = kind, .text = text};
    return SH_OK;
}

[[maybe_unused]] static bool is_operator(char c)
{
    return c == '|' || c == '<' || c == '>';
}

/* TODO(1): Split `line` into tokens. Write the words into `line` itself (no malloc).
 *   - Blanks (space, tab) separate words and are skipped.
 *   - `|`, `<`, `>` outside quotes are operators, even without blanks: "a|b" is three tokens.
 *     `>>` is one SH_TOK_APPEND token. Operator tokens have text == nullptr.
 *   - Single quotes and double quotes group characters, remove the quote marks and keep `|`, `<`, `>`
 *     and blanks as plain text. Pieces that touch each other form one word: a"b c"d is the word `ab cd`.
 *     An empty pair of quotes makes an empty word. No backslash handling, no variables.
 *   - A quote that never closes returns SH_ERR_QUOTE. More than `max` tokens returns SH_ERR_TOO_LONG.
 *   - Set *count to the number of tokens. Return SH_OK.
 * Hint: keep a read pointer and a write pointer into `line`. The write pointer never passes the read
 * pointer. Write the '\0' of a word only after you saved the delimiter character that ended the word,
 * because the '\0' can overwrite it. */
sh_error sh_tokenize(char *line, sh_token tokens[], size_t max, size_t *count)
{
    (void)line;
    (void)tokens;
    (void)max;
    *count = 0;
    return SH_ERR_SYNTAX;
}

/* TODO(2): Turn the tokens into a pipeline. Start from an all-zero *out (memset).
 *   - 0 tokens: return SH_OK with out->count == 0.
 *   - Words go to the argv of the current command. Keep argv ended by nullptr: allow at most
 *     SH_MAX_ARGS - 1 words, else SH_ERR_TOO_LONG.
 *   - SH_TOK_PIPE starts the next command. More than SH_MAX_COMMANDS commands is SH_ERR_TOO_LONG.
 *   - `<` sets infile. `>` sets outfile. `>>` sets outfile and append. The next token must be a word,
 *     else SH_ERR_SYNTAX. The last redirection of the same kind wins.
 *   - SH_ERR_SYNTAX also for a command with no word at all (for example "| ls", "ls |", "ls | | wc",
 *     "> out"). */
sh_error sh_parse(const sh_token tokens[], size_t count, sh_pipeline *out)
{
    (void)tokens;
    (void)count;
    memset(out, 0, sizeof *out);
    return SH_ERR_SYNTAX;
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

/* TODO(3): Convert a waitpid status into a shell status.
 * Normal exit: the exit code. Death by a signal: 128 plus the signal number. Anything else: 1.
 * Use WIFEXITED, WEXITSTATUS, WIFSIGNALED, WTERMSIG. */
int sh_exit_status(int wait_status)
{
    (void)wait_status;
    return -1;
}

/* TODO(4): Apply the redirections of `command` to the calling process (it runs in a child).
 *   - infile: open(O_RDONLY), dup2 to STDIN_FILENO, close the extra descriptor.
 *   - outfile: open with O_WRONLY | O_CREAT and O_APPEND (if append) or O_TRUNC, mode 0644,
 *     dup2 to STDOUT_FILENO, close the extra descriptor.
 *   - On failure: if failed_path is not nullptr store the path that failed in *failed_path.
 *     Close what you opened, keep errno, return -1.
 * Return 0 on success. */
int sh_apply_redirections(const sh_command *command, const char **failed_path)
{
    (void)command;
    (void)failed_path;
    errno = ENOSYS;
    return -1;
}

/* Given: fork. The child resets SIGINT and SIGQUIT to the default action, connects in_fd to stdin and
 * out_fd to stdout (a negative value means no change), closes unused_fd, applies the redirections and
 * runs the program. It exits with 127 when the program does not exist, 126 on another exec error and
 * 1 when a redirection fails. */
[[maybe_unused]] static pid_t spawn_command(const sh_command *command, int in_fd, int out_fd, int unused_fd)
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

[[maybe_unused]] static int wait_for(pid_t pid, int *wait_status)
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

/* Given: wait for one child, retry when a signal interrupts waitpid. */
/* TODO(5): Run all commands of the pipeline at the same time and return the status of the last one.
 *   For each command i:
 *   1. If it is not the last command, pipe(fds). Otherwise fds are {-1, -1}.
 *   2. spawn_command(&pipeline->commands[i], previous_read, fds[1], fds[0]).
 *   3. In the parent close previous_read (if open) and fds[1] (if open). Then previous_read = fds[0].
 *      The parent must not keep any write end, or a reader never sees end of file.
 *   After the loop close previous_read if it is still open.
 *   Then wait_for every started child. The result is sh_exit_status of the LAST command.
 *   If pipe or fork fails: stop starting commands, still wait for those already started,
 *   then return -1 with errno set to the first error.
 * The children are in `pids`. Start with `started = 0` and count each child you start. */
int sh_run_pipeline(const sh_pipeline *pipeline)
{
    (void)pipeline;
    errno = ENOSYS;
    return -1;
}

/* TODO(6): The cd built-in. argv[0] is "cd".
 *   - No argument: go to the directory in $HOME. If HOME is not set or empty, fail with EINVAL.
 *   - One argument: go to it with chdir.
 *   - More than one argument: fail with E2BIG and do not change the directory.
 * Return 0 on success and -1 with errno on failure. The shell process itself must change directory,
 * so cd cannot run in a child. */
int sh_builtin_cd(char *const argv[])
{
    (void)argv;
    errno = ENOSYS;
    return -1;
}
