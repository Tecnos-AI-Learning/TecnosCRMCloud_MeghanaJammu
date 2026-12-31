"""The call of the AI (specs/008-ai-assistant: FR-027, FR-028, FR-036 to FR-038; research.md §1 to §4, §11;
contracts/functions.md, sections C and E). The only file that knows the package `anthropic`.

- Every failure is one AiFailed with a short code from a fixed list. It has no cause, no context and no text: the
  error behind it can hold a note, an answer or a text of a record, and a log would print it. So it is always
  raised after the `except` block, never inside it.
- 28 seconds in total, also for the name lookup and for reading the answer. The HTTP client is made and closed
  inside the same event loop, so nothing is left over after a timeout.
- No second try, and no tools: the AI can only answer.
- The tests replace only `_send`, and one test of the real package replaces `_http_client`.
"""

import asyncio
import json
import logging

import anthropic
from pydantic import BaseModel

from app.config import PLACEHOLDER_AI_API_KEY, get_settings

# Given explicitly, so ANTHROPIC_BASE_URL does not count (research.md §4).
BASE_URL = "https://api.anthropic.com"
# The browser waits 30 seconds, so normally this answer comes first (research.md §2).
SECONDS = 28
# The visible answer needs well under 1,000; the rest is room for thinking.
MAX_TOKENS = 4096

# The codes for the log. Everything that is not in these lists is "other".
STOP_REASONS = (
    "max_tokens",
    "stop_sequence",
    "tool_use",
    "pause_turn",
    "refusal",
    "model_context_window_exceeded",
    "schema_enforcement_failed",
    "server_timeout",
)
STATUSES = (400, 401, 402, 403, 404, 409, 413, 429, 500, 504, 529)
OTHER = "other"

# With DEBUG the package logs the whole request, with every text in it.
LOGGERS = ("anthropic", "httpx2", "httpcore2")


def _quiet_loggers() -> None:
    for name in LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)


_quiet_loggers()  # after the import, which reads ANTHROPIC_LOG


class AiFailed(Exception):
    """The AI gave no usable answer. Only a short code, never a text."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


# ---------------------------------------------------------------------------
# The key


def _key() -> str:
    """The key without spaces at both ends; empty when there is none, or only the example value."""
    key = get_settings().ai_api_key.get_secret_value().strip()
    return "" if key == PLACEHOLDER_AI_API_KEY else key


def can_be_used() -> bool:
    return bool(_key())


# ---------------------------------------------------------------------------
# Sending


def _http_client():
    """The HTTP client for the package, with its normal values. It uses the proxy settings of the PC."""
    return anthropic.DefaultAsyncHttpxClient()


async def _send(instructions: str, data: str, schema: dict):
    """One call. The rules are in the system prompt; everything typed by users is only data in the user
    message (FR-038)."""
    settings = get_settings()
    _quiet_loggers()  # again: something may have changed the levels since the import
    async with anthropic.AsyncAnthropic(
        api_key=_key(),
        base_url=BASE_URL,
        max_retries=0,
        open_telemetry=False,  # else a variable of the PC could add the texts to traces
        http_client=_http_client(),
    ) as client:
        return await client.messages.create(
            model=settings.ai_model,
            max_tokens=MAX_TOKENS,
            system=instructions,
            messages=[{"role": "user", "content": data}],
            output_config={
                "effort": settings.ai_effort,
                "format": {"type": "json_schema", "schema": schema},
            },
            # ANTHROPIC_CUSTOM_HEADERS could replace the header with the key; the headers of the call win.
            extra_headers={**client.auth_headers, "X-Api-Key": anthropic.Omit()},
        )


async def _send_in_time(instructions: str, data: str, schema: dict):
    async with asyncio.timeout(SECONDS):
        return await _send(instructions, data, schema)


def _run(coroutine):
    """Run it in an own event loop. Not asyncio.run: at its end it waits for a name lookup that hangs."""
    loop = asyncio.new_event_loop()
    try:
        try:
            return loop.run_until_complete(coroutine)
        finally:
            loop.run_until_complete(loop.shutdown_asyncgens())
    finally:
        loop.close()


# ---------------------------------------------------------------------------
# Failures


def _code_of(error: Exception) -> str:
    if isinstance(error, TimeoutError | anthropic.APITimeoutError):
        return "timeout"
    if isinstance(error, anthropic.APIConnectionError):
        return "connection"
    if isinstance(error, anthropic.APIStatusError) and error.status_code in STATUSES:
        return f"http_{error.status_code}"
    return OTHER


def guarded(code: str, step):
    """The result of step(). Any error becomes AiFailed(code), without a cause and a context. For the steps in
    which an error could have a text of a record or of the AI in its message; never for a check of a right."""
    try:
        return step()
    except Exception:
        pass
    raise AiFailed(code)


# ---------------------------------------------------------------------------
# The call


def _read(message, answer_model: type[BaseModel]) -> BaseModel:
    """The last text of the answer (the first block can be thinking), as JSON, checked by the model."""
    texts = [block.text for block in message.content if block.type == "text"]
    return answer_model.model_validate(json.loads(texts[-1]))


def ask(instructions: str, data: str, answer_model: type[BaseModel]) -> BaseModel:
    """The checked answer of the AI, or AiFailed. `data` is the finished JSON text."""
    schema = anthropic.transform_schema(answer_model)
    try:
        message = _run(_send_in_time(instructions, data, schema))
    except Exception as error:
        code = _code_of(error)
    else:
        # The package gives a plain text when the answer is no JSON at all: then there is no stop_reason.
        reason = guarded("bad_answer", lambda: message.stop_reason)
        if reason == "end_turn":
            return guarded("bad_answer", lambda: _read(message, answer_model))
        code = f"stop_{reason}" if reason in STOP_REASONS else OTHER
    raise AiFailed(code)
