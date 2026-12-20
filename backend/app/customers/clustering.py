"""Frozen K-means selection protocol. Inputs are sorted by internal key only."""

from statistics import median
from time import perf_counter

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .analytics import ratio

SEED = 9127
FEATURES = ("days", "orders", "INR")


def transform(x):
    # Signed log retains valid negative net amounts and zero.
    return np.sign(x) * np.log1p(np.abs(x))


def describe(x):
    out = {}
    for name, v in zip(FEATURES, x.T, strict=True):
        low, q1, mid, q3, high = np.percentile(v, [0, 25, 50, 75, 100])
        fence = 1.5 * (q3 - q1)
        out[name] = dict(
            quartiles=[low, q1, mid, q3, high],
            distinct=len(np.unique(v)),
            skew=float(np.mean(((v - v.mean()) / v.std()) ** 3)) if np.ptp(v) else None,
            outside_iqr=int(((v < q1 - fence) | (v > q3 + fence)).sum()),
        )
    return out


def profile(rows, labels):
    total = sum(r[2] for r in rows)
    centers = [median(c) for c in zip(*rows, strict=True)]
    profiles = []
    for i in sorted(set(labels)):
        group = [r for r, label in zip(rows, labels, strict=True) if label == i]
        columns = list(zip(*group, strict=True))
        days, orders, money = [median(c) for c in columns]
        terms = []
        for value, base, low, high in zip(
            (days, orders, money),
            centers,
            ("recent", "less frequent", "lower spend"),
            ("less recent", "more frequent", "higher spend"),
            strict=True,
        ):
            if value != base:
                terms.append(low if value < base else high)
        advice = (
            "Review return visits among higher spenders"
            if days > centers[0] and money > centers[2]
            else "Evaluate loyalty benefits"
            if orders > centers[1]
            else "Review opportunities for repeat visits"
        )
        revenue = sum(columns[2])
        profiles.append(
            dict(
                cluster=int(i),
                count=len(group),
                share_pct=ratio(100 * len(group), len(rows)),
                mean=[ratio(sum(c), len(c)) for c in columns],
                median=list(map(str, (days, orders, money))),
                revenue=str(revenue),
                revenue_pct=ratio(100 * revenue, total),
                aov=ratio(revenue, sum(columns[1])),
                label=", ".join(terms) or "At population medians",
                recommendation=advice,
            )
        )
    return profiles


def stability(x, k, labels):
    scores = []
    for seed in range(SEED + 1, SEED + 11):
        sample = np.random.default_rng(seed).choice(len(x), len(x) * 4 // 5, replace=False)
        part = x[sample]
        if len(np.unique(part, axis=0)) < k:
            raise ValueError("Sparse subsample")
        scaler = StandardScaler().fit(part)
        model = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(scaler.transform(part))
        scores.append(float(adjusted_rand_score(labels, model.predict(scaler.transform(x)))))
    return scores


def evaluate(features):
    ids = sorted(features)
    rows = [features[i] for i in ids]
    evidence = dict(
        family="KMeans",
        seed=SEED,
        n_init=10,
        features=list(FEATURES),
        population=len(ids),
        candidates=[],
        profiles=[],
        selected=None,
        reason=None,
    )
    if not rows:
        evidence["reason"] = "NO_PURCHASES"
        return evidence, {}
    x = np.asarray(rows, dtype=float)
    if x.shape != (len(ids), 3) or not np.isfinite(x).all() or (x[:, :2] < 1).any():
        raise ValueError("Invalid RFM")
    start = perf_counter()
    keep = np.ptp(x, axis=0) > 0
    distinct = len(np.unique(x, axis=0))
    with np.errstate(invalid="ignore", divide="ignore"):
        correlations = np.corrcoef(x.T) if len(x) > 1 else np.full((3, 3), np.nan)
    evidence.update(
        distribution=describe(x),
        duplicates=len(x) - distinct,
        missing=0,
        correlations=[[float(v) if np.isfinite(v) else None for v in row] for row in correlations],
    )
    if len(ids) < 50 or keep.sum() < 2 or distinct < 3:
        evidence["reason"] = "SMALL_POPULATION" if len(ids) < 50 else "LOW_VARIATION"
        return evidence, {}
    raw = transform(x[:, keep])
    scaler = StandardScaler().fit(raw)
    z = scaler.transform(raw)
    evidence.update(
        preprocessing="signed_log1p_standard",
        keep=keep.tolist(),
        center=scaler.mean_.tolist(),
        scale=scaler.scale_.tolist(),
        preprocessing_seconds=perf_counter() - start,
    )
    valid = []
    with threadpool_limits(limits=1):
        for k in range(2, min(6, distinct - 1) + 1):
            result = dict(k=k, reason=None)
            evidence["candidates"].append(result)
            try:
                t = perf_counter()
                model = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(z)
                labels = model.labels_
                sizes = np.bincount(labels, minlength=k)
                result.update(
                    fit_seconds=perf_counter() - t,
                    sizes=sizes.tolist(),
                    inertia=float(model.inertia_),
                )
                t = perf_counter()
                if sizes.min() < 2:
                    result["reason"] = "DEGENERATE_CLUSTER"
                    continue
                scores = stability(raw, k, labels)
                silhouette = float(silhouette_score(z, metric="euclidean", labels=labels))
                ari = median(scores)
                result.update(
                    silhouette=silhouette,
                    ari=ari,
                    refits=scores,
                    davies_bouldin=float(davies_bouldin_score(z, labels)),
                    calinski_harabasz=float(calinski_harabasz_score(z, labels)),
                )
                if sizes.min() < max(5, (len(ids) + 19) // 20):
                    result["reason"] = "UNDERSIZED"
                elif silhouette <= 0 or ari < 0.70:
                    result["reason"] = "WEAK_OR_UNSTABLE"
                else:
                    valid.append((silhouette, -k, model))
            except (ValueError, FloatingPointError) as exc:
                result["reason"] = type(exc).__name__
            finally:
                result["evaluation_seconds"] = perf_counter() - t
    if not valid:
        evidence["reason"] = "NO_VALID_CONFIGURATION"
        return evidence, {}
    _, _, best = max(valid)
    evidence.update(
        selected=best.n_clusters,
        centroids=best.cluster_centers_.tolist(),
        profiles=profile(rows, best.labels_),
    )
    return evidence, dict(zip(ids, best.labels_.tolist(), strict=True))


def drift(earlier, later):
    """Apply earlier parameters unchanged to the later eligible population."""
    model, original = evaluate(earlier)
    if not original or not later:
        return {"reason": model["reason"] or "NO_LATER_POPULATION"}
    ids = sorted(later)
    raw = np.asarray([later[i] for i in ids], dtype=float)[:, model["keep"]]
    z = (transform(raw) - model["center"]) / model["scale"]
    distance = ((z[:, None, :] - np.asarray(model["centroids"])) ** 2).sum(axis=2)
    predicted = dict(zip(ids, np.argmin(distance, axis=1).tolist(), strict=True))
    shared = sorted(set(original) & set(predicted))
    return dict(
        earlier_sizes=[g["count"] for g in model["profiles"]],
        later_sizes=np.bincount(list(predicted.values()), minlength=model["selected"]).tolist(),
        shared=len(shared),
        earlier_only=len(original) - len(shared),
        later_only=len(ids) - len(shared),
        ari=float(
            adjusted_rand_score([original[i] for i in shared], [predicted[i] for i in shared])
        )
        if len(shared) > 1
        else None,
    )
