# The History of C: What Went Wrong, Why, and When
> **Level:** Beginner · **Time:** 4-5 hours · **Tested with:** gcc 14.2.0 (`-std=c23`), checked against the C23 working draft N3220 and the C2y working draft N3998

## What you will build
This is a reading module. You do not write a project. You build three things:

- a time line of the C language from 1969 to the C2y work;
- a map of the main design decisions behind the known problems;
- a short list of lessons for writing C today. Each lesson links to a historical event.

You check your knowledge with 12 review questions.

## What you will learn
- Place the main C versions (K&R, C89/C90, C99, C11, C17, C23, C2y) on a time line. Say what problem each one solved.
- Explain why seven design decisions were reasonable when C was made. The seven decisions are: null-terminated strings, array-to-pointer conversion, no bounds checks, manual memory, undefined behavior, implicit `int`, and the preprocessor.
- Describe the main incidents (Morris worm 1988, format-string bugs 2000, Linux null-check removal 2009, Heartbleed 2014). Name the C feature behind each one.
- Explain why `gets` was removed. Explain why Annex K (the optional bounds-checking library) did not succeed.
- Read memory-safety statistics (Microsoft, Chromium, Android, the list of the 25 most dangerous software weaknesses (CWE Top 25)) with their limits in mind.
- Name the main responses (standard changes, compiler hardening, sanitizers, coding standards, safer languages). Say where C is still a good choice.
- Apply 10 lessons from this history when you write C code.

## Before you start

### Prerequisites (skills)
- You can read a short C program. The program has a function, a loop, an array, and a pointer.
- You know that a program keeps data in memory. Memory has addresses.
- You do not need to know any security topic. The module explains each term the first time it appears.

Recap of the C ideas that the module uses:
- An array is a block of equal items in a row, for example `char name[8]`.
- A pointer is a value that holds a memory address, for example `char *p`.
- A string in C is an array of `char` that ends with the byte `'\0'`.
- `malloc` takes a block of memory from the heap. `free` gives it back.
- The compiler turns C source into machine code. The preprocessor runs before the compiler.
- A "library function" is a function that the standard library supplies, for example `strcpy`.

### Setup
1. No install is needed to read this module.
2. Optional: to run the snippets, install a C compiler that supports C23, for example gcc 14 or clang 19.
3. Open a terminal in the module folder. Run these commands:

```
gcc --version
gcc -std=c23 -Wall -Wextra snippet.c -o snippet && ./snippet
```

4. If your compiler is older than gcc 14, replace `-std=c23` with `-std=c2x`. This replacement is for `nullptr` and `<stdckdint.h>`. This replacement was not tested. Mark it as "not confirmed" in your own notes.

## Part 1. A time line: what changed, and why

### 1.1 BCPL, B, and C (1969-1973)
Key facts:
- Dennis Ritchie says C "came into being in the years 1969-1973, in parallel with the early development of the Unix operating system". He says the most creative period was 1972. [S1]
- C is derived from the typeless language BCPL, through the language B. [S1]
- Bell Labs left the Multics project in 1969. Ken Thompson then led an informal group that looked for alternatives. [S1]
- BCPL and B had one data type: the machine word. The DEC PDP-11 exposed problems with this model. A byte-addressed machine needed different handling of characters and pointers. [S1]
- In BCPL a string started with a byte that held the length. B changed this. A B string ended with a special end character. Ritchie gives two reasons. The length byte limited the string length to what fits in an 8-bit or 9-bit slot. Also, "maintaining the count seemed, in our experience, less convenient than using a terminator". [S1]
- C added types to B. Arrays, pointers, and structures came with this typing. [S1]
- The preprocessor (`#include`, `#define`) came around 1972-73. At first it was "an optional adjunct to the language". [S1]
- By early 1973 the essentials of modern C were complete. The Unix kernel was rewritten in C for the PDP-11 in the summer of 1973. Thompson had tried an earlier version of C in 1972 and "gave up the effort". [S1]
- The problem it solved: Unix needed a language. The language had to be higher level than assembly language. It had to be small enough to run on a PDP-11 with 24K bytes of memory. It had to be portable to other machines. [S1] (The memory figure applies to the earliest PDP-11 Unix system.)

Snippet. A string in C is the characters plus one end byte:

```c
#include <stdio.h>
int main(void) {
    char s[] = "hi";
    printf("%zu\n", sizeof s);
}
```

Output with gcc 14.2.0: `3`. The array holds `'h'`, `'i'`, and `'\0'`.

### 1.2 K&R C (1978)
Key facts:
- In 1978 Brian Kernighan and Ritchie published *The C Programming Language*. The book "served as the language reference until a formal standard was adopted more than ten years later". [S1]
- Kernighan wrote almost all the expository text. Ritchie wrote the reference manual in the appendix and the chapter about the Unix interface. [S1]
- Between 1973 and 1980 the language gained `unsigned`, `long`, `union`, and enumeration types. Structures became nearly first-class objects. [S1]
- The problem it solved: before 1978, C had no written reference. Compilers differed. The book gave one description.
- The problem it left: Ritchie writes that in 1977 compilers "did not complain about usages such as assigning between integers and pointers or using objects of the wrong type". He also says that in K&R C, "supplying arguments of the proper type to a function call was the responsibility of the programmer, and the extant compilers did not check for type agreement". [S1]
- Ritchie calls this lack of argument types in a function's type "a significant weakness". [S1]
- The tool `lint` (by Steve Johnson) was made to scan source files. It finds dubious constructions and mismatched function arguments. [S1]

Snippet. The K&R style of function declaration. It names no argument types:

```c
double sin();
```

The C89 style names them:

```c
double sin(double);
```

Both forms appear in [S1]. K&R definitions with identifier lists were removed from the standard in C23. [S4]

### 1.3 ANSI X3.159-1989 and ISO C90 (the first standards)
Key facts:
- ANSI set up the X3J11 committee in the summer of 1983, at the urging of M. D. McIlroy. [S1]
- X3J11 "produced its report at the end of 1989". ISO then accepted it as ISO/IEC 9899:1990. [S1]
- The ISO committee for the C language (WG14) lists the first standard as "C89: ANSI X3.159-1989" and "C90: ISO/IEC 9899:1990". [S22]
- The committee stated its goal as a standard "which codifies the common, existing definition of C and which promotes the portability of user programs across C language environments". [S1] The committee was cautious about new features.
- Ritchie says X3J11 "introduced only one genuinely important change to the language itself". The change put the types of the function arguments in the function type. These are prototypes. The syntax was borrowed from C++. [S1]
- The committee kept the old function forms for compatibility. Ritchie writes that this made "the language definition ... complicated by permitting both forms". [S1]
- It also added the type qualifiers `const` and `volatile`. [S1] (The source text lists `const`. `volatile` is from the standard itself. It was not checked in a source read for this module. Mark: not confirmed.)
- The problem it solved: many compilers, many dialects, and no shared rules.
- The C89 Committee also wrote down the "spirit of C" principles. Among them are: "Trust the programmer", "Don't prevent the programmer from doing what needs to be done", "Keep the language small and simple", "Provide only one way to do an operation", and "Make it fast, even if it is not guaranteed to be portable". [S8]

### 1.4 Amendment 1 (1995)
Key facts:
- WG14 lists "ISO/IEC 9899:1990/Amd 1:1995". [S22]
- The change history in the C23 draft says that the amendment added three things. It added the predefined macro `__STDC_VERSION__` (with the value `199409L`). It added digraphs and `<iso646.h>` for restricted character sets. It added wide-character libraries in `<wchar.h>` and `<wctype.h>`. [S4]
- The problem it solved: keyboards and character sets that lacked some C punctuation. Also, programs that needed more than 8-bit characters.

### 1.5 C99 (ISO/IEC 9899:1999)
Key facts:
- The C11 draft lists the main changes in the second edition. The changes are: restricted pointers (`restrict`), variable length arrays (VLAs), flexible array members, `long long int`, complex numbers, type-generic math, compound literals, designated initializers, `//` comments, `<stdint.h>`, mixed declarations and code, "more precise aliasing rules via effective type", "remove implicit int", and "remove implicit function declaration". [S3]
- The problem it solved: the language lacked fixed-width integer types. It had unclear aliasing rules. It allowed code that compilers could not check, such as implicit `int` and implicit function declarations.
- The C99 Rationale says that in C99 "implicit int declarations are not allowed". [S8]
- The WG14 page lists the C99 draft N1256 and the date 2007-09-07 for that draft. [S22]
- The standard grew by Technical Corrigenda. In Technical Corrigendum 3 (2007), WG14 marked `gets` as obsolete. [S7]

Snippet. Designated initializers and a compound literal (C99):

```c
struct point { int x, y; };
struct point p = { .y = 2, .x = 1 };
```

### 1.6 C11 (ISO/IEC 9899:2011)
Key facts:
- WG14 lists the C11 publication as ISO/IEC 9899:2011. It lists the draft N1570 as dated 2011-04-04. [S22] (The N1570 cover itself says April 12, 2011. The two dates differ in the sources. Mark: not confirmed which is the correct draft date.)
- Foreword of N1570: "conditional (optional) features (including some that were previously mandatory)". The foreword lists these changes: threads (`<threads.h>`), atomics (`<stdatomic.h>`), thread-local storage, alignment control, Unicode types (`<uchar.h>`), type-generic expressions (`_Generic`), static assertions, anonymous structures and unions, no-return functions, "removed the gets function (<stdio.h>)", `aligned_alloc`, `quick_exit`, and "(conditional) support for bounds-checking interfaces". [S3]
- Optional features are tested with macros. N1570 defines `__STDC_NO_VLA__`, `__STDC_NO_THREADS__`, and `__STDC_NO_ATOMICS__`. [S3] A compiler that defines `__STDC_NO_VLA__` does not support variable length arrays. [S3]
- The problem it solved: C had no memory model for threads. Threaded C programs relied on compiler and platform behavior. The standard also dropped the one library function that could not be used safely (`gets`).
- The cost: some C99 features became optional. Implementers did not want to support them. The standard now has two layers: a core and optional features.
- C11 Annex K is covered in Part 3.

Snippet. `_Static_assert` (C11) stops compilation when a fact is false:

```c
_Static_assert(sizeof(int) >= 2, "int is too small");
```

### 1.7 C17 (ISO/IEC 9899:2018)
Key facts:
- The C23 draft says "There were no major changes in the fourth edition (`__STDC_VERSION__ 201710L`), only technical corrections and clarifications." [S4]
- The WG14 page lists it as ISO/IEC 9899:2018. [S22]
- The problem it solved: defects in the C11 text.
- The name "C17" comes from the value `201710L`. The ISO number says 2018. Both names are in use. [S4] [S22]

### 1.8 C23 (ISO/IEC 9899:2024)
Key facts:
- The ISO catalog data, as reported by a web search, shows a fifth edition dated 2024-10. The publication date is 2024-10-31. The ISO page could not be opened (HTTP 403). This date is "not confirmed from the ISO page". [S31]
- WG14 lists the publication as ISO/IEC 9899:2024. The draft N3220 is dated 2024-02-22. [S22]
- Annex M of N3220 lists the main changes. The fifth edition uses `__STDC_VERSION__ 202311L`. [S4] Key items:
  - new keywords `bool`, `true`, `false`, `static_assert`, `thread_local`;
  - removed "integer width constraints and obsolete sign representations (so-called 1's complement and sign-magnitude)". The text of 6.2.6.2 says: "The sign representation defined in this document is called two's complement". [S4]
  - "removed support for function definitions with identifier lists" (K&R definitions);
  - an empty parameter list `()` now means the same as `(void)`;
  - attributes (`[[deprecated]]`, `[[fallthrough]]`, `[[maybe_unused]]`, `[[nodiscard]]`, `[[noreturn]]`, `[[reproducible]]`, `[[unsequenced]]`);
  - `constexpr` for objects, `typeof` and `typeof_unqual`, `auto` type inference for single objects, empty braces `{}` initialization;
  - `nullptr` and `nullptr_t`;
  - `_BitInt(N)` bit-precise integers;
  - `#embed`, `#elifdef`, `#elifndef`, `#warning`, `__has_include`;
  - `<stdbit.h>`, `<stdckdint.h>` (checked integer arithmetic, clause 7.20);
  - `memset_explicit` ("for making sensitive information inaccessible");
  - `free_sized` and `free_aligned_sized`;
  - "zero-sized reallocations with realloc are undefined behavior";
  - `unreachable`;
  - binary literals and digit separators;
  - "mandated support for variably modified types (but not variable length arrays themselves)".
- Annex K stays in N3220 as an optional annex. [S4]
- N3220 adds Note 3 to the definition of undefined behavior: "all observable behavior ... appears as specified in this document when it happens before an operation with undefined behavior". [S4] This note limits how far the effect of undefined behavior can reach backward. Compare with Part 3.
- The problem it solved: C23 removed old forms that hid errors, such as K&R definitions and `()` meaning "any arguments". It removed hardware assumptions, such as sign representations. It added tools for safer code, such as `<stdckdint.h>`, `nullptr`, and `[[nodiscard]]`.

Snippet. Checked arithmetic and `nullptr` (C23). Tested with gcc 14.2.0, `-std=c23 -Wall -Wextra`. It prints `overflow detected` and `1`.

```c
#include <stdckdint.h>
#include <stdio.h>
#include <limits.h>
int main(void) {
    int r;
    if (ckd_add(&r, INT_MAX, 1)) puts("overflow detected");
    int *p = nullptr;
    printf("%d\n", p == nullptr);
}
```

### 1.9 C2y (work in progress)
Key facts:
- The WG14 project page (dated 2026-11-09) lists the next revision as "C2y". The publication is "Not available". The similar draft is N3998, dated 2026-10-25. [S22]
- N3998 lists these changes so far (Annex M, "sixth edition", `__STDC_VERSION__ 202ymmL`): `_Countof`, named loops, declarations in the header of `if` and `switch`, ranges in `case` labels, `__COUNTER__`, `0o` octal literals, `static` assertions in expressions, "New strnlen and wcsnlen functions", and "New u(l)(l)abs and umaxabs functions, to compute the absolute value without undefined behavior". [S5]
- The page also lists Technical Specifications in work. TS 25755 "defer" is a mechanism for scope-based cleanup (draft N3928). TS 25007 covers tail calls and `constexpr` functions (draft N3389). The page lists TS 6010, a provenance-aware memory object model, "published in May 2025". [S22]
- Annex K is still in N3998. [S5]
- Treat every C2y item as a draft. It can change before publication.

## Part 2. The design decisions: why they made sense then

For each decision, this part gives the original reason and the later cost.

### 2.1 Null-terminated strings
- Reason: B used a terminator character instead of a length count. Ritchie gives two reasons. A length count limits the string length to what the count slot can hold. Also, the count "seemed ... less convenient than using a terminator". [S1]
- Cost: the length of a string is not stored. `strlen` must scan all bytes. A function that copies a string cannot know how big the target is. A missing terminator makes functions read past the end of the array.
- A critical view: Poul-Henning Kamp wrote an essay on this topic ("The Most Expensive One-byte Mistake", ACM Queue, 2011). The page returned HTTP 403. The claims in the essay are "not confirmed" in this module. [S32]

Snippet. `strncpy` does not always write the end byte:

```c
#include <string.h>
char buf[8];
strncpy(buf, "0123456789", sizeof buf);
```

After this call, `buf` holds `01234567` and no `'\0'`. A call to `printf("%s", buf)` would read past the array. If the source has `n` or more characters, `strncpy` writes no null terminator. Source: https://en.cppreference.com/w/c/string/byte/strncpy

### 2.2 Arrays become pointers
- Reason: early B arrays stored a pointer next to the data. For C structures this was a problem. Ritchie asked how to set up the hidden pointer when an object holds "structures containing arrays containing structures to arbitrary depth". [S1]
- The fix: "It eliminated the materialization of the pointer in storage, and instead caused the creation of the pointer when the array name is mentioned in an expression." Ritchie writes that the rule "survives in today's C". [S1]
- Cost: a function parameter that looks like an array is really a pointer. The length is lost. Ritchie calls the `int f(a) int a[];` notation "a living fossil". He says it "serves as much to confuse the learner as to alert the reader". [S1]

Snippet. The size of a parameter array:

```c
#include <stdio.h>
void f(int a[4]) { printf("%zu\n", sizeof a); }
```

On a 64-bit machine, `sizeof a` gives the size of a pointer (8), not 16. (Tested idea: a test of a local array and a pointer gave 3 and 8 for `sizeof s` and `sizeof(&s[0])`. This exact snippet was not compiled. Mark: not confirmed.)

### 2.3 No bounds checks
- Reason: the C89 Committee wrote the principles "Trust the programmer" and "Make it fast, even if it is not guaranteed to be portable". [S8] Machines were small. A check costs time and memory.
- Cost: an access outside an array is undefined behavior. The language has no way to detect it. Almost all later buffer-overflow problems come from this decision.
- The hazard was known in 1988. The Spafford report says: "The standard C language I/O library has a few routines that read input without checking for bounds on the buffer involved." [S2]

### 2.4 Manual memory
- Reason: the language was made to write an operating system. An operating system manages memory itself. A hidden allocator or a garbage collector was not suitable. [Author's summary. Not stated in [S1] in these words.]
- Cost: use-after-free, double free, and leaks. The CWE Top 25 lists "Use After Free" (CWE-416). See Part 3.

### 2.5 Undefined behavior as a portability tool
- The C99 Rationale gives the purpose. The categories of behavior "allow a certain variety among implementations which permits quality of implementation to be an active force in the marketplace as well as to allow certain popular extensions". [S8]
- It also says: "Undefined behavior gives the implementor license not to catch certain program errors that are difficult to diagnose." [S8]
- The C23 draft defines undefined behavior as "behavior, upon use of a nonportable or erroneous program construct or of erroneous data, for which this document imposes no requirements". [S4]
- Example from the standard: "If an exceptional condition occurs during the evaluation of an expression (that is, if the result is not mathematically defined or not in the range of representable values for its type), the behavior is undefined." [S4] This is the rule for signed integer overflow.
- Reason: on 1970s machines, signed overflow gave different results. The machines used one's complement, two's complement, or sign-magnitude. The standard did not choose one. C23 later fixed two's complement for the representation. C23 kept signed overflow undefined. [S4] (The statement that signed overflow stays undefined in C23 follows from the rule in 6.5.1. [S4] confirms it.)
- Cost: compilers use undefined behavior to optimize. See Part 3, items 3.6 and 3.7.

### 2.6 Implicit `int` and implicit function declarations
- Reason: B had one type. Early C code did not need to name `int`. Ritchie says the early design is "explained (if not justified) by my avoidance of technological problems, especially cross-checking between separately-compiled source files". [S1]
- Cost: a call to a function with the wrong arguments compiled without any message.
- Fix: C99 removed implicit `int` and implicit function declarations. [S3] [S8] C23 removed K&R function definitions. C23 made `()` mean `(void)`. [S4]
- The C99 Rationale gives the reason: "The Committee decided that the inherent danger of this feature outweighed its convenience". [S8]
- Note: the C99 Rationale says that an implementation may still accept an implicit `int`. It may do so after it gives a diagnostic message ("After issuing the diagnostic, an implementation may choose to assume an implicit int ..."). [S8] The removal does not force a compiler to reject old code. Compilers add their own options. The behavior of specific compilers was not checked for this module. Mark: not confirmed.

### 2.7 The preprocessor
- Reason: partly at the urging of Alan Snyder. File inclusion existed in BCPL and PL/I. The first version had only `#include` and parameterless `#define`. Macros with arguments and conditional compilation came soon after. Mike Lesk and John Reiser mostly added them. [S1]
- Ritchie says the preprocessor "was originally considered an optional adjunct to the language itself". This "explains both the incomplete integration of the syntax of the preprocessor with the rest of the language and the imprecision of its description in early reference manuals". [S1]
- Cost: macros work on text, not on types. A macro argument can be evaluated more than once.

Snippet. A macro that evaluates an argument twice:

```c
#define SQUARE(x) ((x) * (x))
int i = 3;
int r = SQUARE(i++);
```

The expression `i++` is evaluated twice. The behavior is undefined, because `i` is changed twice without a sequence point between the changes. (The unsequenced-modification rule is from the standard in general. It was not checked in a clause read for this module. Mark: not confirmed.)

## Part 3. The problems and the incidents, with dates

### 3.1 The Morris worm (2 November 1988)
Key facts:
- On "the evening of 2 November 1988", a worm program infected the Internet. It "exploited flaws in utility programs in systems based on BSD-derived versions of UNIX". It "eventually spread to thousands of machines". [S2]
- The worm infected only Sun 3 systems and VAX computers that ran variants of 4 BSD UNIX. [S2]
- The worm used three routes: `rsh`, `fingerd`, and `sendmail`. [S2]
- The `fingerd` bug: "The bug exploited to break fingerd involved overrunning the buffer the daemon used for input... the gets call takes input to a buffer without doing any bounds checking; this was the call exploited by the Worm." The input "rewrote the stack frame, thus altering the behavior of the program". [S2]
- The report says `gets` is not alone: "There is a whole family of routines in the C library that may also overrun buffers". [S2]
- The report also says these routines are "codified not only by historical inclusion in UNIX and the C language, but more formally in the forthcoming ANSI language standard for C". [S2]
- The report author is Eugene Spafford. The report is "The Internet Worm Incident", Purdue Technical Report CSD-TR-933, dated September 19, 1991. [S2]
- The report of the US Office of the National Cyber Director (ONCD) of 2024 names the Morris worm as an early case of a major vulnerability. The vulnerability came from a memory-safety flaw. [S15]
- Not confirmed: the exact number of infected machines. The report says "thousands". Other numbers circulate. This module does not give any.
- The `gets` function stayed in the standard for 23 more years, until C11. Compare the dates: 1988 incident; 2007 Technical Corrigendum 3, TC3 (obsolete); 2011 C11 (removed). [S2] [S7] [S3]

### 3.2 The story of `gets`
Key facts:
- `gets` reads a line into a buffer. It has no parameter for the size of the buffer. A caller cannot make it safe.
- In Technical Corrigendum 3 to C99 (2007), "WG14 marked this function as obsolete". [S7]
- On 2009-10-26, Nick Stoughton (USENIX Association) wrote WG14 paper N1420, "On The Removal of gets()". The paper asks the project editor to remove `gets` from the next revision. It says the function "has long been a source of programming errors and vulnerabilities". It says many compilers already warn when a program uses it. [S7]
- C11 "removed the gets function (<stdio.h>)". [S3]
- A search in the C23 draft N3220 for the function gives no `gets` entry. The only matches are other words that contain the letters "gets". [S4] (Local text search. Mark as author's check.)
- The replacement is `fgets`. It takes a buffer size. (The replacement is named by the CERT/SEI and cppreference pages found in a search. Those pages were not read in full. Mark: not confirmed.)

Snippet. The safe form:

```c
#include <stdio.h>
char line[80];
if (fgets(line, sizeof line, stdin) == NULL) { /* handle end of input */ }
```

### 3.3 Format-string bugs (about 1999-2000)
Key facts:
- A format-string bug happens when a program passes data from an outside source as the format argument of `printf` or a similar function. The format directives in that data then read or write memory.
- CERT note VU#29823, "Format string input validation error in wu-ftpd site_exec() function". The flaw "is the result of missing character-formatting argument in several function calls". A remote user could make the daemon "execute arbitrary code as root". The date public is 2000-06-23. The note was first released on 2000-10-02. [S26]
- The US National Vulnerability Database (NVD) entry for the public vulnerability ID (CVE) CVE-2000-0573: "The lreply function in wu-ftpd 2.6.0 and earlier does not properly cleanse an untrusted format string, which allows remote attackers to execute arbitrary commands via the SITE EXEC command." Published 2000-07-07. [S9]
- A mailing-list post says the flaw appears to have been in wu-ftpd since version 2.0 (1993). This is from a search summary. Mark: not confirmed. [S33]
- Not confirmed: who first exploited a format-string bug, and in which year. The search for this did not find a source. The task text says "about 1999-2000". The first confirmed date in this module is June 2000.
- C feature behind it: variadic functions. A function such as `printf` cannot check how many arguments it received or their types. The format string is the only guide.

Snippet. The wrong and the right call:

```c
printf(user_text);        /* wrong: the user controls the format */
printf("%s", user_text);  /* right */
```

### 3.4 Integer overflow and conversions
Key facts:
- Rule in the standard: signed overflow is undefined. [S4] Unsigned arithmetic wraps. (The unsigned wrap rule is well known. It was not read as a clause in this work. Mark: not confirmed.)
- Case: CVE-2021-3156 (the Sudo bug known as "Baron Samedit"). NVD says: "Sudo before 1.9.5p2 contains an off-by-one error that can result in a heap-based buffer overflow, which allows privilege escalation to root via 'sudoedit -s' and a command-line argument that ends with a single backslash character." Published 2021-01-26. CVSS 3.1 score 7.8. [S9]
- Case: CVE-2015-0235 ("GHOST"): "Heap-based buffer overflow in the __nss_hostname_digits_dots function in glibc 2.2, and other 2.x versions before 2.18". Published 2015-01-28. [S9]
- Case: CVE-2015-1538 (Android Stagefright): "Integer overflow in the SampleTable::setSampleToChunkParams function in SampleTable.cpp in libstagefright in Android before 5.1.1 LMY48I ... trigger an unchecked multiplication". Published 2015-10-01. The file is C++ code (`.cpp`). The case shows the same weakness in C++, not in C. [S9]
- The response in C23 is `<stdckdint.h>` with `ckd_add`, `ckd_sub`, and `ckd_mul`. [S4] (Only `ckd_add` was compiled for this module.)
- The CWE Top 25 2024 lists "Integer Overflow or Wraparound" (CWE-190) at rank 23. [S17]

Snippet. A multiplication that can overflow, and the checked form:

```c
#include <stdckdint.h>
size_t n;
if (ckd_mul(&n, count, size)) { /* handle overflow */ }
```

(Untested as written. The call form follows the `ckd_add` snippet in Part 1.8. Mark: not confirmed.)

### 3.5 Heartbleed (CVE-2014-0160)
Key facts:
- NVD description: "The (1) TLS and (2) DTLS implementations in OpenSSL 1.0.1 before 1.0.1g do not properly handle Heartbeat Extension packets, which allows remote attackers to obtain sensitive information from process memory via crafted packets that trigger a buffer over-read, as demonstrated by reading private keys, related to d1_both.c and t1_lib.c, aka the Heartbleed bug." Published 2014-04-07. NVD weakness: CWE-125 (out-of-bounds read). CVSS 3.1 score 7.5. [S9]
- The Codenomicon site says the bug was found independently by Codenomicon and by Neel Mehta of Google Security. The Codenomicon team found it on 3 April 2014. The public advisory followed on 7 April 2014. [S10]
- The same site says OpenSSL 1.0.1 through 1.0.1f are vulnerable. It says the bug "was introduced to OpenSSL in December 2011". It says the bug was in releases since 1.0.1 of March 2012. [S10]
- Cause, as OWASP states it: "a missing bounds check before a memcpy() call that uses non-sanitized user input as the length parameter". The fix in 1.0.1g "is essentially a bounds check". [S11]
- What leaked: secret keys, user credentials, protected content, and memory addresses and overflow-protection canaries. [S10]
- The ONCD report lists Heartbleed (2014) with the Morris worm (1988), the Slammer worm (2003), and BLASTPASS (2023). It names them as major incidents "facilitated by memory safety vulnerabilities". [S15]
- Lesson: this is a read, not a write. A language with no bounds checks lets a read go outside an object. Memory content then leaves the program.
- Not confirmed: how many servers were vulnerable. The sources read for this module do not give a number.

### 3.6 Optimizers that use undefined behavior: the Linux null-check case (July 2009)
Key facts:
- LWN (Jonathan Corbet, 2009-07-20) describes a local kernel exploit in the Linux 2.6.30 `tun` driver. Brad Spengler posted the exploit. [S12]
- The new code dereferenced a pointer on a line before the null test:

```c
struct sock *sk = tun->sk;
if (!tun) return POLLERR;
```

  The article says GCC "will, by default, optimize the NULL test out". The reason is that "since the pointer has already been dereferenced (and has not been changed), it cannot be NULL". [S12]
- NVD describes CVE-2009-1897: "The tun_chr_poll function in drivers/net/tun.c in the tun subsystem in the Linux kernel 2.6.30 and 2.6.30.1, when the -fno-delete-null-pointer-checks gcc option is omitted, allows local users to gain privileges via vectors involving a NULL pointer dereference and an mmap of /dev/net/tun". Published 2009-07-20. CVSS v2 score 6.9. Weakness: CWE-119. [S9]
- The GCC manual says that `-fdelete-null-pointer-checks` means: "Assume that programs cannot safely dereference null pointers, and that no code or data element resides at address zero." The manual says the option is "enabled by default on most targets". It is listed in the `-O2` set. [S21]
- Kernel code can map address zero. An exploit used this. The compiler assumption was wrong for that case. The NVD text says the fix was to build with `-fno-delete-null-pointer-checks`. [S9]
- The LWN article does not name this flag. It does not give the full patch. The article is not the source for the fix. Mark: not confirmed beyond the NVD text. [S12]
- Author's test with gcc 14.2.0 at `-O2` on this code: the null test disappears from the assembly output. With `-fno-delete-null-pointer-checks`, the test stays.

Snippet. Tested with gcc 14.2.0:

```c
int g(int *p) { int v = *p; if (!p) return -1; return v; }
```

At `-O2`, the output has the single load `movl (%rdi), %eax` and `ret`. There is no test of `rdi`. With `-fno-delete-null-pointer-checks`, a `testq %rdi, %rdi` and a branch appear.

Research view: Wang, Zeldovich, Kaashoek, and Solar-Lezama wrote "Towards Optimization-Safe Systems: Analyzing the Impact of Undefined Behavior" (SOSP 2013). They built a checker called STACK. It found "160 new bugs". It estimated unstable code in "about 40% of Debian Wheezy packages containing C/C++ code". These numbers come from a search summary. The PDF was not read for this module. Mark: not confirmed. [S23]

### 3.7 Signed overflow and optimization
Key facts:
- Because signed overflow is undefined, a compiler may assume that it never happens. [S4]
- Author's test with gcc 14.2.0: the function `int f(int x) { return x + 1 > x; }` was called with `INT_MAX`. It printed `1` at `-O0` and at `-O2`. With `-fwrapv` it printed `0`. This shows that the compiler treats the comparison as always true.
- The GCC manual lists `-fwrapv` as a flag that takes precedence when units conflict during link-time optimization. The excerpt read did not define `-fwrapv`. Mark: the definition is not confirmed here. [S21]
- C2y adds "u(l)(l)abs and umaxabs functions, to compute the absolute value without undefined behavior". [S5] The reason is that `abs(INT_MIN)` overflows. (The reason for these functions is the author's reading of the draft text.)

### 3.8 Strict aliasing
Key facts:
- Clause 6.5, paragraph 7 of the standard says: "An object shall have its stored value accessed only by an lvalue expression that has one of the following types:". A list follows. The list starts with "a type compatible with the effective type of the object". [S4]
- C99 added "more precise aliasing rules via effective type". [S3]
- The GCC manual says that `-fstrict-aliasing` lets "the compiler ... assume the strictest aliasing rules applicable to the language being compiled". The manual says the option is enabled at `-O2`, `-O3`, and `-Os`. [S21]
- Cost: code that reads a `float` through an `int *` cast is not valid. The compiler can reorder or remove the access.
- Reason: if the compiler can assume that two pointers of different types do not refer to the same object, it can keep values in registers.
- Not confirmed: real-world incident lists for strict-aliasing bugs. No source for incidents was read for this module.

### 3.9 Annex K: the bounds-checking interfaces
Key facts:
- C11 made "(conditional) support for bounds-checking interfaces (originally specified in ISO/IEC TR 24731-1:2007)" part of the standard as Annex K. [S3]
- WG14 paper N1967, "Field Experience With Annex K - Bounds Checking Interfaces", by Carlos O'Donell and Martin Sebor (Red Hat), dated 2015-09-25. [S6]
- Findings in N1967: adoption "is far more intrusive than the TR 24731-1 Rationale suggested". Common mistakes include passing a wrong size and assuming that `strncpy_s` zeroes the rest of the buffer. The global runtime-constraint handler is poor for multithreaded programs. The error paths are hard to test. The functions are often less efficient. [S6]
- Implementation status in N1967: Microsoft Visual Studio is incomplete and deviates from both C11 and the TR. Open Watcom is nearly conforming. Safe C Library covers only `<string.h>`. Slibc was rejected for the GNU C Library in 2012. "No major open-source distribution ships the APIs". [S6]
- Conclusion in N1967: "no viable conforming implementations has emerged". It also says: "The design of the Bounds checking interfaces, though well-intentioned, suffers from far too many problems to correct." It proposes that "Annex K be either removed from the next revision of the C standard, or deprecated and then removed." [S6]
- The authors name alternatives that need no code change: AddressSanitizer, Intel Pointer Checker, Object Size Checking, static analysis, and Valgrind. [S6]
- Status today: Annex K is still in the C23 draft N3220 and in the C2y draft N3998. It is an optional annex. The macro is `__STDC_LIB_EXT1__`. [S4] [S5]
- Not confirmed: the WG14 decision after N1967. This module found no source that states one.

### 3.10 VLAs and threads made optional
Key facts:
- C99 added variable length arrays. [S3]
- C11 made some previously mandatory features conditional. The macros are `__STDC_NO_VLA__`, `__STDC_NO_THREADS__`, and `__STDC_NO_ATOMICS__`. [S3]
- C23 "mandated support for variably modified types (but not variable length arrays themselves)". [S4]
- The C23 draft still defines `__STDC_NO_VLA__`. [S4]
- Not confirmed: the reasons the committee gave for making VLAs optional. No WG14 document that gives the reasons was read for this module. Do not state a reason as fact.

### 3.11 The statistics
Read each figure with its limits.

Microsoft:
- Microsoft Security Response Center (MSRC), 18 July 2019, Ryan Levick and Sebastian Fernandez: "approximately 70% of security vulnerabilities that Microsoft fixes and assigns a CVE ... are due to memory safety issues". The chart caption says "~70% of the vulnerabilities Microsoft assigns a CVE each year continue to be memory safety issues". The text gives no years for the data. [S13]
- Not confirmed: the data range "2006 to 2018". A secondary source states this range. The Microsoft text that was read states only "for over a decade". [S13]
- Limit: the figure is a share, not a count. It covers Microsoft products, not all C code. It covers C and C++, not only C. The post recommends memory-safe languages and "modern C++ features like smart pointers and span". [S13]

Chromium:
- The Chromium security page says "Around 70% of our high severity security bugs are memory unsafety problems". The page explains these as mistakes with C/C++ pointers. The figure is based on "912 high or critical severity security bugs since 2015, affecting the Stable channel". The page is not dated in the text read. [S14]
- Limit: Chromium is mostly C++, not C.

Android (Google):
- Google Security Blog, 2024-09-25: "Memory safety issues, which accounted for 76% of Android vulnerabilities in 2019, and are currently 24% in 2024, well below the 70% industry norm". The post says that "vulnerabilities decay exponentially". It links the fall to the choice of language for new code. [S19]
- Limit: Google presents a correlation with the language of new code. The claim is a vendor claim about one product.

US government:
- The ONCD report (February 2024) says "up to 70 percent of security vulnerabilities in memory unsafe languages patched and assigned a CVE designation are due to memory safety issues". It also says "When large code bases are migrated to a memory safe language, evidence shows that memory safety vulnerabilities are nearly eliminated." It names C and C++ as languages with "high proliferation across critical systems" that lack memory-safety traits. [S15]
- The US Cybersecurity and Infrastructure Security Agency (CISA), "Product Security Bad Practices" version 2.0 (January 2025; version 1.0 in October 2024): "For existing products, software manufacturers should publish a memory safety roadmap by the end of 2025." The rule does not apply to products with an announced end of support before 1 January 2030. [S16]
- Joint guide "The Case for Memory Safe Roadmaps" (CISA, the US National Security Agency (NSA), FBI, and partners, released 6 December 2023). NSA information sheet "Software Memory Safety" (10 November 2022). Both were found only in search results. The documents were not read. Mark: not confirmed. [S30]

CWE Top 25 (MITRE):

| Weakness | 2024 rank | 2025 rank |
|---|---|---|
| CWE-787 Out-of-bounds Write | 2 | 5 |
| CWE-125 Out-of-bounds Read | 6 | 8 |
| CWE-416 Use After Free | 8 | 7 |
| CWE-119 Improper Restriction of Operations within the Bounds of a Memory Buffer | 20 | not in the list |
| CWE-476 NULL Pointer Dereference | 21 | 13 |
| CWE-190 Integer Overflow or Wraparound | 23 | not in the list |
| CWE-120 Classic Buffer Overflow | not in the list | 11 |
| CWE-121 Stack-based Buffer Overflow | not in the list | 14 |
| CWE-122 Heap-based Buffer Overflow | not in the list | 16 |

Source for the table: [S17] for 2024 and [S18] for 2025.

- Limit: these weaknesses are not limited to C. CWE-787 and CWE-125 also occur in C++, in Rust `unsafe` code, and in other languages with raw memory access. The list does not state a language. The release dates of the 2024 and 2025 lists were not confirmed.
- In 2025, the CWE-787 entry shows 12 CVEs in the CISA Known Exploited Vulnerabilities (KEV) catalog. CWE-416 shows 14. [S18]

## Part 4. How the language and the ecosystem responded

### 4.1 Standard changes
- `gets` removed (C11). [S3]
- `_Static_assert` and `_Noreturn` (C11). `static_assert` and `[[noreturn]]` are the spelled forms in C23. [S3] [S4]
- Optional Annex K (C11). It did not succeed. See 3.9. [S3] [S6]
- C23: `nullptr`, `constexpr`, `typeof`, `<stdckdint.h>`, `memset_explicit`, `[[nodiscard]]`, `unreachable`, and `free_sized`. [S4]
- C23: K&R function definitions removed. `()` means `(void)`. [S4]
- C23: two's complement is the only sign representation. [S4]
- C23: "zero-sized reallocations with realloc are undefined behavior". [S4] This removes a past ambiguity. It makes some old code undefined.
- C2y (draft): `_Countof`, named loops, and a new `strnlen`. [S5]
- TS 6010 (May 2025): a provenance-aware memory object model for C. This is a technical specification. It is not part of the standard. [S22]
- Not confirmed: a C-standard mechanism that makes out-of-bounds access defined or trapped. No such feature was found in N3220 or N3998 in this work.

Snippet. `memset_explicit` (C23) clears a secret. The optimizer does not remove the write. The function is from the C23 change list. This snippet was not compiled, because the local C library may not provide it. Mark: NOT RUN.

```c
#include <string.h>
char key[32];
/* use the key */
memset_explicit(key, 0, sizeof key);
```

### 4.2 Compiler and library hardening
- StackGuard (Cowan and others, 7th USENIX Security Symposium, January 1998): a patch to gcc. It places a canary value before the return address and checks it. The authors say that programs rebuilt with it "enter a fail-safe state". The paper was found in a search and not read in full. Mark: not confirmed beyond the abstract. [S25]
- The Heartbleed page lists "overflow-protection canaries" among the data that could leak. So canaries were in use in 2014. [S10]
- `-fstack-protector`, `_FORTIFY_SOURCE`, and address-space layout randomization are standard hardening features. This module did not read a source for their dates. Mark: not confirmed.
- Clang documentation says that the `__counted_by` and `__sized_by` annotations "are used by `-fsanitize=array-bounds` and `_FORTIFY_SOURCE=3`". [S20]

### 4.3 Sanitizers
- AddressSanitizer: "AddressSanitizer: A Fast Address Sanity Checker", Serebryany, Bruening, Potapenko, and Vyukov (Google), USENIX Annual Technical Conference, June 2012, pages 309-318. The tool finds out-of-bounds accesses to heap, stack, and global objects. It finds use-after-free. The search summary reports an average slowdown of about 73%. It reports more than 300 previously unknown bugs in Chromium. The paper was not read in full. Mark: figures not confirmed. [S24]
- The N1967 authors said in 2015 that AddressSanitizer and similar tools solved the problem that Annex K tried to solve. They solved it without code changes. [S6]
- Limit: a sanitizer finds a bug only on an executed path. It costs time and memory. It suits testing, not every production build.

### 4.4 Static analysis, coding standards, and subsets
- `lint` was an early static checker (Steve Johnson, Bell Labs). [S1]
- SEI CERT C Coding Standard: "Rules are meant to provide normative requirements for code." The 2016 edition targets C11 and also covers C99. [S27]
- MISRA C: MISRA C:2025 was released in March 2025 with 225 active guidelines (search-result summaries). Not confirmed: the date of MISRA C:2012. [S34]
- A coding standard can ban a feature (for example `gets`). It cannot prove memory safety.

### 4.5 Bounds-safe C: `-fbounds-safety`
- The Clang documentation says: "-fbounds-safety is a C extension to enforce bounds safety to prevent out-of-bounds (OOB) memory accesses". It "aims to eliminate this class of bugs by turning OOB accesses into deterministic traps". [S20]
- Status in the documentation read for this module: "Upstreaming of -fbounds-safety is still in progress, and the feature is not yet available for users." A preview exists in the `swiftlang/llvm-project` fork. The project aims to have the bounds annotations ready for open-source projects "by early 2027". [S20]
- `__counted_by`, `__sized_by`, and their `_or_null` variants work on struct fields now, with limits. [S20]

Snippet. The shape of an annotation (not compiled for this module. It needs a compiler that supports it):

```c
struct buf {
    int len;
    char *data __counted_by(len);
};
```

Mark: NOT RUN: needs a clang build that supports `__counted_by` on fields.

### 4.6 Memory-safe languages
- Microsoft (2019): move to memory-safe languages "whenever possible". Rust is a systems choice. The post says Rust is "currently the best choice for systems programming", but it defers the case to a later post. [S13]
- ONCD (2024): "the highest leverage method to reduce memory safety vulnerabilities" is to use memory-safe languages. The report notes space systems as an edge case where memory-safe hardware and formal methods help. [S15]
- Linux: LWN, 13 December 2025. The 2025 Maintainers Summit session concluded that the Rust experiment "is indeed a success". Miguel Ojeda argued that the "experimental" tag should be removed. Linus Torvalds agreed that the time had come. The article reports no formal vote. The graphics maintainer said the DRM subsystem is "about a year away" from requiring Rust for new drivers. Core kernel code should not depend on Rust for "another year or two". [S28]
- Android: Google links the 76% and 24% figures in 3.11 to new code in memory-safe languages. [S19]

### 4.7 Where C is still the right tool
This section is the author's analysis. It is not a claim from a source, except where a tag appears.
- A very large installed base of C code exists. Operating system kernels such as Linux, and libraries such as OpenSSL and glibc, are examples. All of them appear in this module's incidents. New C code often has to fit this code.
- The government papers do not say "stop using C". CISA asks for roadmaps for existing products. It exempts products that are near end of support. [S16] The ONCD report says that "in some distinct situations, using a memory safe language may not be feasible". [S15]
- Small targets (microcontrollers) often have a C compiler and no other tool chain. This is common knowledge. No source was read for it. Mark: not confirmed.
- The C application binary interface (ABI, the rules for calls between compiled code) is the common interface between languages. This is common knowledge. Mark: not confirmed.
- The right choice depends on risk. Code that parses data from an untrusted source, runs with high privilege, or is exposed to a network needs the strongest protection. Prefer a memory-safe language for new code of this kind, if the project can use one. [S15] [S19]

## Part 5. Lessons for writing C today

Each lesson links to a history item.

1. Never use a function that cannot take a buffer size. `gets` is the model case. Use `fgets`. (Links to 3.1 and 3.2.)
2. Pass the length with every pointer to a buffer. Keep the pair together, for example in a struct. (Links to 2.2, 2.3, and 4.5.)
3. Never give outside data to a format argument. Write `printf("%s", s)`. Turn on format warnings (`-Wformat -Wformat-security`. The flags are not confirmed against a source here). (Links to 3.3.)
4. Check every size calculation before you allocate. Use `ckd_mul` and `ckd_add` in C23. (Links to 3.4 and 4.1.)
5. Check the length of every field from the network before you copy. A length from the sender is not a safe size. (Links to 3.5.)
6. Do not use undefined behavior as a test. Do not dereference a pointer before you test it. (Links to 3.6 and 3.7.)
7. Do not cast between unrelated pointer types to read data. Use `memcpy` for type punning. (Links to 3.8. The advice to use `memcpy` was not checked in a source read here. Mark: not confirmed.)
8. Prefer the standard library and the compiler features of the newest standard you can use: `nullptr`, `constexpr`, `static_assert`, `[[nodiscard]]`, and `<stdckdint.h>`. (Links to 1.8 and 4.1.)
9. Build with warnings, hardening flags, and a sanitizer in your tests. Run the tests with AddressSanitizer. (Links to 4.2 and 4.3.)
10. Use a coding standard and a static analyzer. Do not trust either one to prove that code is safe. Choose a memory-safe language for new network-facing code if you can. (Links to 4.4, 4.6, and 4.7.)

## Coming from another language
- Java, Python, and JavaScript: an out-of-range array index raises an error. In C it is undefined behavior. The program may continue with wrong data.
- These languages have a string type that knows its length. A C string is a pointer to bytes. The end is a zero byte.
- These languages free memory for you. In C you call `free` once for each allocation.
- The compiler of these languages checks function calls. C89 and later check calls only when a prototype is in scope.

## Review questions
This module has no code project. Answer the 12 reading questions. Open each answer block after you answer.

1. Name two reasons Ritchie gives for the terminator in B strings. Say which later problem comes from this decision.

<details>
<summary>Answer</summary>

The count slot limited the string length (8 or 9 bits). A terminator seemed more convenient than keeping a count. [S1] The string length is not stored, and functions cannot know the buffer size. See Part 2.1 and 2.3.

</details>

2. What is the rule that turns an array into a pointer? What does a function parameter `int a[4]` really declare?

<details>
<summary>Answer</summary>

Array values convert to a pointer to the first item when they appear in an expression. [S1] The parameter is a pointer. The length is lost. See Part 2.2.

</details>

3. In what year did C get the first formal standard, and which committee wrote it?

<details>
<summary>Answer</summary>

The ANSI X3J11 committee wrote it. The report was ready at the end of 1989. ISO accepted it as ISO/IEC 9899:1990. [S1] [S22]

</details>

4. What was "the one genuinely important change" in C89, according to Ritchie?

<details>
<summary>Answer</summary>

Function prototypes. Argument types became part of the function type. The syntax was borrowed from C++. [S1]

</details>

5. Which two features did C99 remove, and what problem did they cause?

<details>
<summary>Answer</summary>

Implicit `int` and implicit function declarations. A call to a function with wrong arguments compiled with no message. [S3] [S8] [S1]

</details>

6. Describe the `fingerd` bug in the Morris worm. Which C library function was involved, and what did the input overwrite?

<details>
<summary>Answer</summary>

`gets` read input into a buffer without a bounds check. The input overran the buffer and rewrote the stack frame. [S2]

</details>

7. Give the three dates in the story of `gets`.

<details>
<summary>Answer</summary>

1988 (the worm). 2007 (marked obsolete in TC3). 2011 (removed by C11). N1420 (2009-10-26) proposed the removal. [S2] [S7] [S3]

</details>

8. Why did Annex K not succeed, according to N1967? Give three reasons.

<details>
<summary>Answer</summary>

Examples: no viable conforming implementation has emerged. Adoption is more intrusive than the Rationale suggested. The global runtime-constraint handler is bad for threads. Error paths are hard to test. The functions are often less efficient. [S6]

</details>

9. In the 2009 Linux case, what did the compiler remove, and why was the removal allowed?

<details>
<summary>Answer</summary>

It removed a null test that came after a dereference of the same pointer. The dereference of a null pointer is undefined, so the compiler assumed the pointer was not null. [S12] [S21]

</details>

10. What does the Microsoft "70%" figure measure, and which three limits should you remember?

<details>
<summary>Answer</summary>

It measures the share of Microsoft CVEs that are memory-safety issues. It is a share, not a count. It covers Microsoft products. It covers C and C++. The text gives no years. [S13]

</details>

11. Name three changes in C23 that help you write safer code or remove old hazards.

<details>
<summary>Answer</summary>

Examples: `<stdckdint.h>`, `nullptr`, removal of K&R function definitions, `()` means `(void)`, two's complement only, and `[[nodiscard]]`. [S4]

</details>

12. A manager says "CISA told us to stop writing C." Is this correct?

<details>
<summary>Answer</summary>

No. CISA's Product Security Bad Practices asks manufacturers of existing memory-unsafe products to publish a memory safety roadmap by the end of 2025. Products with an end-of-support date before 1 January 2030 are exempt. The ONCD report says that in some situations a memory-safe language "may not be feasible". [S16] [S15]

</details>

## Run the tests
There are no automated tests. To check your knowledge, answer the 12 questions in "Review questions" without notes. Then compare your answers with the answer blocks. The expected result is 12 of 12 answers that name the main fact and the source tag.

## Common mistakes
- Saying "C has no bounds checks because the designers did not think about security". The C89 principles ("Trust the programmer", "Make it fast") and the machines of the 1970s explain the choice. [S8] [S1]
- Treating the 70% figures as proof about C alone. The Microsoft, Chromium, and Android data cover C and C++ mixed. [S13] [S14] [S19]
- Saying that undefined behavior means "the compiler does what the hardware does". It means the standard imposes no requirements. [S4]
- Saying that Annex K was removed. It is still an optional annex in N3220 and N3998. [S4] [S5]
- Mixing the edition name and the year, for example "C17" and "ISO 9899:2018". They name the same edition. [S4] [S22]
- Reading CWE ranks as a count of C bugs. The list ranks weakness types, with no language filter. [S17] [S18]

## Going further
- Read Ritchie's paper "The Development of the C Language" in full [S1]. Write a one-page time line of the 1972-73 changes.
- Read the C99 Rationale section on undefined behavior [S8]. List three behaviors in Annex J of the standard [S4] that surprise you.
- Compile the `g` function from 3.6 with `gcc -O2 -S` and with `-fno-delete-null-pointer-checks`. Compare the assembly. Do the same with `clang`. Write down the difference.
- Read WG14 paper N1967 [S6]. Write 5 lines: what would you change in Annex K, and why.

## Verification status
What the author ran, with gcc (Debian 14.2.0-19) 14.2.0, on 2026-12-14:
- `gcc -std=c23 -Wall -Wextra` on the `<stdckdint.h>` and `nullptr` snippet: built with no warnings. Output `overflow detected` and `1`. PASS.
- `gcc -std=c23 -Wall -Wextra` on a `strncpy` snippet: built. Output confirmed that `buf[7]` holds `'7'` (no end byte stored in the first 8 positions). PASS.
- `gcc -O2`, `gcc -O0`, and `gcc -O2 -fwrapv` on `f(INT_MAX)` with `x + 1 > x`: printed `1`, `1`, and `0`. PASS (observed).
- `gcc -O2 -S` on the `g` function, with and without `-fno-delete-null-pointer-checks`: the null test is absent without the flag and present with it. PASS (observed).
- `sizeof` snippet: `sizeof s` for `char s[] = "hi"` printed `3`. `sizeof(&s[0])` printed `8`. PASS.
- NVD API (`services.nvd.nist.gov/rest/json/cves/2.0`) queried for CVE-2014-0160, CVE-2009-1897, CVE-2021-3156, CVE-2015-0235, CVE-2000-0573, and CVE-2015-1538. All six returned the descriptions quoted here.
- Standards text: N1570, N3220, and N3998 were converted to text with `pdftotext` and searched for the quoted lines.
- NOT RUN: `memset_explicit` snippet (needs a C library that provides it).
- NOT RUN: `__counted_by` snippet (needs a clang that supports it).
- NOT RUN: `ckd_mul` snippet and `fgets` snippet were not compiled.
- NOT RUN: `-std=c2x` replacement for compilers older than gcc 14. Needs an older compiler.

## Sources
Each source lists the facts it checks. A source marked "search only" was seen only as a search result summary. It was not read in full.

Content without a source is the author's own design.

Primary sources that were read:
- [S1] Dennis M. Ritchie, "The Development of the C Language", HOPL-II, 1993. https://www.nokia.com/bell-labs/about/dennis-m-ritchie/chist.html (read in full by text conversion). Checks: 1969-1973 dates; BCPL/B to C; string terminator reasons; array rule; preprocessor; 1973 kernel rewrite; K&R 1978; lint; X3J11 1983-1989; prototypes; "living fossil".
- [S2] Eugene H. Spafford, "The Internet Worm Incident", Purdue CSD-TR-933, 19 September 1991. https://www.cerias.purdue.edu/techreports-ssl/public/933.pdf (read by text conversion). Checks: 2 November 1988; `fingerd` and `gets`; three routes; Sun 3 and VAX; the ANSI remark.
- [S3] ISO/IEC 9899:201x Committee Draft N1570, 12 April 2011. https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf (read by text conversion). Checks: Foreword change lists for C99 and C11; `gets` removed; optional features and macros; clause 6.5.
- [S4] ISO/IEC 9899:2024 working draft N3220 (22 February 2024). https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf (read by text conversion). It is a working draft, not the ISO text. Checks: Annex M change history; two's complement note; undefined behavior definition; Annex K present; `stdckdint.h`; C17 change note.
- [S5] WG14 working draft N3998 (25 October 2026). https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3998.pdf (read by text conversion). Checks: C2y change list; Annex K still present.
- [S6] Carlos O'Donell and Martin Sebor, WG14 N1967, "Field Experience With Annex K - Bounds Checking Interfaces", 25 September 2015. https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1967.htm (read through a page-summary tool, with the quotes returned by the tool). Checks: findings, status, and the removal proposal.
- [S7] Nick Stoughton, WG14 N1420, "On The Removal of gets()", 2009-10-26. https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1420.htm (read through a page-summary tool). Checks: TC3 marked `gets` obsolete; the removal proposal.
- [S8] "Rationale for International Standard - Programming Languages - C", Revision 5.10, April 2003. https://www.open-std.org/jtc1/sc22/wg14/www/docs/C99RationaleV5.10.pdf (read by text conversion). Checks: spirit of C; undefined behavior; implicit int.
- [S9] NIST National Vulnerability Database, via the REST API. https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2014-0160 (and the same URL with CVE-2009-1897, CVE-2021-3156, CVE-2015-0235, CVE-2000-0573, and CVE-2015-1538). Checks: descriptions, publication dates, scores, weakness types.
- [S10] Codenomicon, "The Heartbleed Bug". https://heartbleed.com/ (read through a page-summary tool). Checks: discoverers, dates, affected versions, what leaked.
- [S11] OWASP, "Heartbleed Bug". https://community.owasp.org/vulnerabilities/Heartbleed_Bug (read by text conversion). Checks: missing bounds check before `memcpy`; the fix.
- [S12] Jonathan Corbet, LWN, 2009-07-20. https://lwn.net/Articles/342330/ (read through a page-summary tool). Checks: the tun driver code; GCC removes the null test.
- [S13] MSRC, "We need a safer systems programming language", 18 July 2019. https://www.microsoft.com/en-us/msrc/blog/2019/07/we-need-a-safer-systems-programming-language (read through a page-summary tool). Checks: the 70% statement; recommendations.
- [S14] Chromium project, "Memory safety". https://www.chromium.org/Home/chromium-security/memory-safety/ (read through a page-summary tool). Checks: 70% and 912 bugs.
- [S15] Office of the National Cyber Director, "Back to the Building Blocks: A Path Toward Secure and Measurable Software", February 2024. https://bidenwhitehouse.archives.gov/wp-content/uploads/2024/02/Final-ONCD-Technical-Report.pdf (read by text conversion). The title is from the cover page. Checks: incident list; 70 percent; "nearly eliminated"; C and C++ remark; "may not be feasible".
- [S16] CISA, "Product Security Bad Practices", version 2.0, January 2025. https://www.cisa.gov/resources-tools/resources/product-security-bad-practices (read through a page-summary tool). Checks: roadmap by end of 2025; exemption before 2030-01-01.
- [S17] MITRE, "2024 CWE Top 25". https://cwe.mitre.org/top25/archive/2024/2024_top25_list.html (read by text conversion). Checks: ranks in 2024.
- [S18] MITRE, "2025 CWE Top 25". https://cwe.mitre.org/top25/archive/2025/2025_cwe_top25.html (read by text conversion). Checks: ranks in 2025; KEV counts.
- [S19] Google Security Blog, "Eliminating Memory Safety Vulnerabilities at the Source", 2024-09-25. https://security.googleblog.com/2024/09/eliminating-memory-safety-vulnerabilities-Android.html (read by text conversion). Checks: 76% to 24%; decay.
- [S20] LLVM, "-fbounds-safety". https://clang.llvm.org/docs/BoundsSafety/index.html (read by text conversion). Checks: purpose, status, early 2027 aim.
- [S21] GCC manual, "Options That Control Optimization". https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html (first 100000 characters read through a page-summary tool). Checks: `-fdelete-null-pointer-checks`; `-fstrict-aliasing`.
- [S22] WG14, "Project status and milestones". https://www.open-std.org/jtc1/sc22/wg14/www/projects (read by text conversion; page dated 2026-11-09). Checks: standard list; C2y status; TS list.
- [S26] CERT/CC, VU#29823. https://kb.cert.org/vuls/id/29823 (read through a page-summary tool). Checks: wu-ftpd format-string issue; dates.
- [S27] SEI CERT C Coding Standard. https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/ (read through a page-summary tool). Checks: rules and recommendations; 2016 edition.
- [S28] Jonathan Corbet, LWN, 13 December 2025. https://lwn.net/Articles/1050174/ (read through a page-summary tool). Checks: Rust experiment concluded a success.

Secondary and search-only sources (claims marked "not confirmed" unless a primary source is also listed):
- [S23] Wang, Zeldovich, Kaashoek, Solar-Lezama, "Towards Optimization-Safe Systems: Analyzing the Impact of Undefined Behavior", SOSP 2013. https://pdos.csail.mit.edu/papers/stack:sosp13.pdf (search only; the URL in the search result has the colon written as %3A).
- [S24] Serebryany et al., "AddressSanitizer: A Fast Address Sanity Checker", USENIX ATC 2012. https://www.usenix.org/conference/atc12/technical-sessions/presentation/serebryany (search only).
- [S25] Cowan et al., "StackGuard: Automatic Adaptive Detection and Prevention of Buffer-Overflow Attacks", 7th USENIX Security Symposium, 1998. https://www.usenix.org/legacy/publications/library/proceedings/sec98/cowan.html (search only).
- [S29] Wikipedia, "C (programming language)". https://en.wikipedia.org/wiki/C_(programming_language) (secondary; used only to cross-check edition names. Not used for any fact in the text above that lacks a primary tag).
- [S30] CISA/NSA/FBI and partners, "The Case for Memory Safe Roadmaps", 6 December 2023: https://www.cisa.gov/case-memory-safe-roadmaps . NSA, "Software Memory Safety" information sheet, 10 November 2022: https://media.defense.gov/2022/Nov/10/2003112742/-1/-1/0/CSI_SOFTWARE_MEMORY_SAFETY.PDF (the PDF returned HTTP 403). Search only.
- [S31] ISO, "ISO/IEC 9899:2024". https://www.iso.org/standard/82075.html (HTTP 403; publication date 2024-10-31 comes from a search summary only).
- [S32] Poul-Henning Kamp, "The Most Expensive One-byte Mistake", ACM Queue, 2011. https://queue.acm.org/detail.cfm?id=2010365 (HTTP 403; not read).
- [S33] Bugtraq post on wu-ftpd format string. Found through a search on https://diswww.mit.edu/menelaus/bt/15690 (search only).
- [S34] MISRA C:2025 coverage, for example https://www.perforce.com/blog/sca/misra-c-2025 (search only).
- Kernighan, Brian W., and Dennis M. Ritchie, *The C Programming Language*, Prentice Hall, 1978. Not read. Cited only through [S1].

Content that does not come from a source: the lessons in Part 5, the explanations marked "Author's summary" or "author's analysis", the "Coming from another language" section, and the wording of the review questions.
- cppreference, `strncpy`: https://en.cppreference.com/w/c/string/byte/strncpy — checks the missing null terminator in Part 2.1.
