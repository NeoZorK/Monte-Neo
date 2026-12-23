"""HONEST: the causal twin of seasonal_decompose_residual: trailing trend, seasonal means of earlier cycles only."""

import numpy as np

PERIOD = 60


def signal(df):
    close = df["close"]
    detrended = close - close.rolling(PERIOD).mean()
    phase = np.arange(len(df)) % PERIOD
    season = detrended.groupby(phase).transform(lambda s: s.shift(1).expanding().mean())
    return -np.sign(detrended - season).fillna(0)
