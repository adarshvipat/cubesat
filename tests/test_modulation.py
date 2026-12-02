"""Checks on the modulator's outputs (generated fresh into a temp dir)."""

import wave

import numpy as np
import pytest

from framing.tx_bits import frames_to_bits
from modulation.plots import SPS, matched_filter, symbol_phase
from modulation.tx_mod import SAMPLE_RATE, generate, make_test_frames


@pytest.fixture(scope="module")
def outputs(tmp_path_factory):
    return generate(tmp_path_factory.mktemp("recordings"))


@pytest.fixture(scope="module")
def wav(outputs):
    with wave.open(str(outputs[1]), "rb") as w:
        params = w.getparams()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    return params, pcm


def test_wav_is_48k_mono_16bit(wav):
    params, pcm = wav
    assert params.framerate == SAMPLE_RATE == 48000
    assert params.nchannels == 1
    assert params.sampwidth == 2
    assert len(pcm) > 0


def test_wav_does_not_clip(wav):
    _, pcm = wav
    peak = np.max(np.abs(pcm.astype(np.int32)))
    assert peak < 32767 * 0.95


def test_wav_power_between_5_and_19_khz(wav):
    _, pcm = wav
    x = pcm.astype(np.float64)
    power = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SAMPLE_RATE)
    in_band = power[(f >= 5000) & (f <= 19000)].sum() / power.sum()
    assert in_band > 0.99


def test_baseband_symbols_match_bits(outputs):
    """Matched-filtered baseband, sliced at symbol centres, gives back the bits."""
    bits = np.array(frames_to_bits(make_test_frames()))
    baseband = np.fromfile(outputs[0], dtype=np.complex64)
    mf = matched_filter(baseband)
    sliced = (mf[symbol_phase(mf)::SPS].real > 0).astype(int)
    # Find the filter delay by correlation, then compare bit for bit.
    sym = 2 * bits - 1
    corr = np.correlate(2 * sliced - 1, sym[:1000], mode="valid")
    delay = int(np.argmax(corr))
    n = min(len(bits), len(sliced) - delay) - 64  # last bits are padding in the filter
    assert n > len(bits) - 200
    assert np.array_equal(sliced[delay:delay + n], bits[:n])
