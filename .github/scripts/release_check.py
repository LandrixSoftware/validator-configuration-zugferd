#!/usr/bin/env python3
"""Checks the release zip of the validator configuration.

  release_check.py <zipfile> <commit> <version>

Run inside a clone that contains <commit>. The check passes only if
  * the zip holds every file of <commit> except the repository tooling (TOOLING_*), byte
    for byte, without a top-level folder, and nothing else
    (no duplicate entries, no folders other than parents of those files),
  * scenarios.xml in the zip is named "Validator Configuration ZUGFeRD <version>",
  * README.md in the zip states "ZUGFeRD <version> /" as the supported version,
  * every <location> in scenarios.xml and scenarios_zugferd1.xml points to a file inside
    the zip.
"""
import hashlib
import posixpath
import re
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile

NS = "{http://www.xoev.de/de/validator/framework/1/scenarios}"


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def fail(msg: str) -> None:
    print(f"::error::{msg}")
    sys.exit(1)


# Repository tooling, kept out of the zip via export-ignore in .gitattributes. The expected
# zip content is derived from this list, not from .gitattributes, so that an attribute rule
# cannot silently drop a file of the configuration.
TOOLING_FILES = {".gitattributes", "RELEASING.md", "BACKLOG.md", "CHANGELOG.md"}
TOOLING_DIRS = (".github/",)


def expected_files(commit: str) -> set:
    names = [n for n in git("ls-tree", "-r", "--name-only", "-z", commit).decode().split("\0") if n]
    return {n for n in names if n not in TOOLING_FILES and not n.startswith(TOOLING_DIRS)}


def check(zip_path: str, commit: str, version: str) -> None:
    expected = expected_files(commit)
    z = zipfile.ZipFile(zip_path)
    infos = z.infolist()

    names = [i.filename for i in infos]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        fail(f"zip has duplicate entries: {dupes}")

    parents = {posixpath.dirname(n) + "/" for n in expected if "/" in n}
    for n in list(parents):
        d = n.rstrip("/")
        while "/" in d:
            d = posixpath.dirname(d)
            parents.add(d + "/")
    dirs = {i.filename for i in infos if i.is_dir()}
    if dirs - parents:
        fail(f"zip has unexpected folders: {sorted(dirs - parents)}")

    files = {i.filename for i in infos if not i.is_dir()}
    if files != expected:
        fail(f"zip differs from {commit}: only in zip {sorted(files - expected)}, "
             f"missing in zip {sorted(expected - files)}")
    for name in sorted(expected):
        if hashlib.sha256(git("show", f"{commit}:{name}")).digest() != hashlib.sha256(z.read(name)).digest():
            fail(f"zip entry differs from {commit}: {name}")

    root = ET.fromstring(z.read("scenarios.xml"))
    want = f"Validator Configuration ZUGFeRD {version}"
    have = (root.findtext(f"{NS}name") or "").strip()
    if have != want:
        fail(f"scenarios.xml is named '{have}', expected '{want}'")

    readme = re.sub(r"<!--.*?-->", "", z.read("README.md").decode("utf-8"), flags=re.S)
    m = re.search(r"to validate ZUGFeRD (\S+) /", readme)
    if not m or m.group(1) != version:
        fail(f"README.md states ZUGFeRD {m.group(1) if m else '(none)'}, expected {version}")

    for cfg in ("scenarios.xml", "scenarios_zugferd1.xml"):
        missing = []
        for loc in ET.fromstring(z.read(cfg)).iter(f"{NS}location"):
            path = posixpath.normpath(urllib.parse.unquote((loc.text or "").strip()))
            if path not in files:
                missing.append(loc.text)
        if missing:
            fail(f"{cfg} references files not in the zip: {missing}")

    print(f"ok: {len(expected)} files identical to {commit}, ZUGFeRD {version}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        fail(__doc__)
    check(*sys.argv[1:])
