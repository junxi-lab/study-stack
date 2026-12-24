"""Translate the latest observed lesson event into a teaching action, never a grade."""

ACTIONS = {
    "untested": "probe",
    "probe-sent": "probe",
    "probe-miss": "teach",
    "route-pass": "mixed-transfer",
    "modeled": "fade",
    "faded": "fresh-attempt",
    "assisted": "fresh-attempt",
    "applied": "closed-recall",
    "recall-miss": "repair-then-recall",
    "recall-pass": "recall-then-mix",
    "independent-miss": "diagnose",
    "transfer-pass": "spaced-check",
    "done": "done",
}


def next_action(event: str, kind: str) -> str:
    if kind not in ("concept", "vocab") or not isinstance(event, str) or event not in ACTIONS:
        raise ValueError(f"Invalid lesson event or kind: {event!r}, {kind!r}")
    action = ACTIONS[event]
    if kind == "vocab" and action not in ("done", "diagnose", "probe"):
        return "small-set" if event in ("probe-miss", "recall-miss") else "bidirectional-recall"
    return action
