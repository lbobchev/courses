#include <stdio.h>
#include <threads.h>

static mtx_t lock;
static cnd_t ready_cv;
static bool ready;
static once_flag once = ONCE_FLAG_INIT;
static int init_calls;
static thread_local int per_thread;
static tss_t key;

static void init_once(void)
{
    init_calls++;
}

static void free_tss(void *p)
{
    (void)p;
}

static int waiter(void *arg)
{
    (void)arg;
    call_once(&once, init_once);
    mtx_lock(&lock);
    while (!ready) {
        cnd_wait(&ready_cv, &lock);
    }
    mtx_unlock(&lock);
    per_thread = 7;
    tss_set(key, &per_thread);
    return *(int *)tss_get(key);
}

int main(void)
{
    mtx_init(&lock, mtx_plain);
    cnd_init(&ready_cv);
    tss_create(&key, free_tss);
    thrd_t t[3];
    for (int i = 0; i < 3; i++) {
        thrd_create(&t[i], waiter, nullptr);
    }
    mtx_lock(&lock);
    ready = true;
    cnd_broadcast(&ready_cv);
    mtx_unlock(&lock);
    int sum = 0;
    for (int i = 0; i < 3; i++) {
        int res = 0;
        thrd_join(t[i], &res);
        sum += res;
    }
    printf("sum=%d init_calls=%d main_per_thread=%d\n", sum, init_calls, per_thread);
    tss_delete(key);
    cnd_destroy(&ready_cv);
    mtx_destroy(&lock);
    return 0;
}
