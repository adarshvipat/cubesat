"""Build AX.25 UI frames around the telemetry payload (see spec.md).

The frame is returned WITHOUT the FCS: gr-satellites' hdlc_framer appends
the CRC-16/X-25 FCS, bit stuffing and 0x7E flags.

Frame layout:
    dest address (7) | source address (7) | control 0x03 | PID 0xF0 | info
"""

AX25_CONTROL_UI = 0x03
AX25_PID_NO_L3 = 0xF0
AX25_MAX_INFO_LEN = 256

# Placeholder callsigns until real ones are assigned.
DEFAULT_DEST = "CQ"
DEFAULT_SRC = "N0CALL"


def encode_address(callsign: str, ssid: int = 0, *, last: bool = False,
                   command: bool = False) -> bytes:
    """Encode one 7-byte AX.25 address field.

    Each callsign character (space-padded to 6) is shifted left one bit.
    The SSID byte is ``C RR SSSS H``: C = command/response bit, RR = reserved
    bits (both 1), SSSS = SSID, H = 1 on the last address in the header.
    """
    callsign = callsign.upper()
    if not 1 <= len(callsign) <= 6 or not callsign.isascii() or not callsign.isalnum():
        raise ValueError(f"callsign {callsign!r} must be 1-6 ASCII letters/digits")
    if not 0 <= ssid <= 15:
        raise ValueError(f"SSID {ssid} outside 0..15")
    chars = bytes(ord(c) << 1 for c in callsign.ljust(6))
    ssid_byte = (0x80 if command else 0) | 0x60 | (ssid << 1) | (1 if last else 0)
    return chars + bytes([ssid_byte])


def encode_header(dest: str = DEFAULT_DEST, src: str = DEFAULT_SRC,
                  dest_ssid: int = 0, src_ssid: int = 0) -> bytes:
    """Encode the 16-byte UI-frame header (addresses, control, PID).

    Marks the frame as an AX.25 v2 command: C bit set in the destination
    SSID byte and clear in the source SSID byte.
    """
    return (encode_address(dest, dest_ssid, command=True)
            + encode_address(src, src_ssid, last=True)
            + bytes([AX25_CONTROL_UI, AX25_PID_NO_L3]))


def build_ui_frame(info: bytes, dest: str = DEFAULT_DEST, src: str = DEFAULT_SRC,
                   dest_ssid: int = 0, src_ssid: int = 0) -> bytes:
    """Wrap ``info`` (e.g. the telemetry payload) in an AX.25 UI frame, no FCS."""
    if len(info) > AX25_MAX_INFO_LEN:
        raise ValueError(f"info field {len(info)} bytes exceeds {AX25_MAX_INFO_LEN}")
    return encode_header(dest, src, dest_ssid, src_ssid) + bytes(info)
