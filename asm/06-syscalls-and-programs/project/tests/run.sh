#!/bin/sh
pass=0
fail=0
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
bin=$PWD/mycat

ok() {
    pass=$((pass + 1))
}
bad() {
    fail=$((fail + 1))
    echo "FAIL $1"
}
same() {
    if cmp -s "$2" "$3"; then ok; else bad "$1"; fi
}

printf 'hello\nworld\n' > "$dir/a.txt"
printf 'second file, no newline' > "$dir/b.txt"
: > "$dir/empty.txt"
head -c 200000 /dev/urandom > "$dir/big.bin"
printf 'a\0b\0\0c\377\n' > "$dir/nul.bin"

"$bin" "$dir/a.txt" > "$dir/out1"; st=$?
same "one file" "$dir/a.txt" "$dir/out1"
[ "$st" -eq 0 ] && ok || bad "one file status $st"

"$bin" "$dir/a.txt" "$dir/b.txt" > "$dir/out2"
cat "$dir/a.txt" "$dir/b.txt" > "$dir/want2"
same "two files" "$dir/want2" "$dir/out2"

"$bin" "$dir/empty.txt" > "$dir/out3"; st=$?
same "empty file" "$dir/empty.txt" "$dir/out3"
[ "$st" -eq 0 ] && ok || bad "empty file status $st"

"$bin" "$dir/big.bin" > "$dir/out4"
same "big file (several reads)" "$dir/big.bin" "$dir/out4"

"$bin" "$dir/big.bin" | cat > "$dir/out5"
same "big file through a pipe" "$dir/big.bin" "$dir/out5"

"$bin" "$dir/nul.bin" > "$dir/out6"
same "bytes 0 and 255" "$dir/nul.bin" "$dir/out6"

"$bin" < "$dir/b.txt" > "$dir/out7"
same "standard input" "$dir/b.txt" "$dir/out7"

"$bin" "$dir/missing.txt" > "$dir/out8" 2> "$dir/err8"; st=$?
[ "$st" -eq 1 ] && ok || bad "missing file status $st"
grep -q "mycat: $dir/missing.txt: cannot open" "$dir/err8" && ok || bad "missing file message"
[ ! -s "$dir/out8" ] && ok || bad "missing file stdout is empty"

"$bin" "$dir/missing.txt" "$dir/a.txt" > "$dir/out9" 2> /dev/null; st=$?
same "continue after an error" "$dir/a.txt" "$dir/out9"
[ "$st" -eq 1 ] && ok || bad "continue after an error status $st"

"$bin" "$dir" > /dev/null 2> "$dir/err10"; st=$?
[ "$st" -eq 1 ] && ok || bad "directory status $st"
grep -q "cannot read" "$dir/err10" && ok || bad "directory message"

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
