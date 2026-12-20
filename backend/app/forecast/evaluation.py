"""Calendar splits, matched scoring rows, selection and independent final refit."""

from math import isfinite, sqrt
from statistics import mean, pstdev
from time import perf_counter

from .models import BASE, CANDIDATES, fit
from .series import DAY, Unavailable, profile


def split(points, q):
    h = q.horizon
    minimum = 84 if q.grain == "day" else 26
    step = DAY if q.grain == "day" else 7 * DAY
    if any(b.day - a.day != step for a, b in zip(points, points[1:], strict=False)):
        raise Unavailable("IRREGULAR_CALENDAR")
    first = len(points) - 4 * h
    train = [p for p in points[: max(first, 0)] if p.value is not None]
    if len(train) < minimum:
        raise Unavailable("INSUFFICIENT_HISTORY")
    origins = list(range(first, len(points), h))
    if any(p.value is None for p in points[first - h :]):
        raise Unavailable("INCOMPLETE_EVALUATION_BLOCK")
    sparse = bool(q.dish_id and sum(p.value > 0 for p in train) * 4 < len(train))
    return origins, sparse


def scale(points, lag):
    diffs = [
        abs(float(a.value - b.value))
        for a, b in zip(points, points[lag:], strict=False)
        if a.value is not None and b.value is not None
    ]
    return mean(diffs) if diffs else None


def scores(actual, predicted, scales):
    errors = [y - p for y, p in zip(actual, predicted, strict=True)]
    if not errors or len(errors) != len(scales) or not all(map(isfinite, errors)):
        raise Unavailable("INVALID_SCORE_ROWS")
    absolute = sum(map(abs, errors))
    weight = sum(map(abs, actual))
    return dict(
        n=len(errors),
        mae=absolute / len(errors),
        rmse=sqrt(mean(e * e for e in errors)),
        bias=mean(errors),
        wape=100 * absolute / weight if weight else None,
        mase=mean(abs(e) / v for e, v in zip(errors, scales, strict=True)) if all(scales) else None,
    )


def measure(points, q, name, cut):
    train = points[:cut]
    test = points[cut : cut + q.horizon]
    forecast, stats = fit(name, train, q.grain)
    t = perf_counter()
    predictions = forecast(q.horizon)
    stats["predict_seconds"] = perf_counter() - t
    actual = [float(p.value) for p in test]
    unit_scale = scale(train, q.horizon)
    return stats | dict(
        start=str(train[0].day),
        origin=str(train[-1].day),
        dates=[str(p.day) for p in test],
        actual=actual,
        predicted=predictions,
        scale=unit_scale,
        scores=scores(actual, predictions, [unit_scale] * len(actual)),
    )


def pooled(folds):
    actual = [y for f in folds for y in f["actual"]]
    pred = [p for f in folds for p in f["predicted"]]
    scales = [f["scale"] for f in folds for _ in f["actual"]]
    return scores(actual, pred, scales)


def compare(points, q, origins, names):
    results = {}
    for name in names:
        folds = []
        for cut in origins:
            try:
                folds.append(measure(points, q, name, cut))
            except (ArithmeticError, ValueError, RuntimeError) as exc:
                results[name] = dict(
                    failure=type(exc).__name__, origin=str(points[cut - 1].day), folds=folds
                )
                break
        else:
            by_lead = [
                scores(
                    [f["actual"][i] for f in folds],
                    [f["predicted"][i] for f in folds],
                    [f["scale"] for f in folds],
                )
                for i in range(q.horizon)
            ]
            results[name] = dict(
                scores=pooled(folds),
                by_lead=by_lead,
                folds=folds,
                fold_mae_sd=pstdev(f["scores"]["mae"] for f in folds),
            )
    return results


def select(results):
    def rank(name):
        r = results[name]["scores"]
        return (
            r["mae"],
            r["wape"] if r["wape"] is not None else float("inf"),
            CANDIDATES.index(name),
        )

    viable = [n for n, r in results.items() if "scores" in r]
    if not viable:
        raise Unavailable("NO_VALID_MODEL")
    return min(viable, key=rank)


def evaluate(points, q):
    origins, sparse = split(points, q)
    start = perf_counter()
    validation = compare(points, q, origins[:-1], BASE if sparse else CANDIDATES)
    winner = select(validation)
    # The holdout cannot influence the winner, even if a baseline beats it.
    test = compare(points, q, origins[-1:], tuple(dict.fromkeys((*BASE, winner))))
    if "scores" not in test[winner]:
        raise Unavailable("FINAL_MODEL_FAILED")
    backtest = perf_counter() - start
    forecast, stats = fit(winner, points, q.grain)
    t = perf_counter()
    values = forecast(q.horizon)
    stats["predict_seconds"] = perf_counter() - t
    return dict(
        profile=profile(points, q.grain),
        validation=validation,
        test=test,
        selected=winner,
        sparse=sparse,
        backtest_seconds=backtest,
        refit=stats,
    ), values
