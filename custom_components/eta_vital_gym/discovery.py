"""Identify the supported scale from its name or observed advertisement format."""
from .const import MANUFACTURER_ID, MODEL
from .decoder import decode


def is_supported_scale(name: str | None, address: str, manufacturer_data: dict[int, bytes]) -> bool:
    """Match nameless advertisements conservatively, without a specific MAC."""
    if name == MODEL:
        return True
    payload = manufacturer_data.get(MANUFACTURER_ID, b"")
    try:
        if decode(address, payload) is None:
            return False
    except ValueError:
        return False

    # Observed frame types from the supported scale, including idle/wake frames.
    phase, flag = payload[10:12]
    if len(payload) == 23:
        return phase in (0x25, 0x65, 0xA5) and flag == 0
    return ((phase in (0x01, 0x05, 0x0D, 0x15) and flag == 0)
            or (phase == 0x0D and flag == 0x40)
            or (phase == 0xA5 and flag == 0x80))
