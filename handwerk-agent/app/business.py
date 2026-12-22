"""Appointments, prices and texts. Plain code, so the model never does the arithmetic."""
import json
import sqlite3
from datetime import datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from . import db
from .config import BETRIEB

TZ = ZoneInfo(BETRIEB["zeitzone"])
CENT = Decimal("0.01")


class BusinessError(ValueError):
    """A rule was violated; the text is safe to show to the model."""


# --- appointments -----------------------------------------------------------

def free_slots(urgent: bool, limit: int = 6, current: datetime | None = None) -> list[str]:
    current = current or datetime.now(TZ)
    lead = BETRIEB["vorlauf_stunden_dringend" if urgent else "vorlauf_stunden"]
    earliest = current + timedelta(hours=lead)
    taken = {r["start"] for r in db.rows("SELECT start FROM appointments WHERE status IN ('angefragt','bestaetigt')")}
    slots = []
    for offset in range(60):
        day = (current + timedelta(days=offset)).date()
        if day.weekday() not in BETRIEB["arbeitstage"] or day.isoformat() in BETRIEB["geschlossen"]:
            continue
        for hhmm in BETRIEB["termine_ab"]:
            start = datetime.combine(day, time.fromisoformat(hhmm), TZ)
            key = start.strftime("%Y-%m-%dT%H:%M")
            if start >= earliest and key not in taken:
                slots.append(key)
                if len(slots) == limit:
                    return slots
    return slots


def request_appointment(case_id: int, start: str, reason: str, urgent: bool) -> int:
    if start not in free_slots(urgent, limit=1000):
        raise BusinessError("This slot is not free. Call get_free_slots and offer one of those.")
    if db.rows("SELECT 1 FROM appointments WHERE case_id=? AND status='bestaetigt'", case_id):
        raise BusinessError("A confirmed appointment exists. Use hand_over_to_team for changes.")
    try:
        with db.tx() as con:
            con.execute("UPDATE appointments SET status='ersetzt' WHERE case_id=? AND status='angefragt'", (case_id,))
            cur = con.execute(
                "INSERT INTO appointments(case_id, start, reason, created_at) VALUES (?,?,?,?)",
                (case_id, start, reason, db.now()),
            )
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise BusinessError("This slot was just taken. Offer another one.") from None


def format_slot(start: str, lang: str) -> str:
    days = {
        "de": ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"],
        "tr": ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"],
        "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    }[lang]
    moment = datetime.fromisoformat(start)
    return f"{days[moment.weekday()]} {moment:%d.%m.%Y %H:%M}"


# --- quotes -----------------------------------------------------------------

def calculate_quote(items: list[dict]) -> dict:
    if not 1 <= len(items) <= 20:
        raise BusinessError("A quote needs 1 to 20 items.")
    lines, net = [], Decimal(0)
    for item in items:
        price = BETRIEB["preise"].get(item["code"])
        if price is None:
            raise BusinessError(f"Unknown price code {item['code']}.")
        quantity = Decimal(str(item["quantity"]))
        if not quantity.is_finite() or not 0 < quantity <= 1000:
            raise BusinessError("Quantity must be above 0 and at most 1000.")
        total = (Decimal(price["netto"]) * quantity).quantize(CENT, ROUND_HALF_UP)
        net += total
        lines.append({"code": item["code"], "quantity": str(quantity), "unit": price["einheit"],
                      "unit_cents": int(Decimal(price["netto"]) * 100), "total_cents": int(total * 100)})
    vat = (net * BETRIEB["mwst_prozent"] / 100).quantize(CENT, ROUND_HALF_UP)
    return {"items": lines, "net_cents": int(net * 100), "vat_cents": int(vat * 100),
            "gross_cents": int((net + vat) * 100)}


def draft_quote(case_id: int, items: list[dict], note: str) -> int:
    quote = calculate_quote(items)
    with db.tx() as con:
        con.execute("UPDATE quotes SET status='ersetzt' WHERE case_id=? AND status='entwurf'", (case_id,))
        cur = con.execute(
            "INSERT INTO quotes(case_id, items, net_cents, vat_cents, gross_cents, note, created_at) VALUES (?,?,?,?,?,?,?)",
            (case_id, json.dumps(quote["items"]), quote["net_cents"], quote["vat_cents"], quote["gross_cents"], note, db.now()),
        )
        return cur.lastrowid


def tile_area(surfaces: list[dict], openings_m2: float, waste_percent: int) -> dict:
    if not 1 <= len(surfaces) <= 20:
        raise BusinessError("Give 1 to 20 surfaces.")
    gross = Decimal(0)
    for s in surfaces:
        a, b = Decimal(str(s["length_m"])), Decimal(str(s["width_or_height_m"]))
        if not (a.is_finite() and b.is_finite() and 0 < a <= 50 and 0 < b <= 50):
            raise BusinessError("Dimensions are in metres, above 0 and at most 50.")
        gross += a * b
    openings = Decimal(str(openings_m2))
    if not openings.is_finite() or not 0 <= openings < gross:
        raise BusinessError("Openings must be smaller than the total area.")
    if not 0 <= waste_percent <= 30:
        raise BusinessError("Waste must be 0 to 30 percent.")
    net = (gross - openings).quantize(CENT, ROUND_HALF_UP)
    order = (net * (100 + waste_percent) / 100).quantize(Decimal("0.1"), ROUND_CEILING)
    return {"area_to_tile_m2": str(net), "tiles_to_order_m2": str(order)}


def euro(cents: int, lang: str) -> str:
    text = f"{cents / 100:,.2f}"
    if lang != "en":
        text = text.translate(str.maketrans(",.", ".,"))
    return f"{text} €"


def quantity_text(quantity: str, lang: str) -> str:
    return quantity if lang == "en" else quantity.replace(".", ",")


UNITS = {"tr": {"Pauschale": "sabit", "Std": "saat", "Stk": "adet"}, "en": {"Pauschale": "flat", "Std": "h", "Stk": "pc"}}


def quote_message(quote: dict, lang: str) -> str:
    head = {"de": f"Ihr unverbindlicher Kostenvoranschlag Nr. {quote['id']}:",
            "tr": f"{quote['id']} numaralı bağlayıcı olmayan fiyat teklifiniz:",
            "en": f"Your non-binding cost estimate no. {quote['id']}:"}[lang]
    labels = {"de": ("Netto", "MwSt.", "Gesamt"), "tr": ("Net", "KDV", "Toplam"), "en": ("Net", "VAT", "Total")}[lang]
    foot = {"de": "Der endgültige Preis steht nach der Prüfung vor Ort fest. Passt das für Sie?",
            "tr": "Kesin fiyat yerinde kontrolden sonra belli olur. Sizin için uygun mu?",
            "en": "The final price is set after an on-site check. Does this work for you?"}[lang]
    lines = [head]
    for i in json.loads(quote["items"]):
        name = BETRIEB["preise"].get(i["code"], {}).get(lang, i["code"])
        lines.append(f"• {name}: {quantity_text(i['quantity'], lang)} {UNITS.get(lang, {}).get(i['unit'], i['unit'])} × {euro(i['unit_cents'], lang)} = {euro(i['total_cents'], lang)}")
    lines.append(f"{labels[0]}: {euro(quote['net_cents'], lang)}\n{labels[1]}: {euro(quote['vat_cents'], lang)}\n{labels[2]}: {euro(quote['gross_cents'], lang)}")
    if quote["note"]:
        lines.append(quote["note"])
    lines.append(foot)
    return "\n".join(lines)
