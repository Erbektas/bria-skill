import base64
import binascii
import hmac
import io
import json
import logging
import os
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Literal
from urllib.parse import unquote

import segno
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import agent, business, db, push
from .config import BETRIEB, DATA_DIR, ROOT, claude_enabled

log = logging.getLogger("uvicorn.error")
OWNER_TOKEN = os.environ.get("OWNER_TOKEN") or secrets.token_urlsafe(18)
MAX_IMAGE_BYTES = 3_500_000
MAX_MESSAGES_PER_DAY = 60
MAX_NEW_CHATS_PER_HOUR = 20  # per visitor
MAX_NEW_CHATS_PER_DAY = 300  # all visitors together, limits AI costs
MIN_PASSWORD_LENGTH = 12
IMAGE_TYPES = {b"\xff\xd8\xff": ("image/jpeg", "jpg"), b"\x89PNG\r\n\x1a\n": ("image/png", "png")}
_new_chats: dict[str, deque] = defaultdict(deque)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if len(OWNER_TOKEN) < MIN_PASSWORD_LENGTH:
        raise RuntimeError(f"OWNER_TOKEN needs at least {MIN_PASSWORD_LENGTH} characters")
    db.init()
    log.info("Agent mode: %s", "Claude" if claude_enabled() else "DEMO (scripted, no AI)")
    if not os.environ.get("OWNER_TOKEN"):
        log.info("Owner panel password for this run: %s", OWNER_TOKEN)
    yield


app = FastAPI(title="Handwerk-Agent", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return response


# --- customer chat ----------------------------------------------------------

class NewChat(BaseModel):
    lang: Literal["de", "tr", "en"] = "de"


class NewMessage(BaseModel):
    text: str = Field("", max_length=3000)
    image_base64: str | None = Field(None, max_length=MAX_IMAGE_BYTES * 4 // 3 + 8)


def customer_case(token: str) -> dict:
    case = db.case_by_token(token)
    if case is None:
        raise HTTPException(404, "Chat not found")
    return case


@app.get("/")
def chat_page():
    return FileResponse(ROOT / "static" / "chat.html")


@app.get("/static/{name}")
def static_file(name: Literal["chat.js", "panel.js", "style.css", "icon-180.png", "icon-192.png", "icon-512.png"]):
    return FileResponse(ROOT / "static" / name)


@app.get("/api/info")
def info():
    return {"name": BETRIEB["name"], "telefon": BETRIEB["telefon"], "demo": not claude_enabled(),
            "impressum_url": BETRIEB.get("impressum_url", ""), "datenschutz_url": BETRIEB.get("datenschutz_url", "")}


@app.post("/api/chat")
def start_chat(body: NewChat, request: Request):
    visitor = request.client.host if request.client else "?"
    if os.environ.get("RENDER"):  # behind Render's proxy every visitor has the proxy's address
        visitor = request.headers.get("x-forwarded-for", visitor).split(",")[0].strip()
    current = time.monotonic()
    for key, seconds, maximum in (("all", 86400, MAX_NEW_CHATS_PER_DAY), (f"ip {visitor}", 3600, MAX_NEW_CHATS_PER_HOUR)):
        calls = _new_chats[key]
        while calls and calls[0] < current - seconds:
            calls.popleft()
        if len(calls) >= maximum:
            raise HTTPException(429, "Too many new chats")
    _new_chats["all"].append(current)
    _new_chats[f"ip {visitor}"].append(current)
    return {"token": db.create_case(body.lang)["token"]}


@app.get("/api/chat/{token}")
def read_chat(token: str):
    case = customer_case(token)
    return {"messages": db.rows("SELECT id, sender, text, image IS NOT NULL AS has_image, created_at FROM messages WHERE case_id=? ORDER BY id", case["id"])}


def save_image(encoded: str) -> tuple[str, str]:
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, "Invalid image") from None
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Image too large")
    for magic, (media_type, extension) in IMAGE_TYPES.items():
        if raw.startswith(magic):
            name = f"{secrets.token_hex(16)}.{extension}"
            (DATA_DIR / "bilder" / name).write_bytes(raw)
            return name, media_type
    raise HTTPException(422, "Only JPEG and PNG photos are supported")


@app.post("/api/chat/{token}/messages")
def customer_message(token: str, body: NewMessage):
    case = customer_case(token)
    text = body.text.strip()
    if not text and not body.image_base64:
        raise HTTPException(422, "Empty message")
    since = (datetime.now(business.TZ) - timedelta(days=1))
    recent = db.rows("SELECT created_at FROM messages WHERE case_id=? AND sender='kunde'", case["id"])
    if sum(datetime.fromisoformat(m["created_at"]) > since for m in recent) >= MAX_MESSAGES_PER_DAY:
        raise HTTPException(429, "Daily message limit reached")
    image = save_image(body.image_base64) if body.image_base64 else None
    agent.handle_message(case["id"], text, image)
    return read_chat(token)


# --- owner panel ------------------------------------------------------------

def owner(authorization: str = Header("")) -> None:
    # The panel percent-encodes the password, because headers only carry ASCII.
    given = unquote(authorization.removeprefix("Bearer "))
    if not hmac.compare_digest(given.encode(), OWNER_TOKEN.encode()):
        raise HTTPException(401, "Wrong password")


def owner_case(case_id: int) -> dict:
    case = db.case_by_id(case_id)
    if case is None:
        raise HTTPException(404, "Case not found")
    return case


@app.get("/panel")
def panel_page():
    return FileResponse(ROOT / "static" / "panel.html")


@app.get("/panel/")
def panel_redirect():
    return RedirectResponse("/panel")


@app.get("/sw.js")
def service_worker():
    return FileResponse(ROOT / "static" / "sw.js", media_type="text/javascript")


@app.get("/panel.webmanifest")
def manifest():
    return FileResponse(ROOT / "static" / "panel.webmanifest", media_type="application/manifest+json")


@app.get("/api/owner/link", dependencies=[Depends(owner)])
def customer_link(request: Request):
    """The address customers open, with its QR code as PNG."""
    url = os.environ.get("RENDER_EXTERNAL_URL") or str(request.base_url)
    url = url.rstrip("/") + "/"
    png = io.BytesIO()
    segno.make(url, error="m").save(png, kind="png", scale=16, border=4)
    return {"url": url, "qr_png_base64": base64.b64encode(png.getvalue()).decode()}


class PushKeys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class PushSubscription(BaseModel):
    endpoint: str = Field(pattern=r"^https://", max_length=2000)
    keys: PushKeys


class PushRequest(BaseModel):
    subscription: PushSubscription
    lang: Literal["tr", "de"]


@app.get("/api/owner/push", dependencies=[Depends(owner)])
def push_key():
    return {"public_key": push.public_key()}


@app.post("/api/owner/push", dependencies=[Depends(owner)])
def push_subscribe(body: PushRequest):
    push.subscribe(body.subscription.model_dump(), body.lang)
    push.send("test")
    return Response(status_code=204)


def public_case(case: dict) -> dict:
    hidden = {"token", "history"}
    result = {k: v for k, v in case.items() if k not in hidden}
    result["data"] = {k: v for k, v in case["data"].items() if not k.startswith("demo_")}
    return result


def quotes_to_follow_up() -> list[dict]:
    limit = datetime.now(business.TZ) - timedelta(days=BETRIEB["angebot_nachfassen_tage"])
    return [q for q in db.rows("SELECT * FROM quotes WHERE status='gesendet'") if datetime.fromisoformat(q["last_contact_at"]) <= limit]


@app.get("/api/owner/overview", dependencies=[Depends(owner)])
def overview():
    horizon = (datetime.now(business.TZ) + timedelta(days=BETRIEB["wartung_vorschau_tage"])).date().isoformat()
    cases = [public_case(c) for c in db.all_cases()]
    return {
        "demo": not claude_enabled(),
        "prices_checked": BETRIEB["preise_geprueft"],
        "cases": cases,
        "todo": {
            "notfall": [c["id"] for c in cases if c["urgency"] == "notfall" and c["status"] != "erledigt"],
            "mensch": [c["id"] for c in cases if c["needs_human"] and c["urgency"] != "notfall"],
            "termine": [r["case_id"] for r in db.rows("SELECT case_id FROM appointments WHERE status='angefragt' ORDER BY start")],
            "angebote": [r["case_id"] for r in db.rows("SELECT case_id FROM quotes WHERE status='entwurf' ORDER BY id")],
            "nachfassen": [q["case_id"] for q in quotes_to_follow_up()],
            "wartung": [c["id"] for c in cases if c["maintenance_due"] and c["maintenance_due"] <= horizon],
        },
    }


@app.get("/api/owner/cases/{case_id}", dependencies=[Depends(owner)])
def case_detail(case_id: int):
    case = owner_case(case_id)
    quotes = db.rows("SELECT * FROM quotes WHERE case_id=? AND status<>'ersetzt' ORDER BY id DESC", case_id)
    follow_up = {q["id"] for q in quotes_to_follow_up()}
    for quote in quotes:
        quote["items"] = [{**i, "name": BETRIEB["preise"].get(i["code"], {}).get("de", i["code"])} for i in json.loads(quote["items"])]
        quote["follow_up_due"] = quote["id"] in follow_up
    return {
        "case": public_case(case),
        "messages": db.rows("SELECT * FROM messages WHERE case_id=? ORDER BY id", case_id),
        "appointments": db.rows("SELECT * FROM appointments WHERE case_id=? AND status<>'ersetzt' ORDER BY id DESC", case_id),
        "quotes": quotes,
    }


@app.get("/api/owner/images/{name}", dependencies=[Depends(owner)])
def image(name: str):
    if not db.rows("SELECT 1 FROM messages WHERE image=?", name):
        raise HTTPException(404)
    return FileResponse(DATA_DIR / "bilder" / name)


class Decision(BaseModel):
    approve: bool


@app.post("/api/owner/appointments/{appointment_id}", dependencies=[Depends(owner)])
def decide_appointment(appointment_id: int, body: Decision):
    found = db.rows("SELECT * FROM appointments WHERE id=?", appointment_id)
    if not found:
        raise HTTPException(404)
    case = owner_case(found[0]["case_id"])
    with agent.lock_for(case["id"]):
        with db.tx() as con:
            changed = con.execute("UPDATE appointments SET status=? WHERE id=? AND status='angefragt'",
                                  ("bestaetigt" if body.approve else "abgelehnt", appointment_id)).rowcount
        if not changed:
            raise HTTPException(409, "Already decided")
        slot, lang = business.format_slot(found[0]["start"], case["lang"]), case["lang"]
        yes = {"de": f"Ihr Termin ist bestätigt: {slot} Uhr.", "tr": f"Randevunuz onaylandı: {slot}.", "en": f"Your appointment is confirmed: {slot}."}
        no = {"de": f"Der Termin {slot} Uhr passt bei uns leider nicht. Möchten Sie einen anderen?", "tr": f"{slot} randevusu maalesef uygun değil. Başka bir zaman ister misiniz?", "en": f"Unfortunately {slot} does not work for us. Would you like another slot?"}
        agent.send_as_team(case["id"], (yes if body.approve else no)[lang])
        if body.approve:
            db.update_case(case["id"], status="in_arbeit")
        elif not claude_enabled() and case["data"].get("demo_step"):
            data = db.case_by_id(case["id"])["data"]
            data["demo_step"] = "slots"
            db.update_case(case["id"], data=data)
    return case_detail(case["id"])


@app.post("/api/owner/quotes/{quote_id}", dependencies=[Depends(owner)])
def decide_quote(quote_id: int, body: Decision):
    found = db.rows("SELECT * FROM quotes WHERE id=?", quote_id)
    if not found:
        raise HTTPException(404)
    case = owner_case(found[0]["case_id"])
    with agent.lock_for(case["id"]):
        with db.tx() as con:
            changed = con.execute("UPDATE quotes SET status=?, last_contact_at=? WHERE id=? AND status='entwurf'",
                                  ("gesendet" if body.approve else "verworfen", db.now(), quote_id)).rowcount
        if not changed:
            raise HTTPException(409, "Already decided")
        if body.approve:
            agent.send_as_team(case["id"], business.quote_message(found[0], case["lang"]))
    return case_detail(case["id"])


@app.post("/api/owner/quotes/{quote_id}/remind", dependencies=[Depends(owner)])
def remind_quote(quote_id: int):
    found = db.rows("SELECT * FROM quotes WHERE id=? AND status='gesendet'", quote_id)
    if not found:
        raise HTTPException(409, "Quote is not open")
    case = owner_case(found[0]["case_id"])
    text = {"de": f"Haben Sie noch Fragen zu unserem Kostenvoranschlag Nr. {quote_id}? Wir helfen gern weiter.",
            "tr": f"{quote_id} numaralı teklifimizle ilgili sorunuz var mı? Memnuniyetle yardımcı oluruz.",
            "en": f"Do you have any questions about our estimate no. {quote_id}? We are happy to help."}[case["lang"]]
    with agent.lock_for(case["id"]):
        agent.send_as_team(case["id"], text)
        with db.tx() as con:
            con.execute("UPDATE quotes SET last_contact_at=? WHERE id=?", (db.now(), quote_id))
    return case_detail(case["id"])


@app.post("/api/owner/cases/{case_id}/maintenance", dependencies=[Depends(owner)])
def remind_maintenance(case_id: int):
    with agent.lock_for(case_id):
        case = owner_case(case_id)
        if not case["maintenance_due"] or not case["data"].get("wants_maintenance_reminder"):
            raise HTTPException(409, "No maintenance reminder planned")
        text = {"de": "Bei Ihrem Gerät steht die Wartung an. Möchten Sie einen Termin vereinbaren? Wenn Sie keine Erinnerungen mehr möchten, schreiben Sie es einfach hier.",
                "tr": "Cihazınızın bakım zamanı geldi. Randevu almak ister misiniz? Artık hatırlatma istemiyorsanız buraya yazmanız yeterli.",
                "en": "Your device is due for maintenance. Would you like to book an appointment? If you no longer want reminders, just tell us here."}[case["lang"]]
        agent.send_as_team(case_id, text)
        db.update_case(case_id, maintenance_due=None, status="in_arbeit")
    return case_detail(case_id)


class TeamMessage(BaseModel):
    text: str = Field(min_length=1, max_length=3000)


@app.post("/api/owner/cases/{case_id}/messages", dependencies=[Depends(owner)])
def team_message(case_id: int, body: TeamMessage):
    """Writing by hand pauses the bot, so that two do not answer at once."""
    owner_case(case_id)
    with agent.lock_for(case_id):
        agent.send_as_team(case_id, body.text.strip())
        db.update_case(case_id, bot_paused=1, needs_human=None)
    return case_detail(case_id)


class CaseChange(BaseModel):
    bot_paused: bool | None = None
    seen: bool = False
    urgency: Literal["normal", "dringend"] | None = None
    done: bool = False


@app.patch("/api/owner/cases/{case_id}", dependencies=[Depends(owner)])
def change_case(case_id: int, body: CaseChange):
    with agent.lock_for(case_id):
        case = owner_case(case_id)
        changes = {}
        if body.bot_paused is not None:
            changes["bot_paused"] = int(body.bot_paused)
        if body.seen or body.done:
            changes["needs_human"] = None
        if body.urgency:
            changes["urgency"] = body.urgency
        if body.done:
            changes["status"] = "erledigt"
            # Reminders are only planned with the customer's consent.
            if case["data"].get("wants_maintenance_reminder"):
                days = round(BETRIEB["wartung_monate"] * 365 / 12)
                changes["maintenance_due"] = (datetime.now(business.TZ) + timedelta(days=days)).date().isoformat()
        if changes:
            db.update_case(case_id, **changes)
    return case_detail(case_id)


@app.delete("/api/owner/cases/{case_id}", dependencies=[Depends(owner)])
def delete_case(case_id: int):
    owner_case(case_id)
    with agent.lock_for(case_id):
        db.delete_case(case_id)
    return {"deleted": case_id}
