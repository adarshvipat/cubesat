"""Pack and unpack the 5-byte telemetry payload (see spec.md, "Payload").

Layout, little-endian, ``struct`` format ``<HBbB``:

    bytes 0-1  packet counter   uint16
    byte  2    battery voltage  uint8, volts = value * 0.02
    byte  3    temperature      int8, degrees C
    byte  4    status flags     uint8, bit 0 = solar OK, bit 1 = radio on
"""

import struct
from typing import NamedTuple

PAYLOAD_FORMAT = "<HBbB"
PAYLOAD_LEN = struct.calcsize(PAYLOAD_FORMAT)  # 5

VOLTS_PER_LSB = 0.02

STATUS_SOLAR_OK = 0x01
STATUS_RADIO_ON = 0x02
_STATUS_VALID_MASK = STATUS_SOLAR_OK | STATUS_RADIO_ON


class Telemetry(NamedTuple):
    counter: int
    volts: float
    temp_c: int
    status: int


def pack_payload(counter: int, volts: float, temp_c: int, status: int) -> bytes:
    """Pack telemetry readings into the 5-byte payload.

    ``volts`` is rounded to the nearest 0.02 V step. Raises ValueError if any
    field is out of range for its encoding.
    """
    if not 0 <= counter <= 0xFFFF:
        raise ValueError(f"counter {counter} outside 0..65535")
    volts_raw = round(volts / VOLTS_PER_LSB)
    if not 0 <= volts_raw <= 0xFF:
        raise ValueError(f"battery voltage {volts} V outside 0..5.10 V")
    if not -128 <= temp_c <= 127:
        raise ValueError(f"temperature {temp_c} C outside -128..127")
    if status & ~_STATUS_VALID_MASK:
        raise ValueError(f"status 0x{status:02X} sets reserved bits 2-7")
    return struct.pack(PAYLOAD_FORMAT, counter, volts_raw, temp_c, status)


def unpack_payload(data: bytes) -> Telemetry:
    """Unpack a 5-byte payload. Volts are returned rounded to 2 decimals."""
    if len(data) != PAYLOAD_LEN:
        raise ValueError(f"payload must be {PAYLOAD_LEN} bytes, got {len(data)}")
    counter, volts_raw, temp_c, status = struct.unpack(PAYLOAD_FORMAT, data)
    return Telemetry(counter, round(volts_raw * VOLTS_PER_LSB, 2), temp_c, status)
