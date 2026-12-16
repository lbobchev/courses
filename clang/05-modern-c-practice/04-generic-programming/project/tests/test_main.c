#include "check.h"
#include "colors.h"
#include "gmacros.h"
#include "hmap.h"
#include "list.h"
#include "vec.h"

#include <string.h>

VEC_DEFINE(int, intvec)
VEC_DEFINE(double, dvec)

typedef struct {
    int x;
    int y;
} point;
VEC_DEFINE(point, pointvec)

static void test_vec(void)
{
    intvec v;
    intvec_init(&v);
    for (int i = 0; i < 1000; i++) {
        CHECK(intvec_push(&v, i * 2));
    }
    CHECK(v.len == 1000);
    CHECK(v.cap >= 1000);
    CHECK(*intvec_at(&v, 999) == 1998);
    CHECK(intvec_at(&v, 1000) == nullptr);
    int out = 0;
    CHECK(intvec_pop(&v, &out) && out == 1998);
    CHECK(v.len == 999);
    intvec_free(&v);
    CHECK(v.data == nullptr && v.len == 0);
    CHECK(!intvec_pop(&v, &out));

    dvec d;
    dvec_init(&d);
    CHECK(dvec_push(&d, 1.5) && dvec_push(&d, 2.5));
    CHECK(*dvec_at(&d, 1) == 2.5);
    dvec_free(&d);

    pointvec p;
    pointvec_init(&p);
    CHECK(pointvec_push(&p, (point){3, 4}));
    CHECK(pointvec_at(&p, 0)->y == 4);
    pointvec_free(&p);
}

static int calls;
static int next(void)
{
    return ++calls;
}

static void test_max_abs(void)
{
    CHECK(MAX(3, 7) == 7);
    CHECK(MAX(2.5, 1.0) == 2.5);
    CHECK(MAX(3u, 9u) == 9u);
    CHECK(MAX(5L, -9L) == 5L);
    CHECK(MAX(1, 2.5) == 2.5);
    calls = 0;
    int m = MAX(next(), 0);
    CHECK(m == 1 && calls == 1);
    CHECK(ABS(-4) == 4);
    CHECK(ABS(-4.5) == 4.5);
    CHECK(ABS(-7L) == 7L);
    CHECK(ABS(-2.5f) == 2.5f);
}

static void test_swap_and_len(void)
{
    int a = 1;
    int b = 2;
    SWAP(a, b);
    CHECK(a == 2 && b == 1);
    double x = 1.5;
    double y = -2.5;
    SWAP(x, y);
    CHECK(x == -2.5 && y == 1.5);
    int arr[] = {5, 6};
    int i = 0;
    SWAP(arr[i], arr[i + 1]);
    CHECK(arr[0] == 6 && arr[1] == 5);
    if (a > 100)
        SWAP(a, b);
    else
        a = 9;
    CHECK(a == 9);
    int five[5];
    CHECK(ARRAY_LEN(five) == 5);
    CHECK(ARRAY_LEN("abc") == 4);
}

static void test_type_name(void)
{
    CHECK(strcmp(TYPE_NAME(1), "int") == 0);
    CHECK(strcmp(TYPE_NAME(1u), "unsigned") == 0);
    CHECK(strcmp(TYPE_NAME(1L), "long") == 0);
    CHECK(strcmp(TYPE_NAME(1.0), "double") == 0);
    CHECK(strcmp(TYPE_NAME(1.0f), "float") == 0);
    CHECK(strcmp(TYPE_NAME('a'), "int") == 0);
    CHECK(strcmp(TYPE_NAME(true), "bool") == 0);
    char c = 'x';
    CHECK(strcmp(TYPE_NAME(c), "char") == 0);
    char buf[4] = "ab";
    CHECK(strcmp(TYPE_NAME(buf), "char *") == 0);
    CHECK(strcmp(TYPE_NAME("lit"), "char *") == 0);
    const char *cs = "x";
    CHECK(strcmp(TYPE_NAME(cs), "const char *") == 0);
    CHECK(strcmp(TYPE_NAME((void *)nullptr), "void *") == 0);
    point pt = {0, 0};
    CHECK(strcmp(TYPE_NAME(pt), "other") == 0);
}

static void test_arg_count(void)
{
    CHECK(ARG_COUNT() == 0);
    CHECK(ARG_COUNT(a) == 1);
    CHECK(ARG_COUNT(a, b) == 2);
    CHECK(ARG_COUNT(1, 2, 3, 4) == 4);
    CHECK(ARG_COUNT(1, 2, 3, 4, 5) == 5);
}

static void test_colors(void)
{
    CHECK(COLOR_COUNT == 4);
    CHECK(strcmp(color_name(COLOR_RED), "red") == 0);
    CHECK(strcmp(color_name(COLOR_YELLOW), "yellow") == 0);
    CHECK(strcmp(color_name((enum color)77), "unknown") == 0);
    CHECK(color_rgb(COLOR_GREEN) == 0x00FF00u);
    CHECK(color_rgb((enum color)77) == 0);
    enum color c = COLOR_RED;
    CHECK(color_from_name("blue", &c) && c == COLOR_BLUE);
    CHECK(!color_from_name("pink", &c) && c == COLOR_BLUE);
}

typedef struct {
    int id;
    list_node link;
} task;

static void test_list(void)
{
    list l;
    list_init(&l);
    CHECK(list_empty(&l) && list_len(&l) == 0);
    task a = {.id = 1};
    task b = {.id = 2};
    task c = {.id = 3};
    list_push_back(&l, &b.link);
    list_push_back(&l, &c.link);
    list_push_front(&l, &a.link);
    CHECK(!list_empty(&l) && list_len(&l) == 3);
    int ids[3];
    int n = 0;
    for (list_node *p = l.head.next; p != &l.head; p = p->next) {
        task *t = container_of(p, task, link);
        ids[n++] = t->id;
    }
    CHECK(n == 3 && ids[0] == 1 && ids[1] == 2 && ids[2] == 3);
    list_remove(&b.link);
    CHECK(list_len(&l) == 2 && b.link.next == nullptr);
    CHECK(container_of(l.head.next->next, task, link)->id == 3);
    CHECK(container_of(&c.link, task, link) == &c);
}

static void test_fnv(void)
{
    CHECK(fnv1a_64("", 0) == UINT64_C(0xcbf29ce484222325));
    CHECK(fnv1a_64("a", 1) == UINT64_C(0xaf63dc4c8601ec8c));
    CHECK(fnv1a_64("foobar", 6) == UINT64_C(0x85944171f73967e8));
}

static uint64_t hash_int(const void *k)
{
    return fnv1a_64(k, sizeof(int));
}

static bool eq_int(const void *a, const void *b)
{
    return *(const int *)a == *(const int *)b;
}

static uint64_t hash_cstr(const void *k)
{
    const char *s = k;
    return fnv1a_64(s, strlen(s));
}

static bool eq_cstr(const void *a, const void *b)
{
    return strcmp(a, b) == 0;
}

static void test_hmap(void)
{
    hmap *m = hmap_new(sizeof(int), sizeof(double), hash_int, eq_int);
    CHECK(m != nullptr);
    CHECK(hmap_new(0, 1, hash_int, eq_int) == nullptr);
    for (int i = 0; i < 500; i++) {
        double v = i * 0.5;
        CHECK(hmap_put(m, &i, &v));
    }
    CHECK(hmap_len(m) == 500);
    for (int i = 0; i < 500; i++) {
        double *v = hmap_get(m, &i);
        CHECK(v != nullptr && *v == i * 0.5);
    }
    int missing = 9999;
    CHECK(hmap_get(m, &missing) == nullptr);
    int k = 7;
    double nv = -1.0;
    CHECK(hmap_put(m, &k, &nv));
    CHECK(hmap_len(m) == 500 && *(double *)hmap_get(m, &k) == -1.0);
    CHECK(hmap_remove(m, &k));
    CHECK(!hmap_remove(m, &k));
    CHECK(hmap_get(m, &k) == nullptr && hmap_len(m) == 499);
    hmap_free(m);
    hmap_free(nullptr);

    char key[8] = {0};
    hmap *sm = hmap_new(sizeof key, sizeof(int), hash_cstr, eq_cstr);
    CHECK(sm != nullptr);
    strcpy(key, "one");
    int one = 1;
    CHECK(hmap_put(sm, key, &one));
    char probe[8] = "one";
    CHECK(*(int *)hmap_get(sm, probe) == 1);
    hmap_free(sm);
}

static void test_typed_hmap(void)
{
    hmap *m = hmap_new(sizeof(int), sizeof(double), hash_int, eq_int);
    CHECK(m != nullptr);
    calls = 0;
    CHECK(HMAP_PUT(m, next(), 2.5));
    CHECK(calls == 1);
    CHECK(HMAP_PUT(m, 5, 7.0));
    double *p = HMAP_GET(m, double, 5);
    CHECK(p != nullptr && *p == 7.0);
    CHECK(*HMAP_GET(m, double, 1) == 2.5);
    CHECK(HMAP_GET(m, double, 6) == nullptr);
    hmap_free(m);
}

int main(void)
{
    RUN(test_vec);
    RUN(test_max_abs);
    RUN(test_swap_and_len);
    RUN(test_type_name);
    RUN(test_arg_count);
    RUN(test_colors);
    RUN(test_list);
    RUN(test_fnv);
    RUN(test_hmap);
    RUN(test_typed_hmap);
    return check_summary();
}
