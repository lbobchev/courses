# Linux host hardening: CIS and STIG baselines, OpenSSH, sysctl, systemd sandboxing and audit
> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13 (standard library only); OpenSSH 10.6p2 notes; systemd 257; Linux 6.18 (WSL2); no root needed

This module is a defensive course for developers and operators. All checks read files. Nothing in the module changes the machine.

## What you will build
You build `hardaudit.py`, an auditor for three configuration files:

- an OpenSSH server file (`sshd_config`)
- a dump of kernel settings (the output of `sysctl -a`, in `key = value` form)
- a systemd service unit

Each rule has an id, a severity, a message, and a fix. The tool prints a JSON report. The exit code is `1` when a finding reaches the severity that you choose with `--fail-on`.

The project starts with three weak fixture files. The last task is to harden the files until the auditor reports nothing. The tests also run `systemd-analyze security --offline` on the hardened unit when this tool is present.

## What you will learn
- Explain what a CIS Benchmark and a DISA STIG are, and how to use them as a baseline.
- Read and write secure OpenSSH server settings, and explain the post-quantum key exchange defaults.
- Read the kernel settings that affect network and local security.
- Use the sandbox directives of a systemd unit, and measure them with `systemd-analyze security`.
- Explain automatic updates, disk encryption, Secure Boot, and audit rules, and their limits.
- Write a small rule engine with ids, severities, and a machine-readable report.

## Before you start
### Prerequisites (skills)
- You can read a Linux configuration file and use `systemctl`, `sysctl`, and `ssh`.
- You can write Python functions with dictionaries, lists, and regular expressions.
- Recap: a baseline is a list of settings that a team agrees to use. An audit compares the real settings with the baseline and lists the differences.

### Setup
1. Make sure that Python 3.13 or newer and GNU Make are installed. The tool `systemd-analyze` is optional.
2. Go to the project folder (`cd project`, or `cd solution` for the finished code).
3. Run the tests:
```bash
make test
make clean
```
4. Run the auditor on the fixtures:
```bash
python3 hardaudit.py --sshd fixtures/sshd_config --sysctl fixtures/sysctl.dump --unit fixtures/demo.service
python3 hardaudit.py --sshd fixtures/sshd_config --fail-on high
```
5. To audit your own host, copy the real files to a temporary folder first. Make a dump with `sysctl -a > /tmp/sysctl.dump` and run `sshd -T > /tmp/sshd_effective` (needs root). The tool reads copies and does not need root.

## 1. Baselines: CIS Benchmarks and DISA STIGs
- A baseline is a written set of secure settings for one product, for example one Linux distribution. You do not invent the list. You start from a published one.
- The Center for Internet Security (CIS) publishes the CIS Benchmarks. They are configuration guides for more than 25 vendor product families (operating systems, cloud providers, network devices, databases). Experts from many organizations write them by consensus. The CIS tool CIS-CAT assesses a system against a benchmark.
- The Defense Information Systems Agency (DISA) publishes Security Technical Implementation Guides (STIGs). A STIG is a configuration standard with security requirements for one product. The United States Department of Defense uses them, and many other teams use them as a strict baseline. DISA publishes them on the site `cyber.mil`.
- A benchmark has many numbered checks. Each check has a rationale, an audit command, and a remediation. The Linux benchmarks differ for each distribution and version. Use the benchmark that matches your system.
- How to use a baseline in a team:
  1. Choose the benchmark for your product and version.
  2. Choose the profile or level. A stricter profile gives more safety and can break more software. (The CIS benchmarks use levels for this purpose. Read the introduction of your benchmark.)
  3. Tailor it. Write down each check that you skip, with the reason and the owner. An exception without a reason is a hole.
  4. Automate the audit. Run it in a build pipeline for images and on a schedule for hosts.
  5. Treat a deviation as a defect (drift), and fix it in the source (the image or the configuration management), not by hand on the host.
- A baseline is the start, not the end. It does not replace patching, monitoring, and a threat model.
- This module teaches the ideas with a small rule set that the course defines. The rule ids (`SSH-001`, `SYS-003`, `UNIT-007`) are the ids of this module. They are not CIS or STIG ids.

## 2. OpenSSH server settings
- The file `/etc/ssh/sshd_config` controls the server. The manual page `sshd_config(5)` is the reference.
- Rules of the file:
  - A keyword has a case-insensitive name. A value follows after a space or an `=`.
  - For each keyword, the first value that the server obtains is used. A later line does not override an earlier line.
  - A `Match` line starts a block that applies only for matching connections. Put the global settings before the first `Match` line.
- Check a file before you restart the service: `sshd -t`. Show the effective settings with `sshd -T`. Both need the host keys, so they need root on most systems.
- The defaults of the manual page (checked on 2026-12-16):

| Keyword | Default | Hardened value |
|---------|---------|----------------|
| `PermitRootLogin` | `prohibit-password` | `no` |
| `PasswordAuthentication` | `yes` | `no` |
| `PubkeyAuthentication` | `yes` | `yes` |
| `PermitEmptyPasswords` | `no` | `no` |
| `MaxAuthTries` | `6` | `3` or `4` |
| `LoginGraceTime` | `120` seconds | `30` to `60` |
| `X11Forwarding` | `no` | `no` |
| `StrictModes` | `yes` | `yes` |
| `ClientAliveInterval` | `0` (no keepalive) | `300` |
| `UsePAM` | `no` | depends on your system |
| `PerSourcePenalties` | on | keep it on |

- The default for `PermitRootLogin` is already `prohibit-password`. A hardened file still sets `no`. The file then states the policy, and a change of the default does not change it.
- Prefer keys over passwords. Set `PasswordAuthentication no`. Use `AllowGroups` or `AllowUsers` to name the accounts that can log in over SSH.
- `PerSourcePenalties` is on by default. The server then adds a penalty to a client address after a failed login, a crash, or a timeout. The manual page lists the default values (for example, 5 seconds for a failed login and a maximum of 10 minutes). Do not turn it off.
- `ClientAliveInterval 300` with `ClientAliveCountMax 2` closes a dead session after about 10 minutes.
- Keep forwarding off where you do not need it. `AllowTcpForwarding` is `yes` by default, so a user with a shell can open tunnels. Set `AllowTcpForwarding no` on a host that does not need it, and use `Match` blocks for the exceptions.
- Hardened file (the fixture of this module):
```text
PermitRootLogin no
PasswordAuthentication no
PermitEmptyPasswords no
X11Forwarding no
MaxAuthTries 3
LoginGraceTime 30
AllowGroups ssh-users
ClientAliveInterval 300
ClientAliveCountMax 2
```

## 3. Cryptography settings and the post-quantum key exchange
- A quantum computer of sufficient size can break the key exchange methods that use elliptic curves. An attacker can record encrypted traffic today and decrypt it later. This is the "store now, decrypt later" risk. A hybrid key exchange protects against it. It combines a classical method with a post-quantum method. The attacker must break both.
- OpenSSH added hybrid methods in steps. This table is from the official release notes (checked 2026-12-16):

| Release | Date | Change |
|---------|------|--------|
| 9.9 | 2024-09-19 | `mlkem768x25519-sha256` (ML-KEM with X25519) added, available by default |
| 10.0 | 2025-04-09 | `mlkem768x25519-sha256` is the default key agreement. DSA signatures removed. Finite-field Diffie-Hellman off by default in the server |
| 10.1 | 2025-10-06 | The client warns when a connection uses a key agreement that is not post-quantum. New client option `WarnWeakCrypto`, on by default |
| 10.6 | 2026-10-06 | `WarnWeakCrypto` added to the server. It logs when a client uses a key agreement that is not post-quantum safe. On by default |
| 10.6p2 | 2026-11-05 | A fix for a password authentication bypass on some Linux systems that use musl libc with PAM off |

- The default list of `KexAlgorithms` in the manual page starts with `sntrup761x25519-sha512` (two spellings), then `mlkem768x25519-sha256`, then `curve25519-sha256`, and then the NIST curves and Diffie-Hellman groups.
- Practical rules:
  - Update OpenSSH. The post-quantum default needs a current version on the client and on the server.
  - Do not write a `KexAlgorithms` line when the defaults are good. A fixed list becomes old. A newer default will not reach your hosts.
  - If policy requires an explicit list, include at least one hybrid method and no SHA-1 method. The auditor reports `SSH-007` for a list without a post-quantum method (medium) and for a SHA-1 method (high).
  - You can edit the default list with a prefix: `+name` adds, `-name` removes, `^name` puts at the head. Adding `+diffie-hellman-group14-sha1` brings back a weak method, and the auditor reports it.
  - Do not allow CBC ciphers (`aes128-cbc`, `3des-cbc`), `arcfour`, or MACs that use MD5 or a 96-bit tag. Prefer `chacha20-poly1305@openssh.com`, AES-GCM, and the `-etm` SHA-2 MACs. This list is the policy of this course.
- The releases 10.4 to 10.6 also add experimental hybrid signature algorithms (ML-DSA with Ed25519). They are new. Do not require them in a policy yet.
- Check what a server negotiates: `ssh -vv host 2>&1 | grep 'kex: algorithm'`.

## 4. Kernel settings with `sysctl`
- The directory `/proc/sys` holds the kernel settings. The tool `sysctl` reads and writes them. A path such as `/proc/sys/net/ipv4/ip_forward` is the key `net.ipv4.ip_forward`.
- Read all values: `sysctl -a`. The dump has the form `key = value`.
- Persistent settings are files in `/etc/sysctl.d/*.conf`. `sysctl --system` loads them. A change with `sysctl -w` is lost at reboot.
- The settings below are from the kernel documentation (checked 2026-12-16). The column "Policy" is the target of this module.

| Key | Meaning of the values | Policy |
|-----|-----------------------|--------|
| `kernel.kptr_restrict` | `0` hashed addresses; `1` zeros for users without `CAP_SYSLOG`; `2` always zeros | at least `1` |
| `kernel.dmesg_restrict` | `1`: reading the kernel log needs `CAP_SYSLOG` | `1` |
| `kernel.randomize_va_space` | `0` off; `1` stack, mmap base, VDSO; `2` also the heap | `2` |
| `kernel.unprivileged_bpf_disabled` | `1` or `2`: no `bpf()` for unprivileged users (`1` cannot be undone until reboot) | at least `1` |
| `kernel.perf_event_paranoid` | Higher is stricter; the default is `2` | at least `2` |
| `fs.protected_symlinks` | `1` limits symlink following in sticky world-writable directories | `1` |
| `fs.protected_hardlinks` | `1` limits hard links to files that a user does not own | `1` |
| `fs.protected_regular` | `1` or `2` limits opening foreign files with `O_CREAT` in sticky directories | at least `1` |
| `fs.suid_dumpable` | `0` no core dump for a process that changed privilege | `0` |
| `net.ipv4.ip_forward` | `1` forwards packets between interfaces | `0` on a host that is not a router |
| `net.ipv4.conf.all.rp_filter` | `1` strict and `2` loose source address check | at least `1` |
| `net.ipv4.conf.all.accept_redirects` | `0` ignores ICMP redirects | `0` |
| `net.ipv4.conf.all.send_redirects` | `0` does not send ICMP redirects | `0` |
| `net.ipv4.conf.all.accept_source_route` | `0` drops source routed packets | `0` |
| `net.ipv4.tcp_syncookies` | `1` sends SYN cookies when the backlog is full | at least `1` |
| `net.ipv4.conf.all.log_martians` | `1` logs packets with impossible addresses | `1` |

- Note on `rp_filter`: the kernel uses the higher of the `all` and the per-interface value. The documentation says that SYN cookies are a fallback for floods. Do not use them to handle normal load.
- Note on `ip_forward`: a container host or a router needs forwarding. The rule in this module is a default. A team can record an exception.
- Some settings can only go up. `kernel.modules_disabled=1` blocks loading of kernel modules until reboot. `kernel.kexec_load_disabled=1` disables `kexec`. Use them on a stable server after boot, with care.
- The rule table of the auditor has one row for each setting: id, key, a test (`==` or `>=`), the expected number, the severity, and a message. A missing key is a finding too. A dump from `sysctl -a` has the key, so a missing key means that the kernel does not have the feature or that the dump is partial.

## 5. systemd service sandboxing
- A systemd unit can restrict a service with many directives. The manual page `systemd.exec(5)` defines them. They use kernel features such as namespaces, capabilities, and seccomp. You need no code in the service.
- The directives that this module checks (values from the manual page, checked 2026-12-16):

| Directive | Value | Effect |
|-----------|-------|--------|
| `User=` or `DynamicUser=yes` | a name, or yes | Runs the service as a non-root user. `DynamicUser` makes a temporary user |
| `NoNewPrivileges=` | yes | The service and its children cannot gain privilege with setuid or file capabilities |
| `ProtectSystem=` | `strict` | Nearly the whole file system is read only. The paths in `ReadWritePaths=` stay writable |
| `ProtectHome=` | yes, `read-only`, `tmpfs` | Hides or protects `/home`, `/root`, `/run/user` |
| `PrivateTmp=` | yes | A private `/tmp` and `/var/tmp` |
| `PrivateDevices=` | yes | A minimal `/dev` without physical devices |
| `ProtectKernelTunables=` | yes | `/proc/sys` and `/sys` are read only |
| `ProtectKernelModules=` | yes | No loading or unloading of kernel modules |
| `ProtectKernelLogs=` | yes | No access to the kernel log buffer |
| `ProtectControlGroups=` | yes | The cgroup tree is read only |
| `CapabilityBoundingSet=` | a short list | An allow list of capabilities. A list that starts with `~` is a deny list |
| `AmbientCapabilities=` | names | Gives a capability to a non-root service |
| `RestrictAddressFamilies=` | `AF_UNIX AF_INET ...` | Limits the socket families |
| `RestrictNamespaces=` | yes, or a list | Blocks creation of namespaces |
| `RestrictSUIDSGID=` | yes | No setuid or setgid bit on new files |
| `RestrictRealtime=` | yes | No real-time scheduling |
| `LockPersonality=` | yes | No change of the execution domain |
| `MemoryDenyWriteExecute=` | yes | No memory that is both writable and executable. Not compatible with JIT compilers |
| `SystemCallFilter=` | `@system-service` | A seccomp allow list for services. Add `~@privileged` to remove more groups |
| `SystemCallArchitectures=` | `native` | Blocks other system call ABIs |
| `UMask=` | `0027` or `0077` | The mask for new files |

- The directive `ReadWritePaths=` lists the paths that stay writable under `ProtectSystem=strict`. Add only the data folder of the service.
- The manual page says that `DynamicUser=` implies stricter settings. Do not depend on that in a policy file. Write the settings that you want.
- An empty assignment resets a list directive. The parser of this module follows that rule. Repeated `SystemCallFilter=` lines add to the list.
- Hardened unit (the fixture of this module, shortened):
```ini
[Service]
User=demo
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
AmbientCapabilities=CAP_NET_BIND_SERVICE
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
SystemCallFilter=@system-service
SystemCallFilter=~@privileged @resources
```
- `systemd-analyze security` measures a unit. It gives each setting an exposure value and sums them to an overall score from 0.0 to 10.0. A high number means little sandboxing. A low number means strong restrictions. The score covers only what systemd itself applies. It does not prove that a service is safe or unsafe.
```bash
systemd-analyze security --offline=true --threshold=20 ./demo.service
```
- With `--offline=true` the tool reads the unit file and does not need a running manager. With `--threshold` the command returns an error when the exposure is above the limit. On the test machine (systemd 257), the hardened fixture gets `1.7` and a bare unit gets `9.4`. The manual page does not explain which scale the threshold uses, so measure on your version before you set a limit in a pipeline.
- Use the tool as a guide for the next directive to add. Do not aim at zero if the service needs a capability.

## 6. Automatic updates
- Most attacks use a known bug that has a fix. The fastest control is a short time between the release of a fix and its installation.
- On Debian and Ubuntu the package `unattended-upgrades` installs updates by itself. The default configuration installs security updates and not new features. The configuration is in `/etc/apt/apt.conf.d/50unattended-upgrades`. Put your own changes in a separate file such as `52unattended-upgrades-local`. The systemd timers `apt-daily.timer` and `apt-daily-upgrade.timer` run the job. Test with `unattended-upgrade -d`.
- Other systems have a similar tool. Examples are `dnf-automatic` and the update services of a cloud image. This course did not check them.
- A kernel update needs a reboot. Plan reboots in a maintenance window, or use a live patch service where you have one.
- For servers, patch an image and replace the instance when you can. A fleet that is built from one image is easier to keep current.
- Keep a record of the result of each run. An update job that fails without notice is worse than no job.

## 7. Disk encryption, Secure Boot and kernel lockdown (overview)
- Disk encryption protects data at rest. If someone steals the disk or the laptop, the data stays unreadable. It does not protect a running system. Malware on a running host reads the data like any other process.
- On Linux the common tool is LUKS with `cryptsetup`. LUKS2 is the default format. `luksFormat` creates the volume and the first key slot. A key slot holds a passphrase or a key file. The tool measures your machine to choose the cost of the key derivation.
- Make a backup of the LUKS header with `luksHeaderBackup` and store it away from the disk. A damaged header means lost data. Store the backup safely, because it can be used with the old passphrase.
- Decide how the volume unlocks at boot. A passphrase is simple. A TPM or a network key server unlock it without a person. Each choice has a risk. Write the choice in the baseline.
- Secure Boot is a feature of UEFI firmware. The firmware starts only boot code with a trusted signature. This blocks a modified boot loader. The module does not cover the key management.
- Kernel lockdown (since Linux 5.4) blocks direct access to kernel memory (`/dev/mem`, `/dev/kcore`, some BPF and kprobes) and requires signed kernel modules. It is a Linux Security Module that you enable with the `lsm=` boot parameter. A distribution often turns it on when Secure Boot is on.
- Together these features protect the chain from the firmware to the kernel. A stolen disk, a rogue boot loader, and a root user that loads a bad module face a barrier at each step.

## 8. Audit rules with `auditd`
- The Linux audit system writes security-relevant events to a log. The tool `auditctl` loads rules. The files are in `/etc/audit/`.
- Two forms of rules:
  - A watch on a file: `-w /etc/shadow -p wa -k identity` (write and attribute change). The manual page marks watches as deprecated because they cost performance.
  - A system call rule: `-a always,exit -F arch=b64 -S openat -F auid>=1000 -k user_opens`.
- The key `-k` labels the rule. Use it to search: `ausearch -k identity`.
- Prefer a system call rule that limits the path, for example `-F dir=/etc -F success=0`. The manual page says that this is cheaper than a rule that watches every call.
- Set the failure mode `-f` and the backlog `-b` for your risk. A larger backlog (for example `-b 8192`) avoids lost events on a busy host. The failure mode `2` panics the machine when the audit system fails. Use it only where the policy needs it.
- Make the rules immutable with `-e 2`, and put this line last in the file. After this, nobody can change the rules until a reboot, not even root.
- Audit what matters: changes of identity files, use of `sudo`, kernel module loading, time changes, and changes of the audit configuration itself. More rules produce more noise.
- Send the logs to another host. An attacker with root can delete the local log.

## 9. How the auditor works
- Three parsers read the three formats: `parse_sshd_config`, `parse_sysctl`, and `parse_unit`. They return plain dictionaries.
- Each `check_*` function reads the dictionary and returns a list of `Finding` objects. A `Finding` is a frozen dataclass (a value object) with `rule`, `severity`, `target`, `message`, and `fix`.
- The sshd rules are code, because they have different logic (a time value, a list, a default). The sysctl rules are a table, because they all have the same shape: `(id, key, test, value, severity, message)`. Use a table when the rules have one shape. Use code when they differ.
- The severity order is `critical`, `high`, `medium`, `low`. The report sorts by this order, then by the id.
- The report is JSON: `tool`, `summary` (a count for each severity and `total`), and `findings`.
- The exit code is `0` when no finding has the chosen severity or higher. It is `1` otherwise. The default `--fail-on low` fails on any finding. It is `2` for a usage error or a file that the tool cannot read.
- The sshd rules:

| Rule | Severity | Finds |
|------|----------|-------|
| `SSH-001` | high | `PermitRootLogin yes` |
| `SSH-002` | high | `PasswordAuthentication` is not `no` (a missing line counts as `yes`) |
| `SSH-003` | critical | `PermitEmptyPasswords yes` |
| `SSH-004` | low | `X11Forwarding yes` |
| `SSH-005` | medium | `MaxAuthTries` above 4 (a missing line counts as 6) |
| `SSH-006` | low | `LoginGraceTime` above 60 seconds, or `0` (a missing line counts as 120 seconds) |
| `SSH-007` | high or medium | A SHA-1 key exchange (high), or an explicit list with no post-quantum method (medium) |
| `SSH-008` | medium | A CBC cipher, `3des`, or `arcfour` |
| `SSH-009` | medium | A MAC with `md5`, a `-96` suffix, or `umac-64` |
| `SSH-010` | low | Neither `AllowUsers` nor `AllowGroups` |
| `SSH-011` | high | `PermitUserEnvironment yes` |
| `SSH-012` | medium | `PerSourcePenalties no` |
| `SSH-013` | medium | `StrictModes no` |
| `SSH-014` | low | No keepalive (`ClientAliveInterval` is `0`) or `ClientAliveCountMax` above 3 |

- The unit rules apply to the `[Service]` section only. A key in another section has no effect:

| Rule | Severity | Finds |
|------|----------|-------|
| `UNIT-001` | high | `NoNewPrivileges` is not on |
| `UNIT-002` | medium | `ProtectSystem` is not `strict` |
| `UNIT-003` | medium | `ProtectHome` is not on, `read-only`, or `tmpfs` |
| `UNIT-004` | medium | `PrivateTmp` is not on |
| `UNIT-005` | medium | `PrivateDevices` is not on |
| `UNIT-006` | high | The service runs as `root` without `DynamicUser` |
| `UNIT-007` | high | No `CapabilityBoundingSet`, or it starts with `~`, or it contains `CAP_SYS_ADMIN` |
| `UNIT-008` | medium | No `RestrictAddressFamilies` |
| `UNIT-009` | medium | `SystemCallFilter` does not list `@system-service` |
| `UNIT-010` | medium | `ProtectKernelTunables` is not on |
| `UNIT-011` | medium | `ProtectKernelModules` is not on |
| `UNIT-012` | medium | `ProtectKernelLogs` is not on |
| `UNIT-013` | medium | `ProtectControlGroups` is not on |
| `UNIT-014` | low | `LockPersonality` is not on |
| `UNIT-015` | low | `RestrictRealtime` is not on |
| `UNIT-016` | medium | `RestrictSUIDSGID` is not on |
| `UNIT-017` | medium | `MemoryDenyWriteExecute` is not on |
| `UNIT-018` | medium | No `RestrictNamespaces` |
| `UNIT-019` | low | `SystemCallArchitectures` is not `native` |
| `UNIT-020` | low | `UMask` is not `0027`, `027`, `0077`, or `077` |

- "On" means one of `yes`, `true`, `1`, `on`.
- The rules are a policy for a typical network service. A service that needs a JIT compiler cannot use `MemoryDenyWriteExecute`. Record the exception, as in section 1.

## 10. Standards map
| Item id | Item name | Where this module covers it |
|---------|-----------|------------------------------|
| CIS Benchmarks | Distribution-specific Linux benchmarks | Section 1 (use), sections 2 to 8 (the kinds of checks) |
| DISA STIGs | Security Technical Implementation Guides | Section 1 |
| OWASP Top 10:2025 A02 | Security Misconfiguration | Sections 2, 4, 5 and 9 |
| CWE-1188 | Initialization of a Resource with an Insecure Default | Sections 2 and 4 (defaults that the policy changes) |
| CWE-250 | Execution with Unnecessary Privileges | Section 5 (`User=`, capabilities, `NoNewPrivileges`) |
| CWE-327 | Use of a Broken or Risky Cryptographic Algorithm | Section 3 (SHA-1, CBC, MD5) |
| NIST SP 800-53 CM-6 | Configuration Settings | Sections 1 and 9 |
| NIST SP 800-53 AU-2 | Event Logging | Section 8 |
| NIST FIPS 203 | ML-KEM, the post-quantum key encapsulation standard | Section 3 (`mlkem768x25519-sha256` uses ML-KEM-768) |

## Project tasks
Each task matches one `TODO(n)` in `project/hardaudit.py`, except task 10.

1. `parse_seconds(value)`: return seconds for `30`, `30s`, `2m`, `1h`, `1d`, `1w`. Return `None` for other text.
2. `parse_sshd_config(text)`: return a dictionary with lower-case keywords. The first value wins. Stop at the first `Match` line. Accept a space or `=` as the separator.
3. `check_sshd`, part 1: report `SSH-001` to `SSH-006`. Use the defaults of section 2 for a missing keyword.
4. `check_sshd`, part 2: report `SSH-007` to `SSH-009`. Handle the prefixes `+`, `-`, and `^` for a key exchange list.
5. `parse_sysctl(text)`: return a dictionary. Skip comments and lines without `=`. Turn `/` in a key into `.`.
6. `check_sysctl(text, target)`: go through `SYSCTL_POLICY`. Report a missing key, a value that is not a number, and a value that fails the test.
7. `parse_unit(text)`: return a dictionary of sections. An empty value removes the key. Join repeated list directives with a space.
8. `check_unit(text, target)`: apply the rules `UNIT-001` to `UNIT-020` to the `[Service]` section. Use `MUST_BE_YES` for the on/off rules.
9. `render_report(findings)`: return the JSON report of section 9.
10. Harden the three files in `project/fixtures/` until `python3 hardaudit.py --sshd fixtures/sshd_config --sysctl fixtures/sysctl.dump --unit fixtures/demo.service` prints `"total": 0`. Then run `systemd-analyze security --offline=true --threshold=20` on the unit.

## Run the tests
```bash
cd solution
make test
```
Expected last line for `solution/`: `59 passed, 0 failed`. If `systemd-analyze` is missing, or does not support `--offline`, the two tests of that tool report a skip. The runner prints `N skipped` before the last line.

In `project/`, the last line shows failures until all ten tasks are done. The fixture tests pass when task 10 is done.

## Common mistakes
- You put a global `sshd_config` line after a `Match` line. It then applies only to that block.
- You add a second value for a keyword to override the first. The first value wins.
- You write a `KexAlgorithms` list by hand and remove the post-quantum methods. The default list is better.
- You test a unit with `User=` in the `[Unit]` section. Only the `[Service]` section counts.
- You set `ProtectSystem=strict` and the service fails because it cannot write its data folder. Add `ReadWritePaths=`.
- You use `sysctl -w` and think that the change is permanent. Write a file in `/etc/sysctl.d/`.
- You set `-e 2` in the audit rules without a test. You must reboot to fix a mistake.
- You copy a benchmark number into a policy and forget that the number changes with the benchmark version.

## Going further
- Add a rule for `AllowTcpForwarding` and `AllowAgentForwarding`, and let a `Match` block override them.
- Read `sshd -T` output (all keywords in lower case, with the defaults filled in) as a fourth input.
- Add a `--format sarif` output so that a code scanning service can read the report.
- Add rules for `/etc/audit/rules.d` files: a rule for the identity files, and `-e 2` as the last line.
- Write a script that makes `/etc/sysctl.d/99-hardening.conf` from the policy table.

## Verification status
- `make test` in `solution/`: `59 passed, 0 failed` (Python 3.13.5; systemd 257.7; Linux 6.18.40.1-microsoft-standard-WSL2). The two `systemd-analyze` tests ran.
- `make test` in `project/`: `11 passed, 48 failed` (starter; the tests fail until the tasks are done).
- `diff -r project/tests solution/tests`: no difference.
- `systemd-analyze security --offline=true --threshold=20` on the hardened unit: exit code 0, exposure `1.7`. On a bare unit: `9.4`, non-zero exit code.
- NOT RUN: `sshd -t` and `sshd -T` on the fixture (need the host keys and root).
- NOT RUN: `auditctl` (needs root). The audit section is based on the manual page.
- NOT RUN: `unattended-upgrade -d` (needs root).
- NOT RUN: Python 3.15.

## Sources
- https://www.openssh.org/releasenotes.html: OpenSSH 9.9 to 10.6p2 dates and changes: ML-KEM hybrid key exchange, the default in 10.0, removal of DSA, the `WarnWeakCrypto` warnings in 10.1 and 10.6 (checked 2026-12-16).
- https://man7.org/linux/man-pages/man5/sshd_config.5.html: the default values of the keywords and the default `KexAlgorithms` list, `PerSourcePenalties` values (checked 2026-12-16).
- https://www.cisecurity.org/cis-benchmarks: what the CIS Benchmarks are, the number of product families, and CIS-CAT (checked 2026-12-16).
- https://www.cyber.mil/stigs/: the official home of the DISA STIGs. The page text could not be read by the tool. The statement about STIGs comes from search results about the same site (checked 2026-12-16).
- https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html: the sandbox directives and their effects (checked 2026-12-16).
- https://www.freedesktop.org/software/systemd/man/latest/systemd-analyze.html: `systemd-analyze security`, the exposure level, `--offline`, `--threshold`, `--json` (checked 2026-12-16).
- https://www.kernel.org/doc/html/latest/admin-guide/sysctl/kernel.html: `kptr_restrict`, `dmesg_restrict`, `randomize_va_space`, `unprivileged_bpf_disabled`, `perf_event_paranoid`, `kexec_load_disabled`, `modules_disabled` (checked 2026-12-16).
- https://www.kernel.org/doc/html/latest/admin-guide/sysctl/fs.html: `protected_symlinks`, `protected_hardlinks`, `protected_fifos`, `protected_regular`, `suid_dumpable` (checked 2026-12-16).
- https://www.kernel.org/doc/html/latest/networking/ip-sysctl.html: `ip_forward`, `rp_filter`, `accept_redirects`, `send_redirects`, `accept_source_route`, `tcp_syncookies`, `log_martians` (the first 100000 characters of the page; checked 2026-12-16).
- https://wiki.debian.org/UnattendedUpgrades: `unattended-upgrades` files, the security-only default, the timers, and the debug run (checked 2026-12-16).
- https://man7.org/linux/man-pages/man8/cryptsetup.8.html: LUKS2 is the default format, `luksFormat`, `luksHeaderBackup`, the benchmark of the key derivation cost (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/kernel_lockdown.7.html: what kernel lockdown blocks, and the need for signed modules (checked 2026-12-16).
- https://man7.org/linux/man-pages/man8/auditctl.8.html: watch and system call rules, `-k`, `-e 2`, `-b`, `-f`, and the note that watches are deprecated (checked 2026-12-16).
- Not confirmed on the official page (author knowledge): the CIS profile levels and the CAT severity levels of STIGs; the statement that distributions often enable lockdown with Secure Boot; the behavior of Secure Boot; the TPM unlock choices; `dnf-automatic`; CWE-1188, CWE-327, NIST SP 800-53 CM-6 and AU-2, FIPS 203; the exact rule lists and thresholds of this module, which are a course policy and not a CIS or STIG rule.

Content without a source is the author's own design.
