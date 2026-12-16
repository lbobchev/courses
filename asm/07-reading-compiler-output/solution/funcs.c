struct item {
    int id;
    int qty;
    long price;
};

long abs_diff(long a, long b)
{
    return a > b ? a - b : b - a;
}

unsigned clamp_u(unsigned x, unsigned lo, unsigned hi)
{
    if (x < lo)
        return lo;
    if (x > hi)
        return hi;
    return x;
}

long sum_pos(const int *a, long n)
{
    long s = 0;
    for (long i = 0; i < n; i++)
        if (a[i] > 0)
            s += a[i];
    return s;
}

long find_byte(const unsigned char *p, unsigned char c, long n)
{
    for (long i = 0; i < n; i++)
        if (p[i] == c)
            return i;
    return -1;
}

long total_price(const struct item *it, long n)
{
    long t = 0;
    for (long i = 0; i < n; i++)
        t += (long)it[i].qty * it[i].price;
    return t;
}

long mul10p3(long x)
{
    return x * 10 + 3;
}

long call_twice(long (*f)(long), long x)
{
    return f(f(x));
}
