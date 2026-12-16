import json
import re
import shutil
import stat
import tarfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path, PurePosixPath
from xml.parsers import expat


class InputRejected(ValueError):
    pass


class InvalidName(InputRejected):
    pass


class UnsafePath(InputRejected):
    pass


class TooLarge(InputRejected):
    pass


class UnsafeArchive(InputRejected):
    pass


ALLOWED_EXTENSIONS = frozenset({".txt", ".csv", ".json", ".png"})
RESERVED_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{n}" for n in range(1, 10)}
    | {f"LPT{n}" for n in range(1, 10)}
)
_NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")


def clean_filename(name: str) -> str:
    if not isinstance(name, str) or not name:
        raise InvalidName("empty file name")
    if not name.isascii():
        raise InvalidName("only ASCII characters are allowed")
    if _NAME_PATTERN.fullmatch(name) is None:
        raise InvalidName("characters or length not allowed")
    if name.endswith("."):
        raise InvalidName("trailing dot")
    if name.split(".", 1)[0].upper() in RESERVED_NAMES:
        raise InvalidName("reserved device name")
    suffix = PurePosixPath(name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise InvalidName("extension not allowed")
    return name


def safe_join(base, *parts) -> Path:
    root = Path(base).resolve()
    for part in parts:
        text = str(part)
        if "\x00" in text or "\\" in text:
            raise UnsafePath("forbidden character in path")
        if PurePosixPath(text).is_absolute():
            raise UnsafePath("absolute path")
    try:
        target = root.joinpath(*parts).resolve()
    except (OSError, ValueError) as error:
        raise UnsafePath("path cannot be resolved") from error
    if target != root and not target.is_relative_to(root):
        raise UnsafePath("path leaves the base folder")
    return target


def read_limited(stream, limit: int) -> bytes:
    data = stream.read(limit + 1)
    if len(data) > limit:
        raise TooLarge(f"more than {limit} bytes")
    return data


def _new_destination(dest) -> Path:
    dest = Path(dest)
    dest.mkdir(parents=True)
    return dest


def extract_tar_safe(archive, dest, *, max_files=100, max_total=10_000_000, max_archive=10_000_000):
    archive = Path(archive)
    if archive.stat().st_size > max_archive:
        raise TooLarge("archive file is too large")
    dest = _new_destination(dest)
    try:
        with tarfile.open(archive, mode="r:*") as tar:
            members = []
            total = 0
            for member in tar:
                if len(members) >= max_files:
                    raise UnsafeArchive("too many members")
                if not (member.isreg() or member.isdir()):
                    raise UnsafeArchive(f"member type not allowed: {member.name!r}")
                total += member.size
                if total > max_total:
                    raise UnsafeArchive("unpacked size is too large")
                safe_join(dest, member.name)
                members.append(member)
            for member in members:
                tar.extract(member, dest, filter="data")
    except (tarfile.TarError, OSError, InputRejected) as error:
        shutil.rmtree(dest, ignore_errors=True)
        if isinstance(error, InputRejected):
            raise
        raise UnsafeArchive(str(error)) from error
    return dest


def extract_zip_safe(archive, dest, *, max_files=100, max_total=10_000_000, max_archive=10_000_000):
    archive = Path(archive)
    if archive.stat().st_size > max_archive:
        raise TooLarge("archive file is too large")
    dest = _new_destination(dest)
    try:
        with zipfile.ZipFile(archive) as zf:
            infos = zf.infolist()
            if len(infos) > max_files:
                raise UnsafeArchive("too many members")
            total = 0
            for info in infos:
                target = safe_join(dest, info.filename)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                file_type = stat.S_IFMT(info.external_attr >> 16)
                if file_type and not stat.S_ISREG(file_type):
                    raise UnsafeArchive(f"member type not allowed: {info.filename!r}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as source, open(target, "xb") as out:
                    while chunk := source.read(65536):
                        total += len(chunk)
                        if total > max_total:
                            raise UnsafeArchive("unpacked size is too large")
                        out.write(chunk)
    except (zipfile.BadZipFile, OSError, InputRejected) as error:
        shutil.rmtree(dest, ignore_errors=True)
        if isinstance(error, InputRejected):
            raise
        raise UnsafeArchive(str(error)) from error
    return dest


def parse_xml_safe(data: bytes, *, max_size: int = 100_000) -> ET.Element:
    if len(data) > max_size:
        raise TooLarge("XML document is too large")

    def reject(*_args):
        raise InputRejected("DTD and entity declarations are not allowed")

    probe = expat.ParserCreate()
    probe.StartDoctypeDeclHandler = reject
    probe.EntityDeclHandler = reject
    try:
        probe.Parse(data, True)
        return ET.fromstring(data)
    except (expat.ExpatError, ET.ParseError) as error:
        raise InputRejected("XML is not well formed") from error


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputRejected(f"duplicate key {key!r}")
        result[key] = value
    return result


def _reject_constant(name):
    raise InputRejected(f"constant {name} is not allowed")


def load_config_json(data: bytes) -> dict:
    if len(data) > 10_000:
        raise TooLarge("config is too large")
    try:
        raw = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_constant=_reject_constant,
        )
    except InputRejected:
        raise
    except (ValueError, RecursionError) as error:
        raise InputRejected("config is not valid JSON") from error
    if not isinstance(raw, dict):
        raise InputRejected("config must be an object")
    unknown = set(raw) - {"name", "retries", "tags"}
    if unknown:
        raise InputRejected(f"unknown keys: {sorted(unknown)}")
    name = raw.get("name")
    if not isinstance(name, str) or not 1 <= len(name) <= 64 or not name.isprintable():
        raise InputRejected("name must be 1 to 64 printable characters")
    retries = raw.get("retries")
    if type(retries) is not int or not 0 <= retries <= 10:
        raise InputRejected("retries must be an integer from 0 to 10")
    tags = raw.get("tags", [])
    if not isinstance(tags, list) or len(tags) > 10:
        raise InputRejected("tags must be a list of at most 10 items")
    for tag in tags:
        if not isinstance(tag, str) or not 1 <= len(tag) <= 32:
            raise InputRejected("each tag must be 1 to 32 characters")
    return {"name": name, "retries": retries, "tags": list(tags)}


_ALNUM = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
_SEPARATORS = frozenset("._-")


def is_valid_username(value) -> bool:
    if not isinstance(value, str) or not 3 <= len(value) <= 32:
        return False
    if value[0] not in _ALNUM or value[-1] not in _ALNUM:
        return False
    previous_was_separator = False
    for char in value:
        if char in _SEPARATORS:
            if previous_was_separator:
                return False
            previous_was_separator = True
        elif char in _ALNUM:
            previous_was_separator = False
        else:
            return False
    return True


def save_upload(base, filename: str, stream, max_size: int = 1_000_000) -> Path:
    name = clean_filename(filename)
    data = read_limited(stream, max_size)
    target = safe_join(base, name)
    with open(target, "xb") as out:
        out.write(data)
    return target
