"""TRAP (universe): rolling mean over a table sorted by symbol: a symbol's first windows hold the previous symbol's last bars."""

import numpy as np


def signal(df):
    table = df.sort_values(["symbol", "timestamp"])
    mean = table["close"].rolling(20).mean()  # no groupby("symbol")
    return np.sign(table["close"] - mean).fillna(0).reindex(df.index)
