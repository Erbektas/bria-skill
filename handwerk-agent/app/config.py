import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))


def _load_business() -> dict:
    """BETRIEB_JSON, else Render's secret file, else the example in the repository."""
    secret = Path("/etc/secrets/betrieb.json")
    path = os.environ.get("BETRIEB_JSON") or (secret if secret.exists() else ROOT / "betrieb.json")
    business = json.loads(Path(path).read_text("utf-8"))
    business["name"] = os.environ.get("FIRMA_NAME", "").strip() or business["name"]
    business["telefon"] = os.environ.get("FIRMA_TELEFON", "").strip() or business["telefon"]
    return business


BETRIEB = _load_business()

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-6")
EFFORT = os.environ.get("CLAUDE_EFFORT", "medium")
LANGS = ("de", "tr", "en")


def claude_enabled() -> bool:
    """AGENT_MODE=claude|demo; without it, Claude is used when an API key is set."""
    mode = os.environ.get("AGENT_MODE", "auto")
    if mode not in ("auto", "claude", "demo"):
        raise ValueError(f"AGENT_MODE must be auto, claude or demo, not {mode!r}")
    return mode == "claude" or (mode == "auto" and bool(os.environ.get("ANTHROPIC_API_KEY")))
