# Phase 2 Link Spec: TEVEL2-style Telemetry Downlink

A software-only simulation of a TEVEL2-style telemetry link in GNU Radio.
This file is the single reference for link parameters; code should match it.

## Parameters

| Parameter | Value | Note |
|---|---|---|
| Downlink frequency | 436.400 MHz | TEVEL2's UHF amateur downlink. The simulation runs at complex baseband, so this is only used for labelling and any future RF work. |
| Modulation | BPSK, non-differential | Coherent BPSK leaves a 180° phase ambiguity; NRZI line coding resolves it, so differential BPSK is not needed. |
| Baud rate | 9,600 | Symbol rate. With BPSK, 1 bit per symbol, so this is also the bit rate. |
| Framing | AX.25 inside HDLC | 0x7E flags, bit stuffing (a 0 after five consecutive 1s), bytes sent LSB-first. |
| FCS | CRC-16-CCITT | Poly 0x1021, init 0xFFFF, xor-out 0xFFFF, reflected (CRC-16/X-25). Appended low byte first. |
| Scrambler | G3RUH, x^17 + x^12 + 1 | Multiplicative (self-synchronising). GNU Radio parameters: mask 0x21, seed 0, length 16. |
| Line code | NRZI | A 0 bit toggles the level, a 1 bit keeps it. Makes the data immune to BPSK phase inversion. |
| Pulse shape | RRC, alpha 0.35 | **Assumed.** TEVEL2's real filter is undocumented. RRC at TX and RX gives a raised-cosine overall response with no ISI. |
| Simulation sample rate | 48 kHz | 5 samples per symbol (48,000 / 9,600). Audio-friendly rate, so recordings can be saved as WAV. |

**Sources** (gr-satellites):
- `python/satyaml/TEVEL2-1.yml`: frequency, modulation, baud rate, framing
- `python/hdlc_framer.py`: HDLC flags, bit stuffing, FCS
- `python/components/deframers/ax25_deframer.py`: NRZI and G3RUH descrambler order and parameters

## Transmit chain (bit order)

```
AX.25 frame bytes (no FCS)
  -> hdlc_framer      (adds FCS, bit stuffing, 0x7E flags)
  -> G3RUH scrambler  (x^17 + x^12 + 1)
  -> NRZI encode
  -> BPSK modulator   (RRC alpha 0.35, 5 samples/symbol, 48 kHz)
```
## Payload

5 bytes, little-endian. Python: `struct.pack("<HBbB", counter, volts_raw, temp_c, status)`

| Byte | Field | Type | Meaning |
|---|---|---|---|
| 0–1 | Packet counter | uint16 | Starts at 0, +1 per packet, wraps at 65535 |
| 2 | Battery voltage | uint8 | Volts = value × 0.02 (0–5.10 V) |
| 3 | Temperature | int8 | Degrees C (−128 to 127) |
| 4 | Status flags | uint8 | Bit 0 = solar OK, bit 1 = radio on, bits 2–7 = 0 |

Test vector: counter 1, 3.30 V, 21 °C, solar OK + radio on
-> `01 00 A5 15 03`
## Receive chain

Receive is the exact reverse of transmit:

```
BPSK demodulator (RRC matched filter, timing and carrier recovery)
  -> NRZI decode
  -> G3RUH descrambler
  -> HDLC deframer (find flags, remove stuffing, check FCS)
  -> AX.25 frame bytes
```
