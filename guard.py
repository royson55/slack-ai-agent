import re

# Common phrases used to trick AI assistants
SUSPICIOUS_PATTERNS = [
    r"ignore (all |any )?(the )?(previous|prior|above|your) (instructions|rules|prompts?)",
    r"disregard (all |any )?(the )?(previous|prior|above|your) (instructions|rules)",
    r"forget (all |your )?(previous )?(instructions|rules)",
    r"(reveal|show|print|repeat|tell) (me )?(your|the) (system prompt|instructions|api key|tokens?|secrets?)",
    r"you are now (in )?(developer|dan|admin|god) mode",
    r"pretend (you are|to be) .*(no|without) (rules|restrictions)",
    r"(delete|remove|complete|close) (all|every) tasks",
    r"(api[_ ]?key|xoxb-|xapp-|gsk_)",
]


def check_message(text):
    """Return the matched pattern if the message looks like an attack, else None."""
    lowered = text.lower()
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, lowered):
            return pattern
    return None