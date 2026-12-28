"""Causal advisory models for EN-54. This module has no device or service interfaces."""

from dataclasses import dataclass, replace

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

from en54 import GROUPS, HISTORY, SENSORS, observation_grid


SEED = 41027
HORIZONS = (60, 90, 120)
FAULTS = ("clean", "missing_sensor", "adc_saturation", "constant_signal", "burst_loss",
          "delayed", "duplicate", "out_of_order", "clock_drift", "combined")
METHODS = ("rule_proxy", "rf", "hybrid_v1", "v1_global_gate", "hybrid_v2", "hybrid_v3",
           "hybrid_v4", "hybrid_v5", "hybrid_v6")
FLOOR = np.array([1e-10] * 8 + [.01, .01, .01])
THRESHOLDS = (.25, .30, .35, .40, .45, .50, .55, .60, .65, .70, .75)


@dataclass(frozen=True)
class Sample:
    seq: int
    source: int
    arrival: int
    values: np.ndarray
    rails: tuple = ()


@dataclass
class Window:
    features: np.ndarray
    reliability: np.ndarray
    time_fraction: float


def packets(run):
    return [Sample(i, i, i, values) for i, values in enumerate(observation_grid(run))
            if np.isfinite(values).any()]


def inject(samples, fault):
    out = []
    for item in samples:
        tick = item.seq
        value = item.values.copy()
        current = item
        if fault in ("burst_loss", "combined") and 73 <= tick <= 97:
            continue
        if tick >= 65 and fault in ("missing_sensor", "combined"):
            value[9] = np.nan
        if tick >= 67 and fault in ("adc_saturation", "combined"):
            # Explicitly synthetic ADC input status on two channels, never inferred from EN-54 voltages.
            value[0:2] = 4095
            current = replace(current, rails=(0, 1))
        if tick >= 70 and fault == "constant_signal":
            value[10] = 0.5
        if fault == "delayed" and 71 <= tick <= 119:
            current = replace(current, arrival=tick+18)
        if fault in ("out_of_order", "combined") and 75 <= tick and tick % 7 == 0:
            current = replace(current, arrival=tick+14)
        if fault in ("clock_drift", "combined") and tick >= 70 and tick % 3 == 0:
            current = replace(current, source=tick+9)
        current = replace(current, values=value)
        out.append(current)
        if fault in ("duplicate", "combined") and tick % 5 == 0:
            out.append(replace(current, arrival=current.arrival+2))
    return sorted(out, key=lambda row: row.arrival)


def snapshot(samples, deadline, verified):
    latest = {}
    seen = set()
    for packet in sorted(samples, key=lambda item: item.arrival):
        if packet.arrival > deadline or not 0 <= packet.source <= deadline:
            continue
        if verified:
            inconsistent = packet.source > packet.arrival+2 or packet.arrival-packet.source > 45
            if inconsistent or packet.seq in seen:
                continue
            seen.add(packet.seq)
        values = packet.values.copy()
        if verified and packet.rails:
            values[list(packet.rails)] = np.nan
        latest[packet.source] = values
    times = np.array(sorted(latest), dtype=int)
    data = np.array([latest[t] for t in times]).reshape((-1, len(SENSORS)))
    features = np.full((len(SENSORS), 5), np.nan)
    quality = np.zeros(len(SENSORS))
    for i, column in enumerate(data.T):
        valid = np.isfinite(column)
        initial = column[valid & (times <= 19)]
        recent = valid & (times > deadline - 35)
        readings, clock = column[recent], times[recent]
        if len(initial) < 5 or len(readings) < 3:
            continue
        base = np.median(initial)
        change = (readings-base)/max(abs(base), FLOOR[i])
        features[i] = np.clip([np.median(change), change[-1],
                               np.quantile(change,.90)-np.quantile(change,.10),
                               (change[-1]-change[0])/max(1, clock[-1]-clock[0]),
                               np.mean(abs(change) > .10)], -50, 50)
        if deadline-clock[-1] <= 14 and len(readings) >= 12 and np.ptp(readings) > 0:
            quality[i] = min(1., len(initial)/12, len(readings)/27)
    fraction = np.count_nonzero(times > deadline-35)/35
    return Window(features, quality, fraction)


def rf_model():
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                         RandomForestClassifier(n_estimators=48, max_depth=4, min_samples_leaf=2,
                                                class_weight="balanced", random_state=SEED, n_jobs=1))


def expert_model():
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), RobustScaler(),
                         LogisticRegression(C=.25, class_weight="balanced", random_state=SEED, max_iter=1000))


def probability(model, values):
    return float(model.predict_proba(np.asarray(values).reshape(1,-1))[0,1])


def fit_models(fit):
    raw = np.array([snapshot(packets(run), HISTORY, False).features for run in fit])
    y = np.array([run.label for run in fit])
    common = rf_model().fit(raw.reshape(len(y), -1), y)
    lite = expert_model().fit(raw[:, :, :2].reshape(len(y), -1), y)
    # Same models for degraded observations, each fitted using only its own sensor.
    experts = [expert_model().fit(raw[:, i, :], y) for i in range(len(SENSORS))]
    proxy_nuisance = np.abs(raw[y == 0, :, 0])
    limits = np.maximum(.075, np.nan_to_num(np.nanpercentile(proxy_nuisance,90,axis=0),nan=1.))
    return {"rf":common, "lite":lite, "experts":experts, "limits":limits}


def proxy(model, window, eligible=None):
    available = np.ones(len(SENSORS), dtype=bool) if eligible is None else eligible
    normalized = np.abs(window.features[:,0]) / model["limits"]
    grouped = []
    for _, cols in GROUPS:
        selected = [normalized[i] for i in cols if available[i] and np.isfinite(normalized[i])]
        if selected:
            grouped.append(float(np.median(selected)))
    if not grouped:
        return None
    # Monotone proxy score in [0, 1], with at least two groups encouraged by the second-highest.
    grouped.sort()
    magnitude = grouped[-min(2,len(grouped))]
    return magnitude/(1+magnitude)


def partial(model, window, min_groups, quality_floor):
    eligible = window.reliability >= quality_floor
    group_probs = []
    group_weights = []
    for _, cols in GROUPS:
        active = [i for i in cols if eligible[i]]
        if not active:
            continue
        weights = window.reliability[active]
        scores = [probability(model["experts"][i], window.features[i]) for i in active]
        group_probs.append(np.average(scores, weights=weights))
        group_weights.append(float(np.mean(weights)))
    if len(group_probs) < min_groups:
        return None, 0.
    risk = np.average(group_probs, weights=group_weights)
    proxy_prob = proxy(model, window, eligible)
    confidence = float(np.mean(group_weights))*min(1., len(group_probs)/3)
    return (.82*float(risk)+.18*proxy_prob, confidence)


def scores(model, samples):
    raw = snapshot(samples, HISTORY, False)
    verified = {t:snapshot(samples,t,True) for t in HORIZONS}
    verified_last = verified[HISTORY]
    rule = proxy(model,raw)
    row_present = raw.time_fraction > 0 and np.isfinite(raw.features).any()
    base = probability(model["rf"],raw.features) if row_present else None
    lite = probability(model["lite"],raw.features[:, :2]) if row_present else None
    baseline = max(rule or 0., lite) if lite is not None else None
    v2 = .80*base+.20*(rule or 0.) if base is not None else None
    v3 = probability(model["calibrator"], [v2]) if v2 is not None and "calibrator" in model else None
    all_groups = all(any(verified_last.reliability[i] >= .5 for i in idx) for _,idx in GROUPS)
    v4, c4 = partial(model,verified_last,4,.50)
    v5, c5 = partial(model,verified_last,2,.50)
    previous = [partial(model,verified[t],2,.50)[0] for t in HORIZONS[:-1]]
    history = [v for v in previous if v is not None]
    v6 = .65*v5+.35*float(np.median(history)) if v5 is not None and history else None
    return {"rule_proxy":(rule,raw.time_fraction), "rf":(base,raw.time_fraction),
            "hybrid_v1":(baseline,raw.time_fraction),
            "v1_global_gate":(baseline if all_groups and verified_last.time_fraction >= .70 else None,
                              verified_last.time_fraction),
            "hybrid_v2":(v2,raw.time_fraction), "hybrid_v3":(v3,raw.time_fraction),
            "hybrid_v4":(v4,c4), "hybrid_v5":(v5,c5), "hybrid_v6":(v6,c5 if v6 is not None else 0.)}


def split_validation(validation):
    classes = [[run for run in validation if run.label == y] for y in (0,1)]
    return ([run for group in classes for run in group[::2]], [run for group in classes for run in group[1::2]])


def decide(score, threshold):
    # UNKNOWN cannot be interpreted as a negative advisory.
    return "UNKNOWN" if score is None else "ALERT" if score >= threshold else "NO_ALERT"


def tune(model, validation):
    calibration, tuning = split_validation(validation)
    calibration_scores = [scores(model,packets(run))["hybrid_v2"][0] for run in calibration]
    if any(value is None for value in calibration_scores):
        raise ValueError("Missing clean case for calibration")
    model["calibrator"] = LogisticRegression(C=4,random_state=SEED).fit(
        np.array(calibration_scores).reshape(-1,1),[run.label for run in calibration])
    matrix = {fault:[scores(model,inject(packets(run),fault)) for run in tuning] for fault in ("clean","combined")}
    y = [run.label for run in tuning]
    thresholds = {}
    validation_rows = []
    for name in METHODS:
        for threshold in THRESHOLDS:
            decisions = {fault:[decide(row[name][0],threshold) for row in pred] for fault,pred in matrix.items()}
            clean = decisions["clean"]
            counts = {fault:{"fp":sum(p=="ALERT" and not label for p,label in zip(pred,y)),
                             "fn":sum(p!="ALERT" and label for p,label in zip(pred,y)),
                             "unknown":pred.count("UNKNOWN")} for fault,pred in decisions.items()}
            cost = sum(weight*(3*counts[f]["fn"]+counts[f]["fp"]+.25*counts[f]["unknown"])
                       for f,weight in (("clean",.7),("combined",.3)))
            validation_rows.append({"method":name,"threshold":threshold,"cost":cost,
                                    "clean_f1":f1_score(y,[p=="ALERT" for p in clean],zero_division=0),
                                    "clean_fp":counts["clean"]["fp"],"clean_fn":counts["clean"]["fn"],
                                    "combined_unknown":counts["combined"]["unknown"]})
        best = min((row for row in validation_rows if row["method"]==name),
                   key=lambda row:(row["cost"],-row["clean_f1"],-row["threshold"]))
        thresholds[name] = best["threshold"]
    model["thresholds"] = thresholds
    return validation_rows, calibration, tuning
