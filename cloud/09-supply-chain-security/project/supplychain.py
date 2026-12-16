import json

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PROVENANCE_TYPE = "https://slsa.dev/provenance/v1"


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def sha256_file(path):
    # TODO(1): return the SHA-256 of the file as a lowercase hex string. Read in blocks of 64 KiB.
    return ""


def check_statement(statement):
    # TODO(2): return these messages, in this order, for each failed check:
    # "wrong _type", "wrong predicateType", "no subject", "no predicate".
    return []


def check_subject(statement, artifact_sha256):
    # TODO(3): pass when any subject has digest.sha256 equal to artifact_sha256.
    # Otherwise return ["no subject has the artifact sha256"].
    return []


def check_builder(statement, policy):
    # TODO(4): compare predicate.runDetails.builder.id with policy["builder_id"].
    # Failure message: f"builder id {builder!r} is not trusted".
    return []


def check_source(statement, policy):
    # TODO(5): compare predicate.buildDefinition.externalParameters["repository"] with
    # policy["source_repository"]. Failure message: f"source repository {repository!r} is not allowed".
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
    # TODO(6): the purl without the "@version" part. With no purl, use f"{group}/{name}" (group may be empty).
    return ""


def diff_sboms(old, new):
    # TODO(7): raise ValueError if either bomFormat is not "CycloneDX".
    # Return {"added": [...], "removed": [...], "changed": [(key, old_version, new_version), ...]}, all sorted.
    return {"added": [], "removed": [], "changed": []}
