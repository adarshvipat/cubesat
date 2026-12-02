"""BPSK modulator: NRZI-encoded bits from framing/ -> 48 kHz baseband and IF.

    bits (one per byte, from framing.tx_bits)
      -> blocks.unpacked_to_packed_bb(1, MSB first)
      -> digital.constellation_modulator(BPSK [-1, 1], differential=False,
                                         sps=5, excess_bw=0.35)
         (implemented in GNU Radio 3.10 Python as digital.generic_mod)
      -> complex baseband at 48 kHz

as in gr-satellites' examples/ax25/bpsk9k6.grc. Bit 0 maps to -1 and bit 1
to +1, the same mapping the 2.2 loopback test uses.

Outputs (in recordings/ by default):
    sim_baseband.cf32  complex64 IQ, 48 kHz
    sim_if.wav         mono 16-bit PCM, 48 kHz: baseband mixed up to a
                       12 kHz carrier, real part, peak scaled to PEAK_FS,
                       then WAV_TAIL_SILENCE_S of silence

Usage:
    python -m modulation.tx_mod [out_dir]
"""

import sys
import wave
from pathlib import Path

import numpy as np
from gnuradio import blocks, digital, gr

from framing.tx_bits import frames_to_bits
from payload import build_ui_frame, pack_payload

BAUD = 9600
SAMPLE_RATE = 48000
SPS = SAMPLE_RATE // BAUD  # 5
EXCESS_BW = 0.35
IF_FREQ = 12000            # gr-satellites' default audio offset for 9k6
PEAK_FS = 0.8              # WAV peak as a fraction of full scale (~-1.9 dBFS)
# Silence appended to the WAV only. gr_satellites --wavfile stops as soon as
# the file ends, cutting off frames still inside its receiver: without this
# it decoded only 3-6 of the 10 frames, with it all 10.
WAV_TAIL_SILENCE_S = 1.0

REPO_ROOT = Path(__file__).resolve().parent.parent
RECORDINGS = REPO_ROOT / "recordings"
BASEBAND_NAME = "sim_baseband.cf32"
IF_NAME = "sim_if.wav"


class tx_mod(gr.top_block):
    """Bits (0/1 per byte) in a vector source -> complex baseband vector sink."""

    def __init__(self, bits):
        gr.top_block.__init__(self, "TX BPSK modulator", catch_exceptions=True)
        self.src = blocks.vector_source_b(list(bits), False)
        self.pack = blocks.unpacked_to_packed_bb(1, gr.GR_MSB_FIRST)
        self.mod = digital.generic_mod(
            digital.constellation_bpsk().base(),  # points [-1, 1]
            differential=False,
            samples_per_symbol=SPS,
            pre_diff_code=True,
            excess_bw=EXCESS_BW,
            verbose=False,
            log=False,
        )
        self.sink = blocks.vector_sink_c()
        self.connect(self.src, self.pack, self.mod, self.sink)


def make_test_frames(n=10):
    """The 2.2 test frames: counters 0..n-1, 3.30 V, 21 C, status 0x03."""
    return [build_ui_frame(pack_payload(c, 3.30, 21, 0x03)) for c in range(n)]


def modulate(bits):
    """Run the modulator flowgraph and return complex64 baseband samples.

    unpacked_to_packed only emits whole bytes, so the bits are padded with
    zeros to a multiple of 8. The pad lands after framing/'s trailing flags,
    so it carries no data.

    generic_mod's RRC filter delays the signal by ~27 symbols and the
    flowgraph stops when the input ends, so the last ~27 bits never leave
    the filter. framing/'s 16 padding flags (128 bits) absorb that.
    """
    bits = list(bits) + [0] * (-len(bits) % 8)
    tb = tx_mod(bits)
    tb.run()
    return np.asarray(tb.sink.data(), dtype=np.complex64)


def to_if(baseband, if_freq=IF_FREQ, fs=SAMPLE_RATE, peak=PEAK_FS):
    """Mix baseband up to ``if_freq``, take the real part, scale to ``peak``."""
    n = np.arange(len(baseband))
    real = np.real(baseband * np.exp(2j * np.pi * if_freq / fs * n))
    return (real * (peak / np.max(np.abs(real)))).astype(np.float32)


def write_cf32(path, baseband):
    np.asarray(baseband, dtype=np.complex64).tofile(path)


def write_wav(path, samples, fs=SAMPLE_RATE):
    """Write float samples in [-1, 1) as mono 16-bit PCM."""
    pcm = np.round(np.asarray(samples) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(pcm.tobytes())


def generate(out_dir=RECORDINGS, n_frames=10):
    """Build, frame and modulate the test frames; write both recordings."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    baseband = modulate(frames_to_bits(make_test_frames(n_frames)))
    write_cf32(out_dir / BASEBAND_NAME, baseband)
    silence = np.zeros(int(WAV_TAIL_SILENCE_S * SAMPLE_RATE), dtype=np.float32)
    write_wav(out_dir / IF_NAME, np.concatenate([to_if(baseband), silence]))
    return out_dir / BASEBAND_NAME, out_dir / IF_NAME


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else RECORDINGS
    for path in generate(out_dir):
        print(f"wrote {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
