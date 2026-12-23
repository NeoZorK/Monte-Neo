"""TRAP: Hodrick-Prescott trend (statsmodels hpfilter): penalised least squares solved over the whole series at once."""

import numpy as np

LAMBDA = 1600.0


def signal(df):
    close = df["close"].to_numpy()
    n = len(close)
    mirrored = np.concatenate([close, close[::-1]])  # the filter in the frequency domain, reflected at both ends
    gain = 1.0 / (1.0 + LAMBDA * (2.0 - 2.0 * np.cos(np.pi * np.arange(n + 1) / n)) ** 2)
    trend = np.fft.irfft(np.fft.rfft(mirrored) * gain, n=2 * n)[:n]
    return np.sign(np.diff(trend, prepend=trend[0]))
