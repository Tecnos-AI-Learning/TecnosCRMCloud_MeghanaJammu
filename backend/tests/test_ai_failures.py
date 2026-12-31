"""Slow, failed, refused and useless answers of the AI, the count of 20, and the log
(specs/008-ai-assistant US5; FR-027, FR-028, FR-030, FR-033, FR-036, FR-038; SC-003, SC-004;
research.md §1 to §4, §7, §10, §11).

Part 1: the client alone (ai_client.py). Only its last step `_send` is replaced (fixture `ai`), so the time
limit, the reading and the checking are the real code. One group of tests uses the real package with a
stand-in for its transport (fixture `real_send`). Nothing reaches the network (fixture `network`).
Part 2: the count of 20 (ai_limit.py). Part 3: both through endpoint 58, and the whole log; at the end the same
for the rough note, endpoint 59.
"""

import asyncio
import gc
import json
import logging
import socket
import threading
import time
import warnings
from datetime import date
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from app.schemas.ai import VisitSummaryNoActivityParts, VisitSummaryParts
from app.services import ai_client
from app.services.ai_client import AiFailed

MARKER = "MARKERWORD"
INSTRUCTIONS = "Write a summary."
DATA = '{"today":"2026-12-31"}'
PARTS = {"situation": "S", "last_events": "L", "suggestions": "V"}


def ask(model=VisitSummaryParts):
    return ai_client.ask(INSTRUCTIONS, DATA, model)


def code_of(call) -> str:
    """The code of the AiFailed that the call raises, which has nothing else in it."""
    with pytest.raises(AiFailed) as info:
        call()
    error = info.value
    assert error.__cause__ is None
    assert error.__context__ is None
    assert error.args == (error.code,)
    return error.code


# ---------------------------------------------------------------------------
# A good answer


def test_a_good_answer(ai):
    ai.answer = PARTS
    answer = ask()
    assert answer == VisitSummaryParts(**PARTS)
    (received,) = ai.received
    assert (received.instructions, received.data) == (INSTRUCTIONS, DATA)


def test_the_schema_for_the_ai(ai):
    """Every field is required, no other field is allowed, and nothing in it is data of a customer."""
    ask()
    schema = ai.received[0].schema
    assert list(schema["properties"]) == ["situation", "last_events", "suggestions"]
    assert {field["type"] for field in schema["properties"].values()} == {"string"}
    assert schema["required"] == ["situation", "last_events", "suggestions"]
    assert schema["additionalProperties"] is False


def test_the_last_text_is_read_and_not_the_thinking(ai):
    ai.content = [
        SimpleNamespace(type="thinking", thinking=json.dumps({**PARTS, "situation": "thought"})),
        SimpleNamespace(type="text", text="First some words."),
        SimpleNamespace(type="text", text=json.dumps(PARTS)),
    ]
    assert ask().situation == "S"


# ---------------------------------------------------------------------------
# Stop reasons and errors

STOP_REASONS = [
    "max_tokens",
    "stop_sequence",
    "tool_use",
    "pause_turn",
    "refusal",
    "model_context_window_exceeded",
    "schema_enforcement_failed",
    "server_timeout",
]


@pytest.mark.parametrize("reason", STOP_REASONS)
def test_every_other_stop_reason_is_a_failure(ai, reason):
    """Also when the text could be read: a cut or refused answer is never shown."""
    ai.stop_reason = reason
    assert code_of(ask) == f"stop_{reason}"


@pytest.mark.parametrize("reason", [MARKER, None, 5])
def test_an_unknown_stop_reason_is_not_written_down(ai, reason):
    ai.stop_reason = reason
    assert code_of(ask) == "other"


REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def status_error(status):
    response = httpx2.Response(status, request=REQUEST)
    return anthropic.APIStatusError(MARKER, response=response, body={"error": MARKER})


@pytest.mark.parametrize("status", [400, 401, 402, 403, 404, 409, 413, 429, 500, 504, 529])
def test_every_status_of_the_ai_is_a_failure(ai, status):
    ai.error = status_error(status)
    assert code_of(ask) == f"http_{status}"


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (status_error(418), "other"),
        (anthropic.APIConnectionError(message=MARKER, request=REQUEST), "connection"),
        (anthropic.APITimeoutError(request=REQUEST), "timeout"),
        (TimeoutError(MARKER), "timeout"),
        (
            anthropic.APIResponseValidationError(
                httpx2.Response(200, request=REQUEST), body=MARKER, message=MARKER
            ),
            "other",
        ),
        (anthropic.AnthropicError(MARKER), "other"),
        (RuntimeError(MARKER), "other"),
        (ConnectionResetError(MARKER), "other"),
    ],
    ids=lambda value: value if isinstance(value, str) else type(value).__name__,
)
def test_every_other_error_is_a_failure(ai, error, code):
    ai.error = error
    assert code_of(ask) == code


# ---------------------------------------------------------------------------
# Answers that cannot be used


@pytest.mark.parametrize(
    "content",
    [
        None,
        [],
        [SimpleNamespace(type="thinking", thinking="only thinking")],
        [SimpleNamespace(type="text", text="")],
        [SimpleNamespace(type="text", text="Here is your summary.")],
        [SimpleNamespace(type="text", text=json.dumps(PARTS)[:-3])],
        [SimpleNamespace(type="text", text="[]")],
        [SimpleNamespace(type="text", text="null")],
        [SimpleNamespace(type="text", text=json.dumps([PARTS]))],
    ],
)
def test_no_json_or_another_form_is_a_failure(ai, content):
    ai.content = content
    assert code_of(ask) == "bad_answer"


BAD_PARTS = {
    "missing": None,  # the key is taken out
    "null": "null",
    "a number": "5",
    "empty": '""',
    "only spaces": '" \\n "',
    "4,001 characters": f'"{"あ" * 4001}"',
    "half of a character pair": r'"ok \ud83d"',
}


def _answer_with(part, value):
    """JSON as the AI sends it, with this one part changed."""
    parts = {name: json.dumps(text) for name, text in PARTS.items()} | {part: value}
    return "{" + ", ".join(f'"{name}": {text}' for name, text in parts.items() if text) + "}"


@pytest.mark.parametrize("value", BAD_PARTS.values(), ids=BAD_PARTS)
@pytest.mark.parametrize("part", PARTS)
def test_a_part_that_cannot_be_used_spoils_the_whole_answer(ai, part, value):
    ai.answer = _answer_with(part, value)
    assert code_of(ask) == "bad_answer"


@pytest.mark.parametrize("part", PARTS)
def test_a_part_with_4000_characters_and_a_whole_emoji_is_good(ai, part):
    text = "あ" * 3999 + "😀"
    ai.answer = {**PARTS, part: text}
    assert getattr(ask(), part) == text


@pytest.mark.parametrize("value", BAD_PARTS.values(), ids=BAD_PARTS)
def test_without_an_activity_what_happened_last_is_not_looked_at(ai, value):
    """FR-003: the app writes this part. The other two are still checked."""
    ai.answer = _answer_with("last_events", value)
    answer = ask(VisitSummaryNoActivityParts)
    assert (answer.situation, answer.suggestions) == ("S", "V")
    ai.answer = _answer_with("situation", value)
    assert code_of(lambda: ask(VisitSummaryNoActivityParts)) == "bad_answer"


# ---------------------------------------------------------------------------
# The guard for our own steps (research.md §11)


def test_guarded_gives_the_result():
    assert ai_client.guarded("data", lambda: "result") == "result"


def test_guarded_hides_the_error():
    def step():
        raise ValueError(MARKER)

    assert code_of(lambda: ai_client.guarded("data", step)) == "data"


# ---------------------------------------------------------------------------
# The time: 28 seconds in total


def test_the_limit_is_28_seconds():
    assert ai_client.SECONDS == 28


def _timed_out(monkeypatch, call):
    monkeypatch.setattr(ai_client, "SECONDS", 0.3)
    start = time.monotonic()
    assert code_of(call) == "timeout"
    assert time.monotonic() - start < 2


def test_a_slow_answer_is_stopped(ai, monkeypatch):
    ai.seconds = 60
    _timed_out(monkeypatch, ask)


class LocalServer:
    """A server on this PC instead of the AI. It takes one request and then answers never, or one byte at a
    time. `ended` is set when the client has closed the connection."""

    def __init__(self, drip: bytes = b""):
        self.drip = drip
        self.ended = threading.Event()
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        with self.server:
            self.server.settimeout(10)
            conn, _ = self.server.accept()
        with conn:
            conn.settimeout(10)
            conn.recv(65536)
            try:
                for i in range(len(self.drip)):
                    conn.sendall(self.drip[i : i + 1])
                    time.sleep(0.05)
                while conn.recv(65536):
                    pass
            except TimeoutError:
                return  # still open after 10 seconds: `ended` stays unset
            except OSError:
                pass  # closed by the client while we were sending
            self.ended.set()


class ToThisPc(httpx2.AsyncHTTPTransport):
    """The real transport, but every request goes to the LocalServer."""

    def __init__(self, port):
        super().__init__()
        self.port = port

    async def handle_async_request(self, request):
        request.url = httpx2.URL(f"http://127.0.0.1:{self.port}{request.url.path}")
        return await super().handle_async_request(request)


@pytest.mark.parametrize(
    "drip",
    [b"", b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 5000\r\n\r\n" + b" " * 5000],
    ids=["silent", "one byte at a time"],
)
def test_after_the_time_no_connection_and_no_warning_is_left(ai, real_send, monkeypatch, drip):
    """A limit for each step would never end the second one: a byte comes every 0.05 seconds."""
    server = LocalServer(drip)
    monkeypatch.setattr(
        ai_client,
        "_http_client",
        lambda: anthropic.DefaultAsyncHttpxClient(transport=ToThisPc(server.port)),
    )
    loops = []
    real_new_loop = asyncio.new_event_loop

    def new_loop():
        loops.append(real_new_loop())
        return loops[-1]

    monkeypatch.setattr(asyncio, "new_event_loop", new_loop)
    with warnings.catch_warnings(record=True) as shown:
        warnings.simplefilter("always")
        _timed_out(monkeypatch, ask)
        assert server.ended.wait(5), "the connection is still open"
        gc.collect()
    assert [str(warning.message) for warning in shown] == []
    assert len(loops) == 1 and loops[0].is_closed()
    server.thread.join(5)


def test_the_time_includes_the_name_lookup(ai, real_send, monkeypatch):
    """The lookup hangs in a thread. asyncio.run would wait for it (research.md §2)."""
    asked = []

    def hanging_lookup(host, *args, **kwargs):  # above the safety of conftest.py: nothing is looked up
        asked.append(host)
        time.sleep(2.5)
        raise socket.gaierror("no such name")

    monkeypatch.setenv("NO_PROXY", "*")  # no proxy of this PC
    monkeypatch.setattr(socket, "getaddrinfo", hanging_lookup)
    _timed_out(monkeypatch, ask)
    assert [host.decode() if isinstance(host, bytes) else host for host in asked] == ["api.anthropic.com"]


# ---------------------------------------------------------------------------
# The real package, with a stand-in for its transport


@pytest.fixture
def transport(ai, real_send, monkeypatch):
    """The real `_send` and the real package. `transport.requests` is what would go to the AI, and
    `transport.reply(request)` is the answer."""
    message = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-6",
        "content": [
            {"type": "thinking", "thinking": "", "signature": "x"},
            {"type": "text", "text": json.dumps(PARTS)},
        ],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }
    stand_in = SimpleNamespace(requests=[], reply=lambda request: httpx2.Response(200, json=message))

    def handle(request):
        stand_in.requests.append(request)
        return stand_in.reply(request)

    monkeypatch.setattr(
        ai_client,
        "_http_client",
        lambda: anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handle)),
    )
    return stand_in


@pytest.fixture
def wrong_environment(monkeypatch):
    """Everything that the package reads by itself, with wrong values (research.md §4)."""
    for name, value in {
        "ANTHROPIC_API_KEY": "wrong-key",
        "ANTHROPIC_AUTH_TOKEN": "wrong-token",
        "ANTHROPIC_PROFILE": "wrong-profile",
        "ANTHROPIC_BASE_URL": "https://ai.invalid/wrong",
        "ANTHROPIC_CUSTOM_HEADERS": "authorization: Bearer wrong-header\nX-Api-Key: wrong-header",
        "ANTHROPIC_LOG": "debug",
        "ANTHROPIC_OPEN_TELEMETRY": "true",
        "ANTHROPIC_OPEN_TELEMETRY_TRACES_CONTENT_MODE": "content",
    }.items():
        monkeypatch.setenv(name, value)


def test_the_real_package_sends_exactly_this(transport, ai, wrong_environment):
    assert ask() == VisitSummaryParts(**PARTS)
    (request,) = transport.requests
    assert (request.method, str(request.url)) == ("POST", "https://api.anthropic.com/v1/messages")
    assert request.headers["authorization"] == f"Bearer {ai.key}"
    assert "x-api-key" not in request.headers
    assert not [value for value in request.headers.values() if "wrong" in value]
    schema = {
        "type": "object",
        "title": "VisitSummaryParts",
        "properties": {
            "situation": {"type": "string", "title": "Situation"},
            "last_events": {"type": "string", "title": "Last Events"},
            "suggestions": {"type": "string", "title": "Suggestions"},
        },
        "required": ["situation", "last_events", "suggestions"],
        "additionalProperties": False,
    }
    # The whole body: so no tools, no temperature, and the typed text only in the user message.
    assert json.loads(request.content) == {
        "model": "claude-sonnet-5-6",
        "max_tokens": 4096,
        "system": INSTRUCTIONS,
        "messages": [{"role": "user", "content": DATA}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
    }


def test_the_model_and_the_effort_come_from_the_settings(transport, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "ai_model", "another-model")
    monkeypatch.setattr(get_settings(), "ai_effort", "low")
    ask()
    body = json.loads(transport.requests[0].content)
    assert (body["model"], body["output_config"]["effort"]) == ("another-model", "low")


@pytest.mark.parametrize(
    ("reply", "code"),
    [
        (lambda request: httpx2.Response(401, json={"error": {"message": MARKER}}), "http_401"),
        (lambda request: httpx2.Response(429, headers={"retry-after": "0"}), "http_429"),
        (lambda request: httpx2.Response(500, text=MARKER), "http_500"),
        (lambda request: httpx2.Response(529, json={}), "http_529"),
        (lambda request: httpx2.Response(200, text=MARKER), "bad_answer"),
        (lambda request: httpx2.Response(200, json={"stop_reason": "end_turn"}), "bad_answer"),
        (lambda request: (_ for _ in ()).throw(httpx2.ConnectError(MARKER)), "connection"),
        (lambda request: (_ for _ in ()).throw(httpx2.ReadTimeout(MARKER)), "timeout"),
    ],
)
def test_a_failure_of_the_real_package_and_no_second_try(transport, reply, code):
    transport.reply = reply
    assert code_of(ask) == code
    assert len(transport.requests) == 1


def test_the_real_package_makes_no_traces(transport, wrong_environment, monkeypatch):
    from opentelemetry import trace

    asked = []
    real = trace.get_tracer
    monkeypatch.setattr(trace, "get_tracer", lambda *a, **k: asked.append(a) or real(*a, **k))
    ask()
    assert asked == []


# ---------------------------------------------------------------------------
# The log


@pytest.fixture
def whole_log():
    """Everything that is written to any log during the test, with DEBUG on for every logger, also those of
    the package and its HTTP library: a list of texts, with tracebacks and arguments.

    Only SQLAlchemy stays at INFO (the statements, without values): with DEBUG it prints every row that any
    feature reads."""
    lines = []

    class Collect(logging.Handler):
        def emit(self, record):
            lines.append(f"{record.name} {self.format(record)} {record.args!r}")

    handler = Collect(logging.DEBUG)
    names = [None, "app", "asyncio", "httpx", "anthropic", "httpx2", "httpcore2", "sqlalchemy"]
    names += [name for name, logger in logging.root.manager.loggerDict.items() if isinstance(logger, logging.Logger)]
    loggers = {name: logging.getLogger(name) for name in dict.fromkeys(names)}
    before = {name: (logger.level, logger.propagate, logger.disabled) for name, logger in loggers.items()}
    for name, logger in loggers.items():
        part = (name or "").split(".")[0]
        if part == "sqlalchemy":
            logger.setLevel(logging.INFO)
        elif name in (None, "app", "asyncio", "httpx", "anthropic", "httpx2", "httpcore2"):
            logger.setLevel(logging.DEBUG)
        else:
            logger.setLevel(logging.NOTSET)  # from its parent
        logger.propagate, logger.disabled = True, False
    logging.root.addHandler(handler)
    yield lines
    logging.root.removeHandler(handler)
    for name, logger in loggers.items():
        logger.setLevel(before[name][0])
        logger.propagate, logger.disabled = before[name][1:]


def leaks(lines) -> list[str]:
    return [line for line in lines if MARKER in line]


@pytest.mark.parametrize(
    "name", ["app.services.ai_service", "anthropic._base_client", "httpx2", "httpcore2.http11"]
)
def test_the_log_of_these_tests_can_find_a_marker_word(whole_log, name):
    """The control: a marker word that is logged on purpose, at DEBUG and as an argument, is found."""
    logging.getLogger(name).debug("on purpose %s", MARKER)
    assert len(leaks(whole_log)) == 1


@pytest.mark.parametrize("failed", [False, True])
def test_the_real_package_logs_nothing_of_the_request(
    transport, ai, wrong_environment, whole_log, failed
):
    """With DEBUG the package would write the whole request into the log."""
    ai.use_key(f"key-{MARKER}")
    answer = json.dumps({**PARTS, "situation": MARKER})
    if failed:
        transport.reply = lambda request: httpx2.Response(500, text=MARKER)
    else:
        good = transport.reply(None).json()
        good["content"][1]["text"] = answer
        transport.reply = lambda request: httpx2.Response(200, json=good, headers={"x-test": MARKER})
    try:
        ai_client.ask(f"Instructions {MARKER}", json.dumps({"text": MARKER}), VisitSummaryParts)
    except AiFailed as error:
        assert failed and error.code == "http_500"
    assert MARKER in transport.requests[0].headers["authorization"]
    assert MARKER.encode() in transport.requests[0].content
    assert leaks(whole_log) == []


# ---------------------------------------------------------------------------
# Part 2. The count: 20 calls within any 60 minutes (FR-030, D13, D20; data-model.md §6)

KEN, MARI = 1, 2


@pytest.fixture
def count(clock):
    """The module, imported here so that only these tests need it."""
    from app.services import ai_limit

    return ai_limit


def test_20_calls_work_and_the_21st_does_not(count):
    assert [count.reserve(KEN) for _ in range(22)] == [True] * 20 + [False] * 2


@pytest.mark.parametrize(
    ("later", "works"),
    [({"minutes": 59, "seconds": 59}, False), ({"minutes": 60}, True), ({"minutes": 61}, True)],
    ids=["59:59", "60:00", "61:00"],
)
def test_a_call_counts_for_60_minutes(count, clock, later, works):
    """US5-8. The first call is that old and the other 19 are newer, so only one place gets free."""
    count.reserve(KEN)
    clock.advance(minutes=5)
    for _ in range(19):
        count.reserve(KEN)
    clock.advance(minutes=-5)
    clock.advance(**later)
    assert [count.reserve(KEN) for _ in range(2)] == [works, False]


def test_a_refused_call_does_not_count(count, clock):
    for _ in range(20):
        count.reserve(KEN)
    clock.advance(minutes=30)
    assert count.reserve(KEN) is False
    clock.advance(minutes=30)
    assert [count.reserve(KEN) for _ in range(21)] == [True] * 20 + [False]


def test_each_user_has_an_own_count(count):
    for _ in range(20):
        count.reserve(KEN)
    assert (count.reserve(KEN), count.reserve(MARI)) == (False, True)


def test_the_limit_is_20_and_is_read_at_each_call(count, monkeypatch):
    assert count.LIMIT == 20
    monkeypatch.setattr(count, "LIMIT", 1)
    assert [count.reserve(KEN), count.reserve(KEN)] == [True, False]


def test_5_at_the_same_moment_with_1_left_give_exactly_1(count, clock, at_once, monkeypatch):
    """US5-7. The clock is slow and notes how many are inside at once: the whole step is under one lock."""
    from app import clock as app_clock

    for _ in range(19):
        count.reserve(KEN)
    inside, most = [], []

    def slow_clock():
        inside.append(1)
        most.append(len(inside))
        time.sleep(0.03)
        inside.pop()
        return clock.now

    monkeypatch.setattr(app_clock, "utcnow", slow_clock)
    results = at_once([lambda: count.reserve(KEN)] * 5)
    assert sorted(results) == [False] * 4 + [True]
    assert max(most) == 1


# ---------------------------------------------------------------------------
# Part 3. Through endpoint 58 (US5; contracts/api.md "Errors, in this order")

PATH = "/api/ai/visit-summary"
FAILED = {"error": {"code": "ai_failed", "message": "The AI could not answer. Please try again."}}
TOO_OFTEN = {
    "error": {
        "code": "ai_limit_reached",
        "message": "You can use the AI 20 times per hour. Please try again later.",
    }
}


@pytest.fixture
def ken(make_user):
    return make_user(role="Sales Rep", manager=make_user(role="Sales Manager"))


@pytest.fixture
def deal(ken, make_account, make_contact, make_opportunity, make_activity):
    """Ken's Opportunity with a marker word in every text."""
    account = make_account(ken, name=f"Works {MARKER}", description=MARKER)
    make_contact(ken, account, last_name=MARKER, job_title=MARKER)
    deal = make_opportunity(ken, account, name=f"Deal {MARKER}", description=MARKER)
    make_activity(
        ken, opportunity=deal, text=f"Text {MARKER}", next_action=f"Action {MARKER}",
        due_date=date(2027, 1, 5),
    )  # fmt: skip
    return deal


@pytest.fixture
def summary(client, auth_header, ken, deal):
    """summary() -> the response of 58 for Ken's Opportunity."""
    headers, body = auth_header(ken), {"opportunity_id": deal.id, "language": "en"}
    return lambda: client.post(PATH, json=body, headers=headers)


def _set(ai, **values):
    for name, value in values.items():
        setattr(ai, name, value)


FAILURES = {
    "wrong key": ({"error": status_error(401)}, "http_401"),
    "no credits": ({"error": status_error(402)}, "http_402"),
    "too many requests": ({"error": status_error(429)}, "http_429"),
    "overloaded": ({"error": status_error(529)}, "http_529"),
    "no network": ({"error": anthropic.APIConnectionError(message=MARKER, request=REQUEST)}, "connection"),
    "too slow": ({"error": TimeoutError(MARKER)}, "timeout"),
    "unknown error": ({"error": RuntimeError(MARKER)}, "other"),
    "refused": ({"stop_reason": "refusal"}, "stop_refusal"),
    "cut": ({"stop_reason": "max_tokens"}, "stop_max_tokens"),
    "no JSON": ({"answer": f"Summary {MARKER}"}, "bad_answer"),
    "a part is missing": ({"answer": {"situation": MARKER}}, "bad_answer"),
    "a part is too long": ({"answer": {**PARTS, "situation": MARKER * 500}}, "bad_answer"),
    "half of a character pair": (
        {"answer": _answer_with("situation", rf'"{MARKER} \ud83d"')},
        "bad_answer",
    ),
}


def _the_log_line(caplog_lines) -> list[str]:
    return [line for line in caplog_lines if "ai_failed" in line]


@pytest.mark.parametrize(("values", "code"), FAILURES.values(), ids=FAILURES)
def test_each_failure_gives_the_one_message(client, ai, summary, auth_header, ken, whole_log, values, code):
    """US5-2, US5-9, US5-16, US5-17: 503 without a part of a summary, the login goes on, the call counts, and
    the log has only the short code."""
    from app.services import ai_limit

    ai.use_key(f"key-{MARKER}")
    _set(ai, **values)
    response = summary()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert len(ai.received) == 1
    assert len(ai_limit._calls[ken.id]) == 1
    assert client.get("/api/me", headers=auth_header(ken)).status_code == 200
    (line,) = _the_log_line(whole_log)
    assert line.startswith("app.services.ai_service ") and f"ai_failed={code} " in line
    assert leaks(whole_log) == []


def test_a_success_writes_nothing_down(ai, summary, whole_log):
    """US5-16."""
    ai.use_key(f"key-{MARKER}")
    ai.answer = {name: f"{name} {MARKER}" for name in PARTS}
    response = summary()
    assert response.status_code == 200
    assert MARKER in response.json()["situation"] and MARKER in ai.received[0].data
    assert _the_log_line(whole_log) == [] and leaks(whole_log) == []


@pytest.mark.parametrize("key", ["", "   ", "put-your-own-key-here"])
def test_without_a_key(ai, summary, key):
    """US5-5: the same message, nothing is sent and nothing counted."""
    from app.services import ai_limit

    ai.use_key(key)
    response = summary()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert ai.received == [] and ai_limit._calls == {}


def _raise_marker(*args, **kwargs):
    raise ValueError(f"error with {MARKER}")


# The steps of our own that can fail with a text in the error: (what is replaced, the code, sent and counted).
OUR_STEPS = {
    "copying the values": ("app.services.ai_service._plain_values", "data", 0),
    "building the data": ("app.services.ai_data.opportunity_data", "data", 0),
    "making its JSON": ("app.services.ai_service._data_as_json", "data", 0),
    "building our answer": ("app.services.ai_service.VisitSummary", "answer", 1),
    "making its JSON (answer)": ("app.schemas.ai.VisitSummary.model_dump_json", "answer", 1),
}


@pytest.mark.parametrize(("place", "code", "calls"), OUR_STEPS.values(), ids=OUR_STEPS)
def test_an_error_of_our_own_shows_no_text(ai, summary, ken, monkeypatch, whole_log, place, code, calls):
    """research.md §11: 503, only the short code, and nothing from the handler for unexpected errors."""
    from app.services import ai_limit

    monkeypatch.setattr(place, _raise_marker)
    response = summary()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert len(ai.received) == calls
    assert len(ai_limit._calls.get(ken.id, [])) == calls
    (line,) = _the_log_line(whole_log)
    assert f"ai_failed={code} " in line
    assert not [text for text in whole_log if "Unexpected error" in text or "Traceback" in text]
    assert leaks(whole_log) == []


@pytest.mark.parametrize(
    "prepare",
    [
        lambda ai, patch: ai.use_key(""),
        lambda ai, patch: _set(ai, error=RuntimeError(MARKER)),
        lambda ai, patch: _set(ai, answer=MARKER),
        *(lambda ai, patch, place=place: patch.setattr(place, _raise_marker) for place, _, _ in OUR_STEPS.values()),
    ],
    ids=["no key", "error of the AI", "bad answer", *OUR_STEPS],
)
def test_the_503_has_no_cause_and_no_context(ai, db, ken, deal, monkeypatch, prepare):
    """So nothing that prints it can print the error behind it."""
    from app.errors import AppError
    from app.schemas.ai import VisitSummaryRequest
    from app.services import ai_service

    request = VisitSummaryRequest(opportunity_id=deal.id, language="en")
    prepare(ai, monkeypatch)
    with pytest.raises(AppError) as info:
        ai_service.visit_summary(db, ken, request)
    assert (info.value.status, info.value.code) == (503, "ai_failed")
    assert info.value.__cause__ is None and info.value.__context__ is None
    assert MARKER not in repr(info.value.args)


def test_the_21st_call(ai, summary, ken):
    """US5-6, US5-9: failed calls count too. The 21st is not sent."""
    ai.error = status_error(529)
    assert [summary().status_code for _ in range(10)] == [503] * 10
    ai.error = None
    assert [summary().status_code for _ in range(10)] == [200] * 10
    response = summary()
    assert (response.status_code, response.json()) == (429, TOO_OFTEN)
    assert len(ai.received) == 20


def test_5_requests_at_the_same_moment_with_1_left(ai, summary, ken, at_once):
    """US5-7."""
    from app.services import ai_limit

    for _ in range(19):
        ai_limit.reserve(ken.id)
    results = at_once([lambda: summary().status_code] * 5)
    assert sorted(results) == [200, 429, 429, 429, 429]
    assert len(ai.received) == 1


def test_the_order_of_the_errors(client, ai, auth_header, ken, deal):
    """Each step has everything wrong that comes after it. Nothing is ever sent."""
    from app.services import ai_limit

    for _ in range(20):
        ai_limit.reserve(ken.id)
    ai.use_key("")
    headers = auth_header(ken)
    hidden = 2_000_000_000

    def status(body, headers=headers):
        return client.post(PATH, json=body, headers=headers).status_code

    good = {"opportunity_id": deal.id, "language": "en"}
    assert status({"opportunity_id": hidden, "language": "xx"}, headers={}) == 401
    assert status({"opportunity_id": hidden, "language": "xx"}) == 422
    with pytest.MonkeyPatch.context() as patch:
        from app import permissions

        real = permissions.can
        patch.setattr(
            permissions, "can", lambda user, action, kind, record=None:
            kind != "opportunity" and real(user, action, kind, record)
        )  # fmt: skip
        assert status({**good, "opportunity_id": hidden}) == 404
        assert status(good) == 403
    assert status(good) == 503  # no key, before the used-up limit
    ai.use_key("invented")
    assert status(good) == 429
    assert ai.received == []


def test_a_wrong_input_is_not_in_the_log(client, ai, auth_header, ken, whole_log):
    response = client.post(PATH, json={"opportunity_id": MARKER, "language": MARKER}, headers=auth_header(ken))
    assert response.status_code == 422 and MARKER not in response.text
    assert leaks(whole_log) == []


# ---------------------------------------------------------------------------
# The same for an Account (US3)


@pytest.fixture
def account_summary(client, auth_header, ken, deal, make_activity, db):
    """account_summary() -> the response of 58 for the Account of Ken's Opportunity, with a marker word in every
    text."""
    from app.models import Account

    account = db.get(Account, deal.account_id)
    make_activity(ken, account=account, text=f"Text {MARKER}", next_action=MARKER, due_date=date(2027, 1, 5))
    headers, body = auth_header(ken), {"account_id": account.id, "language": "en"}
    return lambda: client.post(PATH, json=body, headers=headers)


@pytest.mark.parametrize(("values", "code"), FAILURES.values(), ids=FAILURES)
def test_each_failure_for_an_account(client, ai, account_summary, auth_header, ken, whole_log, values, code):
    from app.services import ai_limit

    ai.use_key(f"key-{MARKER}")
    _set(ai, **values)
    response = account_summary()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert len(ai.received) == 1 and len(ai_limit._calls[ken.id]) == 1
    assert client.get("/api/me", headers=auth_header(ken)).status_code == 200
    (line,) = _the_log_line(whole_log)
    assert f"ai_failed={code} " in line
    assert leaks(whole_log) == []


@pytest.mark.parametrize(
    ("place", "code", "calls"),
    [
        *(step for name, step in OUR_STEPS.items() if name != "building the data"),
        ("app.services.ai_data.account_data", "data", 0),
    ],
)
def test_an_error_of_our_own_for_an_account(
    ai, account_summary, ken, monkeypatch, whole_log, place, code, calls
):
    from app.services import ai_limit

    monkeypatch.setattr(place, _raise_marker)
    response = account_summary()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert len(ai.received) == len(ai_limit._calls.get(ken.id, [])) == calls
    (line,) = _the_log_line(whole_log)
    assert f"ai_failed={code} " in line
    assert not [text for text in whole_log if "Unexpected error" in text or "Traceback" in text]
    assert leaks(whole_log) == []


def test_a_success_for_an_account_writes_nothing_down(ai, account_summary, whole_log):
    response = account_summary()
    assert response.status_code == 200 and MARKER in response.json()["open_next_actions"][0]["next_action"]
    assert _the_log_line(whole_log) == [] and leaks(whole_log) == []


def test_without_a_key_for_an_account(ai, account_summary):
    from app.services import ai_limit

    ai.use_key("")
    response = account_summary()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert ai.received == [] and ai_limit._calls == {}


def test_both_kinds_of_summary_count_together(ai, summary, account_summary):
    """FR-030."""
    assert [summary().status_code for _ in range(10)] == [200] * 10
    assert [account_summary().status_code for _ in range(10)] == [200] * 10
    for ask in (account_summary, summary):
        response = ask()
        assert (response.status_code, response.json()) == (429, TOO_OFTEN)
    assert len(ai.received) == 20


def test_the_order_of_the_errors_for_an_account(client, ai, auth_header, ken, deal):
    from app import permissions
    from app.services import ai_limit

    for _ in range(20):
        ai_limit.reserve(ken.id)
    ai.use_key("")
    headers, good, hidden = auth_header(ken), {"account_id": deal.account_id, "language": "en"}, 2_000_000_000

    def status(body, headers=headers):
        return client.post(PATH, json=body, headers=headers).status_code

    assert status({"account_id": hidden, "language": "xx"}, headers={}) == 401
    assert status({"account_id": hidden, "language": "xx"}) == 422
    with pytest.MonkeyPatch.context() as patch:
        real = permissions.can
        patch.setattr(
            permissions, "can", lambda user, action, kind, record=None:
            kind != "opportunity" and real(user, action, kind, record)
        )  # fmt: skip
        assert status({**good, "account_id": hidden}) == 404
        assert status(good) == 403
    assert status(good) == 503
    ai.use_key("invented")
    assert status(good) == 429
    assert ai.received == []


# ---------------------------------------------------------------------------
# The rough note, endpoint 59 (US4, US5)

NOTE_PATH = "/api/ai/rough-note"
NOTE_VALUES = {
    "type": "Visit",
    "activity_date": "2026-12-20",
    "text": f"Text {MARKER}",
    "next_action": f"Action {MARKER}",
    "due_date": "2027-01-08",
}


@pytest.fixture
def note(client, clock, auth_header, ken, deal):
    """note() -> the response of 59 for Ken's Opportunity, with a marker word in the note."""
    headers, body = auth_header(ken), {"opportunity_id": deal.id, "note": f"visited {MARKER}"}
    return lambda: client.post(NOTE_PATH, json=body, headers=headers)


# For a note, a missing or too long value is left out (test_ai_note.py). Only an answer of another form fails.
NOTE_FAILURES = {
    name: case for name, case in FAILURES.items() if case[1] != "bad_answer" or name == "no JSON"
} | {
    "a list": ({"answer": json.dumps([NOTE_VALUES])}, "bad_answer"),
    "null": ({"answer": "null"}, "bad_answer"),
    "a text": ({"answer": json.dumps(MARKER)}, "bad_answer"),
    "a number": ({"answer": "5"}, "bad_answer"),
    "an empty text": ({"answer": ""}, "bad_answer"),
    "cut JSON": ({"answer": json.dumps(NOTE_VALUES)[:-3]}, "bad_answer"),
    "no text at all": ({"content": []}, "bad_answer"),
}


@pytest.mark.parametrize(("values", "code"), NOTE_FAILURES.values(), ids=NOTE_FAILURES)
def test_each_failure_for_a_note(client, ai, note, auth_header, ken, whole_log, values, code):
    """US5-2, US5-9, US5-16."""
    from app.services import ai_limit

    ai.use_key(f"key-{MARKER}")
    _set(ai, **values)
    response = note()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert len(ai.received) == 1 and len(ai_limit._calls[ken.id]) == 1
    assert client.get("/api/me", headers=auth_header(ken)).status_code == 200
    (line,) = _the_log_line(whole_log)
    assert line.startswith("app.services.ai_service ") and f"ai_failed={code} " in line
    assert leaks(whole_log) == []


def test_a_slow_answer_for_a_note(ai, note, monkeypatch):
    monkeypatch.setattr(ai_client, "SECONDS", 0.3)
    ai.seconds = 60
    start = time.monotonic()
    response = note()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert time.monotonic() - start < 3


def test_a_success_for_a_note_writes_nothing_down(ai, note, whole_log):
    """US5-16: the marker word is in the note that was sent and in both texts of the answer."""
    ai.use_key(f"key-{MARKER}")
    ai.answer = NOTE_VALUES
    response = note()
    assert (response.status_code, response.json()) == (200, NOTE_VALUES)
    assert MARKER in ai.received[0].data
    assert _the_log_line(whole_log) == [] and leaks(whole_log) == []


@pytest.mark.parametrize("name", NOTE_VALUES)
@pytest.mark.parametrize(
    "value",
    [f"{MARKER} " * 1000, f"{MARKER} \ud83d", [MARKER], {MARKER: MARKER}],
    ids=["too long", "half of a character pair", "a list", "an object"],
)
def test_a_value_that_is_left_out_is_not_in_the_log(ai, note, whole_log, name, value):
    ai.answer = {**NOTE_VALUES, name: value}
    response = note()
    assert (response.status_code, response.json()) == (200, {**NOTE_VALUES, name: None})
    assert _the_log_line(whole_log) == [] and leaks(whole_log) == []


# As OUR_STEPS: (what is replaced, the code, sent and counted).
NOTE_STEPS = {
    "copying the values": ("app.clock.today_jst", "data", 0),
    "building the data": ("app.services.ai_data.note_data", "data", 0),
    "making its JSON": ("app.services.ai_service._data_as_json", "data", 0),
    "making the JSON of our answer": ("app.schemas.ai.RoughNoteValues.model_dump_json", "answer", 1),
}


@pytest.mark.parametrize(("place", "code", "calls"), NOTE_STEPS.values(), ids=NOTE_STEPS)
def test_an_error_of_our_own_for_a_note(ai, note, ken, monkeypatch, whole_log, place, code, calls):
    """research.md §11."""
    from app.services import ai_limit

    ai.answer = {**NOTE_VALUES, "activity_date": None}
    monkeypatch.setattr(place, _raise_marker)
    response = note()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert len(ai.received) == len(ai_limit._calls.get(ken.id, [])) == calls
    (line,) = _the_log_line(whole_log)
    assert f"ai_failed={code} " in line
    assert not [text for text in whole_log if "Unexpected error" in text or "Traceback" in text]
    assert leaks(whole_log) == []


@pytest.mark.parametrize(
    "prepare",
    [
        lambda ai, patch: ai.use_key(""),
        lambda ai, patch: _set(ai, error=RuntimeError(MARKER)),
        lambda ai, patch: _set(ai, answer=MARKER),
        *(lambda ai, patch, place=place: patch.setattr(place, _raise_marker) for place, _, _ in NOTE_STEPS.values()),
    ],
    ids=["no key", "error of the AI", "bad answer", *NOTE_STEPS],
)
def test_the_503_for_a_note_has_no_cause_and_no_context(ai, db, ken, deal, monkeypatch, prepare):
    from app.errors import AppError
    from app.schemas.ai import RoughNoteRequest
    from app.services import ai_service

    request = RoughNoteRequest(opportunity_id=deal.id, note=MARKER)
    prepare(ai, monkeypatch)
    with pytest.raises(AppError) as info:
        ai_service.rough_note(db, ken, request)
    assert (info.value.status, info.value.code) == (503, "ai_failed")
    assert info.value.__cause__ is None and info.value.__context__ is None
    assert MARKER not in repr(info.value.args)


@pytest.mark.parametrize("key", ["", "   ", "put-your-own-key-here"])
def test_a_note_without_a_key(ai, note, key):
    """US5-5."""
    from app.services import ai_limit

    ai.use_key(key)
    response = note()
    assert (response.status_code, response.json()) == (503, FAILED)
    assert ai.received == [] and ai_limit._calls == {}


def test_12_summaries_and_8_notes_count_together(ai, summary, note, client, auth_header, make_user, deal):
    """US5-6: the 21st of either kind is not sent, and another user still can."""
    assert [summary().status_code for _ in range(12)] == [200] * 12
    ai.error = status_error(529)
    assert [note().status_code for _ in range(3)] == [503] * 3
    ai.error = None
    assert [note().status_code for _ in range(5)] == [200] * 5
    for ask_again in (note, summary):
        response = ask_again()
        assert (response.status_code, response.json()) == (429, TOO_OFTEN)
    assert len(ai.received) == 20
    body = {"opportunity_id": deal.id, "note": "hello"}
    assert client.post(NOTE_PATH, json=body, headers=auth_header(make_user())).status_code == 200


def test_a_wrong_note_counts_nothing_and_is_not_in_the_log(client, ai, auth_header, ken, deal, whole_log):
    """US4-10."""
    from app.services import ai_limit

    for wrong in (f"{MARKER} " * 400, f"{MARKER} \ud83d", [MARKER], {"note": MARKER}, "  "):
        content = json.dumps({"opportunity_id": deal.id, "note": wrong})
        headers = auth_header(ken) | {"Content-Type": "application/json"}
        response = client.post(NOTE_PATH, content=content, headers=headers)
        assert response.status_code == 422 and MARKER not in response.text
    assert ai.received == [] and ai_limit._calls == {}
    assert leaks(whole_log) == []


@pytest.mark.parametrize("kind", ["opportunity", "account"])
def test_the_order_of_the_errors_for_a_note(client, ai, auth_header, make_user, ken, deal, kind):
    """contracts/api.md: each step has everything wrong that comes after it. Nothing is ever sent."""
    from app.services import ai_limit

    ceo = make_user(role="CEO")
    record_id = {"opportunity": deal.id, "account": deal.account_id}[kind]
    for user in (ken, ceo):
        for _ in range(20):
            ai_limit.reserve(user.id)
    ai.use_key("")

    def status(user, id_, text="hello"):
        headers = auth_header(user) if user else {}
        return client.post(NOTE_PATH, json={f"{kind}_id": id_, "note": text}, headers=headers).status_code

    assert status(None, 2_000_000_000, "") == 401
    assert status(ceo, 2_000_000_000, "") == 422
    assert status(ceo, 2_000_000_000) == 404
    assert status(ceo, record_id) == 403
    assert status(ken, record_id) == 503  # no key, before the used-up limit
    ai.use_key("invented")
    assert status(ken, record_id) == 429
    assert ai.received == []
