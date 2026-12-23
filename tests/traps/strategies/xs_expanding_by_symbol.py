"""HONEST (universe): each symbol against its own expanding mean, groupby("symbol").expanding()."""

import numpy as np


def signal(df):
    mean = df.groupby("symbol")["close"].expanding(20).mean().droplevel(0).reindex(df.index)
    return np.sign(df["close"] - mean).fillna(0)
