# CubeSat Phase 2: Telemetry Link Simulation

A software-only GNU Radio simulation of a TEVEL2-style 9,600-baud BPSK AX.25 telemetry downlink. See [spec.md](spec.md) for the link parameters.

## Verification

### Reference decode (gr-satellites install check)
Confirmed 1 Dec 2026 that GNU Radio and gr-satellites decode a real
9,600-baud BPSK AX.25 G3RUH signal, using PicSat's recording as a stand-in
for TEVEL2 (same modulation and framing):

    wget -P recordings https://github.com/daniestevez/satellite-recordings/raw/master/picsat_9k6.wav
    gr_satellites PicSat --wavfile recordings/picsat_9k6.wav --hexdump

Result: CRC-valid 56-byte frames, source and destination callsign PICSAT,
control 0x03, PID 0xF0.

## Running the tests

GNU Radio and gr-satellites come from conda-forge (installed here with
Miniforge into a `cubesat` environment):

    mamba create -n cubesat -c conda-forge "gnuradio-satellites>=5" pytest
    mamba run -n cubesat python -m pytest

`tests/test_bit_loopback.py` runs the bit-level TX chain in `framing/`
(HDLC framer, G3RUH scrambler, NRZI) straight into gr-satellites'
`ax25_deframer` and checks 10 frames come back intact and in order.
`tests/test_modulation.py` checks the BPSK modulator's WAV output (48 kHz
mono, no clipping, power within 5-19 kHz) and that its matched-filtered
symbols match the transmitted bits.
