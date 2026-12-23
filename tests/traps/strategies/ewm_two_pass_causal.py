"""HONEST: the causal twin of zero_phase_filter: two smoothing passes, both forwards."""

import numpy as np


def signal(df):
    smooth = df["close"].ewm(span=20).mean().ewm(span=20).mean()
    return np.sign(smooth.diff()).fillna(0)
