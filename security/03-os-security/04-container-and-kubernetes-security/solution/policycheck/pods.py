import yaml

from .finding import Finding

POD_PATHS = {
    "Pod": ("spec",),
    "Deployment": ("spec", "template", "spec"),
    "ReplicaSet": ("spec", "template", "spec"),
    "StatefulSet": ("spec", "template", "spec"),
    "DaemonSet": ("spec", "template", "spec"),
    "Job": ("spec", "template", "spec"),
    "CronJob": ("spec", "jobTemplate", "spec", "template", "spec"),
}
CONTAINER_GROUPS = ("containers", "initContainers", "ephemeralContainers")
ALLOWED_VOLUME_TYPES = {
    "configMap", "csi", "downwardAPI", "emptyDir", "ephemeral",
    "persistentVolumeClaim", "projected", "secret",
}
SAFE_SYSCTLS = {
    "kernel.shm_rmid_forced",
    "net.ipv4.ip_local_port_range",
    "net.ipv4.ip_unprivileged_port_start",
    "net.ipv4.tcp_syncookies",
    "net.ipv4.ping_group_range",
    "net.ipv4.ip_local_reserved_ports",
    "net.ipv4.tcp_keepalive_time",
    "net.ipv4.tcp_fin_timeout",
    "net.ipv4.tcp_keepalive_intvl",
    "net.ipv4.tcp_keepalive_probes",
    "net.ipv4.tcp_rmem",
    "net.ipv4.tcp_wmem",
}
ALLOWED_SELINUX_TYPES = {"", "container_t", "container_init_t", "container_kvm_t", "container_engine_t"}
SECCOMP_TYPES = {"RuntimeDefault", "Localhost"}


def load_documents(text):
    return [doc for doc in yaml.safe_load_all(text) if isinstance(doc, dict)]


def iter_pod_specs(doc):
    path = POD_PATHS.get(doc.get("kind"))
    if path is None:
        return []
    node = doc
    for key in path:
        node = node.get(key) if isinstance(node, dict) else None
    if not isinstance(node, dict):
        return []
    name = (doc.get("metadata") or {}).get("name", "unnamed")
    return [(f"{doc['kind']}/{name}", node)]


def iter_containers(pod):
    for group in CONTAINER_GROUPS:
        for container in pod.get(group) or []:
            if isinstance(container, dict):
                yield group, container


def _sc(obj):
    return obj.get("securityContext") or {}


def _where(label, group, container):
    return f"{label} {group}/{container.get('name', '?')}"


def _effective(pod, container, key):
    value = _sc(container).get(key)
    return value if value is not None else _sc(pod).get(key)


def check_host_process(label, pod):
    findings = []
    scopes = [(label, pod)] + [(_where(label, g, c), c) for g, c in iter_containers(pod)]
    for where, scope in scopes:
        if (_sc(scope).get("windowsOptions") or {}).get("hostProcess") is True:
            findings.append(Finding("PSS-B09", "high", "HostProcess",
                                    "windowsOptions.hostProcess must be false", where))
    return findings


def check_host_namespaces(label, pod):
    findings = []
    for field in ("hostNetwork", "hostPID", "hostIPC"):
        if pod.get(field) is True:
            findings.append(Finding("PSS-B01", "high", "Host Namespaces",
                                    f"{field} must be false", label))
    for group, container in iter_containers(pod):
        if container.get("hostCgroupNamespace") is True:
            findings.append(Finding("PSS-B01", "high", "Host Namespaces",
                                    "hostCgroupNamespace must be false", _where(label, group, container)))
    return findings


def check_privileged(label, pod):
    return [
        Finding("PSS-B02", "critical", "Privileged Containers",
                "privileged must be false", _where(label, group, container))
        for group, container in iter_containers(pod)
        if _sc(container).get("privileged") is True
    ]


def check_host_path(label, pod):
    return [
        Finding("PSS-B03", "high", "HostPath Volumes",
                f"volume {volume.get('name', '?')} uses hostPath", label)
        for volume in pod.get("volumes") or []
        if isinstance(volume, dict) and "hostPath" in volume
    ]


def check_host_ports(label, pod):
    findings = []
    for group, container in iter_containers(pod):
        for port in container.get("ports") or []:
            if isinstance(port, dict) and port.get("hostPort"):
                findings.append(Finding("PSS-B04", "medium", "Host Ports",
                                        f"hostPort {port['hostPort']} must be 0 or unset",
                                        _where(label, group, container)))
    return findings


def check_proc_mount(label, pod):
    return [
        Finding("PSS-B05", "high", "/proc Mount Type",
                "procMount must be Default", _where(label, group, container))
        for group, container in iter_containers(pod)
        if _sc(container).get("procMount") not in (None, "Default")
    ]


def check_sysctls(label, pod):
    return [
        Finding("PSS-B06", "medium", "Sysctls",
                f"sysctl {item.get('name')} is not in the safe list", label)
        for item in _sc(pod).get("sysctls") or []
        if isinstance(item, dict) and item.get("name") not in SAFE_SYSCTLS
    ]


def check_selinux(label, pod):
    findings = []
    scopes = [(label, pod)] + [(_where(label, g, c), c) for g, c in iter_containers(pod)]
    for where, scope in scopes:
        options = _sc(scope).get("seLinuxOptions") or {}
        if (options.get("type") or "") not in ALLOWED_SELINUX_TYPES:
            findings.append(Finding("PSS-B07", "medium", "SELinux",
                                    f"seLinuxOptions.type {options['type']} is not allowed", where))
        if options.get("user") or options.get("role"):
            findings.append(Finding("PSS-B07", "medium", "SELinux",
                                    "seLinuxOptions.user and role must be unset", where))
    return findings


def check_apparmor(label, pod):
    findings = []
    scopes = [(label, pod)] + [(_where(label, g, c), c) for g, c in iter_containers(pod)]
    for where, scope in scopes:
        profile = _sc(scope).get("appArmorProfile") or {}
        if profile.get("type") not in (None, "RuntimeDefault", "Localhost"):
            findings.append(Finding("PSS-B08", "medium", "AppArmor",
                                    f"appArmorProfile.type {profile.get('type')} is not allowed", where))
    return findings


def check_volume_types(label, pod):
    findings = []
    for volume in pod.get("volumes") or []:
        if not isinstance(volume, dict):
            continue
        kinds = set(volume) - {"name"}
        if not kinds & ALLOWED_VOLUME_TYPES:
            findings.append(Finding("PSS-R01", "medium", "Volume Types",
                                    f"volume {volume.get('name', '?')} has a type that restricted does not allow", label))
    return findings


def check_privilege_escalation(label, pod):
    return [
        Finding("PSS-R02", "high", "Privilege Escalation",
                "allowPrivilegeEscalation must be false", _where(label, group, container))
        for group, container in iter_containers(pod)
        if _sc(container).get("allowPrivilegeEscalation") is not False
    ]


def check_run_as_non_root(label, pod):
    return [
        Finding("PSS-R03", "high", "Running as Non-root",
                "runAsNonRoot must be true", _where(label, group, container))
        for group, container in iter_containers(pod)
        if _effective(pod, container, "runAsNonRoot") is not True
    ]


def check_run_as_user(label, pod):
    return [
        Finding("PSS-R04", "high", "Running as Non-root user",
                "runAsUser must not be 0", _where(label, group, container))
        for group, container in iter_containers(pod)
        if _effective(pod, container, "runAsUser") == 0
    ]


def check_seccomp(label, pod):
    findings = []
    for group, container in iter_containers(pod):
        profile = _sc(container).get("seccompProfile") or _sc(pod).get("seccompProfile") or {}
        if profile.get("type") not in SECCOMP_TYPES:
            findings.append(Finding("PSS-R05", "medium", "Seccomp",
                                    "seccompProfile.type must be RuntimeDefault or Localhost",
                                    _where(label, group, container)))
    return findings


def check_capabilities(label, pod):
    findings = []
    for group, container in iter_containers(pod):
        caps = _sc(container).get("capabilities") or {}
        where = _where(label, group, container)
        if "ALL" not in (caps.get("drop") or []):
            findings.append(Finding("PSS-R06", "medium", "Capabilities",
                                    "capabilities.drop must include ALL", where))
        extra = [name for name in caps.get("add") or [] if name != "NET_BIND_SERVICE"]
        if extra:
            findings.append(Finding("PSS-R06", "medium", "Capabilities",
                                    f"capabilities.add may only hold NET_BIND_SERVICE, found {', '.join(extra)}", where))
    return findings


CHECKS = (
    check_host_process, check_host_namespaces, check_privileged, check_host_path,
    check_host_ports, check_proc_mount, check_sysctls, check_selinux, check_apparmor,
    check_volume_types, check_privilege_escalation, check_run_as_non_root,
    check_run_as_user, check_seccomp, check_capabilities,
)


def check_manifests(text):
    findings = []
    for doc in load_documents(text):
        for label, pod in iter_pod_specs(doc):
            for check in CHECKS:
                findings.extend(check(label, pod))
    return findings
