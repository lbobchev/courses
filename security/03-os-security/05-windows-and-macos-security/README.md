# Windows and macOS security: built-in protections and a baseline diff tool
> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** Python 3.13 (standard library only); Windows 11 security baseline 26H2 and Apple Platform Security guide (August 2026 edition) as the reading base

This module is defensive. It is a reading-heavy module with one small tool. You do not need a Windows or a macOS computer. The tool runs on Linux and reads JSON files.

## What you will build
You build `baselinediff`, a command-line tool and library. It compares two JSON files. The first file is a baseline: the settings that a device must have, each with an operator, a severity, and a standard reference. The second file is an export: the actual settings of one device.

The tool gives each baseline setting one status: `pass`, `fail`, or `missing`. It lists the exported settings that the baseline does not cover as `unmanaged`. It computes a score, prints a JSON or text report, and returns an exit code that a pipeline can use. The fixtures hold example baselines for Windows and for macOS, with settings from the sections of this module.

## What you will learn
- Explain access tokens, integrity levels, and what User Account Control (UAC) does.
- Name the UAC settings that matter and their registry values.
- Explain how attack surface reduction (ASR) rules work, and the audit-warn-block roll-out.
- Explain App Control for Business, how it differs from AppLocker, and why it is more than an antivirus.
- Explain BitLocker protectors (TPM, PIN, recovery password) and key escrow.
- Explain System Integrity Protection, Gatekeeper and notarization, consent in macOS, and FileVault.
- Use a security baseline from a vendor or from the CIS and mSCP projects, and explain why a baseline needs tuning.
- Write a drift detector with typed comparisons, a severity model, and an exit code.

## Before you start
### Prerequisites (skills)
- You can read JSON and write Python functions with dictionaries and lists.
- You can run `python3 -m unittest` and read a test failure.
- You know what a user account, a group, and an administrator are.
- Recap: a security baseline is a list of recommended settings. Drift is the difference between the baseline and the real device. A device-management service (MDM, mobile device management) pushes settings to many devices and reads their state.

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
make demo          # text report for a drifted Windows export
python3 -m baselinediff fixtures/macos-baseline.json fixtures/macos-export-good.json
```

## 1. Windows: accounts, tokens and integrity levels
- A user who signs in gets an access token. The token holds the user security identifier (SID), the group SIDs, and the privileges.
- Every process runs with a token. A child process inherits the token of the parent.
- Mandatory Integrity Control (MIC) adds a second check. Windows evaluates it before the discretionary access control list (DACL) of an object.
- There are four integrity levels: low, medium, high, and system. A standard user process runs at medium. An elevated process runs at high. A system service runs at system.
- A process with a lower level cannot write to an object with a higher level, even if the DACL allows it. By default, the system labels each object with "no write up".
- A new process gets the lower of two levels: the level of the user and the level of the executable file. A low-integrity program stays low, even when an administrator starts it.
- Browsers use low integrity and app containers for the parts that handle untrusted content. A flaw in that part then has a smaller effect.
- Rule for developers: use a standard account for daily work. Use elevation only for the task that needs it.

## 2. User Account Control
- User Account Control (UAC) limits the effect of malicious code that runs with the rights of an administrator.
- An administrator signs in and gets two tokens. One is the filtered (standard) token. One is the full administrator token. Admin Approval Mode uses the filtered token by default.
- When an action needs the full token, Windows shows an elevation prompt. A standard user must give administrator credentials. An administrator gives consent.
- The prompt can use the secure desktop. Other processes cannot draw on it or click on it.
- A child process inherits the token of the parent, so an elevated process starts elevated children.

The settings are in `Computer Configuration > Windows Settings > Security Settings > Local Policies > Security Options`. The registry path is `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System`.

| Setting | Registry value | Microsoft default | Baseline value in the fixture |
|---------|----------------|-------------------|-------------------------------|
| Run all administrators in Admin Approval Mode | `EnableLUA` | `1` (enabled) | `1` |
| Admin Approval Mode for the built-in Administrator account | `FilterAdministratorToken` | `0` (disabled) | `1` |
| Behavior of the elevation prompt for administrators | `ConsentPromptBehaviorAdmin` | `5` (consent for non-Windows binaries) | `2` (consent on the secure desktop) |
| Behavior of the elevation prompt for standard users | `ConsentPromptBehaviorUser` | `3` (credentials) | `0` (deny automatically) |
| Switch to the secure desktop when prompting | `PromptOnSecureDesktop` | `1` | `1` |
| Allow UIAccess applications to prompt without the secure desktop | `EnableUIADesktopToggle` | `0` | `0` |

- If `EnableLUA` is `0`, Admin Approval Mode and all related UAC settings are off. Windows tells the user that the security of the system is reduced.
- The Microsoft security baseline values in the fixture come from the Azure Policy guest configuration baseline page. It lists the same registry names and gives CIS and STIG ids for them.
- Administrator protection is a newer feature. It is an Admin Approval Mode type that you choose with the policy "Configure type of Admin Approval Mode". The device must restart to apply it. The feature adds two events under the `Microsoft-Windows-LUA` provider.
- UAC is not a security boundary against a determined local attacker in all cases. Use it as one layer, with application control and a standard user account.

## 3. Microsoft Defender and attack surface reduction rules
- Attack surface reduction (ASR) rules block risky behavior that malware often uses. Examples: Office starting child processes, scripts that start downloaded programs, and credential theft from the Local Security Authority Subsystem Service (LSASS).
- A rule has a GUID. Each rule has a name in Intune, an advanced hunting action type, and dependencies (for example Microsoft Defender Antivirus, or cloud protection).
- A rule has a mode. The modes are: not configured or disabled, audit, warn, and block. Some rules do not support the warn mode.
- Examples (exact names and GUIDs from the Microsoft reference):

| Rule | GUID |
|------|------|
| Block credential stealing from the Windows local security authority subsystem | `9e6c4e1f-7d60-472f-ba1a-a39ef669e4b2` |
| Block all Office applications from creating child processes | `d4f940ab-401b-4efc-aadc-ad5f3c50688a` |
| Block execution of potentially obfuscated scripts | `5beb7efe-fd9a-4556-801d-275e5ffc04cc` |
| Block process creations originating from PSExec and WMI commands | `d1e49aac-8f56-4280-b9ba-993a6d77406c` |
| Block abuse of exploited vulnerable signed drivers (Device) | `56a863a9-875e-4185-98a7-b882c64b5ce5` |

- The Microsoft reference groups the rules into "Standard protection rules" (three rules, including the LSASS and the vulnerable driver rules) and "Other ASR rules".
- If you turn on LSA protection (and Credential Guard), the LSASS rule is not required. The two controls work in a similar way.
- Roll-out in rings, as Microsoft advises:
  1. Turn on the rule in audit mode on a small ring.
  2. Read the rule activity and add exclusions where needed.
  3. Move the rule to warn or block mode on that ring.
  4. Repeat the sequence for the next ring.
- A rule exclusion is better than turning a rule off. Warn mode lets a user click through. You see what block mode would stop, with less disruption.
- The tool stores the rule mode as text (`Block`, `Warn`, `Audit`, `Disabled`). A real export uses the numeric values of the policy. Read the "configure ASR rules" page for the numbers. This module does not repeat them.

## 4. App Control for Business and AppLocker
- Application control changes the default. Normal antivirus lets code run unless the engine says it is bad. Application control lets code run only if the policy says so.
- App Control for Business (earlier names: Windows Defender Application Control, Device Guard, configurable code integrity) controls drivers and applications. It covers scripts, Windows Installer files, and PowerShell, which runs in Constrained Language Mode under the policy.
- A policy rule can use: the signing certificate, the file attributes (original file name, version, hash), the reputation from the Intelligent Security Graph, the managed installer, or the path.
- The policy applies to the whole device and to all users.
- Two modes: audit mode logs what the policy would block; enforced mode blocks and logs. Always start with audit mode.
- Supplemental policies add exceptions to a base policy, for example for one team.
- Smart App Control (Windows 11 version 22H2 and later) is the consumer form. It is built on App Control for Business. It starts in evaluation mode.
- AppLocker is older. It still gets security fixes, but no new features. Microsoft advises App Control for Business where you can use it. AppLocker is useful for per-user and per-group rules on shared computers.
- Application control does not replace antivirus. Use both.
- Developer note: unsigned internal tools are a problem for application control. Sign your internal applications, or use a managed installer or a signed catalog.

## 5. BitLocker
- BitLocker encrypts a volume. It protects data when a disk or a device is lost or stolen.
- The data is encrypted with a full volume encryption key. A volume master key protects that key. One or more key protectors protect the volume master key.
- Protector types: the Trusted Platform Module (TPM), TPM plus PIN, a startup key on a USB drive, and a recovery password.
- The TPM releases the key only when the boot components are as expected. A changed boot file causes recovery mode.
- A PIN is a second factor. It has 4 to 20 digits. An enhanced PIN uses the full keyboard character set. Microsoft says that on new hardware that meets the Windows Hardware Compatibility Program requirements, TPM-only is likely enough when you add device lockout policies. Older hardware may need a PIN.
- The recovery password has 48 digits in eight groups. Without it, a locked drive cannot be recovered.
- Store the recovery information in Microsoft Entra ID, Active Directory Domain Services (AD DS), a Microsoft account, or another safe place. Do not keep a startup key and a recovery key on the same USB drive.
- After a recovery event, find the root cause. A boot file change can come from an intended BIOS update or from malware. Suspend and resume BitLocker to reset the platform validation.
- Useful commands (run on Windows, as administrator):

```text
manage-bde.exe -status
manage-bde.exe -protectors -get C:
```

- The fixture checks three things: protection is on, the recovery password is escrowed, and TPM plus PIN is in use (low severity).

## 6. Microsoft security baselines
- Microsoft publishes security baselines for Windows 11, Windows 10, Windows Server, Microsoft 365 Apps, and Microsoft Edge. The Security Compliance Toolkit (SCT) bundles the baselines and tools. The tools include Policy Analyzer and Local Group Policy Object (LGPO).
- The Windows 11 baselines in the SCT list include versions 23H2, 24H2, 25H2, and 26H2. The Windows Server list includes Windows Server 2025.
- Baseline principles, in short: the baseline is for managed organizations where users are not administrators; it enforces a setting only if it stops a current threat and does not cause worse operational problems; it enforces a default only if an authorized user can otherwise set an unsafe value.
- Deliver a baseline with Group Policy, Configuration Manager, or Intune. The Intune baseline contains the settings that apply to Windows devices managed by Intune. Settings for domain controllers are not in it.
- A Microsoft baseline is not "CIS compliant" in a strict sense. There is no one-to-one mapping. Microsoft talks to CIS and other bodies when it makes its recommendations.
- Intune also has a CIS audit baseline (in preview). It finds gaps. It does not configure settings and it does not certify compliance.
- Always test a baseline in audit or in a pilot ring. A baseline is a starting point that you adapt.

## 7. macOS: System Integrity Protection
- System Integrity Protection (SIP) is a kernel-level mechanism. It limits changes to critical system files, and it restricts what even root can write.
- SIP is separate from Kernel Integrity Protection, which is a hardware feature of Apple silicon.
- Turning off SIP needs the recovery environment. On an Intel-based Mac, turning it off removes protection for all partitions of the physical storage device.
- Check the state with `csrutil status`. A developer needs SIP off only in rare cases. Leave it on.
- The fixture sets `mac.sip_enabled` to `true` with severity `critical`.

## 8. macOS: Gatekeeper, notarization and runtime protection
- Gatekeeper checks software that comes from outside the App Store. It checks that the developer is identified, that Apple notarized the software, and that nobody changed it.
- Notarization means that the developer uploaded the software to Apple. Apple scans it for known malicious content and returns a ticket. Gatekeeper uses the ticket.
- Gatekeeper asks for user approval the first time a downloaded app opens. It tracks the origin of files that downloaded software writes.
- Users and organizations can limit Macs to App Store apps or allow identified developers. A device-management service can restrict the choice. Gatekeeper can be turned off, so the baseline checks it.
- Runtime protection shields system files, resources, and the kernel from the app space. App Store apps run in a sandbox.
- Check the Gatekeeper state with `spctl --status`.
- For developers: sign your Mac software with a Developer ID, notarize it, and test the download path on a clean Mac.

## 9. macOS: consent for data access, and FileVault
- Since macOS 10.15, apps need user consent to read the Documents, Downloads, and Desktop folders, iCloud Drive, and network volumes. This system is often called TCC (Transparency, Consent, and Control). The name is not in the Apple page that this module read.
- Apps that need access to the whole storage device must be added by the user. Accessibility and automation also need permission.
- Users change the settings in System Settings, under Privacy and Security. A device-management service can set a policy for some of these controls. The Apple page does not describe this, so read your MDM documentation.
- FileVault encrypts the volume with AES-XTS. On a Mac with Apple silicon or a T2 chip, the Secure Enclave handles the keys. The key protection uses the login password and the hardware UID.
- Without FileVault, the volume is still encrypted, but the key depends only on the hardware. FileVault adds the user credential, so the data is safe if someone moves the drive to another computer.
- FileVault makes a 24-character recovery key. A management service can escrow it. An administrator can set key rotation as policy.
- Check the state with `fdesetup status`. The fixture checks `mac.filevault_on` with severity `high`.

## 10. The macOS Security Compliance Project and device management
- The macOS Security Compliance Project (mSCP) is an open-source project of NIST. It derives its rules from NIST SP 800-53 Rev. 5.
- It provides baselines such as CIS Benchmarks (Level 1 and Level 2), NIST SP 800-53, DISA STIG, CNSSI 1253, and NIST SP 800-171.
- It generates configuration profiles, Declarative Device Management (DDM) assets, documentation, and compliance scripts for rules that a profile cannot enforce.
- The workflow: choose a baseline, remove or change the rules that do not fit, generate the files, deploy them with MDM, then run the compliance script to measure drift.
- Device management in short: on Windows, Group Policy and Intune push settings. On macOS, an MDM service pushes configuration profiles and DDM declarations. On both, a baseline is only useful if you measure the real state.
- The settings ids in the fixtures are the author's own ids. They are not the rule ids of mSCP.

## 11. Designing a baseline diff
- A baseline entry needs: a stable id, a readable name, an expected value, an operator, a severity, and a source reference.
- Operators: `eq` and `ne` for exact values; `in` and `not_in` for lists; `gte` and `lte` for numbers.
- Types matter. In JSON, `true` and `1` are different. In Python, `True == 1` is true. A diff tool must not treat a Boolean as a number. A string `"14"` is not the number `14`.
- Three states are not enough. A setting that the export does not contain is `missing`. It is not a pass. It is not the same as a wrong value, because the data source may be broken.
- Settings in the export that the baseline does not know are `unmanaged`. They give information. They do not fail the run.
- The score is `pass / (pass + fail + missing)`. Unmanaged settings do not change it.
- The exit code uses a threshold. `--fail-on high` fails the run for any `fail` or `missing` result of severity `high` or `critical`.
- Compare only the same platform. A Windows baseline and a macOS export are an error (exit code 2).
- Treat the export as untrusted input. Validate it. Do not use `eval`.
- A baseline report is evidence for an audit. Keep the baseline version and the host name in it.

## 12. Worked example: read a drift report
Run `make demo` in `solution/`. The report is for the host `ws-demo-02`. These lines show how to read it.

```text
FAIL       [critical] uac.enable_lua: expected eq 1, found 0
FAIL       [high] asr.lsass_credential_theft: expected eq 'Block', found 'Audit'
MISSING    [high] bitlocker.recovery_key_escrowed: expected eq True
FAIL       [medium] account.min_password_length: expected gte 14, found '14'
UNMANAGED  local.extra_setting = 'x'
```

- `uac.enable_lua` is critical. With the value `0`, Admin Approval Mode is off, so every administrator process runs with the full token. Fix this first.
- `asr.lsass_credential_theft` is in audit mode. The rule logs the events, but it does not block them. This is correct during a roll-out. It is a gap when the roll-out has ended. Check if LSA protection makes the rule not required.
- `bitlocker.recovery_key_escrowed` is missing. The export has no value. Find out if the data source is broken, or if the device does not report this setting. A missing value is not a pass.
- `account.min_password_length` fails because the exported value is a string. The check is correct: a tool that reads `"14"` as `14` hides an export bug.
- `local.extra_setting` is unmanaged. Decide if the baseline needs a new entry, or if the setting is local noise.
- The score is `pass / (pass + fail + missing)`. For this host it is `47.1`.
- Compare the drifted export with `windows-export-good.json` and see which values changed. Then write one more test for a setting of your own.

## 13. A short checklist for a developer workstation
Use this list as a start. It is the author's own summary of the sections above.
1. Use a standard account for daily work. Turn on UAC at the default or a stricter level. Do not turn it off to make a tool run.
2. Turn on disk encryption (BitLocker or FileVault). Store the recovery information in a place that is not on the device.
3. Keep the operating system and the browser up to date. Turn on automatic updates.
4. Leave SIP and Gatekeeper on. Sign and notarize the software that you ship for macOS.
5. Sign the tools that you ship for Windows. Unsigned tools are hard to allow under application control.
6. Use the vendor baseline for the managed fleet. Add your own exceptions with a reason and an expiry date.
7. Measure drift on a schedule. A baseline that nobody measures is a document, not a control.

## 14. Standards map

| Item id | Item name | Where this module covers it |
|---------|-----------|-----------------------------|
| CIS Microsoft Windows Benchmarks, 2.3.17.x | User Account Control settings | Section 2; fixture ids `uac.*` |
| DISA STIG (Windows), V-93435 and related | UAC findings (via the Microsoft baseline page) | Section 2 |
| Microsoft security baselines (Windows 11 26H2) | Baseline principles, SCT, Intune MDM baseline | Section 6 |
| Microsoft Defender ASR rules reference | Rules, GUIDs, modes | Section 3; fixture ids `asr.*` |
| App Control for Business | Application control policies | Section 4; fixture id `appcontrol.mode` |
| BitLocker | Protectors, recovery, escrow | Section 5; fixture ids `bitlocker.*` |
| Apple Platform Security guide | SIP, Gatekeeper, FileVault, file access consent | Sections 7 to 9; fixture ids `mac.*` |
| macOS Security Compliance Project | Baselines, profiles, scripts | Section 10 |
| NIST SP 800-53 Rev. 5 | Security controls (the base of mSCP) | Section 10 |

## Project tasks
Open `project/`. Each `TODO(n)` matches the task `n`.
1. `TODO(1)`, `baselinediff/loader.py`: write `validate_baseline`. Require `platform`, `name`, and `settings`. Each setting needs `id` (unique), `name`, `expected` (the value can be `null`), and `severity` (`low`, `medium`, `high`, `critical`). The `operator` is optional and defaults to `eq`. Operators `in` and `not_in` need a list. Add the default `standard` of `""`. Raise `BaselineError` with a clear message.
2. `TODO(2)`, `baselinediff/compare.py`: write `evaluate(operator, actual, expected)`. A Boolean never equals a number. `gte` and `lte` return `False` for values that are not numbers. Raise `BaselineError` for an unknown operator.
3. `TODO(3)`: write `diff(baseline, export)`. Return one `Result` for each baseline setting. Use `pass`, `fail`, or `missing`. Then add one `unmanaged` result for each extra exported key, in sorted order. Use severity `info` for these. Raise `BaselineError` if the platforms differ.
4. `TODO(4)`, `baselinediff/report.py`: write `summarize` and `exit_code`. Order: gaps (`fail` and `missing`) first, by severity (highest first) and id; then `pass`; then `unmanaged`. Round the score to one decimal. A report with nothing to check scores `100.0`.
5. `TODO(5)`: write `render_text`. The first line names the host and the baseline. The second line gives the score and the four counts. Then write one line for each gap and unmanaged setting. Do not list passes.

Rules for the work:
- Read the tests first. Do not change the files in `tests/` or `fixtures/`.
- Keep the functions small. One function does one job.

## Run the tests
```bash
make test
```
- The last line has the form `N passed, M failed`.
- In `project/`, at the start, you see `3 passed, 38 failed`.
- In `solution/`, you see `41 passed, 0 failed`.
- `make demo` in `solution/` prints a text report. It exits with a failure code because the drifted export has gaps. This is expected.
- `make clean` removes the `__pycache__` folders.

## Common mistakes
- Treating `missing` as a pass. A missing value means that you do not know.
- Comparing `True` with `1`. Python says they are equal. The registry and the JSON file do not.
- Stopping at the first failure. A report must list all gaps.
- Letting unmanaged settings lower the score. They are information.
- Turning on an ASR rule or an App Control policy in block mode on all devices on day one. Start in audit mode.
- Storing the BitLocker recovery key only on the device it protects.
- Copying a baseline without a pilot. Some settings break line-of-business applications.
- Turning off SIP, Gatekeeper, or UAC "for a moment" and not turning it on again.
- Using the baseline id of one vendor for another vendor. The Microsoft baseline, the CIS Benchmark, and the DISA STIG are different documents.

## Going further
- Add a `--ignore` file with setting ids that the organization accepts as exceptions, each with a reason and an expiry date.
- Add an operator `matches` for a regular expression, with a length limit for the pattern.
- Add a CSV or a JUnit XML output for a CI system.
- Read the ASR configuration page and store the numeric policy values in the export.
- Read the mSCP rule list and map your macOS ids to the rule ids.
- Compare two exports of the same host over time, and report only the changes.

## Verification status
- `make test` in `solution/`: `41 passed, 0 failed`.
- `make test` in `project/`: `3 passed, 38 failed` (the starter fails on purpose).
- `diff -r project/tests solution/tests` and `diff -r project/fixtures solution/fixtures`: no difference.
- NOT RUN: any command in sections 5, 7, and 8 (`manage-bde.exe`, `csrutil`, `spctl`, `fdesetup`). The module has no Windows or macOS computer. The commands come from the documentation.
- The fixture values are examples. They are not a complete or a certified baseline.

## Sources
- https://learn.microsoft.com/windows/win32/secauthz/mandatory-integrity-control - four integrity levels, labels, no-write-up default, process creation rule (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/application-security/application-control/user-account-control/settings-and-configuration - UAC settings, registry values, defaults (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/application-security/application-control/user-account-control/how-it-works - UAC token behavior and integrity levels (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/application-security/application-control/administrator-protection/ - Administrator protection configuration and events (checked 2026-12-16).
- https://learn.microsoft.com/azure/governance/policy/samples/guest-configuration-baseline-windows - baseline values and CIS and STIG ids for UAC settings (checked 2026-12-16).
- https://learn.microsoft.com/defender-endpoint/attack-surface-reduction-rules-reference - rule names, GUIDs, standard protection rules, warn mode limits, LSA protection note (checked 2026-12-16).
- https://learn.microsoft.com/defender-endpoint/attack-surface-reduction-rules-deployment-implement - audit to block roll-out, rings, exclusions, warn mode (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/application-security/application-control/app-control-for-business/appcontrol - App Control for Business, Smart App Control, editions (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/application-security/application-control/app-control-for-business/appcontrol-and-applocker-overview - rule types, AppLocker status, when to use each (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/operating-system-security/data-protection/bitlocker/faq - protectors, PIN length, recovery password, escrow, key hierarchy (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/operating-system-security/data-protection/bitlocker/recovery-process - recovery root cause analysis, `manage-bde.exe -status` (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/operating-system-security/device-management/windows-security-configuration-framework/windows-security-baselines - baseline principles (checked 2026-12-16).
- https://learn.microsoft.com/windows/security/operating-system-security/device-management/windows-security-configuration-framework/security-compliance-toolkit-10 - SCT contents and baseline versions (checked 2026-12-16).
- https://learn.microsoft.com/intune/device-security/security-baselines/overview - Intune baselines are not strictly CIS or NIST compliant; CIS audit baseline preview (checked 2026-12-16).
- https://support.apple.com/guide/security/ - Apple Platform Security guide, August 2026 edition; SIP is listed under additional macOS system security capabilities (checked 2026-12-16).
- https://support.apple.com/guide/security/gatekeeper-and-runtime-protection-sec5599b66df/web - Gatekeeper, notarization, runtime protection (checked 2026-12-16).
- https://support.apple.com/guide/security/controlling-app-access-to-files-secddd1d86a6/web - consent for protected folders, full storage access, FileVault policy by MDM (checked 2026-12-16).
- https://support.apple.com/guide/security/volume-encryption-with-filevault-sec4c6dc1b6e/web - FileVault keys, Secure Enclave, recovery key, escrow (checked 2026-12-16).
- https://github.com/usnistgov/macos_security - mSCP: basis in NIST SP 800-53 Rev. 5, baselines, generated profiles, DDM assets, and scripts (checked 2026-12-16).
- SIP detail (kernel-level restriction, Intel partition note, separation from Kernel Integrity Protection) comes from a search summary of the Apple guide, not from the page itself: partly not confirmed. The commands `csrutil status`, `spctl --status`, and `fdesetup status` are not confirmed on a source page in this edition.
- The name TCC, the notarization upload and ticket detail, and the numeric ASR policy values are not confirmed on a source page in this edition.

Content without a source is the author's own design.
