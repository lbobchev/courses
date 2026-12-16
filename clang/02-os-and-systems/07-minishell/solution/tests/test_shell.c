#define _POSIX_C_SOURCE 200809L

#include "../shell.h"

#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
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

static bool str_eq(const char *actual, const char *expected)
{
    return actual != nullptr && strcmp(actual, expected) == 0;
}

typedef struct {
    sh_token tokens[SH_MAX_TOKENS];
    size_t count;
    char line[1024];
} lexed;

static sh_error lex(lexed *out, const char *text)
{
    snprintf(out->line, sizeof out->line, "%s", text);
    out->count = 0;
    return sh_tokenize(out->line, out->tokens, SH_MAX_TOKENS, &out->count);
}

static bool word_is(const lexed *l, size_t index, const char *expected)
{
    return index < l->count && l->tokens[index].kind == SH_TOK_WORD &&
           strcmp(l->tokens[index].text, expected) == 0;
}

static bool kind_is(const lexed *l, size_t index, sh_token_kind kind)
{
    return index < l->count && l->tokens[index].kind == kind;
}

static void test_tokenize_words(void)
{
    lexed l;
    CHECK(lex(&l, "") == SH_OK && l.count == 0);
    CHECK(lex(&l, "   \t  ") == SH_OK && l.count == 0);
    CHECK(lex(&l, "ls") == SH_OK && l.count == 1 && word_is(&l, 0, "ls"));
    CHECK(lex(&l, "echo a  b\tc") == SH_OK && l.count == 4);
    CHECK(word_is(&l, 0, "echo") && word_is(&l, 1, "a") && word_is(&l, 2, "b") && word_is(&l, 3, "c"));
    CHECK(lex(&l, "  leading and trailing  ") == SH_OK && l.count == 3);
    CHECK(word_is(&l, 0, "leading") && word_is(&l, 2, "trailing"));
}

static void test_tokenize_operators(void)
{
    lexed l;
    CHECK(lex(&l, "a | b") == SH_OK && l.count == 3);
    CHECK(word_is(&l, 0, "a") && kind_is(&l, 1, SH_TOK_PIPE) && word_is(&l, 2, "b"));

    CHECK(lex(&l, "a|b") == SH_OK && l.count == 3);
    CHECK(word_is(&l, 0, "a") && kind_is(&l, 1, SH_TOK_PIPE) && word_is(&l, 2, "b"));

    CHECK(lex(&l, "cat<in>out") == SH_OK && l.count == 5);
    CHECK(word_is(&l, 0, "cat") && kind_is(&l, 1, SH_TOK_IN) && word_is(&l, 2, "in"));
    CHECK(kind_is(&l, 3, SH_TOK_OUT) && word_is(&l, 4, "out"));

    CHECK(lex(&l, "echo x>>log") == SH_OK && l.count == 4);
    CHECK(kind_is(&l, 2, SH_TOK_APPEND) && word_is(&l, 3, "log"));

    CHECK(lex(&l, "echo x > > y") == SH_OK && l.count == 5);
    CHECK(kind_is(&l, 2, SH_TOK_OUT) && kind_is(&l, 3, SH_TOK_OUT));

    CHECK(lex(&l, "a||b") == SH_OK && l.count == 4);
    CHECK(lex(&l, "|") == SH_OK && l.count == 1 && kind_is(&l, 0, SH_TOK_PIPE));
}

static void test_tokenize_quotes(void)
{
    lexed l;
    CHECK(lex(&l, "echo \"a | b\" 'c > d'") == SH_OK && l.count == 3);
    CHECK(word_is(&l, 1, "a | b") && word_is(&l, 2, "c > d"));

    CHECK(lex(&l, "echo a\"b c\"d") == SH_OK && l.count == 2);
    CHECK(word_is(&l, 1, "ab cd"));

    CHECK(lex(&l, "echo \"\" x") == SH_OK && l.count == 3);
    CHECK(word_is(&l, 1, "") && word_is(&l, 2, "x"));

    CHECK(lex(&l, "echo \"it's\"") == SH_OK && word_is(&l, 1, "it's"));
    CHECK(lex(&l, "echo 'say \"hi\"'") == SH_OK && word_is(&l, 1, "say \"hi\""));

    CHECK(lex(&l, "echo \"open") == SH_ERR_QUOTE);
    CHECK(lex(&l, "echo 'open") == SH_ERR_QUOTE);
    CHECK(lex(&l, "echo \"mixed'") == SH_ERR_QUOTE);
}

static void test_tokenize_limits(void)
{
    lexed l;
    char text[1024] = "";
    for (int i = 0; i < 300; i++) {
        strcat(text, "a ");
    }
    snprintf(l.line, sizeof l.line, "%s", text);
    CHECK(sh_tokenize(l.line, l.tokens, SH_MAX_TOKENS, &l.count) == SH_ERR_TOO_LONG);
    snprintf(l.line, sizeof l.line, "a b c d");
    CHECK(sh_tokenize(l.line, l.tokens, 3, &l.count) == SH_ERR_TOO_LONG);
    snprintf(l.line, sizeof l.line, "a b c");
    CHECK(sh_tokenize(l.line, l.tokens, 3, &l.count) == SH_OK && l.count == 3);
}

static sh_error parse_text(lexed *l, sh_pipeline *p, const char *text)
{
    memset(p, 0, sizeof *p);
    sh_error error = lex(l, text);
    if (error != SH_OK) {
        return error;
    }
    return sh_parse(l->tokens, l->count, p);
}

static void test_parse_simple(void)
{
    lexed l;
    sh_pipeline p;
    CHECK(parse_text(&l, &p, "") == SH_OK && p.count == 0);

    CHECK(parse_text(&l, &p, "ls -l /tmp") == SH_OK && p.count == 1);
    CHECK(str_eq(p.commands[0].argv[0], "ls"));
    CHECK(str_eq(p.commands[0].argv[1], "-l"));
    CHECK(str_eq(p.commands[0].argv[2], "/tmp"));
    CHECK(p.commands[0].argv[3] == nullptr);
    CHECK(p.commands[0].infile == nullptr && p.commands[0].outfile == nullptr);
    CHECK(!p.commands[0].append);
}

static void test_parse_pipeline(void)
{
    lexed l;
    sh_pipeline p;
    CHECK(parse_text(&l, &p, "cat f | grep x | wc -l") == SH_OK && p.count == 3);
    CHECK(str_eq(p.commands[0].argv[0], "cat") && p.commands[0].argv[2] == nullptr);
    CHECK(str_eq(p.commands[1].argv[1], "x") && p.commands[1].argv[2] == nullptr);
    CHECK(str_eq(p.commands[2].argv[0], "wc") && str_eq(p.commands[2].argv[1], "-l"));
}

static void test_parse_redirections(void)
{
    lexed l;
    sh_pipeline p;
    CHECK(parse_text(&l, &p, "sort < in.txt > out.txt") == SH_OK && p.count == 1);
    CHECK(str_eq(p.commands[0].infile, "in.txt"));
    CHECK(str_eq(p.commands[0].outfile, "out.txt") && !p.commands[0].append);
    CHECK(p.commands[0].argv[1] == nullptr);

    CHECK(parse_text(&l, &p, "echo hi >> log") == SH_OK);
    CHECK(str_eq(p.commands[0].outfile, "log") && p.commands[0].append);

    CHECK(parse_text(&l, &p, "> first echo x > second") == SH_OK);
    CHECK(str_eq(p.commands[0].outfile, "second"));
    CHECK(str_eq(p.commands[0].argv[0], "echo") && str_eq(p.commands[0].argv[1], "x"));

    CHECK(parse_text(&l, &p, "a < x | b > y") == SH_OK && p.count == 2);
    CHECK(str_eq(p.commands[0].infile, "x") && p.commands[0].outfile == nullptr);
    CHECK(p.commands[1].infile == nullptr && str_eq(p.commands[1].outfile, "y"));

    CHECK(parse_text(&l, &p, "echo \">\" x") == SH_OK && str_eq(p.commands[0].argv[1], ">"));
    CHECK(p.commands[0].outfile == nullptr);
}

static void test_parse_errors(void)
{
    lexed l;
    sh_pipeline p;
    CHECK(parse_text(&l, &p, "| ls") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "ls |") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "ls | | wc") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "ls >") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "ls <") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "ls > | wc") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "ls > > x") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "> out") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "ls | > out") == SH_ERR_SYNTAX);
    CHECK(parse_text(&l, &p, "echo \"unterminated") == SH_ERR_QUOTE);

    char text[1024] = "echo";
    for (int i = 0; i < 70; i++) {
        strcat(text, " x");
    }
    CHECK(parse_text(&l, &p, text) == SH_ERR_TOO_LONG);

    char many[256] = "a";
    for (int i = 0; i < 16; i++) {
        strcat(many, " | a");
    }
    CHECK(parse_text(&l, &p, many) == SH_ERR_TOO_LONG);

    char exact[256] = "a";
    for (int i = 0; i < 15; i++) {
        strcat(exact, " | a");
    }
    CHECK(parse_text(&l, &p, exact) == SH_OK && p.count == SH_MAX_COMMANDS);

    CHECK(strlen(sh_error_text(SH_ERR_SYNTAX)) > 0);
    CHECK(strcmp(sh_error_text(SH_ERR_QUOTE), sh_error_text(SH_ERR_SYNTAX)) != 0);
}

static void test_exit_status(void)
{
    CHECK(sh_exit_status(0) == 0);
    CHECK(sh_exit_status(3 << 8) == 3);
    CHECK(sh_exit_status(127 << 8) == 127);
    CHECK(sh_exit_status(9) == 128 + 9);
    CHECK(sh_exit_status(2) == 128 + 2);
}

static sh_pipeline make(lexed *l, const char *text)
{
    sh_pipeline p = {};
    sh_error error = parse_text(l, &p, text);
    CHECK(error == SH_OK);
    return p;
}

static void test_run_pipeline(void)
{
    lexed l;
    sh_pipeline p;

    p = make(&l, "true");
    CHECK(sh_run_pipeline(&p) == 0);
    p = make(&l, "false");
    CHECK(sh_run_pipeline(&p) == 1);
    p = make(&l, "sh -c 'exit 42'");
    CHECK(sh_run_pipeline(&p) == 42);
    p = make(&l, "sh -c 'kill -TERM $$'");
    CHECK(sh_run_pipeline(&p) == 128 + SIGTERM);

    p = make(&l, "false | true");
    CHECK(sh_run_pipeline(&p) == 0);
    p = make(&l, "true | false");
    CHECK(sh_run_pipeline(&p) == 1);

    p = make(&l, "no-such-command-xyz");
    int saved_stderr = dup(STDERR_FILENO);
    int null_fd = open("/dev/null", O_WRONLY);
    dup2(null_fd, STDERR_FILENO);
    close(null_fd);
    CHECK(sh_run_pipeline(&p) == 127);
    p = make(&l, "cat < /no/such/file");
    CHECK(sh_run_pipeline(&p) == 1);
    dup2(saved_stderr, STDERR_FILENO);
    close(saved_stderr);

    errno = 0;
    CHECK(waitpid(-1, nullptr, WNOHANG) == -1 && errno == ECHILD);
}

static size_t read_file(const char *path, char *buf, size_t size)
{
    buf[0] = '\0';
    int fd = open(path, O_RDONLY);
    if (fd == -1) {
        return 0;
    }
    ssize_t n = read(fd, buf, size - 1);
    close(fd);
    buf[n > 0 ? n : 0] = '\0';
    return n > 0 ? (size_t)n : 0;
}

static void test_run_pipeline_with_files(void)
{
    lexed l;
    sh_pipeline p;
    char buf[256];
    const char *out = "test_shell_out.tmp";

    p = make(&l, "echo hello > test_shell_out.tmp");
    CHECK(sh_run_pipeline(&p) == 0);
    read_file(out, buf, sizeof buf);
    CHECK(strcmp(buf, "hello\n") == 0);

    p = make(&l, "echo again >> test_shell_out.tmp");
    CHECK(sh_run_pipeline(&p) == 0);
    read_file(out, buf, sizeof buf);
    CHECK(strcmp(buf, "hello\nagain\n") == 0);

    p = make(&l, "echo short > test_shell_out.tmp");
    CHECK(sh_run_pipeline(&p) == 0);
    read_file(out, buf, sizeof buf);
    CHECK(strcmp(buf, "short\n") == 0);

    p = make(&l, "tr a-z A-Z < test_shell_out.tmp | rev > test_shell_out.tmp.2");
    CHECK(sh_run_pipeline(&p) == 0);
    read_file("test_shell_out.tmp.2", buf, sizeof buf);
    CHECK(strcmp(buf, "TROHS\n") == 0);

    p = make(&l, "seq 1 20000 | tail -n 1 | tr -d '\\n' > test_shell_out.tmp");
    CHECK(sh_run_pipeline(&p) == 0);
    read_file(out, buf, sizeof buf);
    CHECK(strcmp(buf, "20000") == 0);

    unlink(out);
    unlink("test_shell_out.tmp.2");
}

static int count_open_fds(void)
{
    int count = 0;
    for (int fd = 0; fd < 256; fd++) {
        if (fcntl(fd, F_GETFD) != -1) {
            count++;
        }
    }
    return count;
}

static void test_no_descriptor_leak(void)
{
    lexed l;
    int before = count_open_fds();
    for (int i = 0; i < 40; i++) {
        sh_pipeline p = make(&l, "echo x | cat | cat > /dev/null");
        CHECK(sh_run_pipeline(&p) == 0);
    }
    CHECK(count_open_fds() == before);
}

static void test_cd(void)
{
    char start[PATH_MAX];
    CHECK(getcwd(start, sizeof start) != nullptr);

    char *to_tmp[] = {"cd", "/tmp", nullptr};
    CHECK(sh_builtin_cd(to_tmp) == 0);
    char now[PATH_MAX];
    CHECK(getcwd(now, sizeof now) != nullptr && strcmp(now, "/tmp") == 0);

    char *missing[] = {"cd", "/no/such/directory", nullptr};
    errno = 0;
    CHECK(sh_builtin_cd(missing) == -1 && errno == ENOENT);
    CHECK(getcwd(now, sizeof now) != nullptr && strcmp(now, "/tmp") == 0);

    char *too_many[] = {"cd", "/", "/usr", nullptr};
    CHECK(sh_builtin_cd(too_many) == -1);
    CHECK(getcwd(now, sizeof now) != nullptr && strcmp(now, "/tmp") == 0);

    char *home_only[] = {"cd", nullptr};
    setenv("HOME", "/usr", 1);
    CHECK(sh_builtin_cd(home_only) == 0);
    CHECK(getcwd(now, sizeof now) != nullptr && strcmp(now, "/usr") == 0);

    unsetenv("HOME");
    errno = 0;
    CHECK(sh_builtin_cd(home_only) == -1 && errno == EINVAL);
    CHECK(getcwd(now, sizeof now) != nullptr && strcmp(now, "/usr") == 0);

    CHECK(chdir(start) == 0);
}

int main(void)
{
    alarm(60);
    test_tokenize_words();
    test_tokenize_operators();
    test_tokenize_quotes();
    test_tokenize_limits();
    test_parse_simple();
    test_parse_pipeline();
    test_parse_redirections();
    test_parse_errors();
    test_exit_status();
    test_run_pipeline();
    test_run_pipeline_with_files();
    test_no_descriptor_leak();
    test_cd();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
