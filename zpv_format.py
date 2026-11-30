"""Zahlen für die Anzeige: Dezimalkomma, kaufmännisches Runden."""

from decimal import ROUND_HALF_UP, Decimal


def num(value: float, digits: int = 2, strip: bool = False) -> str:
    """Zahl mit `digits` Nachkommastellen und Dezimalkomma; mit `strip` ohne überflüssige Nullen (18,00 -> 18)."""
    quantum = Decimal(1).scaleb(-digits)
    text = format(Decimal(repr(round(float(value), digits + 6))).quantize(quantum, rounding=ROUND_HALF_UP), "f")
    if strip and "." in text:
        text = text.rstrip("0").rstrip(".")
    if text.startswith("-") and not any(ch in "123456789" for ch in text):
        text = text[1:]
    return text.replace(".", ",")


def pct(share: float, digits: int = 0) -> str:
    return f"{num(100 * share, digits)} %"


def share_text(share: float) -> str:
    """Ein Anteil in Prozent, ohne ein „0 %“ oder „100 %“ zu behaupten, das nur gerundet ist."""
    if share <= 0:
        return "0 %"
    if share >= 1 - 1e-12:
        return "100 %"
    if share < 0.001:
        return "weniger als 0,1 %"
    if share > 0.999:
        return "mehr als 99,9 %"
    return pct(share, 0 if abs(100 * share - round(100 * share)) < 0.05 else 1)


def thousands(value: int) -> str:
    return f"{value:,}".replace(",", " ")
