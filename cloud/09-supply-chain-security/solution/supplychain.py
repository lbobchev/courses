import hashlib
import json

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PROVENANCE_TYPE = "https://slsa.dev/provenance/v1"


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def check_statement(statement):
    problems = []
    if statement.get("_type") != STATEMENT_TYPE:
        problems.append("wrong _type")
    if statement.get("predicateType") != PROVENANCE_TYPE:
        problems.append("wrong predicateType")
    if not statement.get("subject"):
        problems.append("no subject")
    if not isinstance(statement.get("predicate"), dict):
        problems.append("no predicate")
    return problems


def check_subject(statement, artifact_sha256):
    for subject in statement.get("subject", []):
        if subject.get("digest", {}).get("sha256") == artifact_sha256:
            return []
    return ["no subject has the artifact sha256"]


def check_builder(statement, policy):
    builder = statement["predicate"]["runDetails"]["builder"].get("id")
    if builder != policy["builder_id"]:
        return [f"builder id {builder!r} is not trusted"]
    return []


def check_source(statement, policy):
    params = statement["predicate"]["buildDefinition"]["externalParameters"]
    repository = params.get("repository")
    if repository != policy["source_repository"]:
        return [f"source repository {repository!r} is not allowed"]
    return []


def verify_provenance(statement, artifact_path, policy):
    problems = check_statement(statement)
    if problems:
        return problems
    problems += check_subject(statement, sha256_file(artifact_path))
    problems += check_builder(statement, policy)
    problems += check_source(statement, policy)
    return problems


def component_key(component):
    purl = component.get("purl")
    if purl:
        return purl.split("@", 1)[0]
    return f"{component.get('group', '')}/{component['name']}"


def diff_sboms(old, new):
    if new.get("bomFormat") != "CycloneDX" or old.get("bomFormat") != "CycloneDX":
        raise ValueError("not a CycloneDX document")
    before = {component_key(c): c.get("version") for c in old.get("components", [])}
    after = {component_key(c): c.get("version") for c in new.get("components", [])}
    return {
        "added": sorted(k for k in after if k not in before),
        "removed": sorted(k for k in before if k not in after),
        "changed": sorted((k, before[k], after[k]) for k in after if k in before and before[k] != after[k]),
    }
