"""Local expanding fits. Multi-step tree features consume only the forecast prefix."""

from math import isfinite
from statistics import mean, pstdev
from time import perf_counter

from .series import DAY, Unavailable

SEED = 20261218
BASE = ("last", "seasonal", "mean", "moving")
CANDIDATES = BASE + ("ses_02", "ses_06", "tree_3", "tree_5")
FEATURES = ("lag1", "lag_season", "mean_window", "sd_window", "weekday", "month", "iso_week")


def features(history, day, lag):
    window = history[-lag:]
    if len(window) != lag or None in window:
        raise Unavailable("MISSING_LAG")
    return [
        window[-1],
        window[0],
        mean(window),
        pstdev(window),
        day.weekday(),
        day.month,
        day.isocalendar().week,
    ]


def fit(name, points, grain):
    start = perf_counter()
    h = [None if p.value is None else float(p.value) for p in points]
    seen = [x for x in h if x is not None]
    lag = 7 if grain == "day" else 4
    step = DAY if grain == "day" else 7 * DAY
    if len(seen) < lag or None in h[-lag:]:
        raise Unavailable("MISSING_LAG")
    train_n = len(seen)
    feature_seconds = 0
    if name.startswith("ses_"):
        from statsmodels.tsa.holtwinters import SimpleExpSmoothing

        # At unknown periods no level update occurs.
        model = SimpleExpSmoothing(seen, initialization_method="known", initial_level=seen[0])
        level = float(model.fit(smoothing_level=int(name[-1]) / 10, optimized=False).level[-1])
    elif name.startswith("tree_"):
        from sklearn.tree import DecisionTreeRegressor

        t = perf_counter()
        samples = [
            (features(h[i - lag : i], points[i].day, lag), h[i])
            for i in range(lag, len(h))
            if None not in h[i - lag : i + 1]
        ]
        train_n = len(samples)
        feature_seconds = perf_counter() - t
        if train_n < 10:
            raise Unavailable("INSUFFICIENT_FEATURE_ROWS")
        model = DecisionTreeRegressor(
            random_state=SEED, max_depth=int(name[-1]), min_samples_leaf=5
        )
        model.fit(*zip(*samples, strict=True))
    elif name not in BASE:
        raise Unavailable("UNKNOWN_MODEL")
    training = perf_counter() - start

    def forecast(horizon):
        values = h.copy()
        for j in range(1, horizon + 1):
            if name == "last":
                v = seen[-1]
            elif name == "seasonal":
                v = values[-lag]
            elif name == "moving":
                v = mean(h[-lag:])
            elif name == "mean":
                v = mean(seen)
            elif name.startswith("ses_"):
                v = level
            else:
                x = features(values, points[-1].day + j * step, lag)
                v = float(model.predict([x])[0])
            if not isfinite(v):
                raise Unavailable("NONFINITE_PREDICTION")
            values.append(max(0.0, v))
        return values[len(h) :]

    return forecast, dict(train_n=train_n, fit_seconds=training, feature_seconds=feature_seconds)
