import csv
import io
import unittest
from datetime import datetime

import ble_metadata as bm


class HidDetectionTests(unittest.TestCase):
    def test_full_hid_uuid_detected(self):
        self.assertTrue(bm.is_hid_device(["00001812-0000-1000-8000-00805F9B34FB"]))

    def test_short_16bit_uuid_detected(self):
        self.assertTrue(bm.is_hid_device(["1812"]))

    def test_other_services_not_hid(self):
        self.assertFalse(bm.is_hid_device(["0000180f-0000-1000-8000-00805f9b34fb"]))

    def test_empty_or_none(self):
        self.assertFalse(bm.is_hid_device(None))
        self.assertFalse(bm.is_hid_device([]))


class DistanceTests(unittest.TestCase):
    def test_distance_at_reference_rssi_is_one_metre(self):
        self.assertEqual(bm.estimate_distance([-59], -59.0, 2.5), 1.0)

    def test_weaker_signal_means_greater_distance(self):
        near = bm.estimate_distance([-60], -59.0, 2.5)
        far = bm.estimate_distance([-75], -59.0, 2.5)
        self.assertLess(near, far)

    def test_median_resists_single_outlier(self):
        # One spike at -30 dBm must not pull the estimate to ~0.1 m.
        d = bm.estimate_distance([-70, -71, -30, -69, -70], -59.0, 2.5)
        self.assertGreater(d, 2.0)

    def test_no_values_returns_none(self):
        self.assertIsNone(bm.estimate_distance([], -59.0, 2.5))


class RssiWindowTests(unittest.TestCase):
    def test_keeps_only_last_values(self):
        w = bm.RssiWindow(size=3)
        for v in [-80, -70, -60, -50]:
            w.add(v)
        self.assertEqual(w.values(), [-70, -60, -50])

    def test_ignores_none(self):
        w = bm.RssiWindow()
        w.add(None)
        self.assertIsNone(w.median())


class PrivacyTests(unittest.TestCase):
    def test_pseudonym_hides_raw_address_by_default(self):
        salt = b"s" * 16
        pid = bm.display_id("AA:BB:CC:DD:EE:FF", salt, show_real=False)
        self.assertNotIn("AA:BB", pid)
        self.assertEqual(len(pid), 12)

    def test_pseudonym_is_stable_within_session_and_differs_across_sessions(self):
        addr = "AA:BB:CC:DD:EE:FF"
        self.assertEqual(bm.pseudonymize(addr, b"a" * 16), bm.pseudonymize(addr, b"a" * 16))
        self.assertNotEqual(bm.pseudonymize(addr, b"a" * 16), bm.pseudonymize(addr, b"b" * 16))

    def test_show_real_returns_address(self):
        self.assertEqual(bm.display_id("AA:BB:CC:DD:EE:FF", b"x", show_real=True), "AA:BB:CC:DD:EE:FF")

    def test_export_has_no_name_column_and_uses_pseudonym(self):
        w = bm.RssiWindow()
        w.add(-65)
        row = bm.export_row("AA:BB:CC:DD:EE:FF", True, -65, w, b"s" * 16, False,
                            when=datetime(2026, 12, 24, 18, 0, 0))
        self.assertEqual(set(row.keys()), set(bm.EXPORT_FIELDS))
        self.assertNotIn("AA:BB:CC:DD:EE:FF", str(row))
        self.assertEqual(row["is_hid"], "yes")
        self.assertEqual(row["time"], "2026-12-24T18:00:00")

    def test_csv_round_trip_header(self):
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=bm.EXPORT_FIELDS)
        writer.writeheader()
        self.assertEqual(buf.getvalue().strip(), ",".join(bm.EXPORT_FIELDS))


if __name__ == "__main__":
    unittest.main()
