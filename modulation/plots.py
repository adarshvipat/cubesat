"""Diagnostic PNGs for the modulator output (headless: matplotlib Agg).

    spectrum.png       Welch-averaged spectrum of sim_if.wav
    constellation.png  baseband after an RRC matched filter, at symbol centres
    eye.png            eye diagram of the matched-filtered baseband

The matched filter and symbol-phase choice here are for plotting only; they
are not a receiver (no carrier or timing recovery).

Usage:
    python -m modulation.plots [recordings_dir]
"""

import sys
import wave
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from gnuradio.filter import firdes  # noqa: E402

from modulation.tx_mod import (BASEBAND_NAME, BAUD, EXCESS_BW, IF_FREQ,  # noqa: E402
                               IF_NAME, RECORDINGS, SAMPLE_RATE, SPS)

# generic_mod's TX RRC spans 11 * sps = 55 symbols (delay ~27 symbols); its
# tails are negligible past a few symbols, so an 11-symbol matched filter is
# plenty for plotting.
RRC_SPAN_SYMBOLS = 11
EYE_UPSAMPLE = 8        # smooth the eye by band-limited (FFT) interpolation
EDGE_SYMBOLS = 40       # skip the TX filter's ~27-symbol start-up at both ends


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        assert w.getsampwidth() == 2, "expected 16-bit PCM"
        fs = w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    return pcm.astype(np.float64) / 32768, fs


def welch_psd(x, fs, nfft=1024):
    """Hann-windowed, 50 %-overlap averaged one-sided power spectrum."""
    win = np.hanning(nfft)
    segs = [x[i:i + nfft] * win for i in range(0, len(x) - nfft + 1, nfft // 2)]
    psd = np.mean([np.abs(np.fft.rfft(s)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(nfft, 1 / fs), psd


def matched_filter(baseband):
    taps = firdes.root_raised_cosine(1.0, SPS, 1.0, EXCESS_BW, RRC_SPAN_SYMBOLS * SPS)
    return np.convolve(baseband, taps, mode="full")


def symbol_phase(mf):
    """Sample offset (0..SPS-1) with the most energy: the symbol centres."""
    body = mf[EDGE_SYMBOLS * SPS:-EDGE_SYMBOLS * SPS]
    return int(np.argmax([np.mean(np.abs(body[k::SPS]) ** 2) for k in range(SPS)]))


def fft_upsample(x, factor):
    n = len(x)
    spec = np.fft.fft(x)
    half = n // 2
    padded = np.concatenate([spec[:half], np.zeros(n * (factor - 1), complex), spec[half:]])
    return np.fft.ifft(padded) * factor


def plot_spectrum(wav_path, out_path):
    x, fs = read_wav(wav_path)
    f, psd = welch_psd(x, fs)
    db = 10 * np.log10(psd / psd.max() + 1e-12)
    half_bw = BAUD * (1 + EXCESS_BW) / 2
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(f / 1e3, db, lw=1)
    ax.axvspan((IF_FREQ - half_bw) / 1e3, (IF_FREQ + half_bw) / 1e3, alpha=0.15,
               label=f"{IF_FREQ / 1e3:g} kHz ± {half_bw / 1e3:.2f} kHz "
                     f"({BAUD * (1 + EXCESS_BW) / 1e3:.2f} kHz)")
    ax.set(xlabel="Frequency (kHz)", ylabel="Relative power (dB)", ylim=(-80, 5),
           xlim=(0, fs / 2e3), title=f"Spectrum of {Path(wav_path).name}")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def plot_constellation(mf, out_path):
    k = symbol_phase(mf)
    syms = mf[k::SPS][EDGE_SYMBOLS:-EDGE_SYMBOLS]
    syms = syms / np.sqrt(np.mean(np.abs(syms) ** 2))
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(syms.real, syms.imag, s=4, alpha=0.4)
    ax.set(xlabel="I", ylabel="Q", xlim=(-1.6, 1.6), ylim=(-1.6, 1.6), aspect="equal",
           title=f"Constellation after RRC matched filter\n({len(syms)} symbols)")
    ax.axhline(0, color="gray", lw=0.5)
    ax.axvline(0, color="gray", lw=0.5)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def plot_eye(mf, out_path, n_traces=400):
    k = symbol_phase(mf)
    i_mf = mf.real[k:] / np.sqrt(np.mean(np.abs(mf[k::SPS]) ** 2))
    up = fft_upsample(i_mf, EYE_UPSAMPLE).real
    sps_up = SPS * EYE_UPSAMPLE
    span = 2 * sps_up                       # two symbol periods per trace
    t = np.arange(span + 1) / sps_up - 1    # symbol centre at t = 0
    fig, ax = plt.subplots(figsize=(7, 4))
    # Symbol centres of i_mf fall at multiples of SPS, i.e. of sps_up in `up`.
    centres = range(EDGE_SYMBOLS * sps_up, len(up) - EDGE_SYMBOLS * sps_up, sps_up)
    for c in list(centres)[:n_traces]:
        ax.plot(t, up[c - sps_up:c - sps_up + span + 1], color="C0", alpha=0.08, lw=0.8)
    ax.set(xlabel="Time (symbols, centre at 0)", ylabel="I (normalised)",
           ylim=(-1.8, 1.8), title="Eye diagram after RRC matched filter")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def make_plots(rec_dir=RECORDINGS):
    rec_dir = Path(rec_dir)
    baseband = np.fromfile(rec_dir / BASEBAND_NAME, dtype=np.complex64)
    mf = matched_filter(baseband)
    outputs = [rec_dir / "spectrum.png", rec_dir / "constellation.png", rec_dir / "eye.png"]
    plot_spectrum(rec_dir / IF_NAME, outputs[0])
    plot_constellation(mf, outputs[1])
    plot_eye(mf, outputs[2])
    return outputs


def main():
    rec_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else RECORDINGS
    for path in make_plots(rec_dir):
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
