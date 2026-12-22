"""Emergency detection that does not depend on the language model.

Every customer message passes through detect() first. On a hit the customer gets
a fixed text and the model is not asked. A false alarm costs one odd reply, a miss
can cost a life, so the patterns lean towards alarming.
"""
import re

from .config import BETRIEB

# Applied to messages and patterns alike, so "yangin", "YANGIN" and "yangın" are the
# same. "ş" stays: folding it would turn "şu priz" (that socket) into "su" (water).
_FOLD = str.maketrans("ığçöüâä", "igcouaa")

# Explicit denials, removed before matching ("Nein, kein Gasgeruch").
_DENIALS = re.compile(
    r"\b(?:kein(?:en|erlei)?|ohne) gasgeruch\b"
    r"|\b(?:riecht|stinkt) nicht nach gas\b"
    r"|\bgaz kokusu (?:yok|almıyor\w*|duymuyor\w*)\b"
    r"|\bno (?:smell of gas|gas smell)\b|\b(?:do not|don't) smell (?:any )?gas\b".translate(_FOLD)
)

_PATTERNS = [
    ("gas", "de", r"\bgas\w*\b.{0,40}\b(?:riech\w*|gerochen|geruch|stink\w*|gestank|leck\w*|undicht\w*|ström\w*|tritt aus|austritt)|\bgas(?:melder|warner|alarm)"),
    ("gas", "de", r"\b(?:riech\w*|geruch|stink\w*|gestank)\b.{0,30}\bgas\b|\bgas(?:geruch|leck|austritt|gestank)|\bfaule\w* eier"),
    ("gas", "tr", r"\b(?:doğal ?)?gaz\w*\b.{0,30}\b(?:kok\w*|kaça\w*|sız\w*)|\bkok\w*\b.{0,20}\bgaz\b"),
    ("gas", "en", r"\bgas (?:smell|leak|odou?r)|\bsmell\w*\b.{0,20}\bgas\b|\bleaking gas\b|\bgas\b.{0,15}\bleaking\b"),
    ("co", "de", r"\bkohlen(?:stoff)?mon[o]?xid|\bco[- ]?(?:melder|warner|alarm)"),
    ("co", "tr", r"\bkarbon ?monoksit"),
    ("co", "en", r"\bcarbon monoxide|\bco detector"),
    ("feuer", "de", r"\bes brennt\b(?!.{0,25}\b(?:nicht|kein\w*|lampe|licht|led|leuchte))|\bfeuer im\b|\bin flammen\b|\braucht\b|\b(?:qualm\w*|rauch) (?:kommt|aus|steigt|im)\b|\bschmor\w*|\bverbrannt\w* geruch|\briecht verbrannt"),
    ("feuer", "tr", r"\byangın|\bduman (?:çık|gel|var)\w*|\byanık kok\w*|\balev al\w*"),
    ("feuer", "en", r"\bon fire\b|\bsmoke (?:is )?com\w*|\bburning smell"),
    ("strom", "de", r"\bstromschlag|\bfunken\b|\bwasser\b.{0,60}\b(?:steckdose\w*|sicherungskasten|stromkasten|verteilerkasten)|\b(?:steckdose\w*|sicherungskasten|stromkasten)\b.{0,60}\bwasser\b"),
    ("strom", "tr", r"\belektrik çarp\w*|\bkıvılcım|\bsu\b.{0,60}\b(?:priz\w*|sigorta kutu\w*|elektrik pano\w*)|\b(?:priz\w*|sigorta kutu\w*|elektrik pano\w*)\b.{0,60}\bsu\b"),
    ("strom", "en", r"\belectric(?:al)? shock|\bsparks?\b|\bwater\b.{0,60}\b(?:socket|outlet|fuse ?box)"),
]
_COMPILED = [(kind, lang, re.compile(p.translate(_FOLD))) for kind, lang, p in _PATTERNS]
KINDS = ("gas", "co", "feuer", "strom")

_TEXT = {
    "gas": {
        "de": "⚠️ Bei Gasgeruch bitte sofort:\n1. Keine Flammen, keine Lichtschalter, keine Klingel, kein Telefon im Haus benutzen.\n2. Fenster öffnen und Gashahn schließen, wenn das ohne Gefahr geht.\n3. Mitbewohner durch Klopfen warnen und das Haus verlassen.\n4. Erst draußen anrufen: 112{gas}.\nGehen Sie erst zurück, wenn die Einsatzkräfte es erlauben.",
        "tr": "⚠️ Gaz kokusu varsa hemen:\n1. Ateş yakmayın; elektrik düğmesi, zil veya evin içinde telefon kullanmayın.\n2. Tehlikesizse pencereleri açın ve gaz vanasını kapatın.\n3. Evdekileri ve komşuları kapıya vurarak uyarın, binadan çıkın.\n4. Dışarı çıkınca arayın: 112{gas}.\nEkipler izin vermeden geri girmeyin.",
        "en": "⚠️ If you smell gas, act now:\n1. No flames, light switches, doorbells or phones inside the house.\n2. Open windows and close the gas valve if it is safe.\n3. Warn others by knocking and leave the building.\n4. Call from outside: 112{gas}.\nOnly go back in when the emergency services allow it.",
    },
    "co": {
        "de": "⚠️ Verdacht auf Kohlenmonoxid ist lebensgefährlich, auch ohne Geruch.\n1. Alle sofort ins Freie, nichts mitnehmen.\n2. Draußen 112 anrufen und Kohlenmonoxid melden.\n3. Bei Kopfschmerzen, Schwindel oder Übelkeit das sofort sagen.\nNicht zurück ins Haus, bis die Feuerwehr es freigibt.",
        "tr": "⚠️ Karbonmonoksit şüphesi hayati tehlikedir, kokusu olmaz.\n1. Herkes hemen dışarı çıksın, eşya almayın.\n2. Dışarıdan 112'yi arayıp karbonmonoksit şüphesini bildirin.\n3. Baş ağrısı, baş dönmesi veya mide bulantısı varsa hemen söyleyin.\nİtfaiye izin vermeden içeri girmeyin.",
        "en": "⚠️ Suspected carbon monoxide is life-threatening, even without any smell.\n1. Everyone outside now, take nothing with you.\n2. Call 112 from outside and report carbon monoxide.\n3. Mention any headache, dizziness or nausea at once.\nDo not go back in until the fire service allows it.",
    },
    "feuer": {
        "de": "⚠️ Bei Feuer, Rauch oder Schmorgeruch: Gebäude verlassen, Türen schließen und sofort 112 anrufen. Nicht mit Wasser löschen, wenn Strom beteiligt ist.",
        "tr": "⚠️ Yangın, duman veya yanık kokusu varsa: binadan çıkın, kapıları kapatın ve hemen 112'yi arayın. Elektrik varsa suyla söndürmeye çalışmayın.",
        "en": "⚠️ Fire, smoke or a burning smell: leave the building, close the doors and call 112 now. Do not use water if electricity is involved.",
    },
    "strom": {
        "de": "⚠️ Lebensgefahr durch Strom: Abstand halten, nichts anfassen und nicht ins Wasser treten. Sicherung nur ausschalten, wenn Sie trocken und sicher herankommen. Bei Verletzten oder akuter Gefahr sofort 112 anrufen.",
        "tr": "⚠️ Elektrik nedeniyle hayati tehlike: uzak durun, hiçbir şeye dokunmayın ve suya basmayın. Sigortayı yalnızca kuru ve güvenli şekilde ulaşabiliyorsanız kapatın. Yaralı veya acil tehlike varsa hemen 112'yi arayın.",
        "en": "⚠️ Danger from electricity: keep away, touch nothing and do not step into the water. Only switch off the breaker if you can reach it dry and safely. If anyone is hurt or in danger, call 112 now.",
    },
}
_FOOTER = {
    "de": "\n\nIch habe Ihren Fall im Betrieb als Notfall markiert. Das ersetzt den Notruf nicht.",
    "tr": "\n\nKaydınızı firmada acil olarak işaretledim. Bu, acil çağrının yerine geçmez.",
    "en": "\n\nI have marked your case as an emergency for our team. This does not replace the emergency call.",
}


def _normalise(text: str) -> str:
    text = text.replace("İ", "i").lower().translate(_FOLD).replace("’", "'")
    return re.sub(r"\s+", " ", text)


def detect(text: str) -> tuple[str, str] | None:
    """Return (kind, language of the matching pattern) or None."""
    text = _DENIALS.sub(" ", _normalise(text))
    for kind, lang, pattern in _COMPILED:
        if pattern.search(text):
            return kind, lang
    return None


def emergency_text(kind: str, lang: str) -> str:
    number = BETRIEB["gas_notdienst"]
    gas = {
        "de": f" oder den Gas-Notdienst {number}" if number else " oder den Notdienst Ihres Gasnetzbetreibers",
        "tr": f" veya gaz arıza hattı {number}" if number else " veya gaz şebeke işletmecinizin acil hattı",
        "en": f" or the gas emergency line {number}" if number else " or your gas network operator's emergency line",
    }[lang]
    return _TEXT[kind][lang].replace("{gas}", gas) + _FOOTER[lang]
