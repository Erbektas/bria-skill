"""Notifications to the owner's phone (Web Push). Texts carry no customer data,
because they show up on lock screens and pass through Apple's or Google's servers."""
import base64
import json
import logging
import os
import threading

import requests
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from py_vapid import Vapid
from pywebpush import WebPushException, webpush

from . import db
from .config import DATA_DIR

log = logging.getLogger("handwerk-agent")
_key_lock = threading.Lock()

TEXT = {
    "notfall": {"tr": "⚠️ ACİL DURUM", "de": "⚠️ NOTFALL"},
    "termin": {"tr": "Yeni randevu isteği", "de": "Neue Terminanfrage"},
    "angebot": {"tr": "Teklif onayınızı bekliyor", "de": "Angebot wartet auf Freigabe"},
    "mensch": {"tr": "Müşteri sizi bekliyor", "de": "Kunde wartet auf Sie"},
    "neu": {"tr": "Yeni müşteri mesajı", "de": "Neue Kundenanfrage"},
    "test": {"tr": "Bildirimler çalışıyor", "de": "Benachrichtigungen funktionieren"},
}


def _vapid() -> Vapid:
    path = DATA_DIR / "vapid.pem"
    with _key_lock:
        if path.exists():
            return Vapid.from_file(str(path))
        key = Vapid()
        key.generate_keys()
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(key.private_pem())
        return key


def public_key() -> str:
    raw = _vapid().public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def subscribe(subscription: dict, lang: str) -> None:
    with db.tx() as con:
        con.execute("INSERT OR REPLACE INTO push_subscriptions(endpoint, subscription, lang) VALUES (?,?,?)",
                    (subscription["endpoint"], json.dumps(subscription), lang))


def unsubscribe(endpoint: str) -> None:
    with db.tx() as con:
        con.execute("DELETE FROM push_subscriptions WHERE endpoint=?", (endpoint,))


def send(kind: str, case_id: int | None = None) -> None:
    key = _vapid()
    contact = os.environ.get("RENDER_EXTERNAL_URL") or "mailto:admin@example.com"
    for row in db.rows("SELECT * FROM push_subscriptions"):
        payload = {"title": TEXT[kind][row["lang"]], "case_id": case_id}
        try:
            webpush(json.loads(row["subscription"]), json.dumps(payload), vapid_private_key=key,
                    vapid_claims={"sub": contact}, ttl=86400, timeout=10,
                    headers={"Urgency": "high" if kind == "notfall" else "normal"})
        except WebPushException as error:
            if error.response is not None and error.response.status_code in (404, 410):
                unsubscribe(row["endpoint"])  # app removed or permission withdrawn
            else:
                log.warning("Push notification failed: %s", error)
        except (requests.RequestException, ValueError) as error:
            log.warning("Push notification failed: %s", error)


def notify(kind: str, case_id: int) -> None:
    threading.Thread(target=send, args=(kind, case_id), daemon=True).start()
