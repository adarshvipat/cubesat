"""Bit-level transmit chain: AX.25 frames (no FCS) -> transmitted bit stream.

    AX.25 frame PDUs
      -> satellites.hdlc_framer     (FCS, bit stuffing, 0x7E flags; PDU of bits)
      -> pdu.pdu_to_tagged_stream   (byte)
      -> digital.scrambler_bb       (G3RUH x^17 + x^12 + 1: mask 0x21, seed 0, len 16)
      -> satellites.nrzi_encode
      -> blocks.vector_sink_b

This is gr-satellites' examples/ax25/bpsk9k6.grc up to the modulator, plus
the G3RUH scrambler. After the last frame, PADDING_FLAGS extra 0x7E flags
(as raw bits, not through the framer) are sent so the receiver's
descrambler and deframer flush completely.

Usage:
    python -m framing.tx_bits            # prints bit count for 10 test frames
"""

import time

import pmt
from gnuradio import blocks, digital, gr, pdu
import satellites

PREAMBLE_BYTES = 50
POSTAMBLE_BYTES = 7
PADDING_FLAGS = 16

G3RUH_MASK = 0x21
G3RUH_SEED = 0
G3RUH_LEN = 16

LEN_TAG = "packet_len"
_HDLC_FLAG_BITS = [0, 1, 1, 1, 1, 1, 1, 0]  # 0x7E; symmetric, so LSB-first is the same


class tx_bits(gr.top_block):
    """Flowgraph whose message input is the hdlc_framer's 'in' port."""

    def __init__(self, preamble_bytes=PREAMBLE_BYTES, postamble_bytes=POSTAMBLE_BYTES):
        gr.top_block.__init__(self, "TX bits", catch_exceptions=True)
        self.framer = satellites.hdlc_framer(preamble_bytes=preamble_bytes,
                                             postamble_bytes=postamble_bytes)
        self.to_stream = pdu.pdu_to_tagged_stream(gr.types.byte_t, LEN_TAG)
        self.scrambler = digital.scrambler_bb(G3RUH_MASK, G3RUH_SEED, G3RUH_LEN)
        self.nrzi = satellites.nrzi_encode()
        self.sink = blocks.vector_sink_b()

        self.msg_connect((self.framer, "out"), (self.to_stream, "pdus"))
        self.connect(self.to_stream, self.scrambler, self.nrzi, self.sink)

    def post_frame(self, frame: bytes):
        """Queue one AX.25 frame (no FCS) for the HDLC framer."""
        self._post_pdu(self.framer, "in", list(frame))

    def post_raw_bits(self, bits):
        """Queue raw bits straight into the stream, bypassing the framer."""
        self._post_pdu(self.to_stream, "pdus", list(bits))

    @staticmethod
    def _post_pdu(block, port, data):
        msg = pmt.cons(pmt.PMT_NIL, pmt.init_u8vector(len(data), data))
        block.to_basic_block()._post(pmt.intern(port), msg)

    def bursts_done(self):
        """(number of PDUs fully received by the sink, all data accounted for)."""
        tags = self.sink.tags()
        expected = sum(pmt.to_long(t.value) for t in tags
                       if pmt.symbol_to_string(t.key) == LEN_TAG)
        return len(tags), expected == len(self.sink.data())


def _wait_for(tb, n_bursts, deadline):
    while time.monotonic() < deadline:
        count, complete = tb.bursts_done()
        if count >= n_bursts and complete:
            return
        time.sleep(0.01)
    raise TimeoutError(f"TX produced {tb.bursts_done()[0]} of {n_bursts} bursts")


def frames_to_bits(frames, padding_flags=PADDING_FLAGS, timeout=10.0):
    """Run the TX chain on ``frames`` and return the transmitted bits (0/1).

    Frames are sent first and fully collected; only then is the padding
    posted, so it is guaranteed to come after the last frame.
    """
    frames = list(frames)
    tb = tx_bits()
    tb.start()
    try:
        deadline = time.monotonic() + timeout
        for frame in frames:
            tb.post_frame(frame)
        _wait_for(tb, len(frames), deadline)
        if padding_flags:
            tb.post_raw_bits(_HDLC_FLAG_BITS * padding_flags)
            _wait_for(tb, len(frames) + 1, deadline)
    finally:
        tb.stop()
        tb.wait()
    return list(tb.sink.data())


def main():
    from payload import build_ui_frame, pack_payload

    frames = [build_ui_frame(pack_payload(n, 3.30, 21, 0x03)) for n in range(10)]
    bits = frames_to_bits(frames)
    print(f"{len(frames)} frames -> {len(bits)} bits")


if __name__ == "__main__":
    main()
