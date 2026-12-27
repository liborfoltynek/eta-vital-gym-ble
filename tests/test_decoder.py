"""Synthetic and anonymized-format fixtures, no real measurements or addresses."""
import sys
import types
from pathlib import Path
from datetime import datetime, timezone
import unittest

# Load pure decoding code without importing the HA runtime.
name = "custom_components.eta_vital_gym"
package = types.ModuleType(name)
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "eta_vital_gym")]
sys.modules[name] = package
from custom_components.eta_vital_gym.decoder import COMPOSITION_KEYS, Measurements, decode
from custom_components.eta_vital_gym.discovery import is_supported_scale
from custom_components.eta_vital_gym.body_composition import BodyCompositionProfile, Sex

MAC = "C1:11:22:33:44:55"
STAMP = 1800000000
NOW = datetime.fromtimestamp(STAMP, timezone.utc)


def frame(stamp=STAMP, mass=8100, pulse=72, flag=0x80, phase=0xA5, raw=None):
    data = bytes.fromhex("112233445500") + stamp.to_bytes(4,"little")
    data += bytes([phase,flag]) + mass.to_bytes(2,"little") + bytes([0,pulse,0])
    if raw is not None:
        data += b"".join(x.to_bytes(2,"little") for x in raw)
    return data


class DecoderTest(unittest.TestCase):
    def setUp(self):
        self.m = Measurements(MAC, BodyCompositionProfile(Sex.MALE, 180, 35))

    def test_foreign_or_invalid_payload(self):
        for mac,data in [("C1:12:22:33:44:55",frame()), (MAC,b""), (MAC,frame()[:-1])]:
            self.assertIsNone(decode(mac,data))

    def test_final_only_and_duplicates(self):
        self.assertFalse(self.m.feed(frame(flag=0,phase=1),0,NOW))
        self.assertTrue(self.m.feed(frame(),1,NOW))
        self.assertEqual(self.m.values["weight"],81)
        self.assertEqual(self.m.values["pulse"],72)
        self.assertFalse(self.m.feed(frame(),2,NOW))
        self.assertTrue(self.m.feed(frame(stamp=STAMP+60,mass=8120),61,NOW))
        self.assertEqual(self.m.values["delta"],0.2)

    def test_matching_impedance(self):
        self.assertFalse(self.m.feed(frame(stamp=STAMP-1,flag=0,raw=(4000,5000,100)),0,NOW))
        self.assertTrue(self.m.feed(frame(),1,NOW))
        self.assertEqual(self.m.values["impedance"],400)
        self.assertIsNotNone(self.m.values["fat"])
        previous_fat = self.m.values["fat"]
        self.assertTrue(self.m.feed(frame(stamp=STAMP+60,pulse=0),61,NOW))
        self.assertEqual(self.m.values["fat"], previous_fat)
        self.assertIsNone(self.m.values["pulse"])

    def test_mismatch_and_timeout(self):
        for delay,mass in [(1,8200),(26,8100)]:
            m=Measurements(MAC)
            m.feed(frame(flag=0,raw=(4000,5000,100),mass=mass),0,NOW)
            m.feed(frame(),delay,NOW)
            self.assertIsNone(m.values["raw1"])

    def test_weight_only(self):
        m=Measurements(MAC)
        m.feed(frame(flag=0,raw=(4000,5000,100)),0,NOW)
        m.feed(frame(),1,NOW)
        self.assertIsNone(m.values["fat"])
        self.assertEqual(m.values["raw1"],4000)

    def test_restore(self):
        self.m.feed(frame(),0,NOW)
        m=Measurements(MAC,saved=self.m.values)
        self.assertEqual(m.values["weight"],81)
        self.assertFalse(m.feed(frame(),1,NOW))

    def test_new_session_clears_pending(self):
        self.m.feed(frame(flag=0,raw=(4000,5000,100)),0,NOW)
        self.m.feed(frame(phase=0x0D,flag=0,mass=0),1,NOW)
        self.m.feed(frame(),2,NOW)
        self.assertIsNone(self.m.values["raw1"])

    def test_zero_and_out_of_range(self):
        for mass in (0,20001):
            self.assertFalse(self.m.feed(frame(mass=mass),0,NOW))

    def test_late_impedance_completes_same_measurement(self):
        self.assertTrue(self.m.feed(frame(), 0, NOW))
        measurement_time = self.m.values["measured"]
        self.assertIsNone(self.m.values["fat"])
        self.assertTrue(self.m.feed(frame(stamp=STAMP-1, flag=0, raw=(4000, 5000, 100)), 1, NOW))
        self.assertEqual(self.m.values["impedance"], 400)
        self.assertEqual(self.m.values["measured"], measurement_time)
        self.assertIsNone(self.m.values["delta"])
        self.assertFalse(self.m.feed(frame(stamp=STAMP-1, flag=0, raw=(4000, 5000, 100)), 2, NOW))

    def test_late_impedance_rejects_mismatch_and_timeout(self):
        for delay, stamp, mass in [(26, STAMP, 8100), (1, STAMP-26, 8100), (1, STAMP, 8200)]:
            m = Measurements(MAC)
            m.feed(frame(), 0, NOW)
            self.assertFalse(m.feed(frame(stamp=stamp, mass=mass, flag=0, raw=(4000, 5000, 100)), delay, NOW))
            self.assertIsNone(m.values["raw1"])

    def test_late_impedance_not_attached_after_new_session_or_restart(self):
        self.m.feed(frame(), 0, NOW)
        restored = Measurements(MAC, saved=self.m.values)
        self.m.feed(frame(stamp=STAMP+1, phase=1, flag=0, mass=0), 1, NOW)
        packet = frame(stamp=STAMP-1, flag=0, raw=(4000, 5000, 100))
        for m in (self.m, restored):
            self.assertFalse(m.feed(packet, 2, NOW))
            self.assertIsNone(m.values["raw1"])

    def test_empty_impedance_does_not_replace_valid_packet(self):
        self.m.feed(frame(stamp=STAMP-2, flag=0, raw=(4000, 5000, 100)), 1, NOW)
        self.m.feed(frame(stamp=STAMP-1, flag=0, raw=(0, 0, 0)), 2, NOW)
        self.assertTrue(self.m.feed(frame(), 3, NOW))
        self.assertEqual(self.m.values["impedance"], 400)


    def test_weight_only_retains_complete_composition_and_timestamp(self):
        self.m.feed(frame(stamp=STAMP-1, flag=0, raw=(4000, 5000, 100)), 0, NOW)
        self.m.feed(frame(), 1, NOW)
        old = {key: self.m.values[key] for key in COMPOSITION_KEYS}
        composition_time = self.m.values["composition_measured"]
        old_bmi = self.m.values["bmi"]
        self.assertTrue(self.m.feed(frame(stamp=STAMP+60, mass=8300), 61, NOW))
        self.assertEqual(self.m.values["weight"], 83)
        self.assertEqual(self.m.values["delta"], 2)
        self.assertNotEqual(self.m.values["bmi"], old_bmi)
        self.assertIsNone(self.m.values["raw1"])
        self.assertEqual(self.m.values["composition_measured"], composition_time)
        self.assertNotEqual(self.m.values["measured"], composition_time)
        self.assertEqual({key: self.m.values[key] for key in COMPOSITION_KEYS}, old)

        restored = Measurements(MAC, self.m.profile, self.m.values)
        self.assertEqual({key: restored.values[key] for key in COMPOSITION_KEYS}, old)
        self.assertEqual(restored.values["composition_measured"], composition_time)

        self.m.feed(frame(stamp=STAMP+119, mass=8400, flag=0, raw=(4200, 5000, 100)), 120, NOW)
        self.m.feed(frame(stamp=STAMP+120, mass=8400), 121, NOW)
        self.assertEqual(self.m.values["impedance"], 420)
        self.assertEqual(self.m.values["composition_measured"], self.m.values["measured"])

    def test_invalid_impedance_keeps_previous_composition(self):
        self.m.feed(frame(flag=0, raw=(4000, 5000, 100)), 0, NOW)
        self.m.feed(frame(), 1, NOW)
        previous = self.m.values["composition_measured"]
        self.m.feed(frame(stamp=STAMP+59, flag=0, raw=(10, 5000, 100)), 60, NOW)
        self.m.feed(frame(stamp=STAMP+60), 61, NOW)
        self.assertEqual(self.m.values["impedance"], 400)
        self.assertEqual(self.m.values["composition_measured"], previous)

    def test_first_weight_only_has_no_composition(self):
        self.m.feed(frame(), 0, NOW)
        self.assertIsNone(self.m.values["composition_measured"])
        self.assertTrue(all(self.m.values[key] is None for key in COMPOSITION_KEYS))

    def test_upgrade_restores_previous_complete_sample(self):
        self.m.feed(frame(flag=0, raw=(4000, 5000, 100)), 0, NOW)
        self.m.feed(frame(), 1, NOW)
        saved = dict(self.m.values)
        saved.pop("composition_sample")
        saved.pop("composition_measured")
        upgraded = Measurements(MAC, self.m.profile, saved)
        self.assertEqual(upgraded.values["composition_measured"], saved["measured"])
        upgraded.feed(frame(stamp=STAMP+60, mass=8200), 61, NOW)
        self.assertEqual(upgraded.values["impedance"], 400)
        self.assertEqual(upgraded.values["composition_measured"], saved["measured"])


class DiscoveryTest(unittest.TestCase):
    def test_exact_name(self):
        self.assertTrue(is_supported_scale("ETA777990000", MAC, {}))

    def test_nameless_advertisements(self):
        for packet in (frame(), frame(phase=0x0D, flag=0, mass=0),
                       frame(phase=0x65, flag=0, raw=(4000, 5000, 100))):
            for name in (None, MAC):
                self.assertTrue(is_supported_scale(name, MAC, {0xCF64: packet}))

    def test_unrelated_advertisements(self):
        for address, manufacturer_data in (
            (MAC, {0x1234: frame()}),
            (MAC, {0xCF64: b"\x00" * 17}),
            ("C1:12:22:33:44:55", {0xCF64: frame()}),
            (MAC, {0xCF64: frame(phase=0xFF, flag=0)}),
            (MAC, {0xCF64: frame(flag=0, phase=0x65)}),
            (MAC, {0xCF64: frame()[:-1]}),
        ):
            self.assertFalse(is_supported_scale("Other device", address, manufacturer_data))


if __name__=="__main__":
    unittest.main()
