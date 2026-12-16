#ifndef SHELL_H
#define SHELL_H

#include <stdbool.h>
#include <stddef.h>

constexpr size_t SH_MAX_TOKENS = 256;
constexpr size_t SH_MAX_ARGS = 64;
constexpr size_t SH_MAX_COMMANDS = 16;

typedef enum {
    SH_TOK_WORD,
    SH_TOK_PIPE,
    SH_TOK_IN,
    SH_TOK_OUT,
    SH_TOK_APPEND
} sh_token_kind;

typedef struct {
    sh_token_kind kind;
    char *text;
} sh_token;

typedef struct {
    char *argv[SH_MAX_ARGS];
    char *infile;
    char *outfile;
    bool append;
} sh_command;

typedef struct {
    sh_command commands[SH_MAX_COMMANDS];
    size_t count;
} sh_pipeline;

typedef enum {
    SH_OK = 0,
    SH_ERR_QUOTE,
    SH_ERR_SYNTAX,
    SH_ERR_TOO_LONG
} sh_error;

[[nodiscard]] sh_error sh_tokenize(char *line, sh_token tokens[], size_t max, size_t *count);
[[nodiscard]] sh_error sh_parse(const sh_token tokens[], size_t count, sh_pipeline *out);
const char *sh_error_text(sh_error error);
int sh_exit_status(int wait_status);
[[nodiscard]] int sh_apply_redirections(const sh_command *command, const char **failed_path);
[[nodiscard]] int sh_run_pipeline(const sh_pipeline *pipeline);
[[nodiscard]] int sh_builtin_cd(char *const argv[]);

#endif
