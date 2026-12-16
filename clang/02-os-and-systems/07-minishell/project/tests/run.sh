#!/bin/sh
passed=0
failed=0
work=$(mktemp -d)
shell=$(pwd)/minishell
cd "$work" || exit 1

# run <label> <expected stdout> <input>
run() {
    actual=$(printf '%s\n' "$3" | timeout 20 "$shell" 2>/dev/null)
    if [ "$actual" = "$2" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1" >&2
        echo "  expected: $2" >&2
        echo "  actual:   $actual" >&2
    fi
}

expect_status() {
    printf '%s\n' "$3" | timeout 20 "$shell" > /dev/null 2>&1
    rc=$?
    if [ "$rc" -eq "$2" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1 (status $rc, expected $2)" >&2
    fi
}

run "simple command" "hello" "echo hello"
run "extra blanks" "a b c" "echo a    b	c"
run "blank and empty lines" "ok" "

echo ok
   "
run "pipe" "HELLO" "echo hello | tr a-z A-Z"
run "pipe without spaces" "HELLO" "echo hello|tr a-z A-Z"
run "three stages" "a
b" "printf 'b\\na\\nc\\n' | sort | head -n 2"
run "redirect out and in" "data" "echo data > f.txt
cat < f.txt"
run "append" "one
two" "echo one > g.txt
echo two >> g.txt
cat g.txt"
run "truncate" "short" "echo a long first line > h.txt
echo short > h.txt
cat h.txt"
run "redirect without spaces" "x" "echo x>i.txt
cat<i.txt"
run "redirect in a pipeline" "3" "printf 'a\\nb\\nc\\n' > j.txt
wc -l < j.txt"
run "quotes keep operators" "a | b c > d" "echo \"a | b\" 'c > d'"
run "quotes keep spaces" "[  two  spaces ]" "echo '[  two  spaces ]'"
run "cd and pwd" "/usr" "cd /usr
pwd"
actual=$(printf 'cd /usr\ncd\npwd\n' | HOME=/tmp timeout 20 "$shell" 2>/dev/null)
if [ "$actual" = "/tmp" ]; then
    passed=$((passed + 1))
else
    failed=$((failed + 1))
    echo "FAIL: cd without argument uses HOME (got $actual)" >&2
fi
run "cd failure keeps the shell alive" "after" "cd /no/such/directory
echo after"
run "unknown command keeps the shell alive" "after" "no-such-command-xyz
echo after"
run "syntax error keeps the shell alive" "after" "echo a | | wc
echo after"
run "unterminated quote keeps the shell alive" "after" "echo 'oops
echo after"
run "missing redirect file keeps the shell alive" "after" "cat < /no/such/file
echo after"
run "long pipeline output" "50000" "seq 1 50000 | wc -l"

fds_outside=$(ls -1 /proc/self/fd | wc -l)
run "no descriptors leak into children" "$fds_outside" "ls -1 /proc/self/fd | wc -l"

expect_status "end of input gives the last status 0" 0 "true"
expect_status "end of input gives the last status 1" 1 "false"
expect_status "unknown command gives 127" 127 "no-such-command-xyz"
expect_status "exit uses the last status" 3 "sh -c 'exit 3'
exit"
expect_status "exit with a number" 5 "exit 5"
expect_status "killed command gives 128 plus the signal" 143 "sh -c 'kill -TERM \$\$'"
expect_status "syntax error gives 2" 2 "echo a |"
expect_status "exit stops the script" 0 "exit 0
false"

( sleep 0.4; echo "echo alive" ) | "$shell" > sigint.out 2>/dev/null &
pid=$!
( sleep 10; kill -KILL "$pid" 2>/dev/null ) &
watchdog=$!
sleep 0.1
kill -INT "$pid" 2>/dev/null
wait "$pid"
kill "$watchdog" 2>/dev/null
if grep -q '^alive$' sigint.out; then
    passed=$((passed + 1))
else
    failed=$((failed + 1))
    echo "FAIL: the shell survives SIGINT" >&2
fi

( echo "sleep 30"; echo "echo unreachable"; sleep 1 ) | "$shell" > sleep.out 2>/dev/null &
pid=$!
( sleep 10; kill -KILL "$pid" 2>/dev/null; pkill -x sleep ) &
watchdog=$!
sleep 0.4
pkill -INT -P "$pid" -x sleep 2>/dev/null
wait "$pid"
kill "$watchdog" 2>/dev/null
if grep -q '^unreachable$' sleep.out; then
    passed=$((passed + 1))
else
    failed=$((failed + 1))
    echo "FAIL: SIGINT stops the child and the shell goes on" >&2
fi

cd / || exit 1
rm -r "$work"
echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
