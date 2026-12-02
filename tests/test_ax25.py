import pytest

from payload import build_ui_frame, encode_address, encode_header, pack_payload

# Header of the PicSat frames gr-satellites decodes from picsat_9k6.wav.
PICSAT_HEADER = bytes.fromhex("a0 92 86 a6 82 a8 e0 a0 92 86 a6 82 a8 65 03 f0")


def test_picsat_reference_header():
    assert encode_header("PICSAT", "PICSAT", dest_ssid=0, src_ssid=2) == PICSAT_HEADER


def test_ui_frame_with_picsat_callsigns():
    info = pack_payload(1, 3.30, 21, 0x03)
    frame = build_ui_frame(info, "PICSAT", "PICSAT", dest_ssid=0, src_ssid=2)
    assert frame == PICSAT_HEADER + bytes.fromhex("0100A51503")


def test_short_callsign_padded_with_spaces():
    # "CQ" + 4 spaces, each shifted left; last address, SSID 0, C bit clear.
    assert encode_address("cq", last=True) == bytes.fromhex("86 a2 40 40 40 40 61")


def test_default_frame_layout():
    frame = build_ui_frame(b"\x01\x02")
    assert len(frame) == 16 + 2
    assert frame[6] & 0x01 == 0          # dest is not the last address
    assert frame[13] & 0x01 == 1         # source is the last address
    assert frame[14:16] == b"\x03\xf0"   # UI control, no layer 3 PID
    assert frame[16:] == b"\x01\x02"     # no FCS appended


@pytest.mark.parametrize("callsign, ssid", [("", 0), ("TOOLONG", 0), ("AB-1", 0), ("AB", 16)])
def test_bad_address_rejected(callsign, ssid):
    with pytest.raises(ValueError):
        encode_address(callsign, ssid)


def test_oversized_info_rejected():
    with pytest.raises(ValueError):
        build_ui_frame(bytes(257))
