# Detection and response on a host: logs, MITRE ATT&CK and a log detector
> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13 (standard library only); NIST SP 800-61 Rev. 3 (April 2025); MITRE ATT&CK technique pages as listed on attack.mitre.org on 2026-12-16

This module is defensive. The log files in the module are invented text. They use documentation addresses (RFC 5737: `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) and invented user names. The detector reads files only. It does not change a system and it does not connect to a network.

## What you will build
You build `logwatch`, a command-line tool and library. It reads two kinds of log file: an authentication log (the lines that `sshd`, `sudo`, `useradd`, and `usermod` write) and a Linux audit log (the lines of `auditd`).

The tool turns each line into an event. Then four detectors look for attacker behavior: a brute force or password spraying run, a user who is added to an administrator group, a login at an unusual hour, and a command that clears a log. Each finding carries a technique id from MITRE ATT&CK, the lines of evidence, and a severity. The tool prints a JSON or text report and returns an exit code.

## What you will learn
- Decide which events a host must log, and where the logs must go.
- Explain `journald` storage, vacuuming, and Forward Secure Sealing.
- Write simple `auditd` rules for files and system calls, and lock the rule set.
- Explain what eBPF-based runtime detection does, in overview.
- Use MITRE ATT&CK as a map, and say why a technique id helps a team.
- Explain the difference between an indicator and a behavior.
- Explain why log integrity and time synchronization decide if a log is useful.
- Describe the incident response work in NIST SP 800-61 Rev. 3.
- Handle evidence in the right order and keep a record of it.
- Write detectors with thresholds, time windows, and correlation across two log sources.

## Before you start
### Prerequisites (skills)
- You can write Python functions, use regular expressions, and work with `datetime`.
- You can read a Linux log line and find the user, the address, and the time.
- You can run `python3 -m unittest` and read a test failure.
- Recap: Linux services write events to a log. `sshd` is the secure shell server. `sudo` runs one command with the rights of another user, usually root. The audit system (`auditd`) is a part of the kernel that records system calls and file access, with a record number and a time in seconds since 1970 (the Unix epoch).

### Setup
1. Make sure that you have Python 3.13 or newer and GNU Make. No package is needed.
2. Go to the `project/` folder and run the tests. At the start, they fail. This is correct.
```bash
cd project
make test          # last line: N passed, M failed
make clean
```
3. Try the finished tool in `solution/`:
```bash
cd ../solution
make demo          # text report for the fixture logs
python3 -m logwatch --auth fixtures/auth.log --audit fixtures/audit.log
```

## 1. What a host must log
- A log is evidence. You cannot detect or investigate what you did not record.
- A host should record these groups of events:
  - Authentication: logins, failed logins, logouts, and the method and the source address.
  - Privilege use: `sudo` commands, `su`, and changes to users and groups.
  - Process and command execution for administrators.
  - Changes to important files: `/etc/passwd`, `/etc/shadow`, `/etc/sudoers`, SSH keys, and service units.
  - Service and kernel messages: start and stop, crashes, and security module denials.
  - Changes to the logging system itself.
- Log enough to answer four questions: who, what, when, and from where.
- Do not log secrets. A password in a command line or in a log is a leak.
- Send the logs off the host, to a central place, as fast as possible. A log that stays on a hacked host is not trustworthy.
- Set a retention time. Keep the logs for long enough to find a slow attack, and short enough to follow the law about personal data.
- Know the volume. A noisy rule that nobody reads is worse than no rule.

## 2. `journald`
- On a system with `systemd`, `journald` collects messages from services, the kernel, and `syslog` clients. It stores them in a structured binary journal.
- The setting `Storage=` controls where it stores the data:
  - `volatile`: in memory, under `/run/log/journal`. The data is lost at a reboot.
  - `persistent`: on disk, under `/var/log/journal`. This is the default in the default namespace.
  - `auto`: persistent if `/var/log/journal` exists, else volatile.
  - `none`: discard the stored data. Forwarding still works.
- Make the journal persistent on a server. A reboot is also a time when an attacker may clean up.
- `SystemMaxUse=` limits the disk space of the persistent journal. The default is 10 percent of the file system, with a limit of 4 G. Only archived files are deleted, so the real use can be higher for a short time.
- `ForwardToSyslog=` sends the messages to a traditional `syslog` daemon, which can send them to a central server.
- Useful commands:

```bash
journalctl -u sshd -o short-iso --since "-2h"    # ISO 8601 times, last two hours
journalctl --verify                              # check the files for consistency
journalctl --vacuum-time=2weeks                  # delete archived files older than two weeks
```

- `--vacuum-size=`, `--vacuum-time=`, and `--vacuum-files=` delete archived journal files. With `--rotate`, the active files are archived first, so a vacuum can delete all current data. For this reason, `journalctl --vacuum-time=1s` by a user is a signal of log clearing. The detector in this module looks for it.
- Forward Secure Sealing (FSS) protects the journal files from unnoticed change. You create keys with `journalctl --setup-keys`. The sealing key stays on the host. Keep the verification key somewhere else. `journalctl --verify --verify-key=...` checks the authenticity.
- FSS finds a change after the fact. An attacker with root can still delete the journal. Remote logging is the stronger control.
- The output mode `-o short-iso` gives timestamps in the RFC 3339 profile of ISO 8601. Use it when you write a parser.

## 3. `auditd`
- The Linux audit system records events from the kernel. A rule decides what to record. `auditctl` loads rules and shows the state.
- Watch rule: watch a file or a folder for read, write, execute, or attribute change.

```text
auditctl -w /etc/sudoers -p wa -k sudoers_change
auditctl -w /etc/ssh/sshd_config -p wa -k sshd_config
```

- `-p` uses the letters `r`, `w`, `x`, and `a`. `-k` adds a short label (a key) that you use to search: `ausearch -k sudoers_change`.
- The man page says that watch rules are deprecated because of the cost in performance. It prefers system call rules. The two forms are equivalent in effect.
- System call rule: for example, record a failed `openat` call.

```text
auditctl -a always,exit -F arch=b64 -S openat -F success=0 -k failed_open
```

- On a 64-bit system, set `arch` explicitly. If you do not, the rule can apply to both the 32-bit and the 64-bit system calls.
- The kernel checks the rules in order. The first match decides. Put the rules that drop noise near the top.
- Lock the rules with `-e 2` as the last line of the rules file. After that, the kernel denies and audits each change. Only a reboot unlocks the rules. An attacker cannot turn auditing off without a reboot.

```text
-w /etc/sudoers -p wa -k sudoers_change
-w /etc/passwd  -p wa -k identity
-w /etc/shadow  -p wa -k identity
-e 2
```

- An audit record has a type (`USER_CMD`, `USER_MGMT`, `ADD_USER`, and so on) and a header `msg=audit(<epoch>:<serial>)`. The fields that follow are `key=value` pairs. A quoted value can contain spaces.
- The login user ID (`auid`) stays the same after `sudo` or `su`. It names the person who logged in. Use it in a case.
- Check your distribution for the rule sets that it provides. Start from a published rule set, then remove the rules that make too much noise.

## 4. Reading authentication logs
The fixtures use these line forms. The first field is an ISO 8601 time with an offset.

```text
2026-12-11T02:14:07+00:00 web01 sshd[2500]: Failed password for root from 203.0.113.50 port 41000 ssh2
2026-12-11T02:14:43+00:00 web01 sshd[2506]: Failed password for invalid user admin from 203.0.113.50 port 41006 ssh2
2026-12-10T09:12:44+00:00 web01 sshd[2301]: Accepted publickey for alice from 192.0.2.10 port 50122 ssh2
2026-12-12T16:05:12+00:00 web01 usermod[2811]: add 'erin' to group 'sudo'
2026-12-12T16:20:30+00:00 web01 sudo: dave : TTY=pts/1 ; PWD=/home/dave ; USER=root ; COMMAND=/usr/bin/journalctl --vacuum-time=1s
```

- "invalid user" means that the account name does not exist on the host. Many invalid names from one address is a sign of guessing.
- One failed login is normal. A person mistypes a password. Count the failures over time.
- Log parsing is fragile. A format changes with the software version. Write the parser to skip a line that it does not know, and do not stop. Add a counter for skipped lines in a production tool.
- A user name in a log line is data from an attacker. A name can contain spaces, quotes, or control characters. Never use it in a shell command or in a SQL query without a safe method. Print it in a safe form.

## 5. Runtime detection with eBPF (overview)
- eBPF lets a small program run inside the Linux kernel. The program runs when an event happens at a hook point, for example a system call, a kernel function, a tracepoint, or a network event.
- The kernel runs a verifier before it attaches a program. The verifier checks that the loader has the right privilege, that the program ends, and that the memory access stays in bounds. The eBPF site says that the verifier is a safety check. It is not a tool that checks what a program does.
- eBPF is a good base for security tools. It gives data from the kernel at a low cost, and it needs no change of the kernel source or a kernel module.
- Falco is an example. It is an open-source runtime security tool and a graduated CNCF project. It reads system calls, evaluates rules (written in YAML), and sends alerts to standard output, a file, `syslog`, a program, or an HTTP endpoint. Its default driver is the modern eBPF probe.
- Typical Falco rules find: a shell in a container, a write to a sensitive directory under `/etc`, a privileged container, and an unexpected outbound connection.
- Cost and risk: a runtime sensor needs privilege on the node. It is a high-value target. Update it, restrict who can change the rules, and watch its health.
- This module does not load eBPF programs. The detector in the project works on text logs, with the same logic that a rule engine uses.

## 6. MITRE ATT&CK as a map
- MITRE ATT&CK is a knowledge base of attacker behavior. It has tactics (the goal, for example Credential Access), techniques (how), and sub-techniques (a more specific way). An id looks like `T1110` or `T1110.001`.
- ATT&CK is a map. It is not a checklist and it is not a list of attacks that will happen to you.
- A shared id helps a team in three ways. A detection rule links to a technique. A coverage review shows which techniques have a rule and which do not. A report links to the public page, which names data sources and mitigations.
- The techniques in this module:

| Id | Name | Tactic (as listed) | Detector |
|----|------|--------------------|----------|
| `T1110.001` | Brute Force: Password Guessing | Credential Access | `brute_force`, one or two user names |
| `T1110.003` | Brute Force: Password Spraying | Credential Access | `brute_force`, three or more user names |
| `T1078` | Valid Accounts | Stealth, Persistence, Privilege Escalation, Initial Access | `odd_hour_login` |
| `T1098` | Account Manipulation | Persistence, Privilege Escalation | `new_sudo_user`, existing account |
| `T1136.001` | Create Account: Local Account | Persistence | `new_sudo_user`, account created in the logs |
| `T1070.002` | Indicator Removal: Clear Linux or Mac System Logs | Defense evasion | `log_cleared` |

- ATT&CK changes. The page for `T1078` lists "Stealth" as one of its tactics in the current release. A search on 2026-12-16 also showed a page `T1685.006` named "Disable or Modify Tools: Clear Linux or Mac System Logs". The relation between `T1685.006` and `T1070.002` is not confirmed. Record the ATT&CK version in your reports, and update the table in `logwatch/attack.py` when you move to a new release.
- A technique id on a finding does not prove an attack. It names the behavior that the rule saw.

## 7. Indicators and behavior
- An indicator is a fact about one attack: an address, a file hash, a domain name. It is easy to match. An attacker changes it at low cost.
- A behavior is what the attacker must do to reach a goal: guess many passwords, add an account to an administrator group, delete a log. The attacker can change tools, but the goal needs the same kind of step.
- Use both. Indicators give fast matches for known bad things. Behavior rules find the new and the unknown.
- The fixture shows the difference. The address `203.0.113.50` is an indicator. Six failures in 36 seconds for the account `root` is a behavior.
- Behavior rules need tuning. A threshold, a window, and an allow list are a trade-off between missed attacks and false alarms.

## 8. Writing a detector
- Parse first. Turn text into typed events: time, host, source, kind, line number, and fields. Detectors then work on events, not on text.
- A detector is a function from a list of events to a list of findings. It has no hidden state, so it is easy to test.
- Brute force: group the failures by source address. Slide a window over the sorted times. A group is a finding when the window holds at least the threshold number of failures. Count the distinct user names. Three or more names is spraying.
- Correlate. A login from the same address after the failures raises the severity. This is the point where the attacker may have succeeded.
- New sudo user: look for a member added to `sudo`, `wheel`, or `admin`. If the logs show that the account was created at the same time, it is a new account (`T1136.001`). If not, it is a change to an existing account (`T1098`).
- Two sources often report the same event. The `usermod` line in the auth log and the `USER_MGMT` record in the audit log are one fact. Merge them in one finding with both lines as evidence.
- Unusual hour: compare the hour in the timestamp with the working hours. The hour uses the offset in the timestamp itself. Know which time zone a log uses. A better rule uses a per-user profile, but it needs history.
- Log cleared: match the command text. The patterns are `journalctl --vacuum-...`, `truncate`, `shred`, or `rm` on a path in `/var/log/`, and a redirect that empties a log file.
- A finding needs evidence: the source and the line number. A reader must be able to go from the finding to the log line.
- Severity is a judgment. Here: a log cleared is `critical`, a new sudo user is `high`, a brute force run that ends in a login is `high`, a brute force run alone is `medium`, an odd-hour login is `medium`.
- Test the quiet cases too. A detector that cannot stay quiet on normal activity will be switched off.

## 9. Log integrity
- Attackers delete or change logs to hide their steps. Plan for this.
- Controls, from weak to strong:
  1. File permissions: only root writes the log, and only a small group reads it.
  2. Rotation and retention rules that a normal user cannot change.
  3. Forward Secure Sealing for the journal, and file hashes for archives.
  4. Locked `auditd` rules (`-e 2`).
  5. Remote logging to a collector that the host cannot write to in a way that changes old data. Use TLS for the transport.
  6. Write-once storage for long-term archives.
- Log the logging system. An event such as `auditd` stopped, `journald` restarted, or a log file smaller than before is a signal.
- A gap in time is also a signal. A host that is quiet for an hour, when it is normally busy, is a case to check.
- Keep the access to logs under control. Logs hold user names, addresses, and sometimes personal data.

## 10. Time synchronization
- Every correlation uses time. If two hosts disagree by minutes, you cannot order the events of one attack.
- Run a time service on every host (for example `chrony` or `systemd-timesyncd`) and point it to trusted sources.
- Network Time Security (NTS) is defined in RFC 8915 (September 2020). It uses TLS to set up keys, then it authenticates the NTP packets. An attacker on the path cannot move your clock without detection.
- Store and exchange times in UTC with an explicit offset, for example `2026-12-11T02:14:07+00:00`. A time without a zone is a bug.
- When you collect evidence, write down if a clock was wrong and by how much (RFC 3227 says to record whether the time is UTC or local).
- The audit log uses epoch seconds. The detector converts them to a timezone-aware `datetime`.

## 11. Incident response: NIST SP 800-61 Rev. 3
- NIST published SP 800-61 Rev. 3 in April 2025. It replaces Rev. 2 (2012). The title is "Incident Response Recommendations and Considerations for Cybersecurity Risk Management: A CSF 2.0 Community Profile".
- The new edition ties incident response to the six functions of the NIST Cybersecurity Framework (CSF) 2.0: Govern, Identify, Protect, Detect, Respond, and Recover.
- Govern, Identify, and Protect are the preparation work. They also support many other risk goals. Detect, Respond, and Recover are the incident response work itself.
- Lessons from each incident go back to all functions as improvements. Rev. 2 used four phases (preparation; detection and analysis; containment, eradication, and recovery; post-incident activity). Rev. 3 does not use that structure.
- What this means for a developer or an engineer on call:
  - Before: have logging, time synchronization, contact lists, and a way to isolate a host. Practice with a simple exercise.
  - Detect: alerts such as the ones in this module, with an owner and a runbook.
  - Respond: decide the scope, contain the damage, collect evidence, and communicate. Contain in a way that keeps evidence.
  - Recover: rebuild from a known good source, rotate credentials, and watch for return.
  - Improve: write a short review that does not blame a person. Change the rules, the training, or the design.
- Example for the fixture finding `log_cleared` by `dave`: the same user logged in from `198.51.100.77` after a spraying run. Isolate the host, keep a copy of the logs from the central collector, and rotate the credentials of the account.

## 12. Evidence handling
- RFC 3227 (BCP 55, February 2002) is the classic guide for evidence collection. NIST SP 800-86 (August 2006) adds forensic techniques for incident response.
- Collect the most volatile data first. The RFC order: registers and cache; routing table, ARP cache, process table, kernel statistics, and memory; temporary file systems; disk; remote logging and monitoring data; physical configuration and network topology; archival media.
- Collect before you analyze. Work on a copy. Keep the original read-only.
- Do not rely on programs on the host. They can be replaced. Use trusted tools from read-only media.
- Do not shut down the host before you collect memory and the process list. Do not disconnect the network without a plan.
- Keep a dated record: what you did, when, and who did it. Write if the time is UTC. Record every hand-over of evidence (chain of custody).
- Make a hash of each evidence file and write it in the record.
- Check with your legal and privacy teams before you collect data about people. The detector in this module handles user names and addresses.

## 13. Standards map

| Item id | Item name | Where this module covers it |
|---------|-----------|-----------------------------|
| NIST SP 800-61 Rev. 3 | Incident response as a CSF 2.0 community profile | Section 11 |
| NIST SP 800-86 | Integrating forensic techniques into incident response | Section 12 |
| RFC 3227 (BCP 55) | Guidelines for evidence collection and archiving | Sections 10 and 12 |
| RFC 8915 | Network Time Security for NTP | Section 10 |
| RFC 5737 | Documentation address blocks | Fixtures (introduction) |
| MITRE ATT&CK | `T1110.001`, `T1110.003`, `T1078`, `T1098`, `T1136.001`, `T1070.002` | Sections 6 and 8; `logwatch/attack.py` |
| CIS Benchmarks (Linux), logging and auditing sections | Audit rules, journald settings | Sections 2, 3, and 9 (the benchmark text was not read) |
| OWASP Top 10:2025, security logging and alerting failures | Logging and alerting | Sections 1 and 9 (not read in this edition) |
| NIST SP 800-190 | Container host logging (runtime) | Section 5, in part |

## Project tasks
Open `project/`. Each `TODO(n)` matches the task `n`.
1. `TODO(1)`, `logwatch/parsers.py`: write `parse_auth_line(line, line_no)`. Use `AUTH_LINE` to split the line. Return an `Event` with kind `ssh_failed`, `ssh_accepted`, `command`, `group_add`, or `user_added`. Return `None` for any other line and for a bad timestamp.
2. `TODO(2)`: write `parse_audit_line(line, line_no)`. Read the type, the epoch seconds, and the `key=value` fields (a quoted value can hold spaces). Return `command` for `USER_CMD`, `group_add` for `USER_MGMT` with `op=add-user-to-group`, and `user_added` for `ADD_USER`. The time is timezone-aware UTC.
3. `TODO(3)`, `logwatch/detectors.py`: write `detect_brute_force`. Group the failures by address. Find the largest group of failures that fit in `config.window_seconds`. The group needs `config.failed_threshold` failures. Use `T1110.003` for `config.spray_users` or more distinct names, else `T1110.001`. The severity is `high` if an accepted login from the same address follows (within the window after the last failure), else `medium`.
4. `TODO(4)`: write `detect_new_sudo_user` and `detect_log_cleared`. Merge the same (user, group) from the two logs in one finding. Group the clearing commands by user. Severities: `high` and `critical`.
5. `TODO(5)`: write `detect_odd_hour_login`. Use the hour of the event time. Working hours start at `work_start_hour` and end before `work_end_hour`.
6. `TODO(6)`: write `attack_entry` (`logwatch/attack.py`) and `build_report` and `exit_code` (`logwatch/report.py`). Each finding in the report gets an `attack` entry. Count the findings by rule and by technique.

Rules for the work:
- Read the tests first. The test names state the behavior.
- Do not change the files in `tests/` or `fixtures/`.
- Run `make demo` at the end and read the report as an analyst would.

## Run the tests
```bash
make test
```
- The last line has the form `N passed, M failed`.
- In `project/`, at the start, you see `8 passed, 51 failed`.
- In `solution/`, you see `59 passed, 0 failed`.
- `make demo` prints a text report. It exits with a failure code because the fixtures hold findings. This is expected.
- `make clean` removes the `__pycache__` folders.

## Common mistakes
- Logging only on the host. An attacker with root edits the file.
- Parsing in the detector. Parse once and give typed events to the rules.
- A fixed number of failures with no time window. Ten failures in a month are not an attack.
- Mixing time zones. Convert to an aware `datetime` and compare these.
- Counting the same fact twice because two logs show it.
- A rule that matches `rm` in any word. Use word boundaries and a path.
- Using the user name from a log in a shell command.
- Turning on every audit rule at once. The noise hides the signal.
- Treating a technique id as proof of an attack.
- Collecting evidence on the host with the host tools, and shutting the host down first.

## Going further
- Add a rule for `su` and for `sudo` authentication failures.
- Add a per-user profile of login hours, built from the first days of logs.
- Add a rule for a gap in the logs (no events for a long time on a busy host).
- Read a real `auditd` rule set from your distribution and write the matching parser records.
- Add output in a common alert format and send it to a collector.
- Try `journalctl -o short-iso` and `journalctl --verify` on a test machine.
- Read the NIST SP 800-61 Rev. 3 document and write a one-page runbook for each finding in the report.

## Verification status
- `make test` in `solution/`: `59 passed, 0 failed`.
- `make test` in `project/`: `8 passed, 51 failed` (the starter fails on purpose).
- `diff -r project/tests solution/tests` and `diff -r project/fixtures solution/fixtures`: no difference.
- NOT RUN: the `auditctl` and `journalctl` commands in sections 2 and 3. They need `auditd` or `systemd` and root. The text follows the man pages.
- NOT RUN: eBPF programs and Falco. The section is an overview.
- The fixture logs are invented. The formats follow common `sshd`, `sudo`, and `auditd` output, but a real system can differ.

## Sources
- https://csrc.nist.gov/pubs/sp/800/61/r3/final - SP 800-61 Rev. 3, April 2025, final, supersedes Rev. 2, CSF 2.0 community profile (checked 2026-12-16).
- https://csrc.nist.gov/news/2025/nist-revises-sp-800-61 - search summary: the six CSF 2.0 functions play a role; Detect, Respond, and Recover are the incident response layer; improvement feeds all functions. The page itself was not read; the full document text was not read: partly not confirmed (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc3227 - RFC 3227: order of volatility, collection principles, chain of custody (checked 2026-12-16).
- https://csrc.nist.gov/pubs/sp/800/86/final - NIST SP 800-86, August 2006, final (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc8915 - RFC 8915, Network Time Security for NTP, September 2020 (checked 2026-12-16).
- https://www.freedesktop.org/software/systemd/man/latest/journald.conf.html - `Storage=`, `Seal=`, `SystemMaxUse=`, `ForwardToSyslog=` (checked 2026-12-16).
- https://www.freedesktop.org/software/systemd/man/latest/journalctl.html - `--vacuum-*`, `--verify`, `--rotate`, `--setup-keys`, `-o short-iso`, `--since` (checked 2026-12-16).
- https://man7.org/linux/man-pages/man8/auditctl.8.html - watch rules, system call rules, keys, rule order, `-e 2` (checked 2026-12-16).
- https://ebpf.io/what-is-ebpf/ - what eBPF is, hooks, verifier, security use cases (checked 2026-12-16).
- https://falco.org/docs/ - what Falco is, rules, outputs, default driver, CNCF graduated (checked 2026-12-16).
- https://attack.mitre.org/techniques/T1110/001/ - `T1110.001` name and tactic; sub-techniques `T1110.001` to `T1110.004` (checked 2026-12-16).
- https://attack.mitre.org/techniques/T1136/001/ - `T1136.001` Create Account: Local Account, Persistence (checked 2026-12-16).
- https://attack.mitre.org/techniques/T1098/ - `T1098` Account Manipulation, Persistence and Privilege Escalation (checked 2026-12-16).
- https://attack.mitre.org/techniques/T1078/ - `T1078` Valid Accounts and its tactics list (checked 2026-12-16).
- https://attack.mitre.org/techniques/T1070/002 - the name `T1070.002` comes from a web search result; the page content did not load in this edition. The `T1685.006` relation is not confirmed (checked 2026-12-16).
- https://attack.mitre.org/techniques/T1548/003/ - `T1548.003` Sudo and Sudo Caching, Privilege Escalation; read for context, not used by a detector (checked 2026-12-16).
- `T1110.003` (Password Spraying): the name is listed on the `T1110` sub-technique list of the `T1110.001` page; the page of `T1110.003` itself was not read.
- The CIS Benchmark text and the OWASP Top 10:2025 page were not read for this edition.

Content without a source is the author's own design.
