import unittest

from bluetooth_audit import parse_devices


class ParseDevicesTests(unittest.TestCase):
    def test_parses_device_lines_and_normalizes_address(self):
        devices = parse_devices(
            "Device aa:bb:cc:dd:ee:ff My Keyboard\n"
            "Device 01:23:45:67:89:ab Mouse"
        )
        self.assertEqual(
            [(device.address, device.name) for device in devices],
            [("AA:BB:CC:DD:EE:FF", "My Keyboard"), ("01:23:45:67:89:AB", "Mouse")],
        )

    def test_ignores_invalid_lines_and_deduplicates(self):
        devices = parse_devices(
            "No address here\n"
            "Device aa:bb:cc:dd:ee:ff Keyboard\n"
            "Device AA:BB:CC:DD:EE:FF Duplicate"
        )
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].name, "Keyboard")

    def test_uses_fallback_name(self):
        devices = parse_devices("Device aa:bb:cc:dd:ee:ff")
        self.assertEqual(devices[0].name, "(nomi ko'rsatilmagan)")


if __name__ == "__main__":
    unittest.main()
