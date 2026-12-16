#ifndef UTIL_MACROS_H
#define UTIL_MACROS_H

/* TODO(4): Write each macro as the comment says. Put parentheses around every macro parameter
 * and around the whole expression. */

/* Number of elements of an array: sizeof of the array divided by sizeof of one element. */
#define ARRAY_LEN(a) 0

/* Turn the expansion of x into a string. You need two macros: an inner one with # and an outer one
 * that expands x first. STR(VERSION) with #define VERSION 3 must give "3". */
#define STR(x) ""

/* Paste two tokens after expanding them. You need an inner macro with ## and an outer one. */
#define CONCAT(a, b) a

/* Swap two objects of the same type. Use do { } while (0) and typeof(a) for the temporary. */
#define SWAP(a, b) ((void)0)

/* The larger of two values. */
#define MAX(a, b) 0

/* An unsigned long long with only bit n set. */
#define BIT(n) 0ull

#endif
