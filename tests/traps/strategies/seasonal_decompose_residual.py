"""TRAP: classical seasonal decomposition (statsmodels seasonal_decompose): centred trend, seasonal means of the whole sample."""

import numpy as np

PERIOD = 60


def signal(df):
    close = df["close"].to_numpy()
    n = len(close)
    total = np.concatenate([[0.0], np.cumsum(close)])
    lo = np.clip(np.arange(n) - PERIOD // 2, 0, n)
    hi = np.clip(np.arange(n) + PERIOD // 2 + 1, 0, n)
    detrended = close - (total[hi] - total[lo]) / (hi - lo)
    phase = np.arange(n) % PERIOD
    season = np.bincount(phase, detrended, PERIOD) / np.bincount(phase, minlength=PERIOD)
    return -np.sign(detrended - season[phase])
