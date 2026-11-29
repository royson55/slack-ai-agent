import json
from datetime import datetime
from pathlib import Path

AUDIT_FILE = Path(__file__).parent / "audit_log.jsonl"


def log_event(event_type, **details):
    """Add one line to the audit log: when, what happened, and the details."""
    entry = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "event": event_type,
        **details,
    }
    with AUDIT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")