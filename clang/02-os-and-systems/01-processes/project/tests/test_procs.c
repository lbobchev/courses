#define _POSIX_C_SOURCE 200809L

#include "../procs.h"

#include <errno.h>
#include <stdio.h>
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

typedef int (*runner)(char *const argv[], proc_status *out);

static bool no_children_left(void)
{
    errno = 0;
    return waitpid(-1, nullptr, WNOHANG) == -1 && errno == ECHILD;
}

static void test_decode(void)
{
    proc_status st;
    proc_decode(3 << 8, &st);
    CHECK(st.exited && st.exit_code == 3 && !st.signaled);
    proc_decode(0, &st);
    CHECK(st.exited && st.exit_code == 0);
    proc_decode(9, &st);
    CHECK(st.signaled && st.term_signal == 9 && !st.exited);
    proc_decode(15, &st);
    CHECK(st.signaled && st.term_signal == 15);
}

static void test_runner(runner run, const char *label)
{
    proc_status st = {.exit_code = 99};
    char *true_cmd[] = {"true", nullptr};
    CHECK(run(true_cmd, &st) == 0);
    CHECK(st.exited && st.exit_code == 0);

    char *false_cmd[] = {"false", nullptr};
    CHECK(run(false_cmd, &st) == 0);
    CHECK(st.exited && st.exit_code == 1);

    char *seven[] = {"sh", "-c", "exit 7", nullptr};
    CHECK(run(seven, &st) == 0);
    CHECK(st.exited && st.exit_code == 7);

    char *killed[] = {"sh", "-c", "kill -KILL $$", nullptr};
    CHECK(run(killed, &st) == 0);
    CHECK(st.signaled && st.term_signal == SIGKILL && !st.exited);

    char *args[] = {"sh", "-c", "test \"$1\" = hello && exit 4; exit 5", "name", "hello", nullptr};
    CHECK(run(args, &st) == 0);
    CHECK(st.exited && st.exit_code == 4);

    char *missing[] = {"no-such-command-xyz", nullptr};
    errno = 0;
    CHECK(run(missing, &st) == -1);
    CHECK(errno == ENOENT);

    char *not_exec[] = {"/etc", nullptr};
    errno = 0;
    CHECK(run(not_exec, &st) == -1);
    CHECK(errno == EACCES);

    char *exit_127[] = {"sh", "-c", "exit 127", nullptr};
    CHECK(run(exit_127, &st) == 0);
    CHECK(st.exited && st.exit_code == 127);

    CHECK(no_children_left());
    (void)label;
}

static void test_many_runs_leave_no_zombies(void)
{
    char *cmd[] = {"true", nullptr};
    proc_status st;
    bool all_ok = true;
    for (int i = 0; i < 50; i++) {
        if (proc_run_fork(cmd, &st) != 0 || proc_run_spawn(cmd, &st) != 0) {
            all_ok = false;
        }
    }
    CHECK(all_ok);
    CHECK(no_children_left());
}

static void test_describe(void)
{
    char buf[96] = {};
    proc_status st = {.exited = true, .exit_code = 3};
    size_t n = proc_describe(&st, buf, sizeof buf);
    CHECK(strcmp(buf, "exited with status 3") == 0);
    CHECK(n == strlen(buf));

    st = (proc_status){.signaled = true, .term_signal = SIGKILL};
    n = proc_describe(&st, buf, sizeof buf);
    CHECK(strcmp(buf, "killed by signal 9 (Killed)") == 0);
    CHECK(n == strlen(buf));

    st = (proc_status){};
    (void)proc_describe(&st, buf, sizeof buf);
    CHECK(strcmp(buf, "unknown state") == 0);

    char small[8] = {};
    st = (proc_status){.exited = true, .exit_code = 12345};
    n = proc_describe(&st, small, sizeof small);
    CHECK(n == strlen("exited with status 12345"));
    CHECK(strlen(small) == 7);
}

int main(void)
{
    test_decode();
    test_runner(proc_run_fork, "fork");
    test_runner(proc_run_spawn, "spawn");
    test_many_runs_leave_no_zombies();
    test_describe();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
