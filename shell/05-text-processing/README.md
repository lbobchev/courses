# Text Processing: sort, awk, and jq

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** GNU/Linux, bash 5.2, GNU coreutils (`sort`, `uniq`, `cut`, `tr`, `paste`), POSIX awk (mawk 1.3.4 and any POSIX awk), `jq` 1.7, python3

## What you will build

You will build two report scripts. `logreport` reads a web access log and prints a short summary: requests, unique clients, errors, the most used path, and total bytes.
`jsonreport` reads a JSON file of events and prints a similar summary.

You will also finish 16 short pipeline tasks. They cover `sort`, `uniq`, `cut`, `tr`, `paste`, `awk`, and `jq`, and they show why a CSV file needs a real parser.

A coding agent (a program that lets a language model run commands) uses these tools to turn a large output into a short answer.
A model reads 20 lines better than 20,000 lines. A pipeline that counts, groups, and sorts gives the model the facts, not the noise.
The text describes the general pattern. It makes no claim about the internals of a named product.

## What you will learn

- Build a pipeline of small tools, and read its exit code.
- Count and rank values with `sort | uniq -c | sort -rn`.
- Pick columns with `cut` and `awk`, and join lines with `paste`.
- Change characters with `tr`.
- Group, sum, and average with `awk` arrays.
- Select, transform, and group JSON with `jq`. Pass values with `--arg`.
- Produce TSV from JSON, and handle a missing key.
- Explain why a CSV file with quoted fields breaks `cut` and `awk -F,`.
- Make a report stable (a fixed order and a fixed format) so that tests and programs can read it.

## Before you start

You must know these skills:

- You can use a pipe (`|`) and a redirection (`<`, `>`).
- You know what a regular expression is, at a basic level.
- You know what JSON is: objects, arrays, strings, numbers, `null`.
- You can read a shell script with `if` and variables.

Set up the module:

1. Open a terminal on GNU/Linux (a WSL shell is also good).
2. Check the tools: `sort --version`, `awk -W version` (or `awk --version`), `jq --version`, `python3 --version`.
3. Go to the module folder: `cd project`.
4. Run `make test`. At the start, all tests fail. This is correct.

The tool `awk` on many Linux systems is `mawk`, not GNU awk (`gawk`). This module uses only features of POSIX awk, so it runs on both.
The tool `column` is useful to align a table. This module does not need it, because some systems do not have it.
The tool `yq` (YAML) is not needed.

## Pipelines

A pipeline connects the stdout of one command to the stdin of the next. Each tool does one small job.

```bash
awk '{print $4}' access.log | sort | uniq -c | sort -k1,1nr -k2,2
```

How to read it: take column 4, sort the values so that equal values are next to each other, count the groups, then sort by the count.

Facts about pipelines:

- All commands start at the same time. Data flows as it is made.
- The exit code of a pipeline is the exit code of the last command, unless `set -o pipefail` is on. With `pipefail`, it is the code of the last command that failed.
- If a command in the pipeline reads only the start of the data (`head -n 3`), the earlier commands may get `SIGPIPE`. With `pipefail`, the pipeline can then exit with 141. This is not a real error.
- For a debug view, run the pipeline one step at a time and look at the output of each step.

For a report that a person or a test reads, make the output stable. Sort the output. Set `LC_ALL=C` when the order of the sort must not depend on the language setting.
The POSIX specification of `sort` recommends `LC_ALL=C` for stable sorting of file names, and the locale changes the order of letters.

## sort and uniq

`sort` orders lines. `uniq` collapses lines that are equal and next to each other. This is why you sort first.

| Command | Result |
|---------|--------|
| `sort` | Sort as text, in the order of the locale. |
| `sort -n` | Sort by the number at the start of the key. |
| `sort -r` | Reverse the order. |
| `sort -u` | Keep one line for each set of equal keys. |
| `sort -t, -k2,2` | Use `,` as the separator. Sort by field 2 only. |
| `sort -k1,1nr -k2,2` | Sort by field 1 as a number, descending. Equal values: by field 2 as text. |
| `uniq -c` | Put the count of each group in front of the line. |
| `uniq -d` | Print only the lines that occur more than once. |

Rules for `-k`:

- `-k2` means "from field 2 to the end of the line". `-k2,2` means "field 2 only". Use the second form.
- A modifier (`n`, `r`) after a key applies to that key only.
- A number sort (`-n`) reads the number at the start of the key. A text sort puts `10` before `9`.
- Always add a second key as a tie-break. Equal lines then come out in the same order each time.

```bash
cut -d' ' -f1 access.log | sort -u
```

## cut, tr, and paste

`cut` takes columns from each line.

```bash
cut -d' ' -f1 access.log
cut -d, -f2,3 sales.csv
cut -c1-10 file
```

`-d` is the delimiter (one character). `-f` is the list of fields. `-c` selects character positions. `cut` cannot reorder columns and cannot treat several spaces as one.
Use `awk` for that.

`tr` changes or removes single characters. It reads stdin only.

```bash
tr 'A-Z' 'a-z' <words.txt
tr -d '\r' <crlf.txt
tr -cs 'a-z' '\n' <words.txt
```

- `tr 'A-Z' 'a-z'` makes lowercase (for ASCII text).
- `-d` deletes the characters in the set.
- `-s` squeezes a run of the same character into one.
- `-c` uses the complement of the set. The last example turns every run of non-letters into one newline, so each word is on its own line.

`paste` joins files line by line, or joins the lines of one file.

```bash
paste -d, names.txt scores.txt
paste -sd';' names.txt
```

The first command makes `alice,90` from two files. The second joins all lines of one file with `;`.

A word-frequency pipeline uses most of these tools:

```bash
tr 'A-Z' 'a-z' <words.txt | tr -cs 'a-z' '\n' | sort | uniq -c | sort -k1,1nr -k2,2
```

## awk

`awk` reads text line by line, splits each line into fields, and runs a program: `pattern { action }`.

| Name | Meaning |
|------|---------|
| `$0`, `$1`, `$2` | The whole line, the first field, the second field. |
| `NF` | The number of fields in the line. `$NF` is the last field. |
| `NR` | The number of the current line. |
| `-F,` | Set the field separator (a single character, or a regular expression if longer). |
| `-v name=value` | Set a variable before the program starts. |
| `BEGIN { ... }` | Run once before the first line. |
| `END { ... }` | Run once after the last line. |

By default, a run of spaces and tabs separates the fields.

```bash
awk '$4 >= 500 {print $3, $4}' access.log
```

The pattern `$4 >= 500` selects lines. The action prints two fields. A field that looks like a number is compared as a number.
A text compare would put `1000` before `99`.

### Aggregate with arrays

An awk array has string keys and needs no declaration. A missing element counts as 0.

```bash
awk '{b[$1] += $5} END {for (ip in b) print ip, b[ip]}' access.log | sort
```

- `b[$1] += $5` adds the bytes of each line to the total of its IP.
- The loop `for (ip in b)` visits the keys in an unspecified order. The POSIX standard says this. So always pipe the result to `sort`, or sort the keys yourself.
- `printf "%.1f\n", x` prints a number with one decimal. `awk` has no integer division. `7 / 2` is `3.5`.

```bash
awk '{s += $6} END {printf "%.1f\n", s / NR}' access.log
awk -F, 'NR > 1 {t += $2 * $3} END {printf "%.2f\n", t}' sales.csv
```

The second command skips the header row with `NR > 1`.

Rules for portable awk:

- Use only POSIX features. GNU awk (`gawk`) adds `FPAT`, `gensub`, `asort`, and `strftime`. `mawk` does not have them.
- To write to stderr, use `print ... > "/dev/stderr"`.
- Guard a division: `n ? total / n : 0`.
- Put the program in single quotes. A `$1` in double quotes is expanded by the shell first.

## jq

`jq` reads JSON and runs a filter. A filter takes one input value and gives zero or more outputs.

```bash
jq -r '.[] | select(.level == "error") | .id' events.json
```

Read the pipe `|` inside jq as "send each output to the next step". Here: for each element of the array, keep it if the level is `error`, then print its `id`.

Options:

| Option | Effect |
|--------|--------|
| `-r` | Print strings without quotes (raw output). |
| `-c` | One JSON value per line (compact). |
| `-e` | Set the exit code from the last output: 0 for a value that is not `false` or `null`, 1 for `false` or `null`, 4 if no output. |
| `-s` | Read all inputs into one array (slurp). |
| `-n` | Do not read input. Use `null` as input. |
| `--arg name value` | Bind `$name` to a string. |
| `--argjson name JSON` | Bind `$name` to a parsed JSON value. |
| `-R` | Read each input line as a string. |

Exit codes of `jq`: 0 for success, 2 for a usage error or invalid input, 3 for an error in the filter itself.

### Common filters

| Filter | Meaning |
|--------|---------|
| `.a.b`, `.[0]`, `.[]` | A field, an element, all elements. |
| `select(cond)` | Keep the value if `cond` is true. |
| `map(f)` | Apply `f` to each element of an array. |
| `length`, `add`, `unique`, `sort_by(f)`, `max_by(f)` | Count, sum, unique values, sort, find the maximum. |
| `group_by(f)` | Group the elements of an array that have the same `f`. |
| `.x // "none"` | Use `"none"` when `.x` is missing, `null`, or `false`. |
| `[ ... ]`, `{k: v}` | Build an array or an object. |
| `"text \(.id)"` | String interpolation. |
| `@tsv`, `@csv` | Format an array as one TSV or CSV line. |

Pass a value with `--arg`. Do not build a filter with shell variables inside the filter text.

```bash
jq -r --arg u bob '.[] | select(.user == $u) | .ms' events.json
```

The value of `u` is data, not code. A user name with a quote cannot break the filter.

Group and count:

```bash
jq -c 'group_by(.user) | map({user: .[0].user, count: length})[]' events.json
```

`group_by` gives an array of groups. `map` builds one object for each group. The final `[]` prints each object on its own line (with `-c` it is one line).

Table output:

```bash
jq -r '.[] | [.id, .user, .ms] | @tsv' events.json
```

Missing keys and sums:

```bash
jq -r '.[] | "\(.id) \(.tag // "none")"' events.json
jq '[.[].ms] | add' events.json
```

`add` of an empty array is `null`. Use `(add // 0)` when the array can be empty.

For a file with one JSON object on each line (JSON Lines), `jq` runs the filter once for each line. Use `-s` to see all lines as one array.
For a JSON error, `jq` exits with 2 and prints the position of the error on stderr. Test a file with `jq -e . file >/dev/null`.

## CSV caveats

CSV looks simple. It is not. RFC 4180 (an informational RFC) describes the common format: a field that has a comma, a double quote, or a line break is put in double quotes, and a double quote inside a field is written twice.

The file `people.csv` has a field `"Smith, John"`. A naive split on commas cuts it in two:

```bash
awk -F, '{print NF}' people.csv | sort | uniq -c
```

The result shows 3 fields on some lines and 4 on others. `cut -d,` and `awk -F,` have the same problem.

Options when the data can have quotes:

- Use a real parser. The `csv` module of python3 is always there:
  `python3 -c 'import csv, sys; [print(r[1]) for r in list(csv.reader(sys.stdin))[1:]]' <people.csv`
- Use GNU awk with `FPAT` (not portable to `mawk`), or a tool such as `mlr` (Miller) or `csvkit`, when they are installed.
- Ask for TSV or JSON from the source. A tab is rare inside data. Remember that `jq` has `@tsv` and `@csv`.
- Do not use `sed` or `awk` for CSV with line breaks inside fields.

Rule: if you do not know the data, check the field counts first.

## Report scripts

A report script turns a raw file into a fixed summary. These rules make it useful to a program or a model:

- One fact on each line, in a fixed order, with fixed labels (`requests: 12`).
- Messages for a person go to stderr. The data goes to stdout.
- Exit codes: 0 for success, 1 for an unreadable file, 2 for a wrong call or an invalid file. Say what each code means.
- An empty input gives zeros and not an error or a division by zero.
- Bad lines are counted and reported, not hidden and not fatal.

`logreport` reads lines with 6 fields: `ip method path status bytes ms`. Its core is one awk program:

```bash
awk '
  NF != 6 { bad++; next }
  {
    n++
    ips[$1] = 1
    paths[$3]++
    bytes += $5
    if ($4 >= 500) err++
  }
  END { ... }
' "$1"
```

The first rule skips damaged lines and counts them. The `END` block loops over `ips` and `paths`, and it picks the top path. For equal counts, it picks the smaller name, so the result does not depend on the loop order.

`jsonreport` uses one `jq` program with several outputs, separated by commas. A `jq` filter such as `max_by(.ms)` finds the slowest event.

## Coming from another language

- Python: `collections.Counter(words).most_common()` is `sort | uniq -c | sort -rn`. `csv.DictReader` and `json.load` are the safe parsers.
- JavaScript (Node.js): `Object.groupBy` and `Array.prototype.reduce` are `group_by` and `add`.
- SQL: `GROUP BY` with `COUNT(*)` is `sort | uniq -c`. A `jq` `select` is a `WHERE` clause.
- A shell pipeline works on text. A typed language works on objects. Use `jq` when the data is JSON, so that you stay with objects.

## Project tasks

Work in `project/`. Each task is a function in `tasks.sh`. The test runs `bash tasks.sh task_N` in a copy of `fixtures/`.
It compares stdout and the exit code with `tests/expected/N.out`.

1. `task_1`: count the status codes (column 4) of `access.log`, most frequent first.
2. `task_2`: print the unique client IPs, sorted.
3. `task_3`: print the word frequency of `words.txt`, ignoring case.
4. `task_4`: join `names.txt` and `scores.txt` with `paste`. Then join the names with `;`.
5. `task_5`: print the bytes sum for each IP, sorted by IP.
6. `task_6`: print the path and status of each request with status 500 or more.
7. `task_7`: print the average time with one decimal.
8. `task_8`: print the 3 slowest requests.
9. `task_9`: print the total of `price * qty` of `sales.csv`.
10. `task_10`: show the field counts of `people.csv`, then print the names with a real CSV parser.
11. `task_11`: print the ids of the events with level `error`.
12. `task_12`: print the `ms` values of user `bob` with `--arg`.
13. `task_13`: print one compact object for each user with the number of events.
14. `task_14`: print `id`, `user`, and `ms` as TSV.
15. `task_15`: print `ID TAG` and use `none` for a missing tag.
16. `task_16`: print the sum of all `ms` values.
17. `bin/logreport` (TODO(17)): write the log report. The tests `task_17` to `task_20` cover a normal file, a file with a damaged line, an empty file, and a missing file.
18. `bin/jsonreport` (TODO(18)): write the JSON report. The tests `task_21` to `task_24` cover a normal file, an empty array, an invalid file, and a wrong call.

Hints:

- Look at `tests/expected/17.out` and `21.out` for the exact format of the reports.
- For the average, `awk` needs `printf "%.1f\n"`. `print` would show many digits.
- For tasks that group, sort with a second key so that equal values keep a fixed order.
- In `jsonreport`, use `jq -e 'type == "array"'` to test the input before the real program.

## Run the tests

```bash
cd project && make test     # starter: tests fail
cd ../solution && make test # reference: all pass
```

Expected last line in `solution/`: `24 passed, 0 failed`.
In `project/`, the first run ends with `0 passed, 24 failed` and a non-zero exit code.
Run `make clean` when you finish.

## Common mistakes

- Using `uniq` without `sort`. Only neighbors are collapsed.
- Sorting numbers as text (`sort` without `-n`). `10` comes before `9`.
- Writing `-k2` when you mean `-k2,2`.
- Printing an `awk` array in loop order. The order is unspecified. Pipe to `sort`.
- Using double quotes for an awk or jq program. The shell then expands `$1` and `$u`.
- Putting a shell variable inside a jq filter. Use `--arg`.
- Splitting CSV with `cut -d,` when a field can hold a comma.
- Using `gawk` features (`FPAT`, `gensub`) in a script that must run on `mawk`.
- Dividing by zero in a report for an empty file.
- Forgetting that `jq` `add` of an empty array is `null`.

## Going further

- Add the option `--top N` to `logreport`, and print the N most used paths.
- Add the 95th percentile of the time to `logreport`. Use `sort -n` and `awk`.
- Make `jsonreport` accept JSON Lines with `jq -s`.
- Write `logreport` in Python, and compare the length and the speed on a file with a million lines.

## Verification status

- `make test` in `solution/` (bash 5.2, GNU coreutils, mawk 1.3.4, jq 1.7, python3): last line `24 passed, 0 failed`.
- `make test` in `project/`: builds and runs; last line `0 passed, 24 failed`, exit code not 0.
- `diff -r project/tests solution/tests`: no difference.
- NOT RUN: `gawk` (GNU awk). It is not installed on the build machine; `awk` is `mawk`. The text mentions `FPAT` as a GNU feature, and no test uses it.
- NOT RUN: `column`, `mlr`, `csvkit`, and `yq`. They are not installed. No test uses them.
- NOT RUN: the GNU coreutils and GNU awk manuals on www.gnu.org were not reachable on 2026-12-16. The facts come from the POSIX pages and from running the tools.

## Sources

- https://jqlang.org/manual/ - `jq` options `-r`, `-c`, `-e`, `-s`, `-n`, `-R`, `--arg`, `--argjson`; exit codes 0, 2, 3, and with `-e` 0, 1, 4; `select`, `map`, `group_by`, `unique`, `@csv`, `@tsv`, `//`, `add`, `length` (checked 2026-12-16). Only the first 100,000 characters of the page were read.
- https://pubs.opengroup.org/onlinepubs/9799919799/utilities/sort.html - POSIX `sort`: `-k`, `-t`, `-n`, `-r`, `-u`, `-b`, the effect of the locale, the advice to use `LC_ALL=C` (checked 2026-12-16).
- https://pubs.opengroup.org/onlinepubs/9799919799/utilities/awk.html - POSIX `awk`: field splitting, `-F`, `-v`, `NR`, `NF`, arrays, unspecified order of `for (k in array)`, `printf`, number-like string comparison (checked 2026-12-16). Only the first 100,000 characters were read.
- https://www.rfc-editor.org/rfc/rfc4180 - the CSV format: quoting of commas, quotes, and line breaks; doubled quotes; the RFC is Informational (checked 2026-12-16).
- The behavior of `cut`, `tr`, `paste`, and `uniq` is in the POSIX utilities and the GNU coreutils manual (https://www.gnu.org/software/coreutils/manual/). Not reached on 2026-12-16; checked by running the tools (not confirmed against the page).
- The `SIGPIPE` exit code 141 is 128 plus signal 13. This rule is from the POSIX exit status text (https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) and was checked by running bash (not read again in this module).
- The note about `gawk` features (`FPAT`, `gensub`, `asort`, `strftime`) is from the GNU awk manual (https://www.gnu.org/software/gawk/manual/). Not reached on 2026-12-16 (not confirmed).

Content without a source is the author's own design.
