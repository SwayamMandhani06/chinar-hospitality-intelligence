"""Trusted release contracts. Never use uploaded names as paths or SQL identifiers."""

import csv
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from scripts.hospitality.acquire import PINS
from scripts.hospitality.files import DATA, digest, fingerprint
from scripts.hospitality.schema import TABLES, Config, metadata
from scripts.hospitality.validate import Invalid, require

RELEASES = ("A1", "A2", "B-small", "B-full")
WORK = "B-work"
WORK_SCOPE = "B-work-a8c70231b2443961"
MAPPING = "hospitality/1"
LIMIT = 80_000_000


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate manifest key")
    return obj


def read_json(path):
    require(
        path.is_file() and not path.is_symlink() and path.stat().st_size < 1_000_000,
        "missing or oversized metadata",
    )
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_keys)


@dataclass(frozen=True)
class Release:
    code: str
    root: Path
    meta: dict
    stamp: datetime
    identity: str

    @property
    def scope(self):
        return self.meta["dataset_id"]

    @property
    def files(self):
        return self.meta["files"]

    def verify(self):
        current = release(self.code, self.root)
        require(current == self, "metadata changed")
        require(
            {
                p.name
                for p in self.root.iterdir()
                if p.suffix.lower() in {".csv", ".xlsx", ".xls", ".xlsm"}
            }
            == set(self.files),
            "file inventory",
        )
        seen = set()
        for name, spec in self.files.items():
            path = self.root / name
            require(path.is_file() and not path.is_symlink(), f"missing file {name}")
            require(0 < path.stat().st_size == spec["bytes"] <= LIMIT, f"size {name}")
            sha = digest(path)
            require(sha not in seen, "duplicate file")
            require(sha == spec["sha256"], f"checksum {name}")
            seen.add(sha)

    def registry(self):
        m = self.meta
        attrs = {
            k: m[k]
            for k in (
                "dataset_id",
                "name",
                "source_type",
                "version",
                "schema_version",
                "license",
                "currency",
                "units",
                "limitations",
            )
        }
        if "config" in m:
            attrs.update(
                seed=m["config"]["seed"],
                config_hash=fingerprint(m["config"]),
                generator_hash=m["generator_sha256"],
                timezone=m["timezone"],
            )
        else:
            attrs["attribution"] = (
                " | ".join(m[k] for k in ("authors", "publisher", "doi", "redistribution"))
                + " | Selected and normalized"
            )
        return dict(
            **attrs,
            source_ref=m["source_url"] or self.scope,
            source_at=self.stamp,
            manifest_hash=self.identity,
            revision=0,
            status="active",
        )


class Workspace(Release):
    """Read original B-small rows and emit under a distinct, provenance-bound scope."""

    @property
    def scope(self):
        return WORK_SCOPE

    def registry(self):
        parent = super().registry()
        return parent | dict(
            dataset_id=self.scope,
            source_ref=self.scope,
            name="Writable simulation derived from B-small",
            limitations="Operator scenario on "
            + self.meta["dataset_id"]
            + ". Source closing controls apply to revision 1 only. No company records.",
        )

    def verify(self):
        parent = release("B-small", self.root)
        parent.verify()
        require(workspace(parent) == self, "workspace parent changed")


def workspace(parent):
    require(parent.code == "B-small" and WORK_SCOPE == "B-work-" + parent.scope[2:], "wrong parent")
    identity = fingerprint(dict(scope=WORK_SCOPE, parent=parent.identity))
    return Workspace(WORK, parent.root, parent.meta, parent.stamp, identity)


def catalogue(code, root=None):
    if code == WORK:
        return workspace(catalogue("B-small", root))
    require(code in RELEASES, "unsupported release")
    meta = read_json(DATA / "manifests" / f"{code}.json")
    simulated = code.startswith("B-")
    root = (
        Path(root)
        if root
        else DATA / ("generated" if simulated else "raw") / code.removeprefix("B-")
    )
    clock = "generated_at" if simulated else "acquired_at"
    return Release(code, root, meta, datetime.fromisoformat(meta[clock]), fingerprint(meta))


def release(code, root=None):
    if code == WORK:
        return workspace(release("B-small", root))
    pinned = catalogue(code, root)
    root, meta = pinned.root, pinned.meta
    simulated = code.startswith("B-")
    require(root.is_dir() and not root.is_symlink(), "missing source directory")
    local = read_json(root / ("manifest.json" if simulated else "source.json"))
    expected = json.loads(json.dumps(meta))
    clock = "generated_at" if simulated else "acquired_at"
    stamp = datetime.fromisoformat(local[clock])
    require(stamp.tzinfo is not None, "source timestamp")
    expected[clock] = local[clock]
    if simulated:
        cfg = Config(**meta["config"])
        require(
            cfg.profile == code[2:]
            and all(meta[k] == v for k, v in metadata(cfg).items())
            and set(meta["files"]) == {t + ".csv" for t in TABLES},
            "scenario",
        )
        require(re.fullmatch(r"3\.12\.\d+", local["python"]), "generator runtime")
        expected["python"] = local["python"]
    else:
        profile = read_json(DATA / "evidence" / f"{code}.profile.json")
        require(
            meta == profile["source"] and set(meta["files"]) == set(PINS[code]), "public release"
        )
        del expected["date_coverage"]
        for name, entry in expected["files"].items():
            require(entry["sha256"] == PINS[code][name][1], "publisher digest")
            del entry["rows"]
    require(fingerprint(expected) == fingerprint(local), "manifest mismatch")
    return Release(code, root, meta, stamp, fingerprint(meta))


def records(path, fields, delimiter=","):
    require(path.suffix.lower() == ".csv" and path.stat().st_size <= LIMIT, "CSV required")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter=delimiter, strict=True)
        header = next(rows, [])
        require(len(header) == len(set(header)) and set(header) == set(fields), "invalid header")
        for number, row in enumerate(rows, 2):
            if len(row) != len(header) or any("\0" in v for v in row):
                raise Invalid(f"invalid record width or character at row {number}")
            yield number, dict(zip(header, row, strict=True))
