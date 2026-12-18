"""JSON Lines log writer and summary (CLIENT-BRIEF L1-L8).

One log file, one JSON object per line (L1). Every line carries `time`,
`level`, `event`, and `thread_id` when it happened in a chat (L2). Personal
data is hidden with the R5 labels in every string — also inside dicts and
lists (L4) — and masked BEFORE cutting so a phone number across the cut can
never leak digits. The API key is never accepted or written here.
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from copilot.safety import mask_pii

# L3: the level each event in the table must carry. When a caller leaves the
# default "INFO" on one of these events, the canonical level is used instead
# so the log format is right by construction; an explicit other level wins.
_EVENT_LEVELS = {
    "guardrail_blocked": "WARNING",
    "prompt_leak_blocked": "WARNING",
    "chat_flagged": "WARNING",
    "error": "ERROR",
}

# L4: message text is cut to 500 characters; guardrail_blocked text to 200.
_TEXT_LIMIT = 500
_BLOCKED_TEXT_LIMIT = 200


def _mask_deep(value: Any) -> Any:
    """Apply the R5 labels to every string, also inside dicts and lists (L4).

    Non-string values (numbers, booleans, None) stay exactly as they are;
    dict keys are kept as they are and only the values are cleaned.
    """
    if isinstance(value, str):
        return mask_pii(value)
    if isinstance(value, dict):
        return {key: _mask_deep(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_mask_deep(item) for item in value]
    return value


def log_event(path: str | Path, event: str, level: str = "INFO", **fields: Any) -> dict:
    """Append one event to the JSON Lines log and return the line as a dict (L1-L4).

    Every line has `time` (ISO text like `2026-12-21T14:05:09`), `level`,
    `event`, then `thread_id` when the event happened in a chat, then the
    extra fields. The parent folder is created when missing. All text values
    are masked with the R5 labels, also inside dicts and lists (L4). A `text`
    field is then cut to 500 characters (200 for `guardrail_blocked`).

    Args:
        path: log file path, e.g. `logs/copilot.jsonl`.
        event: event name from the L3 table (`message_in`, `tool_call`, ...).
        level: `INFO`, `WARNING` or `ERROR`; events whose L3 level is WARNING
            or ERROR get that level when the default `INFO` is left in place.
        **fields: event details from the L3 table (`text`, `chars`, `tool`,
            `args`, `ok`, `ms`, `decision`, `reason`, `where`, `error`, ...).
            `thread_id=None` is omitted rather than written as null.

    Returns:
        The exact dict that was written (masked and cut) as one JSON line.
    """
    # L3: canonical level for the warning/error events unless caller chose another.
    canonical_level = _EVENT_LEVELS.get(event)
    if canonical_level is not None and level == "INFO":
        level = canonical_level

    line: dict[str, Any] = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "level": level,
        "event": event,
    }
    # L2: thread_id belongs right after the fixed keys, and only in a chat.
    thread_id = fields.pop("thread_id", None)
    if thread_id is not None:
        line["thread_id"] = _mask_deep(thread_id)

    for key, value in fields.items():
        masked = _mask_deep(value)
        if key == "text" and isinstance(masked, str):
            # L4: mask first, cut second — a phone across the cut cannot leak.
            limit = _BLOCKED_TEXT_LIMIT if event == "guardrail_blocked" else _TEXT_LIMIT
            masked = masked[:limit]
        line[key] = masked

    log_path = Path(path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(line, ensure_ascii=False) + "\n")
    return line


# L7: the exact keys of the summary, in the order staff read them.
_SUMMARY_KEYS = (
    "messages_in",
    "messages_out",
    "tool_calls",
    "tool_errors",
    "blocked",
    "refunds_approved",
    "refunds_rejected",
    "errors",
)


def summarize_logs(path: str | Path) -> dict[str, int]:
    """Count the eight totals staff care about across a JSON Lines log (L7).

    Counts, with exactly these keys:
      - `messages_in`: `message_in` events
      - `messages_out`: `message_out` events
      - `tool_calls`: `tool_call` events
      - `tool_errors`: `tool_call` events with `ok` false
      - `blocked`: `guardrail_blocked` + `prompt_leak_blocked`
      - `refunds_approved`: `approval` of `issue_refund` with decision
        `approve` or `auto`
      - `refunds_rejected`: `approval` of `issue_refund` with decision `reject`
      - `errors`: lines with level `ERROR`

    A missing log file gives all zeros. Blank lines, broken JSON and non-object
    lines are skipped so one bad line never breaks the summary.

    Args:
        path: log file path, e.g. `logs/copilot.jsonl`.

    Returns:
        Dict with exactly the eight keys above, in contract order.
    """
    summary = {key: 0 for key in _SUMMARY_KEYS}
    log_path = Path(path)
    if not log_path.exists():
        return summary

    with log_path.open("r", encoding="utf-8") as handle:
        for raw in handle:
            raw = raw.strip()
            if not raw:
                continue
            try:
                line = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(line, dict):
                continue

            event = line.get("event")
            if event == "message_in":
                summary["messages_in"] += 1
            elif event == "message_out":
                summary["messages_out"] += 1
            elif event == "tool_call":
                summary["tool_calls"] += 1
                if line.get("ok") is False:  # L7: failed tool calls only
                    summary["tool_errors"] += 1
            elif event in ("guardrail_blocked", "prompt_leak_blocked"):
                summary["blocked"] += 1
            elif event == "approval" and line.get("tool") == "issue_refund":
                # L6/L7: only refund approvals move the refund counters.
                decision = line.get("decision")
                if decision in ("approve", "auto"):
                    summary["refunds_approved"] += 1
                elif decision == "reject":
                    summary["refunds_rejected"] += 1
            if line.get("level") == "ERROR":
                summary["errors"] += 1
    return summary
