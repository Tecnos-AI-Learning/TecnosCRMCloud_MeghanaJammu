"""The stand-in for the AI, for the developer's checks by hand (specs/008-ai-assistant: D29; quickstart.md, section 3;
research.md §23; contracts/functions.md, section G). It is not a part of the app and not a test.

    cd backend
    uv run python -m tests.manual_ai
    uv run python -m tests.manual_ai --calls-left 2

It starts the normal app, with the normal data, on the same port, but every answer of the AI is prepared here. Nothing
is sent to the AI and nothing is paid. The answer is chosen by a word such as [fail] in the text of the newest
Activity (visit summary) or in the rough note; words can be combined, for example "[slow] [html]" or "[slow] [full]".

The order in main() matters: the invented key must be in the environment before anything of `app` is imported. It wins
over the settings file, so the real key is never used. Nothing happens when this file is only imported.
"""

import argparse
import asyncio
import itertools
import json
import os
import sys
from datetime import date, timedelta
from types import SimpleNamespace

INVENTED_KEY = "invented-key-of-the-stand-in"
HOST = "127.0.0.1"  # only this PC: whoever reaches it works with the normal data
PORT = 8000
SLOW_SECONDS = 10
NEVER_SECONDS = 3600  # the app gives up after 28 seconds

# By the language that the app asks for. {number}: a new one for each answer, so a new summary can be seen.
SHORT = {
    "English": {
        "situation": "Stand-in answer {number}, not the real AI. The deal is open.",
        "last_events": "The customer asked for more information.\nWe sent it.",
        "suggestions": "Ask what is still open.\nAgree on the next step.",
    },
    "Japanese": {
        "situation": "代役の回答{number}です。実際のAIではありません。商談は進行中です。",
        "last_events": "お客様から追加情報の依頼がありました。\n資料を送付しました。",
        "suggestions": "未解決の点を確認する。\n次のステップを合意する。",
    },
}
HTML = {
    "situation": "<b>Bold?</b> Answer {number}.",
    "last_events": "<script>document.title = 'changed'</script>\n<img src=x onerror=\"document.title = 'changed'\">",
    "suggestions": 'See https://example.com or <a href="https://example.com">this link</a>.',
}
LONG_WORD = "Longword" * 60
LONG = {
    "situation": "Answer {number}. " + "This is a long sentence about the situation of the deal. " * 30,
    "last_events": "\n".join(f"{n}. Something happened, and we wrote it down here." for n in range(1, 31)),
    "suggestions": f"{LONG_WORD}\n" + "Talk about this point during the visit, too. " * 30,
}

_numbers = itertools.count(1)

# The values for a note by its word; the first word that is found counts. A number is a date: days from "today" in the
# data. A name that is not there is null. No word: all five are null.
FULL = {
    "type": "Visit",
    "activity_date": -1,
    "text": "Visited Tanaka. Wants a new quote.",
    "next_action": "Call Tanaka",
    "due_date": 8,
}
NOTES = {
    "[full]": FULL,
    "[second]": {
        "type": "Email",
        "activity_date": -2,
        "text": "Second text.",
        "next_action": "Second action",
        "due_date": 9,
    },
    "[bad]": {**FULL, "type": "Lunch", "activity_date": 1, "text": "x" * 4001},
    "[bad2]": {**FULL, "next_action": "y" * 256},
    "[early]": {**FULL, "due_date": -3},
    "[nodate]": {**FULL, "due_date": None},
    "[onlydate]": {"due_date": 12},
}


def _text_with_the_words(data: dict) -> str:
    """The rough note, or the text of the newest Activity; empty when there is none."""
    if "note" in data:
        return data["note"]
    activities = data.get("activities")
    return activities[0]["text"] if activities else ""


def _summary(text: str, language: str) -> dict:
    if "[html]" in text:
        parts = HTML
    elif "[long]" in text:
        parts = LONG
    else:
        parts = SHORT[language]
    number = str(next(_numbers))
    return {name: part.replace("{number}", number) for name, part in parts.items()}


def _values(note: str, today: date) -> dict:
    chosen = next((values for word, values in NOTES.items() if word in note), {})
    answer = {name: chosen.get(name) for name in FULL}
    for name in ("activity_date", "due_date"):
        if answer[name] is not None:
            answer[name] = (today + timedelta(days=answer[name])).isoformat()
    return answer


async def send(instructions: str, data: str, schema: dict):
    """Instead of ai_client._send. The time limit, the reading and the checking of the answer are the real code."""
    sent = json.loads(data)
    text = _text_with_the_words(sent)
    if "[never]" in text:
        await asyncio.sleep(NEVER_SECONDS)
    if "[slow]" in text:
        await asyncio.sleep(SLOW_SECONDS)
    if "[fail]" in text:
        raise RuntimeError("The stand-in fails, as asked.")
    if "note" in sent:
        answer = _values(text, date.fromisoformat(sent["today"]))
    else:
        answer = _summary(text, sent["language"])
    return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=json.dumps(answer))])


def _whole_number(value: str) -> int:
    number = int(value)
    if number < 0:
        raise ValueError
    return number


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m tests.manual_ai", description="The stand-in for the AI.")
    parser.add_argument(
        "--calls-left", type=_whole_number, metavar="N", help="each user has only N calls (without it: no limit)"
    )
    calls_left = parser.parse_args().calls_left

    # 1. Before the first import of the app.
    os.environ["AI_API_KEY"] = INVENTED_KEY

    # 2. and 3.
    import uvicorn

    from app.main import app
    from app.services import ai_client, ai_limit

    ai_client._send = send
    ai_limit.LIMIT = sys.maxsize if calls_left is None else calls_left

    limit = "no limit" if calls_left is None else f"{calls_left} calls for each user"
    print(f"STAND-IN, NOT THE REAL AI: prepared answers, nothing is sent, {limit}. Your normal data.", flush=True)

    # 4.
    uvicorn.run(app, host=HOST, port=PORT)


if __name__ == "__main__":
    main()
