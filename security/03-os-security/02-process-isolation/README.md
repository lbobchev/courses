# Process isolation on Linux: capabilities, namespaces, cgroups, seccomp and Landlock
> **Level:** Advanced · **Time:** 6-8 hours · **Tested with:** ISO C23 (GCC 14.2.0), Python 3.13, Linux 6.18 (WSL2); no root needed

This module is a defensive course for developers. You build a small tool that restricts a process. You also build a checker for container seccomp profiles. No part of the module needs root or changes the host.

## What you will build
You build two tools.

1. `sandbox`, a C helper. It runs a command after it applies restrictions. It sets the `no_new_privs` flag. It can enter a new user namespace. It drops the capability bounding set where the kernel permits it. If the kernel refuses, it prints a skip note and continues, or it stops when you use `--strict`.
2. `isolation.py`, a Python tool. It decodes the capability masks of `/proc/<pid>/status`. It reads the features of the kernel. It checks a seccomp profile in the JSON format of the Open Container Initiative (OCI) runtime specification. It reports an allowing default action, dangerous system calls, a missing architecture list, and rule conflicts.

The tests start the helper, read `/proc/self/status` of the started command, and check the numbers. If the kernel lacks a feature, the test reports a skip and not a failure.

## What you will learn
- Explain the five capability sets and the rule that the kernel uses at `execve`.
- Set `no_new_privs` and explain what it blocks and what it does not block.
- Name the Linux namespace types and say what each one isolates.
- Create a user namespace without root and write its ID maps.
- Explain cgroups v2 and the limits that protect a host from one process.
- Explain how a seccomp filter works, the return actions, and why an allow list is better than a deny list.
- Read and check an OCI seccomp profile.
- Explain Landlock, and how a program uses it with a best-effort rule.
- Explain how a container runtime combines these tools, and what a container does not isolate.

## Before you start
### Prerequisites (skills)
- You can write C functions that call the operating system and check the return values and `errno`.
- You can write Python functions and read a JSON file.
- You can use a Linux shell and read `/proc/self/status`.
- Recap: a process is a running program with a user ID, a table of open files, and a memory space. A system call is a request of the program to the kernel. The kernel allows or denies each call.

### Setup
1. Make sure that GCC 13 or newer (with `-std=c23`), GNU Make, and Python 3.13 or newer are installed. The OS must be Linux.
2. Go to the project folder (`cd project`, or `cd solution` for the finished code).
3. Build and test:
```bash
make            # builds ./sandbox
make test       # builds, then runs tests/run_tests.py
make clean
```
4. Try the tools. They only restrict the command that they start:
```bash
./sandbox --no-new-privs -- grep NoNewPrivs /proc/self/status
./sandbox --userns --drop-caps -- sh -c 'id -u; grep ^Cap /proc/self/status'
python3 isolation.py --status
python3 isolation.py profile.json
```

## 1. The layers of isolation
- A secure host does not rely on one wall. It uses layers. Each layer limits what a compromised process can do.

| Layer | Question that it answers | Section |
|-------|--------------------------|---------|
| File permissions (DAC) | Who can access this file? | - |
| Capabilities | Which special rights does this process hold? | 2 |
| `no_new_privs` | Can this process gain rights with `execve`? | 3 |
| Namespaces | Which resources can this process see? | 4 |
| cgroups | How much can this process use? | 5 |
| seccomp | Which system calls can this process make? | 6 |
| Landlock and LSMs | Which objects can this process touch? | 8 and 9 |

- A container is not a kernel feature. A container is a normal process with all of these layers applied. The runtime sets them up before it starts the program.
- All containers on a host share one kernel. A kernel bug can break all layers. For stronger isolation, use a virtual machine or a user-space kernel (not covered here).

## 2. Capabilities
- Linux splits the power of `root` into units called capabilities. A process needs the capability for a privileged action. The manual page `capabilities(7)` lists them.
- A thread has five capability sets:

| Set | Meaning |
|-----|---------|
| Permitted | The upper limit of what the effective set can hold |
| Effective | What the kernel checks for permission |
| Inheritable | What `execve` can pass on, together with the file's inheritable set |
| Bounding | The limit of what a program can gain with `execve` |
| Ambient | Capabilities that an unprivileged program keeps over `execve` (since Linux 4.3) |

- At `execve` the kernel computes the new sets from the old sets and from the sets of the file. The manual page gives these formulas (P is the process before, P' after, F is the file):
```text
P'(ambient)     = 0 if the file is privileged, else P(ambient)
P'(permitted)   = (P(inheritable) & F(inheritable)) | (F(permitted) & P(bounding)) | P'(ambient)
P'(effective)   = F(effective) ? P'(permitted) : P'(ambient)
P'(inheritable) = P(inheritable)
P'(bounding)    = P(bounding)
```
- A key fact follows from the second line. A capability that is not in the bounding set can never enter the permitted set through a file. Dropping it from the bounding set is permanent for the process and its children.
- The call `prctl(PR_CAPBSET_DROP, cap)` removes a capability from the bounding set. It needs `CAP_SETPCAP`. A normal process does not have this capability. In a new user namespace it has all capabilities, and the call works.
- `prctl(PR_CAPBSET_READ, cap)` returns 1 when the capability is in the bounding set.
- A process shows its sets in `/proc/<pid>/status` as hexadecimal masks. Bit 0 is `CAP_CHOWN`. Bit 21 is `CAP_SYS_ADMIN`.
```text
CapInh: 0000000000000000
CapPrm: 0000000000000000
CapEff: 0000000000000000
CapBnd: 000001ffffffffff
CapAmb: 0000000000000000
```
- `000001ffffffffff` has 41 bits. These are the capabilities that Linux 6.18 defines (0 to 40). The file `/proc/sys/kernel/cap_last_cap` gives the last number.
- Decode a mask in Python:
```python
def decode_caps(mask: str) -> list[str]:
    value = int(mask, 16)
    return [name for bit, name in enumerate(CAP_NAMES) if value >> bit & 1]
```
- Use the smallest capability that works. `CAP_NET_BIND_SERVICE` lets a program bind a low port. The manual page says: do not choose `CAP_SYS_ADMIN` if you can avoid it.
- Securebits change how the kernel treats UID 0. `SECBIT_NOROOT` stops root-related capability grants. Each bit has a lock bit that cannot be undone.
- An ambient capability is the tool to start a non-root service with one capability. The unit setting `AmbientCapabilities=CAP_NET_BIND_SERVICE` uses it.

## 3. `no_new_privs`
- The flag `no_new_privs` says that this process and its descendants cannot gain privileges with `execve`.
- After the flag is set:
  - the setuid and setgid bits do not change the IDs
  - file capabilities do not add to the permitted set
  - a Linux Security Module (LSM) does not relax its rules at `exec`
- Set it with `prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)`. It is available since Linux 3.5.
- The flag is inherited over `fork`, `clone`, and `execve`. A process cannot clear it.
- The flag has limits. It does not stop a privileged process from calling `setuid`. It only affects what `execve` can give.
- It has a second job: an unprivileged process can install a seccomp filter only after it sets `no_new_privs` (or with `CAP_SYS_ADMIN`). The reason is that a hostile filter, run by a setuid program, could trick it.
```c
int sandbox_set_no_new_privs(void)
{
    return prctl(PR_SET_NO_NEW_PRIVS, 1L, 0L, 0L, 0L);
}
```
- The status file shows the flag in the line `NoNewPrivs:`. The value is `0` or `1`.
- Set the flag in every service that does not need to gain privilege. In a systemd unit, `NoNewPrivileges=yes` does it.

## 4. Namespaces
- A namespace gives a process its own view of one kind of resource. The manual page `namespaces(7)` lists eight types:

| Type | Flag | Isolates |
|------|------|----------|
| Mount | `CLONE_NEWNS` | The mount points |
| PID | `CLONE_NEWPID` | The process IDs |
| Network | `CLONE_NEWNET` | Network devices, stacks, ports |
| IPC | `CLONE_NEWIPC` | System V IPC and POSIX message queues |
| UTS | `CLONE_NEWUTS` | Host name and NIS domain name |
| User | `CLONE_NEWUSER` | User and group IDs |
| Cgroup | `CLONE_NEWCGROUP` | The root directory of the cgroup view |
| Time | `CLONE_NEWTIME` | The boot and monotonic clocks |

- Three system calls handle namespaces. `clone` makes a new process in new namespaces. `unshare` moves the calling process into new namespaces. `setns` joins an existing namespace through a file descriptor.
- The links in `/proc/<pid>/ns/` identify the namespaces. Two processes are in the same namespace when the links show the same inode number.
```bash
ls -l /proc/self/ns/
readlink /proc/self/ns/user      # user:[4026531837]
```
- Creating most namespaces needs `CAP_SYS_ADMIN`. A user namespace is the exception: since Linux 3.8 an unprivileged process can create it.
- A user namespace has its own map of IDs. The process can be UID 0 inside, and be your normal user outside. The map is in the files `/proc/<pid>/uid_map` and `gid_map`.
- Inside the new user namespace, the process holds all capabilities, but only over the resources that this namespace owns. It cannot use them on the host.
- The steps to enter a user namespace without root:
  1. Read the real IDs with `geteuid` and `getegid`.
  2. Call `unshare(CLONE_NEWUSER)`.
  3. Write `deny` to `/proc/self/setgroups`.
  4. Write `0 <uid> 1` to `/proc/self/uid_map`, and `0 <gid> 1` to `/proc/self/gid_map`.
```c
if (unshare(CLONE_NEWUSER) < 0)
    return -1;
if (write_file("/proc/self/setgroups", "deny") < 0)
    return -1;
snprintf(map, sizeof map, "0 %u 1\n", (unsigned)uid);
if (write_file("/proc/self/uid_map", map) < 0)
    return -1;
```
- The step with `setgroups` must come before the `gid_map` write. This is a kernel rule for an unprivileged writer.
- A system can disable unprivileged user namespaces, or limit them. The `ENOSPC` error means that a limit in `/proc/sys/user/max_*_namespaces` is reached. The helper reports a failure as `sandbox: userns: ...` with exit code `125`, and the tests skip.
- A user namespace is also an attack surface. It lets an unprivileged process reach kernel code that needs root otherwise. Many hardened systems restrict it. Allow it only where you need it, for example for a rootless container runtime.
- A PID namespace gives the first process the PID 1. It cannot see the processes of the host. A mount namespace with a new root hides the files of the host. A network namespace has no network devices except loopback until the runtime adds a link.

## 5. cgroups v2
- Control groups (cgroups) limit and account the resources of a group of processes. The unified hierarchy of version 2 has one tree. Mount it with `mount -t cgroup2`.
- A process is in a cgroup. `/proc/self/cgroup` shows the path. On version 2 the line starts with `0::`.
```bash
cat /proc/self/cgroup            # 0::/user.slice/...
cat /sys/fs/cgroup/cgroup.controllers
```
- The controllers of version 2 include `cpu`, `cpuset`, `io`, `memory`, `pids`, `hugetlb`, `rdma`, and `freezer`.
- A parent enables a controller for its children with `cgroup.subtree_control`, for example `echo '+pids' > cgroup.subtree_control`.
- The limit files are in the cgroup directory:

| File | Effect |
|------|--------|
| `pids.max` | Maximum number of processes (stops a fork bomb) |
| `memory.max` | Hard memory limit; the kernel kills a process that goes over it |
| `memory.high` | Soft limit that slows the group down |
| `cpu.max` | CPU time quota in a period |

- Only the file names `pids.max` and `memory.high` appear in the manual page that this course checked. The other names are from the kernel documentation for cgroup v2. Read them on your kernel before you use them.
- The "no internal processes" rule: a non-root cgroup that has processes cannot enable controllers for its children. Put the processes in a leaf cgroup.
- An administrator can delegate a subtree to an unprivileged user. The administrator changes the owner of the directory and of `cgroup.procs`. A service manager such as systemd does this for user sessions.
- A limit is a security control. A runaway or hostile process cannot take all memory or all PIDs of the host. Set `pids.max` and `memory.max` for every service.
- A cgroup limit does not hide anything. It only limits how much a process can use.

## 6. seccomp
- Secure computing mode (seccomp) filters system calls. A program loads a filter written in the classic Berkeley Packet Filter (BPF) language. The kernel runs the filter on every call.
- The call is `seccomp(SECCOMP_SET_MODE_FILTER, flags, &program)`. It needs `no_new_privs`, or `CAP_SYS_ADMIN` in the user namespace. Otherwise it fails with `EACCES`.
- A filter looks at the call number, the architecture, and the arguments (as numbers, not as what pointers point to).
- The result of a filter is an action. The manual page `seccomp(2)` lists them from the highest to the lowest precedence:

| Action | Effect |
|--------|--------|
| `SECCOMP_RET_KILL_PROCESS` | Kills the whole process |
| `SECCOMP_RET_KILL_THREAD` | Kills only the calling thread |
| `SECCOMP_RET_TRAP` | Sends `SIGSYS`; the call does not run |
| `SECCOMP_RET_ERRNO` | The call fails with the chosen `errno` |
| `SECCOMP_RET_USER_NOTIF` | A supervisor in user space decides |
| `SECCOMP_RET_TRACE` | A `ptrace` tracer decides |
| `SECCOMP_RET_LOG` | The kernel logs the call, then runs it |
| `SECCOMP_RET_ALLOW` | The call runs |

- A thread can have several filters. All of them run, and the action with the highest precedence wins. You can only add filters. You cannot remove one.
- The file `/proc/self/status` shows the mode in `Seccomp:` (`0` none, `1` strict, `2` filter) and the number of filters in `Seccomp_filters:`.
- Write an allow list. A filter that allows the calls that the program needs and denies all the rest is safe against new calls that a kernel adds later. A deny list is not: every new dangerous call is open by default. The manual page says that an allow list is strongly recommended.
- Check the architecture in the filter. Call numbers differ by architecture. On x86-64 the 32-bit x32 ABI uses the same architecture value, so a deny list can be bypassed if it ignores the x32 flag.
- Use `SECCOMP_FILTER_FLAG_TSYNC` to apply a filter to all threads of a process.
- seccomp does not replace the other layers. It does not stop a program from misusing the calls that it is allowed to make. It reduces the part of the kernel that the program can reach.
- You usually do not write BPF by hand. Use a library (`libseccomp`) or the profile of a container runtime. Check which calls your program makes with a tracing tool in a test environment, then write the allow list.
- Container runtimes ship a default profile. Read it, and run the profile checker of this module on it, before you accept it for a sensitive workload.
- `SCMP_ACT_NOTIFY` in an OCI profile maps to `USER_NOTIF`. It lets a supervisor decide on selected calls. A supervisor is a new piece of code to trust.

## 7. The OCI seccomp profile
- The OCI runtime specification defines the field `linux.seccomp`. Tools such as Docker and Podman read profiles with a similar JSON form.
- The fields:

| Field | Meaning |
|-------|---------|
| `defaultAction` | Required. The action for a call that no rule names |
| `defaultErrnoRet` | The `errno` for an `ERRNO` action. The default is `EPERM` |
| `architectures` | A list such as `SCMP_ARCH_X86_64` and `SCMP_ARCH_AARCH64` |
| `flags` | For example `SECCOMP_FILTER_FLAG_TSYNC` |
| `listenerPath` | A socket path that is used with `SCMP_ACT_NOTIFY` |
| `syscalls` | A list of rules |

- A rule has `names` (a list of at least one call name), `action`, optional `errnoRet`, and optional `args`. An argument entry has `index`, `value`, optional `valueTwo`, and `op`.
- The action names are `SCMP_ACT_KILL`, `SCMP_ACT_KILL_PROCESS`, `SCMP_ACT_KILL_THREAD`, `SCMP_ACT_TRAP`, `SCMP_ACT_ERRNO`, `SCMP_ACT_TRACE`, `SCMP_ACT_ALLOW`, `SCMP_ACT_LOG`, and `SCMP_ACT_NOTIFY`.
- Good profile, as an allow list:
```json
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "architectures": ["SCMP_ARCH_X86_64"],
  "syscalls": [
    {"names": ["read", "write", "close", "exit_group", "openat"], "action": "SCMP_ACT_ALLOW"}
  ]
}
```
- A real program needs more calls than this example. Start from the profile of your runtime, then reduce it.
- The checker of this module applies these rules:

| Rule | Severity | Finds |
|------|----------|-------|
| `SEC-000` | high | The profile is not valid: no `defaultAction`, an unknown action, a rule without names |
| `SEC-001` | high | `defaultAction` allows the call (`SCMP_ACT_ALLOW` or `SCMP_ACT_LOG`) |
| `SEC-002` | high or medium | A dangerous call is in an allow rule without argument filter |
| `SEC-003` | medium | No `architectures` list |
| `SEC-004` | high | The default allows, and some dangerous calls have no deny rule |
| `SEC-005` | medium | The same call name is in two rules (the result depends on the runtime) |
| `SEC-006` | low | A dangerous call is allowed only with an argument filter: review it |

- The list of dangerous calls is a policy of this course. It contains calls that load kernel code (`init_module`, `finit_module`, `kexec_load`, `bpf`), change mounts and roots (`mount`, `umount2`, `pivot_root`, `chroot`), change namespaces (`unshare`, `setns`), read other processes (`ptrace`, `process_vm_readv`), and a few more. Adjust it for your workload.
- The checker does not decide whether a call is needed. A debugger needs `ptrace`. The report gives the review list and the final decision is yours.

## 8. Landlock
- Landlock is a Linux security feature that lets an unprivileged process restrict itself. The process says which files and network ports it may use. The restriction applies to the process and its future children, and it cannot be removed.
- Three system calls make a policy:
  1. `landlock_create_ruleset` makes a ruleset and states the kinds of access that it handles.
  2. `landlock_add_rule` adds rules. A file rule opens the path with `O_PATH`, and gives the allowed rights under it.
  3. `landlock_restrict_self` enforces the ruleset on the calling thread.
- The manual page example sets `PR_SET_NO_NEW_PRIVS` before it calls `landlock_restrict_self`.
- Landlock has ABI versions. Check the ABI version, not the kernel version. Call `landlock_create_ruleset(NULL, 0, LANDLOCK_CREATE_RULESET_VERSION)`. It returns the version, or `-1` when Landlock is not available.

| ABI | Linux | Adds |
|-----|-------|------|
| 1 | 5.13 | Basic file system rights |
| 2 | 5.19 | Linking and renaming between directories (`REFER`) |
| 3 | 6.2 | `TRUNCATE` |
| 4 | 6.7 | TCP `BIND` and `CONNECT` rules |
| 5 | 6.10 | `IOCTL_DEV` |
| 6 | 6.12 | Scopes for abstract UNIX sockets and signals |

- The manual page lists newer versions too (7 and higher). This course checked the table on 2026-12-16. Read the page for your kernel.
- Best-effort rule: ask for the ABI at run time, and remove the rights that the kernel does not know. If Landlock is not available, run without it and log this fact. Do not stop the program.
- Landlock is active only when the kernel was built with `CONFIG_SECURITY_LANDLOCK` and `landlock` is in the `lsm=` boot parameter. A good check is the file `/sys/kernel/security/lsm`. On the WSL2 test machine this file does not exist. The function `kernel_features` returns `landlock: False` and the module works.
- Use Landlock for a program that parses data from the outside. It can limit the program to one input folder and one output folder.

## 9. Mandatory access control (overview)
- Discretionary access control lets the owner decide. Mandatory access control (MAC) is a policy of the system that the owner cannot change.
- The Linux Security Module (LSM) framework lets MAC systems hook into the kernel. The kernel documentation lists AppArmor, SELinux, Smack, TOMOYO, Yama, SafeSetID, LoadPin, Landlock, and the integrity modules IMA and EVM.
- The module "capability" is always in the list. The system can run any number of "minor" modules and at most one "major" module.
- The file `/sys/kernel/security/lsm` shows the active modules, in the order of the checks.
- SELinux labels every file and process, and the policy says which label can do what. It is strong and has a steep learning cost. The distributions of the Red Hat family use it.
- AppArmor uses path-based profiles for a program. It is simpler to write. The distributions of the Debian and SUSE families use it.
- A container runtime applies a profile of the host MAC system to each container. This is one more layer.
- A MAC system protects against a bug in a program that runs as root. DAC alone cannot.

## 10. How containers combine the layers
- A runtime such as `runc` does these steps for a container (the order can differ):
  1. Create new namespaces (mount, PID, network, IPC, UTS, and often user and cgroup).
  2. Put the process in a cgroup with limits.
  3. Change the root (`pivot_root`) to the image file system.
  4. Mask paths such as `/proc/kcore`, and make `/proc/sys` read only (the OCI fields `maskedPaths` and `readonlyPaths`).
  5. Drop capabilities to a short list.
  6. Set `no_new_privs`.
  7. Load the seccomp filter.
  8. Apply the AppArmor or SELinux profile.
  9. Start the program.
- Rootless containers add a user namespace. The user is root inside the container and a normal user on the host. A bug in the runtime then gives the attacker only a normal user.
- What a container does not give you:
  - It does not isolate the kernel. A kernel bug is a host bug.
  - It does not make a bad image good. A program that runs as root in the container is still a risk.
  - A privileged container (all capabilities, no seccomp, host devices) removes most layers.
- Rules for developers:
  - Run as a non-root user in the image.
  - Drop all capabilities and add only the ones that you need.
  - Keep the default seccomp profile, or use a stricter one. Never use `unconfined` in production.
  - Set `no_new_privs`.
  - Set memory, PID, and CPU limits.
  - Mount the root file system read only. Write only to named volumes or tmpfs.
- The helper of this module is the same idea at a small scale. It applies three layers to one command.

## 11. The helper
- `main.c` parses the options and calls three functions of `sandbox.c`. The order is fixed: first the user namespace, then the capability drop, then `no_new_privs`, then `execvp`.
- The order matters. Dropping the bounding set needs `CAP_SETPCAP`. The process has it only after it enters the user namespace.
- Exit codes follow the convention of `env` and `timeout`: `125` for a helper error, `127` for a command that cannot be executed, and the status of the command otherwise.
- The drop loop reads the last capability number from `/proc/sys/kernel/cap_last_cap` and uses `40` when the file is not readable:
```c
for (int cap = 0; cap <= last; cap++) {
    int present = prctl(PR_CAPBSET_READ, (unsigned long)cap, 0L, 0L, 0L);
    if (present < 0)
        return -1;
    if (!present)
        continue;
    if (prctl(PR_CAPBSET_DROP, (unsigned long)cap, 0L, 0L, 0L) < 0)
        return -1;
    count++;
}
```
- Without `--userns`, an unprivileged caller gets `EPERM` on the first drop. The helper then prints `sandbox: skip: bounding set not changed (EPERM)` and runs the command. With `--strict`, it stops with code `125`.
- After the command starts as UID 0 inside a user namespace with an empty bounding set, `CapPrm`, `CapEff`, and `CapBnd` are all zero. The tests check this.
- The tests need no root, and they change only the child process. When the kernel does not allow user namespaces, the helper exits with `sandbox: userns: ...`, and the tests call `skipTest`.

## 12. Standards map
| Item id | Item name | Where this module covers it |
|---------|-----------|------------------------------|
| NIST SP 800-190 | Application Container Security Guide | Sections 1, 4, 5, 6, 10 (runtime isolation, limits, seccomp, MAC) |
| CIS Docker Benchmark | Container runtime settings (capabilities, seccomp, `no-new-privileges`, limits) | Sections 2, 3, 6, 10 |
| OCI Runtime Specification | `linux.seccomp`, namespaces, masked and read-only paths | Sections 7 and 10 |
| CWE-250 | Execution with Unnecessary Privileges | Sections 2, 3, 10 |
| CWE-269 | Improper Privilege Management | Sections 2, 3, 4 |
| MITRE ATT&CK T1611 | Escape to Host | Sections 4, 6, 10 (the layers that make an escape hard) |
| OWASP Top 10:2025 A02 | Security Misconfiguration | Section 10 (privileged containers, `unconfined` profiles) |

## Project tasks
Each task matches one `TODO(n)` in `project/`.

1. `sandbox_set_no_new_privs` in `sandbox.c`: call `prctl` with `PR_SET_NO_NEW_PRIVS`. Return its result. The tests read `NoNewPrivs:` in the status of the command and of its child.
2. `sandbox_enter_userns` in `sandbox.c`: call `unshare(CLONE_NEWUSER)`, write `deny` to `setgroups`, then map your user and group to `0`. Use the helper `write_file`.
3. `sandbox_drop_bounding_set` in `sandbox.c`: drop each capability that is in the bounding set. Return `-1` and keep `errno` when a call fails. Count the drops.
4. `decode_caps` in `isolation.py`: return the capability names for the bits of a hexadecimal mask, lowest bit first.
5. `parse_proc_status` in `isolation.py`: return a dictionary of the fields of a status text. Split at the first colon only.
6. `check_default_action` in `isolation.py`: report `SEC-001` and `SEC-003`.
7. `check_dangerous_syscalls` in `isolation.py`: report `SEC-002`, `SEC-006`, and `SEC-004`. A rule with `args` is conditional and does not count as a deny rule.
8. `render_report` in `isolation.py`: return the JSON report with the summary and the findings sorted by severity, rule, and subject.

## Run the tests
```bash
cd solution
make test
```
Expected last line for `solution/` on a kernel with user namespaces: `44 passed, 0 failed`. When the kernel does not allow user namespaces, the runner prints `N skipped` before the last line, and the number of passes is lower by the number of skips. In `project/`, the last line shows failures until you finish the tasks.

## Common mistakes
- You call `PR_CAPBSET_DROP` before you enter the user namespace. The call fails with `EPERM`.
- You write `gid_map` before `setgroups`. The kernel refuses the write for an unprivileged process.
- You expect `no_new_privs` to remove capabilities that the process already holds. It only blocks the gain at `execve`.
- You write a seccomp deny list and think that it is complete. New calls are open by default.
- You forget the architecture check in a filter.
- You think that a container is a virtual machine. All containers share the kernel.
- You treat a skipped test as a pass for the feature. A skip means that the kernel feature was not available.

## Going further
- Add a `--landlock-ro PATH` option that makes the whole file system read only except one folder. Query the ABI first and use the best-effort rule.
- Add a `--cgroup` option for a systemd user session. Write `pids.max` in a delegated cgroup if the directory is writable.
- Install a seccomp filter in the helper with `libseccomp`, if the library is available. Check the result in `/proc/self/status`.
- Extend `isolation.py` to check the `capabilities` and `maskedPaths` of a full OCI `config.json`.

## Verification status
- `make test` in `solution/`: `44 passed, 0 failed` (GCC 14.2.0, Python 3.13.5, Linux 6.18.40.1-microsoft-standard-WSL2; user namespaces available).
- `make test` in `project/`: `16 passed, 27 failed` and `1 skipped` (starter).
- `diff -r project/tests solution/tests`: no difference.
- NOT RUN: Landlock calls. The test machine shows no `/sys/kernel/security/lsm`. The module does not call Landlock.
- NOT RUN: a real seccomp filter load. The module checks the profile format only.
- NOT RUN: cgroup writes. The tests only read `/proc/self/cgroup`.
- NOT RUN: Python 3.15.

## Sources
- https://man7.org/linux/man-pages/man7/capabilities.7.html: the five sets, the `execve` formulas, ambient and bounding set rules, `PR_CAPBSET_DROP` needs `CAP_SETPCAP`, the warning about `CAP_SYS_ADMIN` (checked 2026-12-16).
- https://www.kernel.org/doc/html/latest/userspace-api/no_new_privs.html: what `no_new_privs` blocks, inheritance, and that it cannot be cleared (checked 2026-12-16).
- https://man7.org/linux/man-pages/man2/seccomp.2.html: the need for `no_new_privs`, the return actions and their precedence, TSYNC, architecture check, allow list advice (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/namespaces.7.html: the eight namespace types, the flags, the `/proc/<pid>/ns` links, and the privilege rules (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/cgroups.7.html: cgroups v2 hierarchy, controllers, `cgroup.subtree_control`, the no internal processes rule, delegation, the `0::` line (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/landlock.7.html: the three system calls, the ABI table, the ABI query, the best-effort advice, and how to enable it (checked 2026-12-16).
- https://www.kernel.org/doc/html/latest/admin-guide/LSM/index.html: the list of LSMs, stacking, and `/sys/kernel/security/lsm` (checked 2026-12-16).
- https://github.com/opencontainers/runtime-spec/blob/main/config-linux.md: the `linux.seccomp` fields, the action names, namespaces, `maskedPaths`, `readonlyPaths` (checked 2026-12-16).
- Not confirmed on the official page (author knowledge): the `Seccomp:` values 0, 1, and 2 (documented in `proc(5)`); the names `memory.max` and `cpu.max` (kernel cgroup v2 documentation); the rule that `setgroups` must be written before `gid_map` (`user_namespaces(7)`); the X32 detail beyond the seccomp page; the layout of the `runc` steps; NIST SP 800-190, the CIS Docker Benchmark, CWE-250, CWE-269, and MITRE ATT&CK T1611 mappings.

Content without a source is the author's own design.
