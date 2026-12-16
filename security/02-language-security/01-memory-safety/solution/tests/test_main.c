#include "check.h"
#include "safelib.h"

#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>

static char *heap_copy(const void *src, size_t n)
{
    char *p = malloc(n);
    CHECK(p != nullptr);
    memcpy(p, src, n);
    return p;
}

static void test_list_pop_order(void)
{
    node *head = nullptr;
    head = list_push(head, 1);
    head = list_push(head, 2);
    head = list_push(head, 3);
    int v = 0;
    CHECK(list_pop(&head, &v) == 0 && v == 3);
    CHECK(list_pop(&head, &v) == 0 && v == 2);
    CHECK(list_pop(&head, &v) == 0 && v == 1);
    CHECK(head == nullptr);
    CHECK(list_pop(&head, &v) == -1);
}

static void test_list_pop_reads_before_free(void)
{
    node *head = list_push(nullptr, 42);
    int v = 0;
    CHECK(list_pop(&head, &v) == 0);
    CHECK(v == 42);
    list_free(head);
}

static void test_copy_name_fits(void)
{
    char *dst = malloc(8);
    CHECK(dst != nullptr);
    CHECK(copy_name(dst, 8, "abcdefg") == 0);
    CHECK(strcmp(dst, "abcdefg") == 0);
    free(dst);
}

static void test_copy_name_exact_size_rejected(void)
{
    char *dst = malloc(8);
    CHECK(dst != nullptr);
    CHECK(copy_name(dst, 8, "abcdefgh") == -1);
    CHECK(dst[0] == '\0');
    free(dst);
}

static void test_copy_name_long_input_rejected(void)
{
    char *dst = malloc(8);
    CHECK(dst != nullptr);
    CHECK(copy_name(dst, 8, "this name is much longer than eight bytes") == -1);
    CHECK(dst[0] == '\0');
    free(dst);
}

static void test_copy_name_bad_arguments(void)
{
    char buf[4] = "xyz";
    CHECK(copy_name(nullptr, 4, "a") == -1);
    CHECK(copy_name(buf, 0, "a") == -1);
    CHECK(copy_name(buf, 4, nullptr) == -1);
    CHECK(buf[0] == '\0');
}

static void test_table_new_ok(void)
{
    table *t = table_new(100, 16);
    CHECK(t != nullptr);
    CHECK(t->count == 100 && t->elem_size == 16);
    for (size_t i = 0; i < 100 * 16; i++) {
        CHECK(t->data[i] == 0);
    }
    table_free(t);
}

static void test_table_new_rejects_wrapping_product(void)
{
    size_t count = SIZE_MAX / 4 + 2;
    table *t = table_new(count, 4);
    CHECK(t == nullptr);
}

static void test_table_new_rejects_max_product(void)
{
    CHECK(table_new(SIZE_MAX, 2) == nullptr);
    CHECK(table_new(2, SIZE_MAX) == nullptr);
}

static void test_table_new_rejects_zero(void)
{
    CHECK(table_new(0, 8) == nullptr);
    CHECK(table_new(8, 0) == nullptr);
}

static void test_log_format_plain(void)
{
    char out[64];
    CHECK(log_format(out, sizeof out, "login ok") == 0);
    CHECK(strcmp(out, "event: login ok") == 0);
}

static void test_log_format_keeps_percent_signs(void)
{
    char out[64];
    CHECK(log_format(out, sizeof out, "%x %x %x %s") == 0);
    CHECK(strcmp(out, "event: %x %x %x %s") == 0);
}

static void test_log_format_truncation_rejected(void)
{
    char out[8];
    CHECK(log_format(out, sizeof out, "hello world") == -1);
    CHECK(out[sizeof out - 1] == '\0');
}

static void test_read_label_truncates_and_terminates(void)
{
    char *field = heap_copy("ABCDEFGH", 8);
    char *dst = malloc(4);
    CHECK(dst != nullptr);
    CHECK(read_label(dst, 4, (const unsigned char *)field, 8) == 3);
    CHECK(strcmp(dst, "ABC") == 0);
    free(dst);
    free(field);
}

static void test_read_label_stops_at_embedded_nul(void)
{
    char *field = heap_copy("AB\0DEFGH", 8);
    char *dst = malloc(16);
    CHECK(dst != nullptr);
    CHECK(read_label(dst, 16, (const unsigned char *)field, 8) == 2);
    CHECK(strcmp(dst, "AB") == 0);
    free(dst);
    free(field);
}

static void test_read_label_unterminated_field_in_small_buffer(void)
{
    char *field = heap_copy("ABC", 3);
    char *dst = malloc(16);
    CHECK(dst != nullptr);
    CHECK(read_label(dst, 16, (const unsigned char *)field, 3) == 3);
    CHECK(strcmp(dst, "ABC") == 0);
    free(dst);
    free(field);
}

static void test_read_label_bad_arguments(void)
{
    char dst[4] = "xyz";
    CHECK(read_label(nullptr, 4, (const unsigned char *)"a", 1) == -1);
    CHECK(read_label(dst, 0, (const unsigned char *)"a", 1) == -1);
    CHECK(read_label(dst, 4, nullptr, 1) == -1);
    CHECK(dst[0] == '\0');
}

static void test_hardened_binary(void)
{
    execlp("sh", "sh", "tools/check_hardening.sh", "build/memtool_hardened",
           (char *)nullptr);
    _exit(127);
}

typedef struct {
    const char *name;
    void (*fn)(void);
} test_case;

static const test_case tests[] = {
    {"list_pop_order", test_list_pop_order},
    {"list_pop_reads_before_free", test_list_pop_reads_before_free},
    {"copy_name_fits", test_copy_name_fits},
    {"copy_name_exact_size_rejected", test_copy_name_exact_size_rejected},
    {"copy_name_long_input_rejected", test_copy_name_long_input_rejected},
    {"copy_name_bad_arguments", test_copy_name_bad_arguments},
    {"table_new_ok", test_table_new_ok},
    {"table_new_rejects_wrapping_product", test_table_new_rejects_wrapping_product},
    {"table_new_rejects_max_product", test_table_new_rejects_max_product},
    {"table_new_rejects_zero", test_table_new_rejects_zero},
    {"log_format_plain", test_log_format_plain},
    {"log_format_keeps_percent_signs", test_log_format_keeps_percent_signs},
    {"log_format_truncation_rejected", test_log_format_truncation_rejected},
    {"read_label_truncates_and_terminates", test_read_label_truncates_and_terminates},
    {"read_label_stops_at_embedded_nul", test_read_label_stops_at_embedded_nul},
    {"read_label_unterminated_field", test_read_label_unterminated_field_in_small_buffer},
    {"read_label_bad_arguments", test_read_label_bad_arguments},
    {"hardened_binary", test_hardened_binary},
};

int main(void)
{
    int passed = 0;
    int failed = 0;
    for (size_t i = 0; i < sizeof tests / sizeof tests[0]; i++) {
        fflush(stdout);
        fflush(stderr);
        pid_t pid = fork();
        if (pid < 0) {
            perror("fork");
            return 2;
        }
        if (pid == 0) {
            tests[i].fn();
            exit(0);
        }
        int status = 0;
        waitpid(pid, &status, 0);
        if (WIFEXITED(status) && WEXITSTATUS(status) == 0) {
            printf("PASS %s\n", tests[i].name);
            passed++;
        } else {
            printf("FAIL %s\n", tests[i].name);
            failed++;
        }
    }
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
