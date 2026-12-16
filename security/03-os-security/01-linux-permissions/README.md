# Linux permissions and least privilege: mode bits, umask, setuid, ACLs, capabilities and sudo
> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** Python 3.13 (standard library only); Linux 6.18 (WSL2); no root needed

This module is a defensive course for developers. It does not ship a vulnerable program. It teaches you to find unsafe file permissions and to fix them.

## What you will build
You build `permaudit.py`, a permission auditor for a directory tree. The tool walks the tree and does not follow symbolic links. It reports these problems:

- world-writable files, and world-writable directories that have no sticky bit
- setuid and setgid files, with an allowlist for known programs
- private keys that group or others can read
- a `umask` value that creates files with too much access
- unsafe lines in a `sudoers` file

Each finding has a rule id, a severity, a path, and a text. The tool prints a JSON report. Its exit code is `1` when it finds a problem. The tests build the tree in a temporary folder. They need no root, and they change nothing outside that folder.

## What you will learn
- Explain the user, group, and process credentials that the kernel uses for access checks.
- Read and write mode bits in symbolic and octal form, including the setuid, setgid, and sticky bits.
- Calculate the mode of a new file from the requested mode and the `umask`.
- Explain why setuid programs are a risk, and how a program drops its privilege.
- Read an access control list (ACL), and explain the mask entry.
- Explain Linux capabilities and the `no_new_privs` flag, and give a capability to a program instead of full root.
- Write least-privilege `sudo` rules and name the common mistakes.
- Create temporary files without a race.

## Before you start
### Prerequisites (skills)
- You can use a Linux shell: `ls -l`, `chmod`, `id`, `stat`.
- You can write Python functions, use `os`, `stat`, and `pathlib`, and read a `unittest` file.
- Recap: Linux gives every file an owner (a user), a group, and a set of permission bits. Every process runs as a user. The kernel compares the process with the file to allow or deny each action.

### Setup
1. Make sure that Python 3.13 or newer and GNU Make are installed. The module has no other dependency.
2. Go to the project folder (`cd project`, or `cd solution` for the finished code).
3. Run the tests:
```bash
make test        # runs tests/run_tests.py
make clean
```
4. Run the tool on a folder of your choice:
```bash
python3 permaudit.py "$HOME/dev" --allow-setuid bin/tool --sudoers /etc/sudoers.d/myfile
```
The tool only reads. It never changes a file mode.

## 1. Users, groups and process credentials
- A user has a number, the user ID (UID). A group has a number, the group ID (GID). Names are only labels for these numbers.
- UID `0` is `root`. A process of `root` has all capabilities, so almost every permission check passes for it (see section 7).
- Every process has several IDs. The manual page `credentials(7)` lists them.

| ID | Purpose |
|----|---------|
| Real UID and GID | Who started the process |
| Effective UID and GID | The ID that the kernel uses for checks on shared objects such as signals and shared memory |
| Saved set-UID and set-GID | A copy of the effective ID from the time of `exec`. A program can switch back to it |
| Filesystem UID and GID | The ID that Linux uses for file access checks. It equals the effective ID unless a program changes it |
| Supplementary groups | More groups that also count for file access checks |

- Look at your own credentials:
```bash
id                       # uid, gid, supplementary groups
grep -E '^(Uid|Gid|Groups):' /proc/self/status
```
- The `Uid:` line shows four numbers: real, effective, saved, and filesystem.
- A process that runs as a normal user and starts a normal program keeps the same IDs. A setuid program is the exception (see section 5).
- Discretionary access control (DAC) means the owner of an object decides who can access it. The mode bits and ACLs are DAC. A mandatory system (for example SELinux) adds rules that the owner cannot change.

## 2. Mode bits
- Every file has a mode of 12 bits: three bits for the owner, three for the group, three for others, and three special bits.
- Each class has read (`r`, 4), write (`w`, 2), and execute (`x`, 1). The octal digit is the sum.

| Class | Octal digit | Example `rw-` |
|-------|-------------|---------------|
| Owner | first | 6 |
| Group | second | 4 for `r--` |
| Others | third | 0 for `---` |

- The kernel checks the classes in order. If the process owns the file, only the owner bits count. If not, and the process is in the group, only the group bits count. Otherwise the others bits count.
- This order has a consequence. A file with mode `0o070` denies its owner but allows the group.
- Use `stat` to see the mode, and `chmod` to change it:
```bash
stat -c '%A %a %U:%G %n' file     # -rw-r--r-- 644 alice:alice file
chmod 640 file                    # octal form
chmod g-w,o-rwx file              # symbolic form
```
- In Python, `os.lstat(path).st_mode` holds the file type and the mode. `stat.S_IMODE(mode)` gives only the 12 mode bits. The `stat` module has the constants `S_IWOTH`, `S_ISUID`, and so on.
```python
import os, stat
st = os.lstat("file")
if st.st_mode & stat.S_IWOTH:
    print("world-writable")
```
- Use `os.lstat`, not `os.stat`, in an audit. `os.stat` follows a symbolic link and reports the target. An auditor must report the link itself.

## 3. Directories: execute, write, setgid and sticky
- The meaning of the bits is different for a directory.
  - `r` lets a process list the names in the directory.
  - `x` (search) lets a process open a name inside the directory. Without `x` nothing inside the directory is reachable, even if the file itself is open.
  - `w` together with `x` lets a process create, rename, and delete names in the directory. The mode of the file itself does not matter for deletion.
- The set-GID bit on a directory makes new files take the group of the directory. New subdirectories also get the bit. Teams use it for a shared folder.
- The sticky bit on a directory means that only the owner of a file, the owner of the directory, or a privileged process can rename or delete a file there. `/tmp` has mode `1777` for this reason.
- A world-writable directory without the sticky bit lets any user delete or replace the files of other users. The auditor reports it as `PERM-002`.
- `ls -l` shows the special bits in the execute position:

| Bit | Octal | With execute | Without execute |
|-----|-------|--------------|-----------------|
| setuid | `4000` | `s` in the owner class | `S` |
| setgid | `2000` | `s` in the group class | `S` |
| sticky | `1000` | `t` in the others class | `T` |

- `rwsr-xr-x` is mode `4755`. `rwxrwxrwt` on a directory is mode `1777`.
- A capital letter is a warning sign. It means the special bit is set, but the matching execute bit is not.

## 4. `umask`
- The `umask` is a per-process mask. When a program creates a file, the kernel clears the bits of the `umask` from the requested mode.
- The formula is `mode = requested & ~umask`. A program can only remove bits this way. It cannot add bits.
- Programs usually request `0666` for a file and `0777` for a directory.

| `umask` | New file | New directory | Meaning |
|---------|----------|---------------|---------|
| `022` | `644` | `755` | Others can read |
| `027` | `640` | `750` | Group can read, others have no access |
| `077` | `600` | `700` | Only the owner has access |
| `002` | `664` | `775` | Group can write |
| `000` | `666` | `777` | Everyone can write |

```python
def apply_umask(requested: int, umask: int) -> int:
    return requested & ~umask & 0o7777
```
- Check the value with the shell: `umask` prints it, `umask 077` sets it for the current shell and its children.
- Set a safe value for a service in its unit file (`UMask=0027`) or at the start of the program with `os.umask(0o077)`.
- A bad `umask` is an upstream cause. The program creates a secret with a wide mode, and a later `chmod` comes too late. Another user can read the file in between.
- The safe pattern is to request the narrow mode when the file is created: `os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)`.
- The auditor uses two rules. `PERM-006` (medium) reports a `umask` that leaves write access for group or others. `PERM-007` (low) reports a `umask` that leaves read access for others.

## 5. setuid and setgid programs
- A setuid program runs with the effective UID of the file owner, not of the caller. A setgid program does the same with the group.
- This is how `passwd` can change `/etc/shadow` for a normal user. It is also a large risk. The program runs in the environment of a user that it does not trust: the arguments, the environment variables, the current directory, and the open files.
- A bug in a setuid-root program gives root to the attacker. Every setuid file is part of the attack surface.
- A setuid program can drop its privilege with the three IDs from section 1. It calls `setresuid` to give the effective ID back to the real ID, and it does this before it handles any input that it does not trust. It uses `setresuid` with the real ID for all three values when it does not need the privilege again.
- The kernel ignores the setuid bit on a shell script. It also ignores the bit on a file system that is mounted with `nosuid`. Use `nosuid` on `/tmp`, `/home`, and on removable media.
- The setuid bit is cleared when a process writes to the file. This stops an attacker from patching a setuid binary by writing to it as a normal user.
- Find the files on a host:
```bash
find / -xdev \( -perm -4000 -o -perm -2000 \) -type f -ls 2>/dev/null
```
- Keep a short allowlist of programs that must be setuid on your system. Everything else is a finding. `permaudit.py` reports the rest as `PERM-003` (setuid, high) and `PERM-004` (setgid executable, medium).
- Modern systems reduce the need for setuid. Use a file capability (section 7), a service with a socket, or `sudo` instead.

## 6. Access control lists (ACLs)
- Mode bits have only three classes. An ACL adds entries for named users and named groups, so you can share a file with one more person without a new group.
- The manual page `acl(5)` defines the entry types:

| Entry | Text form | Applies to |
|-------|-----------|------------|
| `ACL_USER_OBJ` | `user::rw-` | The owner |
| `ACL_USER` | `user:lisa:rw-` | A named user |
| `ACL_GROUP_OBJ` | `group::r--` | The owning group |
| `ACL_GROUP` | `group:dev:rw-` | A named group |
| `ACL_MASK` | `mask::r--` | The upper limit for the entries of named users, owning group, and named groups |
| `ACL_OTHER` | `other::---` | Everyone else |

- The mask caps the rights of named users and groups. An entry `user:lisa:rw-` with `mask::r--` gives `lisa` the effective right `r--`.
- When a file has an ACL, `ls -l` shows a `+` after the mode. The group digits of the mode now show the mask, not the owning group. A `chmod g-w` changes the mask.
- This is a common trap. A `chmod` on a file with an ACL changes the mask. The change can remove the effective rights of every named user.
- The kernel checks in this order: the owner, then a named user (and the mask), then the groups (and the mask), then others.
- A directory can have a default ACL. New files and directories inside take it as their access ACL.
- Use the tools `getfacl` and `setfacl` from the `acl` package:
```bash
setfacl -m u:lisa:rw report.txt        # add an entry
setfacl -d -m g:dev:rwx shared/        # default ACL for new files
getfacl report.txt
```
- These tools are not installed on every system, and this module does not need them. The auditor reads only mode bits. A file with an ACL can be more open than its mode shows. Read the ACL when the mode looks closed.

## 7. Capabilities
- Historically, UID `0` was all-powerful. Linux splits this power into capabilities. The manual page `capabilities(7)` lists them.
- Examples that matter for developers:

| Capability | Allows |
|------------|--------|
| `CAP_NET_BIND_SERVICE` | Bind a socket to a port below 1024 |
| `CAP_NET_RAW` | Use RAW and PACKET sockets |
| `CAP_CHOWN` | Change the owner of any file |
| `CAP_DAC_OVERRIDE` | Skip the read, write, and execute checks of files |
| `CAP_SETUID` | Change the process UID to any value |
| `CAP_SYS_ADMIN` | A very large set of administration tasks |

- The manual page warns that you should not choose `CAP_SYS_ADMIN` if you can avoid it.
- A thread has five capability sets: permitted, inheritable, effective, bounding, and ambient. The kernel checks the effective set.
- The bounding set limits what a program can gain with `execve`. A dropped capability never comes back.
- `/proc/self/status` shows the sets as hexadecimal masks: `CapInh`, `CapPrm`, `CapEff`, `CapBnd`, `CapAmb`.
```bash
grep '^Cap' /proc/self/status
```
- A normal user usually has `0000000000000000` in `CapEff`. `root` has all bits.
- A file can carry capabilities in an extended attribute (`security.capability`). Read it with `getcap`, and set it with `setcap` (root only):
```bash
sudo setcap 'cap_net_bind_service=+ep' ./webserver   # example, needs root
getcap ./webserver
```
- This is better than setuid root. The program can bind port 80, and it cannot read `/etc/shadow`.
- A file capability is a form of privilege. The auditor tool of this module does not read file capabilities. Add a check for the extended attribute when you extend it (see Going further).
- Another strong control is the `no_new_privs` flag. A process sets it with `prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)`. After this, `execve` gives no extra privilege: the setuid bit and file capabilities have no effect. A process cannot clear the flag. Children inherit it.
- Use `no_new_privs` for a service that must never gain privilege. The kernel needs it, too, before an unprivileged process can install a seccomp filter.

## 8. `sudo` and least privilege
- Least privilege means that a user, a program, and a service get only the rights that they need for the task. This limits the damage of a mistake or a compromise.
- `sudo` lets a user run a command as another user, usually root. The rules are in `/etc/sudoers` and in `/etc/sudoers.d/`. Edit them only with `visudo` (it checks the syntax), and use one file per topic.
- A rule has this form: `who where = (as whom) tags: commands`.
```text
%deploy ALL=(root) /usr/bin/systemctl restart myapp.service
backup  ALL=(root) NOPASSWD: /usr/bin/systemctl status myapp.service
```
- Rules for safe `sudoers` files:
  - Name each command with the full path. Name the arguments when you can.
  - Avoid `ALL` as the command list. `NOPASSWD: ALL` removes the last barrier. The auditor reports it as `SUDO-001` (high).
  - Avoid a wildcard in the arguments. The sudoers manual says that `*` also matches the slash and spaces. A rule such as `/usr/bin/vi /etc/app/*` also allows `/usr/bin/vi /etc/app/x /etc/shadow`. The auditor reports it as `SUDO-002` (medium).
  - Do not allow programs that start a shell or another program: editors, pagers, and many tools. Use `sudoedit` to let a user edit one file.
  - Keep `env_reset` on and set `secure_path`. A user must not bring `PATH` or `LD_PRELOAD` into a privileged command.
  - Keep the logs. `sudo` writes each use to the system log. Use I/O logging only where the policy needs it.
- A `NOPASSWD` tag applies to every command that follows it in the same entry, until a `PASSWD` tag. The linter in this module follows this rule.
- The credential cache of `sudo` lets a user run more commands for about five minutes by default after one password entry. Use `sudo -k` to end it.
- Prefer a dedicated service account and a narrow rule over the membership of a user in an administration group.

## 9. World-writable paths and `/tmp` races
- A file that every user can write is a hole in the system. Any user can change a script, a configuration file, or a library that a privileged process later reads or runs.
- The auditor reports a world-writable regular file as `PERM-001` (high). Shared directories need the sticky bit (section 3).
- A directory like `/tmp` is shared by all users. A program that uses it in an unsafe way has a race condition. The classic bug is time-of-check to time-of-use (TOCTOU).
- Unsafe pattern:
```python
path = "/tmp/report.txt"
if not os.path.exists(path):          # check
    with open(path, "w") as handle:   # use: an attacker can create a symlink here
        handle.write(secret)
```
- Between the check and the use, an attacker creates `/tmp/report.txt` as a symbolic link to a file of the victim. The program then writes into the victim file.
- Another bad habit is a predictable name such as `/tmp/app-1234.log`. The attacker plants the name before the program runs.
- Safe pattern: ask the kernel to create a new file with a random name. Fail if the name exists.
```python
import tempfile
with tempfile.NamedTemporaryFile("w") as handle:
    handle.write(secret)
```
- When you need a fixed name, ask the kernel to fail if the name exists, and refuse a symbolic link:
```python
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
```
- `mkstemp(3)` and the Python `tempfile` module use `O_EXCL`, and they create the file with mode `0600`.
- Use `tempfile.mkdtemp()` for a private directory (mode `0700`). Create the files inside it.
- Better: do not use a shared directory. Use a directory of the user (`$XDG_RUNTIME_DIR`) or a directory of the service (`RuntimeDirectory=` in a unit).
- The kernel helps with these settings (checked on the kernel documentation page for `fs`):

| Setting | Value | Effect |
|---------|-------|--------|
| `fs.protected_symlinks` | `1` | Follow a symlink in a sticky world-writable directory only if the owner matches |
| `fs.protected_hardlinks` | `1` | A user cannot make a hard link to a file that the user cannot read and write |
| `fs.protected_fifos` | `1` or `2` | Limits opening a foreign FIFO with `O_CREAT` in a sticky directory |
| `fs.protected_regular` | `1` or `2` | The same limit for regular files |
| `fs.suid_dumpable` | `0` | No core dump for a process that changed its privilege |

- A good program does not rely on these settings. They are a second layer.
- Audit private keys together with the paths. A key file with mode `0644` shows the key to every user. `ssh` refuses to use such a key. The auditor reports it as `PERM-005` (critical). It finds a key by its name (`id_rsa`, `id_ecdsa`, `id_ed25519`) or by the `-----BEGIN ... PRIVATE KEY-----` header at the start of the file.

## 10. How the auditor works
- The walk uses `os.scandir` and `entry.stat(follow_symlinks=False)`. It does not follow a symbolic link. A link in a shared folder can point anywhere. If the walk followed it, the report would show a file outside the tree.
- The walk sorts the names. The report has the same order on every run.
- Paths in the report are relative to the root of the audit, with `/` as the separator. The root itself is `.`.
- Each rule is a small function that takes a relative path and a `stat` result and returns a list of findings. This is the Strategy pattern: `audit_tree` loops over the entries and the rule functions, and a new rule needs no change in the loop.
- A finding is a frozen dataclass (a value object): `rule`, `severity`, `path`, `detail`.
- The JSON report sorts the findings by severity, then rule id, then path. It has a `summary` with a count for each severity.
- The exit code is `0` for a clean tree and `1` for any finding. This lets a pipeline stop on a problem.

| Rule | Severity | Finds |
|------|----------|-------|
| `PERM-001` | high | World-writable regular file |
| `PERM-002` | high | World-writable directory without the sticky bit |
| `PERM-003` | high | setuid file that is not in the allowlist |
| `PERM-004` | medium | setgid executable file |
| `PERM-005` | critical | Private key with group or other access |
| `PERM-006` | medium | `umask` leaves write access for group or others |
| `PERM-007` | low | `umask` leaves read access for others |
| `SUDO-001` | high | `NOPASSWD` for `ALL` commands |
| `SUDO-002` | medium | Wildcard in a command |

## 11. Standards map
| Item id | Item name | Where this module covers it |
|---------|-----------|------------------------------|
| CWE-732 | Incorrect Permission Assignment for Critical Resource | Sections 2, 4, 9; rules `PERM-001` and `PERM-005` |
| CWE-276 | Incorrect Default Permissions | Section 4; rules `PERM-006` and `PERM-007` |
| CWE-269 | Improper Privilege Management | Sections 5, 7, 8; rules `PERM-003`, `PERM-004`, `SUDO-001` |
| CWE-250 | Execution with Unnecessary Privileges | Sections 7 and 8 |
| CWE-367 | Time-of-check Time-of-use (TOCTOU) Race Condition | Section 9 |
| OWASP Top 10:2025 A02 | Security Misconfiguration | Sections 2 to 9 (permissions and defaults) |
| NIST SP 800-53 AC-6 | Least Privilege | Sections 7 and 8 |
| CIS Benchmarks | File permission and `sudo` sections of the Linux benchmarks | Rules in section 10 are examples of this kind of check |

The CIS Benchmarks differ for each distribution. Read the benchmark for your distribution before you set a policy. Do not copy the numbers of this table.

## Project tasks
Each task matches one `TODO(n)` in `project/permaudit.py`. Edit only that file.

1. `mode_string(mode)`: return the `ls -l` text, for example `-rwsr-xr-x`. Use `s` or `S`, and `t` or `T`, as in section 3. The tests check files, directories, links, and the three special bits.
2. `apply_umask(requested, umask)`: return the mode after the kernel clears the bits of the `umask`. Keep only the 12 mode bits.
3. `umask_findings(umask)`: return `PERM-006` and `PERM-007` as in section 4. Return an empty list for `077`.
4. `check_world_writable(rel, st)`: report `PERM-001` for a world-writable regular file and `PERM-002` for a directory without the sticky bit. Ignore symbolic links.
5. `check_special_bits(rel, st, allowlist)`: report `PERM-003` for the setuid bit and `PERM-004` for the setgid bit on an executable file. Skip the paths of the allowlist. A setgid directory is not a finding.
6. `check_private_key(rel, st, path)`: report `PERM-005` when a key file has any group or other bit. Use the helper `looks_like_private_key`. The public key `id_ed25519.pub` is not a private key.
7. `lint_sudoers(text)`: report `SUDO-001` and `SUDO-002`. Use the line number as the path (`line 3`). Skip comments and `Defaults` lines. Remember that a `PASSWD` tag ends a `NOPASSWD` tag.
8. `render_report(findings)`: return JSON with the keys `summary` and `findings`. The summary has the counts `critical`, `high`, `medium`, `low`, and `total`.

## Run the tests
```bash
cd solution
make test
```
Expected last line for `solution/`: `39 passed, 0 failed`. In `project/`, the same command ends with a line that has a number of failures above zero until you finish the tasks.

A test that needs a mode bit that the file system does not keep reports a skip. The runner prints a line `N skipped` before the last line. A skip is not a failure.

## Common mistakes
- You test a mode with `==` and not with a bit mask. Use `mode & stat.S_IWOTH`.
- You use `os.stat` in an audit. It follows links. Use `os.lstat`.
- You report a setgid directory as a finding. The bit is normal on a shared folder.
- You set a file to a safe mode after you write the secret. Create it with `0600` from the start.
- You test for the file with `os.path.exists` and then create it. Use `O_CREAT | O_EXCL`.
- You trust the group digits of `ls -l` when a `+` is present. They show the ACL mask.
- You give a `sudo` rule for an editor or a shell tool and think it is limited to one file.

## Going further
- Read the extended attribute `security.capability` with `os.getxattr` and report a file with `cap_sys_admin` or `cap_dac_override` as a new rule.
- Read the file with the mount options (`/proc/self/mountinfo`) and report a world-writable directory that is on a file system without `nosuid`.
- Add the check of the group of a file against a list of allowed groups.
- Write a `--fix` mode that prints (and does not run) the `chmod` commands that solve each finding.

## Verification status
- `make test` in `solution/`: `39 passed, 0 failed` (Python 3.13.5, Linux 6.18.40.1-microsoft-standard-WSL2).
- `make test` in `project/`: `15 passed, 24 failed` (starter; the tests fail until the tasks are done).
- `diff -r project/tests solution/tests`: no difference.
- NOT RUN: Python 3.15 (the local machine has Python 3.13.5; the code uses no feature of the newer version).
- NOT RUN: `getfacl` and `setfacl` (not installed on the local machine); the ACL section is based on the manual page. The auditor does not read ACLs.
- NOT RUN: `setcap` (needs root).

## Sources
- https://man7.org/linux/man-pages/man7/credentials.7.html: real, effective, saved, and filesystem IDs; supplementary groups; the file access check (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/inode.7.html: the mode bits and the meaning of setuid, setgid, and sticky on files and directories (checked 2026-12-16).
- https://man7.org/linux/man-pages/man5/acl.5.html: the ACL entry types, the mask, default ACLs, and the access check order (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/capabilities.7.html: the capability sets, the bounding set, the examples of capabilities, and the warning about `CAP_SYS_ADMIN` (checked 2026-12-16).
- https://www.kernel.org/doc/html/latest/userspace-api/no_new_privs.html: the `no_new_privs` flag: effect, inheritance, and that it cannot be cleared (checked 2026-12-16).
- https://www.sudo.ws/docs/man/sudoers.man/: `NOPASSWD` scope, wildcard matching, `env_reset`, `secure_path`, `sudoedit`, and the order of rules (checked 2026-12-16).
- https://www.kernel.org/doc/html/latest/admin-guide/sysctl/fs.html: values of `protected_symlinks`, `protected_hardlinks`, `protected_fifos`, `protected_regular`, and `suid_dumpable` (checked 2026-12-16).
- https://man7.org/linux/man-pages/man3/mkstemp.3.html: `mkstemp` uses `O_EXCL` and mode `0600` (checked 2026-12-16).
- https://cwe.mitre.org/data/definitions/732.html: name and description of CWE-732 (checked 2026-12-16).
- https://cwe.mitre.org/data/definitions/377.html: CWE-377 is deprecated; the temporary file topic maps to other entries (checked 2026-12-16).
- Not confirmed on the official page (author knowledge): CWE-276, CWE-269, CWE-250, CWE-367, NIST SP 800-53 AC-6, the exact CIS control numbers, the behavior that the kernel ignores setuid on scripts and clears it on write, and the default of about five minutes for the `sudo` cache (the `sudoers` page states "about 5 minutes").

Content without a source is the author's own design.
