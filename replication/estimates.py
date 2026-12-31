"""Portable analysis of paired localization counts. No network or file access."""
from collections import Counter
import numpy as np


def coverage(keys, catalogue):
    """Values are (digest of the translated forms, qualifying translation flag)."""
    return sum(bool(catalogue[key][1]) for key in keys if key in catalogue)


def record(keys, baseline, target):
    """Dated, retrieved, target-only and log-screened counts on the same keys.

    Each catalogue input has the form (dated MO, retrieved MO, read_dated).
    A missing target reuses the relevant baseline on both sides of each comparison.
    """
    if not keys:
        raise ValueError("The target has no usable keys")
    old, late, flag = baseline
    start = [coverage(keys, table) for table in (old, late)]
    before = [*start, start[1], start[0 if flag else 1]]
    if target is None:
        return [len(keys), 0, *before, *before]
    old, late, flag = target
    end = [coverage(keys, table) for table in (old, late)]
    after = [*end, end[0], end[0 if flag else 1]]
    return [len(keys), 1, *before, *after]


def summarise(raw):
    """raw has dimensions plugin x window x locale x 10 columns from record()."""
    x = np.asarray(raw, dtype=np.int64)
    if x.ndim != 4 or x.shape[1] != 2 or x.shape[3] != 10 or len(x) < 2:
        raise ValueError("Expected paired plugin observations")
    if not np.all(x[:, :, :, 0] == x[:, :, :1, 0]) or x[:, :, :, 0].min() < 1:
        raise ValueError("Within each release the key set is fixed")
    n = x[:, :, :, 0].sum(axis=2)
    a, b = [v.sum(axis=2) for v in (x[:, :, :, 2:6], x[:, :, :, 6:10])]
    if not (np.all(x >= 0) and np.all(x[:, :, :, 2:] <= x[:, :, :, :1])):
        raise ValueError("Coverage out of bounds")
    if np.any((x[:, :, :, 1] == 0)[:, :, :, None] & (x[:, :, :, 2:6] != x[:, :, :, 6:10])):
        raise ValueError("Missing target must carry forward the baseline")
    g = b - a
    # Subtract integer counts before converting to percentage points.
    gains = np.stack((g[:, :, 0], g[:, :, 1], g[:, :, 1] - g[:, :, 0],
                      g[:, :, 2] - g[:, :, 0], g[:, :, 3] - g[:, :, 0]), axis=-1)
    return n, a, b, 100.0 * gains / n[:, :, None]


def resample(y, seed, draws, probs, weight=None, cluster=None):
    """Mean of paired differences. Weighted sensitivity normalizes within each period."""
    n = len(y)
    if weight is None:
        weight = np.ones((n, 2))
    if cluster is None:
        cluster = range(n)
    groups = {c: j for j, c in enumerate(dict.fromkeys(cluster))}
    indices = [groups[c] for c in cluster]
    m = len(groups)
    if len(indices) != n or m < 2:
        raise ValueError("Need one cluster per row, at least two clusters")
    f = np.random.default_rng(seed).multinomial(m, np.full(m, 1 / m), draws)
    means, samples = [], []
    for period in (0, 1):
        w = np.zeros(m)
        u = np.zeros((m, y.shape[2]))
        np.add.at(w, indices, weight[:, period])
        np.add.at(u, indices, y[:, period, :] * weight[:, period, None])
        means.append(u.sum(axis=0) / w.sum())
        samples.append((f @ u) / (f @ w)[:, None])
    diffs = samples[1] - samples[0]
    bounds = np.quantile(diffs, probs, axis=0, method="linear")
    return m, np.column_stack((*means, means[1] - means[0], *bounds)), diffs


def histogram(samples, scale):
    """Rounded, unordered frequency distribution of aggregate sample means."""
    return sorted(Counter(np.rint(samples * scale).astype(np.int64).tolist()).items())


def classification(raw, threshold, seed, draws, probs, cluster=None):
    """Fraction of retrieved gains below the same threshold when dated.

    Threshold zero uses a strictly positive change. For other thresholds,
    a change equal to the threshold counts. Only target offers enter.
    """
    x = np.asarray(raw, dtype=np.int64)
    def qualifies(k):
        count = x[:, :, :, k+4] - x[:, :, :, k]
        test = count > 0 if threshold == 0 else 100 * count >= threshold * x[:, :, :, 0]
        return test & (x[:, :, :, 1] == 1)
    dated, late, target, screened = [qualifies(k) for k in (2, 3, 4, 5)]
    n = len(x)
    groups = list(range(n)) if cluster is None else list(cluster)
    order = {c: j for j, c in enumerate(dict.fromkeys(groups))}
    m = len(order)
    idx = np.array([order[c] for c in groups])
    def totals(mask):
        return np.bincount(idx, weights=mask.sum(axis=(1, 2)), minlength=m)
    cells = Counter(zip(*(totals(mask).astype(int).tolist() for mask in
                          (x[:, :, :, 1], dated, late, late & ~dated, dated & ~late)), strict=True))
    frequency = [(*key, cells[key]) for key in sorted(cells)]
    bounds, undefined = ratio_interval(frequency, seed, draws, probs)
    return (n, m, int(x[:, :, :, 1].sum()), int(dated.sum()), int(late.sum()),
            int((late & ~dated).sum()), int((dated & ~late).sum()),
            int((dated != target).sum()), int((dated != screened).sum()),
            undefined, *bounds), frequency


def ratio_interval(frequency, seed, draws, probs):
    """Derive the full paired bootstrap from counts, with a reproducible cluster order."""
    rows = np.asarray(sorted(frequency), dtype=np.int64)
    if rows.ndim != 2 or rows.shape[1] != 6 or np.any(rows < 0):
        raise ValueError("Expected five nonnegative counts and a frequency")
    if np.any(rows[:, 2] - rows[:, 1] != rows[:, 3] - rows[:, 4]):
        raise ValueError("The paired marginals disagree")
    if np.any(rows[:, 2] + rows[:, 4] > rows[:, 0]) or np.any(rows[:, 3] > rows[:, 2]):
        raise ValueError("Invalid detection counts")
    v = np.repeat(rows[:, [2, 3]], rows[:, 5], axis=0)
    m = len(v)
    f = np.random.default_rng(seed).multinomial(m, np.full(m, 1 / m), draws)
    denom, numer = (f @ v).T
    valid = denom > 0
    bounds = np.quantile(100*numer[valid]/denom[valid], probs, method="linear") if valid.any() else [None]*2
    return bounds, int((~valid).sum())
