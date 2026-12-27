"""Verify the EN-54 archive and reproduce the per-campaign reference index."""

import argparse
from collections import Counter
import csv
from hashlib import md5, sha256
import io
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from hybrid import csv_out


EN54_MD5 = "7b0f511313478ae7a232c5ddbf4737c3"
ROLES = {
    "Large Scale 1": ("DEVELOPMENT", "Seconds"),
    "Large Scale 2": ("DEVELOPMENT", "Seconds"),
    "Large Scale 3": ("SEALED_CAMPAIGN", "Seconds"),
    "Small Scale": ("SITE_SHIFT", "mSeconds"),
}


def campaign_index(path):
    if md5(path.read_bytes(), usedforsecurity=False).hexdigest() != EN54_MD5:
        raise ValueError("EN-54 archive does not match the checksum published on Zenodo")
    index = []
    with ZipFile(path) as archive:
        for member in sorted(archive.namelist()):
            filename = PurePosixPath(member)
            if filename.suffix != ".csv":
                continue
            campaign = filename.parts[-2]
            role, clock = ROLES[campaign]
            raw = archive.read(member)
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            required = {clock, "Type", "CO", "CO2", "PID"}
            if not required.issubset(reader.fieldnames or []):
                raise ValueError(f"Unexpected EN-54 schema in {member}")
            labels = Counter(row["Type"] for row in reader)
            if len(labels) != 1 or not labels.keys() <= {"Fire", "Nuisance"}:
                raise ValueError(f"Missing or inconsistent EN-54 condition in {member}")
            index.append({"member": member, "campaign": campaign, "role": role,
                          "label": next(iter(labels)), "rows": labels.total(),
                          "time_column": clock, "sha256": sha256(raw).hexdigest()})
    if len(index) != 98 or sum(row["rows"] for row in index) != 727138:
        raise ValueError("Unexpected EN-54 trial or row count")
    return index


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--en54", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    index = campaign_index(args.en54)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    csv_out(args.out, index)
    print(f"Indexed {len(index)} EN-54 runs. No models were evaluated.")
