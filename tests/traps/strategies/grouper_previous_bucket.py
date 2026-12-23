"""HONEST: pd.Grouper buckets shifted by one before use: each bar sees the last completed four hours."""

import numpy as np
import pandas as pd


def signal(df):
    last = df.groupby(pd.Grouper(key="timestamp", freq="4h"))["close"].last().shift(1)
    previous = df["timestamp"].dt.floor("4h").map(last)
    return np.sign(df["close"] - previous).fillna(0)
