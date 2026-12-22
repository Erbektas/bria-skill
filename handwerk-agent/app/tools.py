"""Tools the model may call. Each one only touches the case it was called for."""
from datetime import datetime

from . import business, db
from .config import BETRIEB, LANGS
from .safety import KINDS

TRADES = ["sanitaer", "heizung", "waermepumpe", "klima", "photovoltaik", "fliesen", "bad", "sonstiges"]
URGENCIES = ["normal", "dringend", "notfall"]
CASE_FIELDS = {
    "trade": {"type": "string", "enum": TRADES},
    "problem": {"type": "string", "description": "What is wrong or wanted, in German, for the technician."},
    "customer_name": {"type": "string"},
    "phone": {"type": "string"},
    "email": {"type": "string"},
    "address": {"type": "string", "description": "Street, postcode and town."},
    "device": {"type": "string", "description": "Brand, model and age, as far as known."},
    "error_code": {"type": "string", "description": "Exactly as shown on the device or photo."},
    "details": {"type": "string", "description": "Other facts useful for the visit, in German: building, tenant or owner, access, measurements, current heating."},
    "technician_note": {"type": "string", "description": "In German, only seen by the team: likely causes, what to check, parts to bring. Mark guesses as guesses."},
}


def _tool(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "name": name,
        "description": description,
        "strict": True,
        "input_schema": {"type": "object", "properties": properties, "required": required, "additionalProperties": False},
    }


TOOLS = [
    _tool("save_case", "Save facts about this customer's case. Call it whenever you learn something new; send only new or corrected fields.",
          {**CASE_FIELDS,
           "urgency": {"type": "string", "enum": ["normal", "dringend"], "description": "dringend: no heating in winter, no water, active leak, or vulnerable people affected."},
           "language": {"type": "string", "enum": list(LANGS), "description": "Closest language for automatic texts."},
           "wants_maintenance_reminder": {"type": "boolean", "description": "true only if the customer explicitly agreed to be reminded."}}, []),
    _tool("get_free_slots", "List the next free appointment slots. Only offer slots returned here.", {}, []),
    _tool("request_appointment", "Request one slot after the customer chose it. The team still has to confirm it.",
          {"start": {"type": "string", "description": "The slot's start value from get_free_slots."},
           "reason": {"type": "string", "description": "Short reason in German."}}, ["start", "reason"]),
    _tool("calculate_tile_area", "Calculate the area to tile and the amount to order. Use it instead of doing the arithmetic yourself.",
          {"surfaces": {"type": "array", "items": {"type": "object", "properties": {
              "length_m": {"type": "number"}, "width_or_height_m": {"type": "number"}},
              "required": ["length_m", "width_or_height_m"], "additionalProperties": False}},
           "openings_m2": {"type": "number", "description": "Doors and windows, 0 if none."},
           "waste_percent": {"type": "integer", "description": "10 for straight laying, 15 for diagonal."}},
          ["surfaces", "openings_m2", "waste_percent"]),
    _tool("draft_quote", "Draft a cost estimate from the price list. The team checks it before the customer sees any amount.",
          {"items": {"type": "array", "items": {"type": "object", "properties": {
              "code": {"type": "string", "enum": sorted(BETRIEB["preise"])},
              "quantity": {"type": "number"}}, "required": ["code", "quantity"], "additionalProperties": False}},
           "note": {"type": "string", "description": "Short note to the customer in their language, or an empty string."}},
          ["items", "note"]),
    _tool("record_quote_answer", "Record the customer's clear yes or no to a cost estimate that was already sent.",
          {"answer": {"type": "string", "enum": ["angenommen", "abgelehnt"]}}, ["answer"]),
    _tool("hand_over_to_team", "Flag the case for a person: complaints, wishes you cannot fulfil, changes to confirmed appointments, or when the customer asks for a human.",
          {"reason": {"type": "string", "description": "In German."}}, ["reason"]),
    _tool("report_emergency", "Call at once if a message or photo suggests danger to people. The customer then gets the fixed safety text.",
          {"kind": {"type": "string", "enum": list(KINDS)}}, ["kind"]),
]


def run_tool(case_id: int, name: str, args: dict) -> dict:
    """Run one tool. Raises BusinessError with a message the model can act on."""
    case = db.case_by_id(case_id)
    if case is None:
        raise business.BusinessError("The case was deleted.")
    urgent = case["urgency"] != "normal"

    if name == "save_case":
        return _save_case(case, args)
    if name == "get_free_slots":
        slots = business.free_slots(urgent)
        return {"slots": [{"start": s, "label": business.format_slot(s, case["lang"])} for s in slots]}
    if name == "request_appointment":
        business.request_appointment(case_id, args["start"], args["reason"][:300], urgent)
        return {"status": "requested", "note": "Tell the customer the team will confirm it here."}
    if name == "calculate_tile_area":
        return business.tile_area(args["surfaces"], args["openings_m2"], args["waste_percent"])
    if name == "draft_quote":
        business.draft_quote(case_id, args["items"], args["note"][:500])
        return {"status": "waiting for approval", "note": "Do not mention amounts. The team sends the estimate here."}
    if name == "record_quote_answer":
        sent = db.rows("SELECT id FROM quotes WHERE case_id=? AND status='gesendet' ORDER BY id DESC LIMIT 1", case_id)
        if not sent:
            raise business.BusinessError("No estimate has been sent to this customer yet.")
        with db.tx() as con:
            con.execute("UPDATE quotes SET status=? WHERE id=?", (args["answer"], sent[0]["id"]))
        db.update_case(case_id, needs_human=f"Angebot {sent[0]['id']}: {args['answer']}")
        return {"status": "recorded", "note": "The team will contact the customer about the next step."}
    if name == "hand_over_to_team":
        db.update_case(case_id, needs_human=args["reason"][:300])
        return {"status": "flagged"}
    if name == "report_emergency":
        mark_emergency(case_id, args["kind"])
        return {"status": "fixed safety text sent"}
    raise business.BusinessError(f"Unknown tool {name}.")


def _save_case(case: dict, args: dict) -> dict:
    data, changes = case["data"], {}
    for key, value in args.items():
        if key == "urgency":
            # An emergency can only be downgraded by the team.
            if case["urgency"] != "notfall":
                changes["urgency"] = value
        elif key == "language":
            changes["lang"] = value
        elif key == "wants_maintenance_reminder":
            data["wants_maintenance_reminder"] = value
            data["reminder_consent_at"] = db.now() if value else None
        elif key in CASE_FIELDS:
            data[key] = value.strip()[:2000]
    db.update_case(case["id"], data=data, **changes)
    missing = [k for k in ("trade", "problem", "customer_name", "phone", "address") if not data.get(k)]
    return {"status": "saved", "still_missing": missing}


def mark_emergency(case_id: int, kind: str) -> None:
    db.update_case(case_id, urgency="notfall", needs_human=f"NOTFALL: {kind}")


def today_text() -> str:
    return datetime.now(business.TZ).strftime("%A, %Y-%m-%d")
