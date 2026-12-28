"""Read verified, disjoint EN-54 campaigns and preserve the raw measurement scale."""

import csv
from dataclasses import dataclass
import gzip
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np


CAMPAIGNS = {"Large Scale 1": ("fit", "Seconds", 1), "Large Scale 2": ("validation", "Seconds", 1),
             "Large Scale 3": ("campaign_test", "Seconds", 1), "Small Scale": ("site_test", "mSeconds", 1000)}
SENSORS = ("MLX_259", "MLC_259", "MLV_259", "MLN_259", "MLX_446", "MLC_446", "MLV_446", "MLN_446",
           "CO2", "CO", "PID")
GROUPS = (("mox", tuple(range(8))), ("co2", (8,)), ("co", (9,)), ("pid", (10,)))
MD5 = "7b0f511313478ae7a232c5ddbf4737c3"
HISTORY = 120


@dataclass
class Run:
    identifier: str
    campaign: str
    role: str
    label: int
    seconds: np.ndarray
    values: np.ndarray
    condition: str
    day: str
    time_column: str

    @property
    def duration(self):
        return float(self.seconds.max() - self.seconds.min())


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finite(value):
    try:
        result = float(value)
        return result if np.isfinite(result) else np.nan
    except (ValueError, TypeError):
        return np.nan


def closed_roles(dataset, index, roles):
    """During development, never open any evaluation CSV member."""
    if hashlib.md5(dataset.read_bytes(), usedforsecurity=False).hexdigest() != MD5:
        raise ValueError("Wrong EN-54 source archive")
    with index.open(encoding="utf-8", newline="") as handle:
        indexed = {row["member"]: row for row in csv.DictReader(handle)}
    if len(indexed) != 98:
        raise ValueError("Prior campaign index must contain 98 unique members")
    read_members = set()
    with ZipFile(dataset) as z:
        members = {member for member in z.namelist() if member.endswith(".csv")}
        if members != indexed.keys():
            raise ValueError("Source and prior campaign registry disagree")
        for member in sorted(members):
            campaign = Path(member).parts[-2]
            role, clock, scale = CAMPAIGNS[campaign]
            if role not in roles:
                continue
            lock = indexed[member]
            actual_role = {"fit": "DEVELOPMENT", "validation": "DEVELOPMENT",
                           "campaign_test": "SEALED_CAMPAIGN", "site_test": "SITE_SHIFT"}[role]
            if (lock["campaign"], lock["role"], lock["time_column"]) != (campaign, actual_role, clock):
                raise ValueError("Campaign assignment mismatch")
            content = z.read(member)
            if hashlib.sha256(content).hexdigest() != lock["sha256"]:
                raise ValueError(f"Member checksum mismatch {member}")
            reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
            if not set(SENSORS + (clock, "Type", "Experiment", "Day")).issubset(reader.fieldnames or ()):
                raise ValueError(f"Unexpected sensor schema {member}")
            labels, kinds, days = set(), set(), set()
            seconds, values = [], []
            for row in reader:
                labels.add(row["Type"])
                kinds.add(row["Experiment"])
                days.add(row["Day"])
                seconds.append(finite(row[clock]) / scale)
                values.append(tuple(finite(row[channel]) for channel in SENSORS))
            if len(labels) != 1 or labels - {"Fire", "Nuisance"} or len(values) != int(lock["rows"]):
                raise ValueError(f"Label or row count mismatch {member}")
            label = next(iter(labels))
            if label != lock["label"]:
                raise ValueError(f"Prior label mismatch {member}")
            times = np.array(seconds, dtype=float)
            if not np.isfinite(times).all():
                raise ValueError(f"Missing source times {member}")
            read_members.add(member)
            yield Run(f"{campaign}/{Path(member).stem}", campaign, role, int(label == "Fire"), times,
                      np.array(values), "|".join(sorted(kinds)), "|".join(sorted(days)), clock)
    if not read_members:
        raise ValueError("No requested campaigns found")


def profile(run):
    time = run.seconds
    jumps = np.diff(time)
    positive = jumps[jumps > 0]
    unique = np.unique(time)
    finite_values = np.isfinite(run.values)
    flags = {}
    for i, sensor in enumerate(SENSORS):
        signal = run.values[finite_values[:, i], i]
        if signal.size:
            flags[sensor] = {"missing": int(len(time) - signal.size), "constant": bool(np.ptp(signal) == 0),
                             "min": float(signal.min()), "max": float(signal.max()),
                             "adjacent_abs_delta_p95": float(np.quantile(abs(np.diff(signal)), .95))
                             if signal.size > 1 else None}
        else:
            flags[sensor] = {"missing": len(time), "constant": None}
    return {"run":run.identifier, "role":run.role, "fire":run.label, "condition":run.condition,
            "day":run.day, "raw_time_column":run.time_column, "rows":len(time),
            "first_file_s":float(time[0]), "last_file_s":float(time[-1]), "duration_s":run.duration,
            "negative_source_time":int((time < 0).sum()), "duplicate_times":len(time) - len(unique),
            "backwards_steps":int((jumps < 0).sum()),
            "median_positive_step_s":float(np.median(positive)) if len(positive) else None,
            "available_full_horizon":run.duration >= HISTORY, "onset_s":None, "channels":flags}


def observation_grid(run):
    """Last distinct sample in each completed one-second bin since acquisition start."""
    relative = run.seconds - run.seconds[0]
    matrix = np.full((HISTORY + 1, len(SENSORS)), np.nan)
    observed = np.full(HISTORY + 1, -np.inf)
    previous = -np.inf
    for second, values in zip(relative, run.values):
        if second < previous:
            break   # A reset starts another clock segment. Never project it into an earlier horizon.
        previous = second
        if second > HISTORY:
            break
        if 0 <= second <= HISTORY:
            tick = int(np.ceil(second - 1e-9))
            if tick >= 0 and second > observed[tick]:
                matrix[tick] = values
                observed[tick] = second
    return matrix


def prefix_key(run):
    """Fingerprint the first 61 causal bins, excluding run IDs, labels and exported clock units."""
    data = observation_grid(run)[:61]
    if np.isfinite(data).any(axis=1).sum() < 10:
        return None
    return hashlib.sha256(np.asarray(data, dtype="<f8").tobytes()).hexdigest()


def deduplicate(runs, blocked=()):
    """Keep the first archive member for each eligible prefix; quarantine label conflicts."""
    groups = {}
    for run in runs:
        signature = prefix_key(run)
        # Keep insufficient-data runs for honest coverage accounting.
        key = signature if signature is not None else run.identifier
        groups.setdefault(key, []).append(run)
    eligible, audit = [], []
    for key, members in groups.items():
        if key in blocked:
            statuses = ["DUPLICATE_DEVELOPMENT_PREFIX"] * len(members)
        elif len({r.label for r in members}) > 1:
            statuses = ["CONFLICTING_LABEL_PREFIX"] * len(members)
        else:
            eligible.append(members[0])
            statuses = ["IN_PRIMARY"] + ["DUPLICATE_WITHIN_COHORT"] * (len(members)-1)
        audit.extend({"run":run.identifier,"role":run.role,"prefix_hash":prefix_key(run),
                      "status":status} for run,status in zip(members,statuses))
    return eligible,audit


def normalized_writer(path, runs):
    """One row per source row; replicate exact timestamp order and native-scale channels."""
    with path.open("wb") as output, gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as zipstream:
        with io.TextIOWrapper(zipstream, encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["run", "campaign", "role", "fire", "condition", "day",
                             "source_offset_s", "time_since_first_s", *SENSORS])
            for run in runs:
                writer.writerows((run.identifier,run.campaign,run.role,run.label,run.condition,run.day,
                                  format(second,".10g"),format(second-run.seconds[0],".10g"),
                                  *[format(v,".17g") if np.isfinite(v) else "" for v in values])
                                 for second, values in zip(run.seconds, run.values))
