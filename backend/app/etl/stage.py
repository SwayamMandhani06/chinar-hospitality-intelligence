"""Private, bounded-memory spools. PostgreSQL CSV distinguishes quoted empty and NULL."""

import csv
import hashlib
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.hospitality.validate import require

from .source import MAPPING


class Stage(ExitStack):
    def __init__(self, release, batch=1):
        super().__init__()
        self.release = release
        self.batch = batch
        self.folder = Path(self.enter_context(TemporaryDirectory(prefix="chinar-")))
        self.handles = self.enter_context(ExitStack())
        self.writers = {}
        self.columns = {}
        self.counts = Counter()
        self.outcomes = Counter(
            accepted=0, rejected=0, quarantined=0, duplicate=0, warning=0, error=0
        )
        self.files = Counter()
        self.issues = Counter()
        self.sample = []
        self.seconds = {}
        self.controls = {}
        self.positions = {n: i for i, n in enumerate(sorted(release.files), 1)}

    def emit(self, table, **values):
        if table not in self.writers:
            handle = self.handles.enter_context(
                (self.folder / table).open("x", encoding="utf8", newline="")
            )
            self.writers[table] = csv.writer(handle, quoting=csv.QUOTE_NOTNULL, lineterminator="\n")
            self.columns[table] = tuple(values)
        require(tuple(values) == self.columns[table], "inconsistent target")
        self.writers[table].writerow(values.values())
        self.counts[table] += 1

    def coordinate(self, name, number, key, values, outcome="accepted", issues=()):
        position = self.positions[name]
        row_id = position * 10_000_000 + number
        self.files[name] += 1
        self.outcomes[outcome] += 1
        row_hash = hashlib.sha256(repr(values).encode()).hexdigest()
        self.emit(
            "source_row",
            dataset_id=self.release.scope,
            id=row_id,
            source_file_id=self.batch * 100 + position,
            row_number=number,
            row_hash=row_hash,
            business_key=str(key),
            outcome=outcome,
        )
        if len(self.sample) < 3:
            self.sample.append((name, number, outcome))
        for code, field, severity in issues:
            self.issues[code] += 1
            self.emit(
                "issue",
                dataset_id=self.release.scope,
                id=self.counts["issue"] + 1,
                source_row_id=row_id,
                field=field,
                error_code=code,
                severity=severity,
            )
            self.outcomes[severity] += 1
        return row_id

    def fact(self, table, pk, row_id, key, **values):
        self.emit(
            table,
            dataset_id=self.release.scope,
            id=pk,
            source_row_id=row_id,
            source_key=str(key),
            revision=1,
            **values,
        )

    def finish(self):
        self.handles.close()
        require(
            all(self.files[n] == f["rows"] for n, f in self.release.files.items()), "record counts"
        )
        require(
            sum(self.outcomes[key] for key in ("accepted", "rejected", "quarantined", "duplicate"))
            == sum(self.files.values()),
            "row accounting",
        )
        self.release.verify()

    def report(self):
        return dict(
            release=self.release.code,
            dataset=self.release.scope,
            origin=self.release.meta["source_type"],
            version=self.release.meta["version"],
            source_at=self.release.stamp.isoformat(),
            manifest=self.release.identity,
            mapping=MAPPING,
            read=sum(self.files.values()),
            files=dict(self.files),
            outcomes=dict(self.outcomes),
            issues=dict(self.issues),
            mapped=dict(self.counts),
            sample=self.sample,
            controls=self.controls,
            seconds=self.seconds,
        )
