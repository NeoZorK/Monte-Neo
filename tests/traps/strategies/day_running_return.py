"""HONEST: the return since the day began, a cumsum inside each day: only bars already seen."""

import numpy as np


def signal(df):
    ret = df["close"].pct_change().fillna(0)
    since_open = ret.groupby(df["timestamp"].dt.date).cumsum()
    return np.sign(since_open)
