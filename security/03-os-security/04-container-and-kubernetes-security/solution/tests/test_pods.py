import copy
import unittest
from pathlib import Path

from policycheck.pods import check_manifests, iter_pod_specs, load_documents

SAMPLES = Path(__file__).resolve().parent.parent / "samples"

RESTRICTED_POD = """
apiVersion: v1
kind: Pod
metadata:
  name: demo
spec:
  securityContext:
    runAsNonRoot: true
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      image: registry.example.com/app:1.0
      securityContext:
        allowPrivilegeEscalation: false
        capabilities:
          drop: ["ALL"]
"""


def ids(text):
    return sorted({f.rule_id for f in check_manifests(text)})


def mutate(old, new):
    assert old in RESTRICTED_POD
    return RESTRICTED_POD.replace(old, new)


class DiscoveryTests(unittest.TestCase):
    def test_pod_and_templates_are_found(self):
        deployment = {"kind": "Deployment", "metadata": {"name": "web"},
                      "spec": {"template": {"spec": {"containers": []}}}}
        cron = {"kind": "CronJob", "metadata": {"name": "nightly"},
                "spec": {"jobTemplate": {"spec": {"template": {"spec": {"containers": []}}}}}}
        self.assertEqual([label for label, _ in iter_pod_specs(deployment)], ["Deployment/web"])
        self.assertEqual([label for label, _ in iter_pod_specs(cron)], ["CronJob/nightly"])

    def test_other_kinds_are_ignored(self):
        self.assertEqual(iter_pod_specs({"kind": "ConfigMap", "data": {}}), [])
        self.assertEqual(iter_pod_specs({"kind": "Deployment"}), [])

    def test_multi_document_files(self):
        text = RESTRICTED_POD + "---\n" + RESTRICTED_POD.replace("name: demo", "name: second")
        self.assertEqual(len(load_documents(text)), 2)
        self.assertEqual(ids(text), [])


class RestrictedProfileTests(unittest.TestCase):
    def test_compliant_pod_has_no_findings(self):
        self.assertEqual(check_manifests(RESTRICTED_POD), [])

    def test_restricted_sample_is_clean(self):
        self.assertEqual(check_manifests((SAMPLES / "pod-restricted.yaml").read_text()), [])

    def test_missing_privilege_escalation_flag(self):
        text = mutate("        allowPrivilegeEscalation: false\n", "")
        self.assertEqual(ids(text), ["PSS-R02"])

    def test_privilege_escalation_true(self):
        text = mutate("allowPrivilegeEscalation: false", "allowPrivilegeEscalation: true")
        self.assertEqual(ids(text), ["PSS-R02"])

    def test_non_root_missing(self):
        text = mutate("    runAsNonRoot: true\n", "")
        self.assertEqual(ids(text), ["PSS-R03"])

    def test_container_value_overrides_pod_value(self):
        text = mutate("        allowPrivilegeEscalation: false\n",
                      "        allowPrivilegeEscalation: false\n        runAsNonRoot: false\n")
        self.assertEqual(ids(text), ["PSS-R03"])

    def test_run_as_user_zero(self):
        text = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    runAsUser: 0\n")
        self.assertEqual(ids(text), ["PSS-R04"])

    def test_container_run_as_user_overrides_pod(self):
        text = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    runAsUser: 0\n").replace(
            "      securityContext:\n", "      securityContext:\n        runAsUser: 1000\n", 1)
        self.assertEqual(ids(text), [])

    def test_seccomp_absent_or_unconfined(self):
        absent = mutate("    seccompProfile:\n      type: RuntimeDefault\n", "")
        unconfined = mutate("type: RuntimeDefault", "type: Unconfined")
        self.assertEqual(ids(absent), ["PSS-R05"])
        self.assertEqual(ids(unconfined), ["PSS-R05"])

    def test_container_seccomp_satisfies_rule(self):
        text = mutate("    seccompProfile:\n      type: RuntimeDefault\n", "").replace(
            "      securityContext:\n",
            "      securityContext:\n        seccompProfile:\n          type: Localhost\n", 1)
        self.assertEqual(ids(text), [])

    def test_capabilities_must_drop_all(self):
        text = mutate('drop: ["ALL"]', 'drop: ["NET_RAW"]')
        self.assertEqual(ids(text), ["PSS-R06"])

    def test_only_net_bind_service_may_be_added(self):
        allowed = mutate('drop: ["ALL"]', 'drop: ["ALL"]\n          add: ["NET_BIND_SERVICE"]')
        denied = mutate('drop: ["ALL"]', 'drop: ["ALL"]\n          add: ["CHOWN"]')
        self.assertEqual(ids(allowed), [])
        self.assertEqual(ids(denied), ["PSS-R06"])

    def test_init_containers_are_checked(self):
        text = RESTRICTED_POD + "  initContainers:\n    - name: setup\n      image: registry.example.com/setup:1.0\n"
        found = check_manifests(text)
        self.assertTrue(found)
        self.assertTrue(all("initContainers/setup" in f.location for f in found))

    def test_volume_types(self):
        text = RESTRICTED_POD + "  volumes:\n    - name: cache\n      nfs:\n        server: nfs.example.com\n        path: /x\n"
        self.assertEqual(ids(text), ["PSS-R01"])
        ok = RESTRICTED_POD + "  volumes:\n    - name: cache\n      emptyDir: {}\n"
        self.assertEqual(ids(ok), [])


class BaselineProfileTests(unittest.TestCase):
    def test_host_namespaces(self):
        for field in ("hostNetwork", "hostPID", "hostIPC"):
            with self.subTest(field=field):
                text = mutate("spec:\n", f"spec:\n  {field}: true\n")
                self.assertEqual(ids(text), ["PSS-B01"])

    def test_privileged_is_critical(self):
        text = mutate("allowPrivilegeEscalation: false", "allowPrivilegeEscalation: false\n        privileged: true")
        finding = [f for f in check_manifests(text) if f.rule_id == "PSS-B02"][0]
        self.assertEqual(finding.severity, "critical")
        self.assertEqual(finding.control, "Privileged Containers")

    def test_host_path_also_breaks_volume_types(self):
        text = RESTRICTED_POD + "  volumes:\n    - name: h\n      hostPath:\n        path: /var/run\n"
        self.assertEqual(ids(text), ["PSS-B03", "PSS-R01"])

    def test_host_ports(self):
        text = mutate("      image: registry.example.com/app:1.0\n",
                      "      image: registry.example.com/app:1.0\n      ports:\n        - containerPort: 80\n          hostPort: 80\n")
        self.assertEqual(ids(text), ["PSS-B04"])
        zero = mutate("      image: registry.example.com/app:1.0\n",
                      "      image: registry.example.com/app:1.0\n      ports:\n        - containerPort: 80\n          hostPort: 0\n")
        self.assertEqual(ids(zero), [])

    def test_proc_mount(self):
        text = mutate("allowPrivilegeEscalation: false", "allowPrivilegeEscalation: false\n        procMount: Unmasked")
        self.assertEqual(ids(text), ["PSS-B05"])

    def test_sysctls(self):
        safe = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    sysctls:\n      - name: net.ipv4.tcp_syncookies\n        value: '1'\n")
        unsafe = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    sysctls:\n      - name: kernel.msgmax\n        value: '65536'\n")
        self.assertEqual(ids(safe), [])
        self.assertEqual(ids(unsafe), ["PSS-B06"])

    def test_selinux(self):
        allowed = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    seLinuxOptions:\n      type: container_t\n")
        denied = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    seLinuxOptions:\n      type: spc_t\n")
        role = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    seLinuxOptions:\n      role: sysadm_r\n")
        self.assertEqual(ids(allowed), [])
        self.assertEqual(ids(denied), ["PSS-B07"])
        self.assertEqual(ids(role), ["PSS-B07"])

    def test_apparmor_unconfined(self):
        text = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    appArmorProfile:\n      type: Unconfined\n")
        self.assertEqual(ids(text), ["PSS-B08"])

    def test_host_process(self):
        text = mutate("    runAsNonRoot: true\n", "    runAsNonRoot: true\n    windowsOptions:\n      hostProcess: true\n")
        self.assertEqual(ids(text), ["PSS-B09"])

    def test_bad_sample_hits_many_controls(self):
        found = ids((SAMPLES / "pod-bad.yaml").read_text())
        for rule in ("PSS-B01", "PSS-B02", "PSS-B03", "PSS-R01", "PSS-R02", "PSS-R03", "PSS-R05", "PSS-R06"):
            self.assertIn(rule, found)


if __name__ == "__main__":
    unittest.main()
