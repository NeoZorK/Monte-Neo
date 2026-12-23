"""TRAP: Savitzky-Golay smoothing (scipy.signal.savgol_filter): a parabola fitted in a window centred on each bar."""

import numpy as np

HALF = 10


def signal(df):
    close = df["close"].to_numpy()
    weights = np.linalg.pinv(np.vander(np.arange(-HALF, HALF + 1), 3))[-1]
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(close, HALF, mode="edge"), 2 * HALF + 1)
    return np.sign(windows @ weights - close)
