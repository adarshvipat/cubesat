import pytest

from payload import (STATUS_RADIO_ON, STATUS_SOLAR_OK, Telemetry,
                     pack_payload, unpack_payload)


def test_spec_test_vector():
    data = pack_payload(1, 3.30, 21, STATUS_SOLAR_OK | STATUS_RADIO_ON)
    assert data == bytes.fromhex("0100A51503")


def test_spec_test_vector_unpacks():
    assert unpack_payload(bytes.fromhex("0100A51503")) == Telemetry(1, 3.30, 21, 0x03)


@pytest.mark.parametrize("fields", [
    (0, 0.0, 0, 0x00),
    (1, 3.30, 21, 0x03),
    (65535, 5.10, 127, 0x01),
    (12345, 4.02, -128, 0x02),
    (256, 0.02, -1, 0x03),
])
def test_pack_unpack_round_trip(fields):
    assert unpack_payload(pack_payload(*fields)) == Telemetry(*fields)


@pytest.mark.parametrize("volts_raw", range(256))
def test_every_voltage_step_round_trips(volts_raw):
    data = bytes([0x34, 0x12, volts_raw, 0xF6, 0x01])
    assert pack_payload(*unpack_payload(data)) == data


@pytest.mark.parametrize("temp_c", range(-128, 128))
def test_every_temperature_round_trips(temp_c):
    assert unpack_payload(pack_payload(7, 3.30, temp_c, 0)).temp_c == temp_c


@pytest.mark.parametrize("fields", [
    (-1, 3.3, 20, 0),
    (65536, 3.3, 20, 0),
    (0, -0.02, 20, 0),
    (0, 5.12, 20, 0),
    (0, 3.3, -129, 0),
    (0, 3.3, 128, 0),
    (0, 3.3, 20, 0x04),
])
def test_out_of_range_rejected(fields):
    with pytest.raises(ValueError):
        pack_payload(*fields)


def test_wrong_length_rejected():
    with pytest.raises(ValueError):
        unpack_payload(b"\x00" * 4)
