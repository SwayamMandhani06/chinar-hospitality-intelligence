"""Pin exact publisher originals. Never expand an archive or accept arbitrary remote URLs."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from .files import DATA, digest, now, save

SOURCES = {
    "A1": dict(
        dataset_id="bfkvybtpj6.2",
        name="Sandwich Analytics Part II: Transaction and "
        "Weather Data for 10 Quickserve Sandwich Locations Over a One Year Period",
        authors="Trent Spaulding, Hayden X. Laws, Veronika W. Davenport, "
        "Edgar E. Hassler, Joseph A. Cazier",
        published="2020-12-23",
        intended="Receipt, item and recipe linkage investigation",
        limitations="Partial release. Staff fields restricted. "
        "Ticket completeness and costs uncertain.",
        units="Source Count and recipe Unit. Monetary denomination undocumented.",
        currency=None,
    ),
    "A2": dict(
        dataset_id="xv5kp6mxv7.1",
        name="Restaurant Sales Data with Features",
        authors="Fabian Taigel",
        published="2019-11-06",
        intended="Independent daily servings benchmark",
        limitations="Single preprocessed site. Exclude supplied outcome and weather features.",
        units="Servings. Other feature units unverified.",
        currency=None,
    ),
}

# UUID and SHA-256 shown in the versioned Mendeley file viewer.
PINS = {
    "A1": {
        "Receipt.csv": (
            "37582a3e-9092-44ff-941b-863918f5b6a0",
            "3137193ddf7b42ac1086b4f2555944daa0baf84bd4163addd59f50fe4366179e",
        ),
        "Item_on_receipt.csv": (
            "64686408-108d-407e-aad7-faeffe4bc1a9",
            "301d6044e26d119c7cf78e30995e2fb0bb72b49b0f4e6df60b52f9b063ddc7e4",
        ),
        "Menu_item.csv": (
            "5af1c1f3-485a-47b3-861b-60dc344a79ec",
            "c727a88ae67e163259872c26eacf4931cf5b0ff862a3b54f8a5327dfd1d34fef",
        ),
        "Ingredient.csv": (
            "bd77299a-510b-46bd-8168-369799d7cc31",
            "ba2a5d663fa6e32ca49f619d4d1aedb945ccca82b1e737ad4bc80d6f38457837",
        ),
        "Ing_in_item.csv": (
            "5adb54d6-c7ed-496e-adbd-afdc49fbed18",
            "1b014b796efc4e854ed045a1d288ff1b379f9dedfae467fdc091294184eb8769",
        ),
    },
    "A2": {
        "data_preprocessed.csv": (
            "e5a09515-e549-472b-bf6c-93bd05c59f67",
            "eb7d66f029043e000016015666410ab0b6921d268b20c290a01b1c8949673e8b",
        )
    },
}


def acquire(scope, root, local=None):
    meta = SOURCES[scope].copy()
    key, version = meta["dataset_id"].split(".")
    dest = root / scope
    if dest.exists():
        raise FileExistsError(dest)
    root.mkdir(parents=True, exist_ok=True)
    files = {}
    with TemporaryDirectory(dir=root) as tmp:
        for name, (uid, sha) in PINS[scope].items():
            url = (
                f"https://data.mendeley.com/public-files/datasets/{key}/files/{uid}/file_downloaded"
            )
            path = Path(tmp) / name
            source = (local / name).open("rb") if local else urlopen(url, timeout=180)
            with source, path.open("xb") as out:
                while block := source.read(1024 * 1024):
                    if out.tell() + len(block) > 80_000_000:
                        raise ValueError("oversized original")
                    out.write(block)
            if digest(path) != sha:
                raise ValueError(f"publisher checksum mismatch for {name}")
            files[name] = dict(url=url, sha256=sha, bytes=path.stat().st_size)
        meta.update(
            files=files,
            source_type="public",
            version=version,
            revision=1,
            source_url=f"https://data.mendeley.com/datasets/{key}/{version}",
            doi="10.17632/" + meta["dataset_id"],
            publisher="Mendeley Data",
            acquired_at=now(),
            schema_version=1,
            license="https://creativecommons.org/licenses/by/4.0/",
            redistribution="Attribution and changes required. "
            "Project excludes all originals from Git.",
        )
        save(Path(tmp) / "source.json", meta)
        dest.mkdir()
        for path in Path(tmp).iterdir():
            with path.open("rb") as f, (dest / path.name).open("xb") as out:
                shutil.copyfileobj(f, out)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scope", choices=SOURCES)
    parser.add_argument("--from-dir", type=Path)
    parser.add_argument("--out", type=Path, default=DATA / "raw")
    args = parser.parse_args()
    print(acquire(args.scope, args.out, args.from_dir))
