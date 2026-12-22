"""Scripted stand-in used when no Claude credentials are configured.

It asks fixed questions in a fixed order and uses the same tools as the real agent,
so the whole flow up to the owner panel can be tried out. It understands no free text.
"""
import re

from . import business, db
from .tools import run_tool

TRADE_WORDS = [
    ("fliesen", r"fliese|fayans|seramik|\btile"),
    ("bad", r"badsanierung|neues bad|banyo yenile|bathroom"),
    ("waermepumpe", r"wärmepumpe|waermepumpe|luftpumpe|ısı pompa|isi pompa|heat pump"),
    ("photovoltaik", r"photovoltaik|solar|güneş|\bpv\b"),
    ("klima", r"klima|air con"),
    ("heizung", r"heizung|therme|kombi|kalorifer|boiler|heating"),
    ("sanitaer", r"wasser|rohr|abfluss|toilette|hahn|\bsu\b|musluk|tesisat|boru|tuvalet|tıkan|leak|pipe|drain"),
]
TEXT = {
    "problem": {"de": "Worum geht es? Bitte beschreiben Sie das Problem oder den Wunsch (z. B. Heizung, Klima, Wasser, Fliesen).",
                "tr": "Konu nedir? Lütfen sorunu veya isteğinizi yazın (ör. kombi, klima, su tesisatı, fayans).",
                "en": "What is it about? Please describe the problem or request (e.g. heating, AC, water, tiles)."},
    "area": {"de": "Wie viele Quadratmeter sollen gefliest werden? Bitte nur die Zahl.",
             "tr": "Kaç metrekare fayans döşenecek? Lütfen sadece sayıyı yazın.",
             "en": "How many square metres are to be tiled? Just the number, please."},
    "device": {"de": "Welche Marke und welches Modell ist es, und wird ein Fehlercode angezeigt?",
               "tr": "Cihazın markası ve modeli nedir, ekranda hata kodu var mı?",
               "en": "Which brand and model is it, and does it show an error code?"},
    "customer_name": {"de": "Wie ist Ihr Name?", "tr": "Adınız ve soyadınız nedir?", "en": "What is your name?"},
    "phone": {"de": "Unter welcher Telefonnummer erreichen wir Sie?", "tr": "Size hangi telefondan ulaşabiliriz?", "en": "What phone number can we reach you on?"},
    "address": {"de": "Wie lautet die Adresse mit Postleitzahl?", "tr": "Posta koduyla birlikte adresiniz nedir?", "en": "What is the address, with postcode?"},
    "slots": {"de": "Danke! Diese Termine sind frei. Bitte antworten Sie mit der Nummer:", "tr": "Teşekkürler! Boş randevular aşağıda. Lütfen numarasını yazın:", "en": "Thank you! These slots are free. Please reply with the number:"},
    "done": {"de": "Ihr Terminwunsch ist eingetragen. Das Team bestätigt ihn hier im Chat.", "tr": "Randevu isteğiniz kaydedildi. Ekip buradan onaylayacak.", "en": "Your appointment request is saved. The team will confirm it here."},
    "end": {"de": "Danke, ich gebe das an das Team weiter.", "tr": "Teşekkürler, ekibe iletiyorum.", "en": "Thank you, I will pass this on to the team."},
    "no_slots": {"de": "Zurzeit ist kein Termin frei. Das Team meldet sich bei Ihnen.", "tr": "Şu anda boş randevu yok. Ekip size dönecek.", "en": "No slot is free right now. The team will contact you."},
}


def _trade(text: str) -> str:
    text = text.replace("İ", "i").lower()
    return next((trade for trade, words in TRADE_WORDS if re.search(words, text)), "sonstiges")


def _ask(case_id: int, step: str) -> str:
    case = db.case_by_id(case_id)
    lang, data = case["lang"], case["data"]
    data["demo_step"] = step
    text = TEXT[step][lang]
    if step == "slots":
        slots = business.free_slots(case["urgency"] != "normal", limit=4)
        if not slots:
            run_tool(case_id, "hand_over_to_team", {"reason": "Kein freier Termin"})
            step, text = "end", TEXT["no_slots"][lang]
            data["demo_step"] = step
        else:
            data["demo_slots"] = slots
            text += "".join(f"\n{n}. {business.format_slot(s, lang)}" for n, s in enumerate(slots, 1))
    db.update_case(case_id, data=data)
    return text


def reply(case_id: int, text: str) -> str:
    case = db.case_by_id(case_id)
    data = case["data"]
    step = data.get("demo_step", "problem")
    text = text.strip()
    if step != "end" and not text:
        return _ask(case_id, step)

    if step == "problem":
        trade = _trade(text)
        run_tool(case_id, "save_case", {"problem": text, "trade": trade})
        if trade == "fliesen":
            return _ask(case_id, "area")
        return _ask(case_id, "device" if trade in ("heizung", "klima", "waermepumpe") else "customer_name")
    if step == "area":
        number = re.search(r"\d+(?:[.,]\d+)?", text)
        try:
            area = float(number.group().replace(",", ".")) if number else 0
            run_tool(case_id, "draft_quote", {"note": "", "items": [{"code": "ANFAHRT", "quantity": 1}, {"code": "FLIESEN_VERLEGEN", "quantity": area}]})
        except business.BusinessError:
            return _ask(case_id, "area")
        run_tool(case_id, "save_case", {"details": f"Fläche: {area:g} m²"})
        return _ask(case_id, "customer_name")
    if step in ("device", "customer_name", "phone", "address"):
        run_tool(case_id, "save_case", {step: text})
        order = ["device", "customer_name", "phone", "address", "slots"]
        return _ask(case_id, order[order.index(step) + 1])
    if step == "slots":
        slots = data["demo_slots"]
        if not (text.isdecimal() and 1 <= int(text) <= len(slots)):
            return _ask(case_id, "slots")
        try:
            run_tool(case_id, "request_appointment", {"start": slots[int(text) - 1], "reason": data.get("problem", "")})
        except business.BusinessError:
            return _ask(case_id, "slots")
        data = db.case_by_id(case_id)["data"]
        data["demo_step"] = "end"
        db.update_case(case_id, data=data)
        return TEXT["done"][case["lang"]]
    run_tool(case_id, "hand_over_to_team", {"reason": f"Nachricht: {text}"})
    return TEXT["end"][case["lang"]]
