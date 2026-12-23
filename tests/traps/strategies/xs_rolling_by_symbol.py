"""HONEST (universe): the causal twin of xs_rolling_mixed_symbols: the rolling mean stays inside each symbol."""

import numpy as np


def signal(df):
    mean = df.groupby("symbol")["close"].transform(lambda s: s.rolling(20).mean())
    return np.sign(df["close"] - mean).fillna(0)
