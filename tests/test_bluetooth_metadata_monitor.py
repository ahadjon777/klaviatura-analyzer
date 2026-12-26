import contextlib
import io
import unittest
from unittest import mock

import bluetooth_metadata_monitor as bmm


class AddressTests(unittest.TestCase):
    def test_valid_addresses(self):
        self.assertTrue(bmm.is_valid_address("AA:BB:CC:DD:EE:FF"))
        self.assertTrue(bmm.is_valid_address("aa-bb-cc-dd-ee-ff"))

    def test_invalid_address(self):
        self.assertFalse(bmm.is_valid_address("not-an-address"))

    def test_address_normalization(self):
        self.assertEqual(bmm.normalize_address("aa-bb-cc-dd-ee-ff"), "AA:BB:CC:DD:EE:FF")


class MainTests(unittest.TestCase):
    def test_refuses_live_scan_without_demo(self):
        err = io.StringIO()
        with mock.patch("sys.argv", ["bluetooth_metadata_monitor.py"]), \
                contextlib.redirect_stderr(err):
            self.assertEqual(bmm.main(), 2)
        self.assertIn("--demo", err.getvalue())
        self.assertIn("windows_bluetooth_gui.py", err.getvalue())

    def test_demo_output_is_labelled_synthetic(self):
        out = io.StringIO()
        with mock.patch("sys.argv", ["bluetooth_metadata_monitor.py", "--demo", "--seconds", "0"]), \
                contextlib.redirect_stdout(out):
            self.assertEqual(bmm.main(), 0)
        self.assertIn("DEMO", out.getvalue())
        self.assertIn("AA:BB:CC:DD:EE:FF", out.getvalue())


if __name__ == "__main__":
    unittest.main()
