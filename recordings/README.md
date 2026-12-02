# recordings/

Generated signal captures (WAV or raw IQ files) from simulation runs, used for inspection and offline decoding. Large recording files are excluded by `.gitignore`, so only notes describing how each recording was made are committed here.

## Simulated transmit recordings (step 2.3)

Regenerate with:

    python -m modulation.tx_mod     # sim_baseband.cf32, sim_if.wav
    python -m modulation.plots      # spectrum.png, constellation.png, eye.png

Both recordings hold the 10 test frames (counters 0-9, 3.30 V, 21 °C,
status 0x03) through the full transmit chain: AX.25 -> HDLC -> G3RUH ->
NRZI -> BPSK, RRC alpha 0.35, 5 samples/symbol, 48 kHz.

| File | Contents |
|---|---|
| `sim_baseband.cf32` | Complex baseband IQ, complex64, 48 kHz (not committed) |
| `sim_if.wav` | Mono 16-bit PCM, 48 kHz: baseband on a 12 kHz carrier, real part, peak at 0.8 of full scale, plus 1 s of trailing silence (not committed) |
| `spectrum.png` | Spectrum of `sim_if.wav`: 12 kHz ± 6.48 kHz |
| `constellation.png` | Baseband after an RRC matched filter, at symbol centres |
| `eye.png` | Eye diagram of the matched-filtered baseband |

`sim_if.wav` decodes with the stock gr-satellites receiver (PicSat uses the
same 9k6 BPSK G3RUH AX.25 settings):

    gr_satellites PicSat --wavfile recordings/sim_if.wav --samp_rate 48000 --hexdump

All 10 frames decode. Without the trailing silence only the first 3-6 do,
because the file ends while later frames are still inside the receiver.
