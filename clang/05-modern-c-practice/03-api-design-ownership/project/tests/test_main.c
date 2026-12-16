#include "check.h"
#include "kv.h"

#include <string.h>

static kv *open_store(void)
{
    kv *s = nullptr;
    CHECK(kv_open(&s) == KV_OK);
    CHECK(s != nullptr);
    return s;
}

static void test_open_close(void)
{
    kv *s = open_store();
    CHECK(kv_count(s) == 0);
    kv_close(s);
    kv_close(nullptr);
    CHECK(kv_open(nullptr) == KV_ERR_INVALID);
}

static void test_put_get(void)
{
    kv *s = open_store();
    char value[] = "hello";
    CHECK(kv_put(s, "a", value, sizeof value) == KV_OK);
    value[0] = 'X';
    const void *got = nullptr;
    size_t len = 0;
    CHECK(kv_get(s, "a", &got, &len) == KV_OK);
    CHECK(len == 6);
    CHECK(memcmp(got, "hello", 6) == 0);
    CHECK(kv_count(s) == 1);
    kv_close(s);
}

static void test_replace_and_many(void)
{
    kv *s = open_store();
    char key[16];
    for (int i = 0; i < 200; i++) {
        snprintf(key, sizeof key, "k%d", i);
        CHECK(kv_put(s, key, &i, sizeof i) == KV_OK);
    }
    CHECK(kv_count(s) == 200);
    int v = 7;
    CHECK(kv_put(s, "k5", &v, sizeof v) == KV_OK);
    CHECK(kv_count(s) == 200);
    const void *got = nullptr;
    size_t len = 0;
    CHECK(kv_get(s, "k5", &got, &len) == KV_OK && len == sizeof v);
    CHECK(memcmp(got, &v, sizeof v) == 0);
    kv_close(s);
}

static void test_delete_and_errors(void)
{
    kv *s = open_store();
    const void *got = nullptr;
    size_t len = 0;
    CHECK(kv_put(s, "a", "1", 1) == KV_OK);
    CHECK(kv_get(s, "zz", &got, &len) == KV_ERR_NOTFOUND);
    CHECK(kv_delete(s, "zz") == KV_ERR_NOTFOUND);
    CHECK(kv_delete(s, "a") == KV_OK);
    CHECK(kv_count(s) == 0);
    CHECK(kv_get(s, "a", &got, &len) == KV_ERR_NOTFOUND);
    CHECK(kv_put(nullptr, "a", "1", 1) == KV_ERR_INVALID);
    CHECK(kv_put(s, nullptr, "1", 1) == KV_ERR_INVALID);
    CHECK(kv_put(s, "", "1", 1) == KV_ERR_INVALID);
    CHECK(kv_put(s, "a", nullptr, 1) == KV_ERR_INVALID);
    CHECK(kv_put(s, "empty", nullptr, 0) == KV_OK);
    CHECK(kv_get(s, nullptr, &got, &len) == KV_ERR_INVALID);
    kv_close(s);
}

static void test_strerror(void)
{
    CHECK(strcmp(kv_strerror(KV_OK), "ok") == 0);
    CHECK(strcmp(kv_strerror(KV_ERR_NOTFOUND), "key not found") == 0);
    CHECK(strcmp(kv_strerror(KV_ERR_NOMEM), "out of memory") == 0);
    CHECK(strcmp(kv_strerror(KV_ERR_INVALID), "invalid argument") == 0);
    CHECK(strcmp(kv_strerror(KV_ERR_IO), "i/o error") == 0);
    CHECK(strcmp(kv_strerror(KV_ERR_PARSE), "parse error") == 0);
    CHECK(strcmp(kv_strerror((kv_status)99), "unknown error") == 0);
    CHECK(kv_version() == 1u * 100u + 0u);
}

static void test_clone(void)
{
    kv *a = open_store();
    CHECK(kv_put(a, "x", "1", 1) == KV_OK);
    CHECK(kv_put(a, "y", "22", 2) == KV_OK);
    kv *b = nullptr;
    CHECK(kv_clone(a, &b) == KV_OK);
    CHECK(kv_delete(a, "x") == KV_OK);
    kv_close(a);
    const void *got = nullptr;
    size_t len = 0;
    CHECK(kv_get(b, "x", &got, &len) == KV_OK && len == 1);
    CHECK(kv_get(b, "y", &got, &len) == KV_OK && len == 2);
    kv_close(b);
    kv *c = (kv *)1;
    CHECK(kv_clone(nullptr, &c) == KV_ERR_INVALID);
}

static int load_from_text(const char *text, kv **out)
{
    char path[] = "/tmp/kvtestXXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0);
    CHECK(write(fd, text, strlen(text)) == (ssize_t)strlen(text));
    close(fd);
    int rc = (int)kv_load_file(path, out);
    unlink(path);
    return rc;
}

static void test_load_file(void)
{
    kv *s = nullptr;
    CHECK(load_from_text("a=1\n\nname=bob smith\nempty=\n", &s) == KV_OK);
    CHECK(kv_count(s) == 3);
    const void *got = nullptr;
    size_t len = 0;
    CHECK(kv_get(s, "name", &got, &len) == KV_OK);
    CHECK(len == 9 && memcmp(got, "bob smith", 9) == 0);
    CHECK(kv_get(s, "empty", &got, &len) == KV_OK && len == 0);
    kv_close(s);

    s = (kv *)1;
    CHECK(load_from_text("a=1\nbroken line\n", &s) == KV_ERR_PARSE);
    CHECK(s == nullptr);
    CHECK(load_from_text("=novalue\n", &s) == KV_ERR_PARSE);
    CHECK(s == nullptr);
    char longline[2000];
    memset(longline, 'k', sizeof longline - 1);
    longline[sizeof longline - 1] = '\0';
    CHECK(load_from_text(longline, &s) == KV_ERR_PARSE);
    CHECK(s == nullptr);
    CHECK(kv_load_file("/nonexistent/dir/file", &s) == KV_ERR_IO);
    CHECK(s == nullptr);
}

typedef struct {
    int seen;
    char order[8];
} visit_state;

static int visit(const char *key, const void *value, size_t len, void *user)
{
    (void)value;
    (void)len;
    visit_state *st = user;
    st->order[st->seen++] = key[0];
    return st->seen == 2 ? 42 : 0;
}

static void test_foreach_and_stats(void)
{
    kv *s = open_store();
    CHECK(kv_put(s, "c", "123", 3) == KV_OK);
    CHECK(kv_put(s, "a", "45", 2) == KV_OK);
    CHECK(kv_put(s, "b", "6", 1) == KV_OK);
    visit_state st = {0};
    CHECK(kv_foreach(s, visit, &st) == 42);
    CHECK(st.seen == 2 && st.order[0] == 'c' && st.order[1] == 'a');
    CHECK(kv_delete(s, "c") == KV_OK);
    st = (visit_state){0};
    CHECK(kv_foreach(s, visit, &st) == 42);
    CHECK(st.order[0] == 'a' && st.order[1] == 'b');

    kv_stats full = {.struct_size = sizeof(kv_stats)};
    CHECK(kv_get_stats(s, &full) == KV_OK);
    CHECK(full.count == 2 && full.value_bytes == 3 && full.capacity >= 2);

    kv_stats small = {.struct_size = offsetof(kv_stats, count) + sizeof small.count,
                      .value_bytes = 777};
    CHECK(kv_get_stats(s, &small) == KV_OK);
    CHECK(small.count == 2 && small.value_bytes == 777);
    kv_stats bad = {.struct_size = 0};
    CHECK(kv_get_stats(s, &bad) == KV_ERR_INVALID);
    kv_close(s);
}

int main(void)
{
    RUN(test_open_close);
    RUN(test_put_get);
    RUN(test_replace_and_many);
    RUN(test_delete_and_errors);
    RUN(test_strerror);
    RUN(test_clone);
    RUN(test_load_file);
    RUN(test_foreach_and_stats);
    return check_summary();
}
