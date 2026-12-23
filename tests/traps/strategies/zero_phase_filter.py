"""TRAP: a smoother run forwards and then backwards (what scipy.signal.filtfilt does): the second pass brings later bars in."""

import numpy as np


def signal(df):
    close = df["close"]
    forward = close.ewm(span=20).mean()
    smooth = forward[::-1].ewm(span=20).mean()[::-1]
    return np.sign(smooth.diff()).fillna(0)
