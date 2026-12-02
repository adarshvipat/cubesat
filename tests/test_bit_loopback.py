"""Loop the TX bit stream straight into gr-satellites' AX.25 receiver.

    bits -> chunks_to_symbols_bf([-1, 1]) -> ax25_deframer(G3RUH) -> message_debug
"""

import time

import pmt
from gnuradio import blocks, digital, gr
from satellites.components.deframers import ax25_deframer

from framing.tx_bits import frames_to_bits
from payload import build_ui_frame, pack_payload

N_FRAMES = 10
TIMEOUT_S = 10.0


def receive(bits, n_expected, timeout=TIMEOUT_S):
    tb = gr.top_block("RX bit loopback", catch_exceptions=False)
    src = blocks.vector_source_b(bits, False)
    to_symbols = digital.chunks_to_symbols_bf([-1.0, 1.0], 1)
    deframer = ax25_deframer(g3ruh_scrambler=True)
    dbg = blocks.message_debug()
    tb.connect(src, to_symbols, deframer)
    tb.msg_connect((deframer, "out"), (dbg, "store"))

    tb.start()
    deadline = time.monotonic() + timeout
    while dbg.num_messages() < n_expected and time.monotonic() < deadline:
        time.sleep(0.01)
    tb.stop()
    tb.wait()
    return [bytes(pmt.u8vector_elements(pmt.cdr(dbg.get_message(i))))
            for i in range(dbg.num_messages())]


def test_ten_frames_loop_back_in_order():
    frames = [build_ui_frame(pack_payload(n, 3.30, 21, 0x03)) for n in range(N_FRAMES)]
    bits = frames_to_bits(frames)
    received = receive(bits, N_FRAMES)
    assert received == frames
