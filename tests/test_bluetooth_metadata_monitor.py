from bluetooth_metadata_monitor import normalize_address, is_valid_address


def test_valid_addresses():
    assert is_valid_address("AA:BB:CC:DD:EE:FF")
    assert is_valid_address("aa-bb-cc-dd-ee-ff")


def test_invalid_address():
    assert not is_valid_address("not-an-address")


def test_address_normalization():
    assert normalize_address("aa-bb-cc-dd-ee-ff") == "AA:BB:CC:DD:EE:FF"
