import io
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

import safeupload as su

SRC = str(Path(su.__file__).resolve().parent)


class TempCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)


class CleanFilenameTests(unittest.TestCase):
    def test_accepts_plain_names(self):
        for name in ["report.txt", "data-1.csv", "a_b.JSON", "x.png", "v1.2.3.txt"]:
            with self.subTest(name=name):
                self.assertEqual(su.clean_filename(name), name)

    def test_rejects_path_syntax(self):
        for name in ["../a.txt", "a/b.txt", "a\\b.txt", "/etc/a.txt", ".hidden.txt", "a\x00.txt"]:
            with self.subTest(name=name):
                with self.assertRaises(su.InvalidName):
                    su.clean_filename(name)

    def test_rejects_trailing_newline(self):
        with self.assertRaises(su.InvalidName):
            su.clean_filename("a.txt\n")

    def test_rejects_extension_tricks(self):
        for name in ["a.exe", "a.txt.exe", "noextension", "a.txt.", "a.TXT.php"]:
            with self.subTest(name=name):
                with self.assertRaises(su.InvalidName):
                    su.clean_filename(name)

    def test_rejects_unicode_names(self):
        names = ["ﬁle.txt", "café.txt", "café.txt", "а.txt", "ａ.txt"]
        for name in names:
            with self.subTest(name=ascii(name)):
                with self.assertRaises(su.InvalidName):
                    su.clean_filename(name)

    def test_rejects_reserved_device_names(self):
        for name in ["CON.txt", "nul.txt", "Com1.csv", "lpt9.json"]:
            with self.subTest(name=name):
                with self.assertRaises(su.InvalidName):
                    su.clean_filename(name)

    def test_rejects_spaces_and_long_names(self):
        for name in ["a b.txt", "a.txt ", "a" * 101 + ".txt", ""]:
            with self.subTest(name=name[:20]):
                with self.assertRaises(su.InvalidName):
                    su.clean_filename(name)


class SafeJoinTests(TempCase):
    def test_joins_inside_base(self):
        result = su.safe_join(self.tmp, "a", "b.txt")
        self.assertEqual(result, self.tmp.resolve() / "a" / "b.txt")

    def test_rejects_parent_references(self):
        for parts in [("../x",), ("a/../../x",), ("..",)]:
            with self.subTest(parts=parts):
                with self.assertRaises(su.UnsafePath):
                    su.safe_join(self.tmp, *parts)

    def test_rejects_absolute_part(self):
        with self.assertRaises(su.UnsafePath):
            su.safe_join(self.tmp, "/etc/passwd")
        with self.assertRaises(su.UnsafePath):
            su.safe_join(self.tmp, "a", "/etc/passwd")

    def test_rejects_symlink_escape(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        base = self.tmp / "base"
        base.mkdir()
        (base / "link").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(su.UnsafePath):
            su.safe_join(base, "link", "f.txt")

    def test_rejects_nul_and_backslash(self):
        for part in ["a\x00b", "a\\b"]:
            with self.subTest(part=ascii(part)):
                with self.assertRaises(su.UnsafePath):
                    su.safe_join(self.tmp, part)

    def test_prefix_sibling_is_outside(self):
        (self.tmp / "base").mkdir()
        (self.tmp / "base-evil").mkdir()
        with self.assertRaises(su.UnsafePath):
            su.safe_join(self.tmp / "base", "../base-evil/f.txt")


class Endless:
    def read(self, size=-1):
        if size is None or size < 0:
            raise AssertionError("unbounded read")
        return b"a" * size


class ReadLimitedTests(unittest.TestCase):
    def test_under_and_at_limit(self):
        self.assertEqual(su.read_limited(io.BytesIO(b"abc"), 5), b"abc")
        self.assertEqual(su.read_limited(io.BytesIO(b"abcde"), 5), b"abcde")

    def test_over_limit(self):
        with self.assertRaises(su.TooLarge):
            su.read_limited(io.BytesIO(b"abcdef"), 5)

    def test_endless_stream_is_bounded(self):
        with self.assertRaises(su.TooLarge):
            su.read_limited(Endless(), 1000)


def add_file(tar, name, data=b"hello"):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    tar.addfile(info, io.BytesIO(data))


class TarTests(TempCase):
    def build(self, fill, name="a.tar"):
        path = self.tmp / name
        with tarfile.open(path, "w") as tar:
            fill(tar)
        return path

    def test_extracts_good_archive(self):
        def fill(tar):
            add_file(tar, "docs/a.txt", b"one")
            add_file(tar, "b.txt", b"two")

        out = su.extract_tar_safe(self.build(fill), self.tmp / "out")
        self.assertEqual((out / "docs" / "a.txt").read_bytes(), b"one")
        self.assertEqual((out / "b.txt").read_bytes(), b"two")

    def assert_rejected(self, fill, **limits):
        path = self.build(fill)
        out = self.tmp / "out"
        with self.assertRaises(su.InputRejected):
            su.extract_tar_safe(path, out, **limits)
        self.assertFalse(out.exists())
        self.assertFalse((self.tmp / "evil.txt").exists())

    def test_rejects_parent_traversal(self):
        self.assert_rejected(lambda tar: add_file(tar, "../evil.txt"))

    def test_rejects_absolute_name(self):
        target = str(self.tmp / "abs-evil.txt")
        self.assert_rejected(lambda tar: add_file(tar, target))
        self.assertFalse(Path(target).exists())

    def test_rejects_symlink_member(self):
        def fill(tar):
            info = tarfile.TarInfo("link")
            info.type = tarfile.SYMTYPE
            info.linkname = str(self.tmp)
            tar.addfile(info)

        self.assert_rejected(fill)

    def test_rejects_hardlink_member(self):
        def fill(tar):
            add_file(tar, "a.txt")
            info = tarfile.TarInfo("b.txt")
            info.type = tarfile.LNKTYPE
            info.linkname = "a.txt"
            tar.addfile(info)

        self.assert_rejected(fill)

    def test_rejects_device_member(self):
        def fill(tar):
            info = tarfile.TarInfo("dev")
            info.type = tarfile.CHRTYPE
            tar.addfile(info)

        self.assert_rejected(fill)

    def test_rejects_too_many_members(self):
        def fill(tar):
            for n in range(5):
                add_file(tar, f"f{n}.txt")

        self.assert_rejected(fill, max_files=3)

    def test_rejects_large_total(self):
        def fill(tar):
            add_file(tar, "big.bin", b"\0" * 2_000_000)

        self.assert_rejected(fill, max_total=1_000_000)

    def test_rejects_large_archive_file(self):
        def fill(tar):
            add_file(tar, "big.bin", b"\0" * 5000)

        self.assert_rejected(fill, max_archive=1000)

    def test_rejects_existing_destination(self):
        path = self.build(lambda tar: add_file(tar, "a.txt"))
        (self.tmp / "out").mkdir()
        with self.assertRaises(FileExistsError):
            su.extract_tar_safe(path, self.tmp / "out")

    def test_rejects_corrupt_archive(self):
        path = self.tmp / "bad.tar"
        path.write_bytes(b"not a tar file" * 100)
        with self.assertRaises(su.UnsafeArchive):
            su.extract_tar_safe(path, self.tmp / "out")


class ZipTests(TempCase):
    def build(self, entries, compression=zipfile.ZIP_DEFLATED):
        path = self.tmp / "a.zip"
        with zipfile.ZipFile(path, "w", compression) as zf:
            for name, data in entries:
                zf.writestr(name, data)
        return path

    def test_extracts_good_archive(self):
        path = self.build([("docs/a.txt", b"one"), ("b.txt", b"two")])
        out = su.extract_zip_safe(path, self.tmp / "out")
        self.assertEqual((out / "docs" / "a.txt").read_bytes(), b"one")
        self.assertEqual((out / "b.txt").read_bytes(), b"two")

    def test_rejects_zip_slip(self):
        for name in ["../evil.txt", "a/../../evil.txt", str(self.tmp / "abs-evil.txt")]:
            with self.subTest(name=name):
                path = self.build([(name, b"x")])
                with self.assertRaises(su.InputRejected):
                    su.extract_zip_safe(path, self.tmp / "out")
                self.assertFalse((self.tmp / "out").exists())
                self.assertFalse((self.tmp / "evil.txt").exists())
                self.assertFalse((self.tmp / "abs-evil.txt").exists())

    def test_rejects_compression_bomb(self):
        path = self.build([("zeros.bin", b"\0" * 5_000_000)])
        self.assertLess(path.stat().st_size, 100_000)
        with self.assertRaises(su.UnsafeArchive):
            su.extract_zip_safe(path, self.tmp / "out", max_total=1_000_000)
        self.assertFalse((self.tmp / "out").exists())

    def test_counts_real_bytes_not_declared_size(self):
        path = self.build([("zeros.bin", b"\0" * 5_000_000)])
        data = bytearray(path.read_bytes())
        for signature in (b"PK\x03\x04", b"PK\x01\x02"):
            start = 0
            while (index := data.find(signature, start)) != -1:
                offset = index + (22 if signature == b"PK\x03\x04" else 24)
                data[offset : offset + 4] = (10).to_bytes(4, "little")
                start = index + 4
        path.write_bytes(bytes(data))
        with self.assertRaises(su.InputRejected):
            su.extract_zip_safe(path, self.tmp / "out", max_total=1_000_000)

    def test_rejects_too_many_members(self):
        path = self.build([(f"f{n}.txt", b"x") for n in range(5)])
        with self.assertRaises(su.UnsafeArchive):
            su.extract_zip_safe(path, self.tmp / "out", max_files=3)

    def test_rejects_symlink_member(self):
        path = self.tmp / "link.zip"
        with zipfile.ZipFile(path, "w") as zf:
            info = zipfile.ZipInfo("link")
            info.create_system = 3
            info.external_attr = (0o120777) << 16
            zf.writestr(info, str(self.tmp))
        with self.assertRaises(su.UnsafeArchive):
            su.extract_zip_safe(path, self.tmp / "out")

    def test_rejects_duplicate_names(self):
        path = self.tmp / "dup.zip"
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("a.txt", b"1")
            with self.assertWarns(UserWarning):
                zf.writestr("a.txt", b"2")
        with self.assertRaises(su.UnsafeArchive):
            su.extract_zip_safe(path, self.tmp / "out")

    def test_rejects_corrupt_archive(self):
        path = self.tmp / "bad.zip"
        path.write_bytes(b"not a zip file" * 100)
        with self.assertRaises(su.UnsafeArchive):
            su.extract_zip_safe(path, self.tmp / "out")


class XmlTests(unittest.TestCase):
    def test_parses_plain_xml(self):
        root = su.parse_xml_safe(b"<a><b>text</b></a>")
        self.assertEqual(root.find("b").text, "text")

    def test_rejects_external_entity(self):
        xml = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x SYSTEM "file:///nonexistent/secret">]><a>&x;</a>'
        with self.assertRaises(su.InputRejected):
            su.parse_xml_safe(xml)

    def test_rejects_entity_expansion(self):
        xml = (
            b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY l0 "ha">'
            b'<!ENTITY l1 "&l0;&l0;&l0;&l0;"><!ENTITY l2 "&l1;&l1;&l1;&l1;">]><a>&l2;</a>'
        )
        with self.assertRaises(su.InputRejected):
            su.parse_xml_safe(xml)

    def test_rejects_any_doctype(self):
        with self.assertRaises(su.InputRejected):
            su.parse_xml_safe(b'<!DOCTYPE a SYSTEM "http://127.0.0.1/a.dtd"><a/>')

    def test_rejects_utf16_doctype(self):
        xml = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>'
        with self.assertRaises(su.InputRejected):
            su.parse_xml_safe(xml.encode("utf-16"))

    def test_rejects_malformed_and_large(self):
        with self.assertRaises(su.InputRejected):
            su.parse_xml_safe(b"<a><b></a>")
        with self.assertRaises(su.TooLarge):
            su.parse_xml_safe(b"<a>" + b"x" * 200 + b"</a>", max_size=100)


class ConfigTests(unittest.TestCase):
    def test_accepts_valid_config(self):
        config = su.load_config_json(b'{"name": "svc", "retries": 3, "tags": ["a", "b"]}')
        self.assertEqual(config, {"name": "svc", "retries": 3, "tags": ["a", "b"]})

    def test_tags_default_to_empty(self):
        self.assertEqual(su.load_config_json(b'{"name": "svc", "retries": 0}')["tags"], [])

    def test_rejects_bad_documents(self):
        bad = [
            b"[]",
            b'"text"',
            b"not json",
            b"\xff\xfe",
            b'{"name": "svc"}',
            b'{"name": "svc", "retries": true}',
            b'{"name": "svc", "retries": 11}',
            b'{"name": "svc", "retries": 1.5}',
            b'{"name": "", "retries": 1}',
            b'{"name": "svc", "retries": 1, "extra": 1}',
            b'{"name": "svc", "retries": 1, "tags": "a"}',
            b'{"name": "svc", "retries": 1, "tags": [1]}',
            b'{"name": "svc", "retries": 1, "retries": 2}',
            b'{"name": "svc", "retries": NaN}',
            b"[" * 100_000,
        ]
        for data in bad:
            with self.subTest(data=data[:30]):
                with self.assertRaises(su.InputRejected):
                    su.load_config_json(data)

    def test_rejects_pickle_bytes(self):
        import pickle

        with self.assertRaises(su.InputRejected):
            su.load_config_json(pickle.dumps({"name": "svc", "retries": 1}))

    def test_rejects_large_document(self):
        with self.assertRaises(su.TooLarge):
            su.load_config_json(b" " * 20_000)


class UsernameTests(unittest.TestCase):
    def test_valid_names(self):
        for name in ["abc", "a.b-c_d", "User123", "a" * 32]:
            with self.subTest(name=name):
                self.assertTrue(su.is_valid_username(name))

    def test_invalid_names(self):
        bad = ["ab", "a" * 33, "abc-", "-abc", "a..b", "a b c", "abc\n", "aéb", "a@b", "", None, 5]
        for name in bad:
            with self.subTest(name=ascii(name)):
                self.assertFalse(su.is_valid_username(name))

    def test_hostile_input_is_fast(self):
        code = (
            "import sys, time\n"
            f"sys.path.insert(0, {SRC!r})\n"
            "import safeupload as su\n"
            "start = time.perf_counter()\n"
            "ok = su.is_valid_username('a' * 30 + '!')\n"
            "print(ok, time.perf_counter() - start < 0.5)\n"
        )
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        try:
            run = subprocess.run(
                [sys.executable, "-I", "-c", code],
                env=env,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except subprocess.TimeoutExpired:
            self.fail("validator needs more than 5 seconds for a 31 character name")
        self.assertEqual(run.stdout.strip(), "False True")


class SaveUploadTests(TempCase):
    def test_saves_file(self):
        target = su.save_upload(self.tmp, "a.txt", io.BytesIO(b"data"))
        self.assertEqual(target.read_bytes(), b"data")
        self.assertEqual(target.parent, self.tmp.resolve())

    def test_rejects_bad_name_and_big_body(self):
        with self.assertRaises(su.InvalidName):
            su.save_upload(self.tmp, "../a.txt", io.BytesIO(b"data"))
        with self.assertRaises(su.TooLarge):
            su.save_upload(self.tmp, "a.txt", io.BytesIO(b"x" * 20), max_size=10)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_does_not_overwrite(self):
        su.save_upload(self.tmp, "a.txt", io.BytesIO(b"one"))
        with self.assertRaises(FileExistsError):
            su.save_upload(self.tmp, "a.txt", io.BytesIO(b"two"))
        self.assertEqual((self.tmp / "a.txt").read_bytes(), b"one")


if __name__ == "__main__":
    unittest.main()
