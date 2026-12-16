# Processes and jobs: start, wait for, and stop what you started

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** bash 5.2, GNU coreutils, procps, iproute2 (`ss`), python3 3.13

## What you will build

You will build four small scripts that manage a local web server as a background process.
`start_server.sh` starts a server and records its process ID (PID) and its port.
`wait_port.sh` waits until the port accepts connections.
`stop_pid.sh` stops the process by PID and escalates from `TERM` to `KILL` if needed.
`with_server.sh` runs one command while the server is up, and always stops the server at the end.
You also solve 8 short tasks on jobs, signals, and process groups.

## What you will learn

- Start a command in the background and keep its PID.
- Read the exit status of a background job with `wait`.
- Send the right signal, and know when to escalate.
- Make a command time out, and make sure that it really ends.
- Wait for a network port with a loop, and not with a fixed `sleep`.
- Send the output of a background job to a log file.
- Stop only the processes that you started.

## Before you start

You need these skills:

- You can run a shell command and read `$?`.
- You can write a `while` or `for` loop in bash.
- You know that a process has an ID and a parent.

Setup:

1. Open a terminal in the module folder and run `cd project`.
2. Make sure that `bash`, `python3`, `curl`, `ss`, `timeout`, `setsid`, and `make` exist.
3. Run `make test`. All 13 tests fail at the start.
4. Edit `tasks.sh` and the scripts in `bin/`. Replace each `TODO(n)` with working code.
5. Run `make test` until the last line says `13 passed, 0 failed`.

The tests start servers on `127.0.0.1` with port 0, so the kernel picks a free port.
Each test runs in a temporary folder and stops the processes that it started.
Do not run `pkill` by name while you work on this module.

## Why a process manager matters for agents

A coding agent often starts a dev server, a test watcher, or a database, and then runs other commands against it.
An agent harness (the program that runs the model and its tools) usually runs each command in a new non-interactive shell.
Three facts follow from this.
(This is the general pattern. A specific product can differ. Not confirmed for any named product.)

1. A command that never ends blocks the call. Start a long-running program in the background.
2. A background program must not depend on the shell that started it. It can lose its terminal or get a `SIGHUP`.
3. The agent must stop its own processes. A forgotten server keeps a port and uses memory.

The rule for this module is: stop only what you started, and identify it by PID.

## Processes, PIDs, and groups

Each process has a PID, a parent PID (PPID), and a process group ID (PGID).
A process group is a set of processes that receive a signal together.
A session is a set of process groups. It belongs to one terminal, or to no terminal.

```bash
ps -o pid,ppid,pgid,sid,stat,cmd -p $$
```

The special variable `$$` is the PID of the current shell.
`$!` is the PID of the last background job that the shell started.
`$?` is the exit status of the last foreground command.

Use `ps -o pgid= -p <pid>` to print one value without a header.
Use `pgrep -P <pid>` to list the children of a process.

## Background jobs: &, $!, and wait

The `&` operator starts a command in the background.
The shell goes on with the next line at once.

```bash
sleep 30 &
pid=$!
kill -0 "$pid" && echo alive
kill "$pid"
wait "$pid"
echo "wait status: $?"
```

```text
alive
wait status: 143
```

`kill -0 <pid>` sends no signal. It only checks that the process exists and that you may signal it.
`wait <pid>` blocks until the process ends. It returns the exit status of that process.
A process that a signal ends has the status 128 plus the signal number: `TERM` is 15, so the status is 143.
`wait` without arguments waits for all background children of the shell.

Under `set -e`, a failing `wait` ends the script.
Capture the status with an `||` clause:

```bash
code=0
wait "$pid" || code=$?
```

A shell can only `wait` for its own children.
For a process from another shell, poll with `kill -0` in a loop.

### Keep a PID, never a name

```bash
sleep 301 &
first=$!
sleep 302 &
second=$!
kill "$first"
```

Only the first process ends. The second one stays alive.
`pkill sleep` would end both. It would also end every other `sleep` process that you may signal, and those processes belong to other programs.
`pgrep` and `pkill` match patterns in names and command lines. A pattern can match more than you expect, and it can match the `pgrep` call itself.
Use them to discover a PID. Use `kill <pid>` to act.
Better: save `$!` when you start the process, and write it to a file such as `server.pid`.

## Signals

A signal is a small message that the kernel delivers to a process.

| Signal | Number | Default action | Can the program catch it? |
| --- | --- | --- | --- |
| `HUP` | 1 | End | Yes |
| `INT` | 2 | End | Yes |
| `TERM` | 15 | End | Yes |
| `KILL` | 9 | End at once | No |

`kill <pid>` sends `TERM`.
A program can catch `TERM` to close files and remove temporary data.
The program can also ignore `TERM`. `KILL` cannot be caught, blocked, or ignored.

Use this order:

1. Send `TERM`. Wait a short time.
2. If the process is still alive, send `KILL`.

Use `KILL` as the last step. The process gets no chance to clean up, and it can leave lock files and temporary folders.

A shell script can catch a signal with `trap`:

```bash
trap 'echo cleanup > cleanup.txt; exit 0' TERM
```

The test fixture `graceful.sh` uses this trap.
The fixture `ignore_term.sh` uses `trap '' TERM`, which ignores the signal.
A script that is a child of your shell receives a signal only after the current foreground command ends.
Use short sleeps in a loop (`sleep 0.1`) so the trap runs soon.

## Timeouts

`timeout <seconds> <command>` runs the command and sends `TERM` after the time limit.
The exit status is 124 when the time limit ended the command.

```bash
timeout 5 make test
```

A command can ignore `TERM`. Add `-k <seconds>` (`--kill-after`) to send `KILL` later:

```bash
code=0
timeout -k 1 1 bash ignore_term.sh || code=$?
echo "exit: $code"
```

```text
exit: 137
```

The status 137 is 128 plus 9. It shows that `KILL` ended the command.
Without `-k`, a process that ignores `TERM` runs for ever.
Add `--foreground` only when the command must read from the terminal.

## Detach a job: nohup and setsid

A job in the background still belongs to the process group and the session of its shell.
When the terminal closes, the kernel can send `SIGHUP` to the group.

- `nohup <command>` makes the command ignore `SIGHUP`. It also redirects output to `nohup.out` if the output is a terminal.
- `setsid <command>` starts the command in a new session and a new process group. The PID of the command is the group ID.

```bash
setsid nohup python3 -u -m http.server 0 --bind 127.0.0.1 --directory site \
  >server.log 2>&1 </dev/null &
echo "$!" > server.pid
```

Redirect all three streams: stdout, stderr, and stdin.
If a background program keeps a stream of the caller open, the caller can hang when it waits for the end of the output.
The option `-u` makes Python write without a buffer.
Without `-u`, the line "Serving HTTP" can stay in a buffer for a long time when the output goes to a file.

Because `setsid` gives the process its own group, you can stop the whole tree with one command:

```bash
kill -TERM -- "-$leader"
```

The minus sign before the number means "the process group with this ID".
Use it when a program starts children, for example a dev server that starts a compiler.
`kill <pid>` of the leader alone leaves the children running in some programs.

## Logs go to files

A background process has no screen that you can read.
Send its output to a file, and read the file later.

```bash
nohup bash -c 'echo out-line; echo err-line >&2' >job.log 2>&1 &
wait "$!"
wc -l < job.log
```

`>job.log 2>&1` sends stdout to the file, then sends stderr to the same place.
The order matters. `2>&1 >job.log` would send stderr to the old stdout.
Use `tail -n 20 job.log` to read the end of a log.
Avoid `tail -f` in an agent, because it never ends. Use `timeout 5 tail -f job.log` if you must.

## Wait for a port

A server needs some time to start. A fixed `sleep 2` is too long on a fast machine and too short on a slow one.
Poll instead. The bash feature `/dev/tcp/<host>/<port>` opens a TCP connection:

```bash
deadline=$((SECONDS + 5))
while [ "$SECONDS" -lt "$deadline" ]; do
  if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo ready
    exit 0
  fi
  sleep 0.1
done
echo "timeout waiting for the port" >&2
exit 1
```

`SECONDS` is a bash variable that counts the seconds since the shell started.
The subshell `( ... )` closes file descriptor 3 when it ends.
Always put a limit on a wait loop. A loop without a limit is a hang.

Let the kernel choose the port. Start the server with port 0, and read the port from its first output line:

```bash
sed -n 's/.* port \([0-9][0-9]*\).*/\1/p' server.log | head -n 1
```

This avoids a clash with another program that already uses a fixed port such as 8000.

## Look at ports: ss

`ss` lists sockets. These options are the useful ones:

```bash
ss -ltn                       # listening TCP sockets, numeric ports
ss -ltn "sport = :$port"      # only one port
ss -ltnp                      # add the process (you see only your own without root)
```

`lsof -i :<port>` gives similar information, but `lsof` is not always installed.
This module does not use `lsof`.
To check a port in a script, test the output of `ss` with `grep -q ":$port"`.

After you stop a server, the port closes at once.
Wait a short time before you check, because the kernel needs a moment to close the socket.

## Stop a process: TERM, wait, KILL

```bash
pid=$(cat "$pidfile")
if ! kill -0 "$pid" 2>/dev/null; then
  echo "not running"
  exit 0
fi
kill -TERM "$pid"
for _ in $(seq 1 20); do
  kill -0 "$pid" 2>/dev/null || { echo "stopped (TERM)"; exit 0; }
  sleep 0.1
done
kill -KILL "$pid"
echo "stopped (KILL)"
```

This script has three parts: check, ask politely, and force after a limit.
A PID can be reused by a new process after the old one ends.
Do not use a PID file from an old run. Delete the PID file when you stop the process, or check that the process still has the command that you expect.

## Always clean up: trap EXIT

If the script fails in the middle, the server keeps running.
Use `trap ... EXIT` to stop the server in every case:

```bash
trap '"$here/stop_pid.sh" server.pid >/dev/null' EXIT
```

`with_server.sh` uses this pattern.
It starts the server, waits for the port, exports `PORT`, runs the command that you give, and stops the server.
The exit status of the script is the exit status of your command.

```bash
bin/with_server.sh site bash -c 'curl -sS "http://127.0.0.1:$PORT/hello.txt"'
```

Use single quotes around the `bash -c` text, so that the child shell expands `$PORT` and not the parent shell.

## Coming from another language

Python has `subprocess.Popen` for a background process, `proc.wait()` for the status, and `proc.terminate()` and `proc.kill()` for `TERM` and `KILL`.
Node.js has `child_process.spawn`, `child.kill("SIGTERM")`, and the `exit` event.
The ideas are the same: keep the handle, wait with a limit, and escalate.

## Project tasks

1. Start `sleep 30` in the background. Print `alive`, kill it, print the `wait` status, and print `gone`.
2. Start two sleeps. Kill only the first one by PID. Print which process is alive.
3. Run a job that exits with status 3 in the background. Print the status that `wait` returns.
4. Run `ignore_term.sh` with `timeout -k 1 1`. Print the exit status.
5. Start `graceful.sh`, send `TERM`, and print the content of `cleanup.txt`.
6. Write `bin/start_server.sh`. It must write `server.pid` and `server.port`.
7. Write `bin/wait_port.sh`. It must succeed for an open port and fail with exit status 1 after the limit.
8. Write the `TERM` part of `bin/stop_pid.sh`.
9. Add the `KILL` escalation to `bin/stop_pid.sh`.
10. Use `ss` to print `listening` before and `not listening` after the stop.
11. Run a background job with `nohup`. Send both streams to `job.log`. Print the line count and the sorted lines.
12. Start a script with `setsid`. Show that the leader owns its group, and stop the leader and its child with one `kill` of the group.
13. Write `bin/with_server.sh`. It must stop the server when the command ends.

Each test compares the exact output with a file in `tests/expected/`.

## Run the tests

```bash
cd solution
make test
```

Expected last line: `13 passed, 0 failed`.
The full run takes about 7 seconds.
In `project/`, `make test` prints `0 passed, 13 failed` before you start.
`make clean` removes temporary files.

## Common mistakes

- You use `pkill <name>` and stop a process that you did not start.
- You start a server and run `curl` at once, without a wait for the port.
- You use `sleep 5` as a wait. The wait is wrong on a slow or a fast machine.
- You start a background process and leave stdin, stdout, or stderr open. The caller waits for it.
- You send `KILL` first. The program cannot clean up.
- You forget `trap ... EXIT`. A failed test leaves a server behind.
- You expect Python to print to a file at once. Use `python3 -u`.
- You use a fixed port. Use port 0.

## Going further

- Extend `stop_pid.sh` to check that the process command line still matches before it sends a signal.
- Add a `--group` option to `stop_pid.sh` that signals the whole process group.
- Write `run_with_log.sh` that starts a command in the background, prints the PID, and rotates the log file at 1 MB.
- Read `man 7 signal` and list five more signals with their default actions.

## Verification status

- `make test` in `solution/`: `13 passed, 0 failed` (bash 5.2, python3 3.13.5, run twice).
- `make test` in `project/`: `0 passed, 13 failed`.
- The `tests/` folders of `project/` and `solution/` are identical.
- After the test runs, no `http.server`, `sleep`, or fixture process stayed alive (checked with `pgrep -fa`).
- NOT RUN: `lsof`, `strace`. They are not installed, and no test uses them.
- NOT RUN: Python 3.15. The scripts use only the `http.server` command line of Python 3.13.

## Sources

- https://man7.org/linux/man-pages/man7/signal.7.html - signal numbers, `KILL` cannot be caught or ignored, `TERM` can (checked 2026-12-16).
- https://docs.python.org/3/library/http.server.html - `python -m http.server`, `--bind`, `--directory`, not for production (checked 2026-12-16).
- `timeout --help` on GNU coreutils: exit status 124 for a time-out and 137 for `KILL`, `-k`, `--foreground` (checked 2026-12-16; the manual page https://www.gnu.org/software/coreutils/manual/html_node/timeout-invocation.html was not reachable on 2026-12-16).
- https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html - `wait`, `kill`, `disown` (not confirmed: the page was not reachable on 2026-12-16; the behavior is shown by the tests).
- Exit status 128 plus the signal number: observed in the tests (143 and 137).
- The pattern of agent harnesses (new non-interactive shell for each command) is a general description, not confirmed for any product.

Content without a source is the author's own design.
