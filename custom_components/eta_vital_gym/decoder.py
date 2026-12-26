"""Pure decoding logic for observed ETA Vital Gym 7779 advertisements (kg)."""
from dataclasses import dataclass
from datetime import datetime, timezone

from .body_composition import BodyCompositionProfile, BodyMeasurement, Sex, calculate_body_composition


@dataclass(frozen=True)
class Frame:
    stamp: int
    mass: int
    pulse: int | None
    final: bool
    raw: tuple[int | None, int | None, int | None] | None = None


def decode(address: str, data: bytes) -> Frame | None:
    if len(data) not in (17, 23):
        return None
    if data[:5] != bytes.fromhex(address.replace(":", ""))[1:] or data[5] != 0:
        return None
    stamp = int.from_bytes(data[6:10], "little")
    mass = int.from_bytes(data[12:14], "little")
    if len(data) == 23 and data[10] in (0x25, 0x65, 0xA5) and 0 < mass <= 20000:
        raw = tuple(int.from_bytes(data[i:i+2], "little") for i in (17, 19, 21))
        if data[10] == 0x25:
            raw = (raw[0], None, None)
        return Frame(stamp, mass, data[15] or None, False, raw)
    if len(data) == 17 and data[11] == 0x80 and 0 < mass <= 20000:
        return Frame(stamp, mass, data[15] or None, True)
    return Frame(stamp, mass, None, False)


COMPOSITION_KEYS = ("impedance", "fat", "water", "muscle", "fat_kg", "lean", "muscle_kg")


def estimate(values: dict, profile: BodyCompositionProfile | None) -> None:
    for key in (*COMPOSITION_KEYS, "bmi"):
        values[key] = None
    if not profile or not values.get("weight"):
        return
    kg = values["weight"]
    values["bmi"] = (round(kg * 100) * 1000 // profile.height_cm**2) / 10
    raw = values.get("raw1")
    if not raw:
        return
    try:
        when = datetime.fromisoformat(values["measured"])
        z = raw / 10
        result = calculate_body_composition(profile, BodyMeasurement(kg, z, when))
    except (ValueError, TypeError, ArithmeticError, KeyError):
        return
    values.update(impedance=z, fat=result.body_fat_percent,
                  water=result.body_water_percent, muscle=round(result.muscle_mass_kg*100/kg, 1),
                  fat_kg=result.body_fat_mass_kg, lean=result.lean_body_mass_kg,
                  muscle_kg=result.muscle_mass_kg)


class Measurements:
    """Hold only a single device's pending and last completed measurement."""

    def __init__(self, address: str, profile: BodyCompositionProfile | None = None, saved: dict | None = None):
        self.address = address
        self.profile = profile
        self.values = dict(saved or {})
        self.pending = None
        estimate(self.values, profile)

    def feed(self, payload: bytes, now: float, received_at: datetime) -> bool:
        frame = decode(self.address, payload)
        if frame is None:
            return False
        if not frame.final:
            if frame.raw:
                self.pending = (now, frame)
            elif payload[11] == 0x40 or payload[10] in (1, 5, 0x0D, 0x15):
                self.pending = None
            return False
        last = self.values.get("epoch")
        if last == frame.stamp or (last is not None and 0 < last-frame.stamp < 60):
            return False
        raw = (None, None, None)
        if self.pending:
            seen, previous = self.pending
            if (previous.mass == frame.mass and 0 <= now-seen <= 25
                    and 0 <= frame.stamp-previous.stamp <= 25):
                raw = previous.raw
        self.pending = None
        stamp = datetime.fromtimestamp(frame.stamp, timezone.utc)
        # A scale whose clock is not synced can still report a valid weight.
        if abs((stamp-received_at).total_seconds()) > 86400:
            stamp = received_at
        kg = frame.mass / 100
        old = self.values.get("weight")
        self.values = dict(weight=kg, pulse=frame.pulse, epoch=frame.stamp,
                           measured=stamp.isoformat(), delta=None if old is None else round(kg-old, 2),
                           raw1=raw[0], raw2=raw[1], raw3=raw[2])
        estimate(self.values, self.profile)
        return True
