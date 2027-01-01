"""Does every text of the server have Japanese? (specs/015-japanese FR-009, FR-010, FR-019, SC-002, US5-1,
US5-2; research.md §7, contracts/texts.md.)

The server answers in English; the frontend shows the Japanese from frontend/src/i18n/ja.json. This test
compares that file with the CODE of backend/app, so a new message or a new word in a fixed list is found
without telling the test about it. The screens are checked by `npm run texts:check` in frontend.

What is compared:
- messages: every text in the code that looks like a sentence (`sentences`) -> "server" in ja.json;
- messages that errors.py passes on from Pydantic: a small app with one field of each kind is asked with wrong
  values (`pydantic_messages`) -> "server", or "technical" with the reason why no screen can cause it;
- fixed lists: the tuples of the models -> "lists", in both directions;
- field labels: the label inside "... must be at most N characters." -> "labels", in both directions;
- the words of "Who can do what": rights_overview() -> "lists", in both directions.
"""

import ast
import copy
import importlib
import inspect
import json
import pkgutil
import re
import types
import typing
from dataclasses import dataclass, replace
from pathlib import Path

import pytest
from fastapi import FastAPI, params
from fastapi.security import HTTPBearer
from fastapi.testclient import TestClient
from pydantic import BaseModel, create_model

import app.models
import app.routers
from app import permissions
from app.errors import register_error_handlers
from app.models import account, activity, lead, opportunity, user
from app.schemas.fields import length_message

APP = Path(app.models.__file__).parents[1]
JA_FILE = APP.parents[1] / "frontend" / "src" / "i18n" / "ja.json"

# ---------------------------------------------------------------------------
# Texts in the code that are not a message for a user: (file, text) -> reason. An entry that is no longer
# in the code fails.

SETTINGS = "stops the start of the server or of the setup command; read in the terminal"
PROGRAMMER = "an error for programmers: a wrong call in our own code, answered as a 500"
LOG = "a line of the server log"
SQL = "SQL or a part of a table"

NOT_A_MESSAGE = {
    ("main.py", "Tecnos CRM Cloud API"): "the title of the API documentation; the app name",
    ("main.py", "Tecnos CRM Cloud cannot start: {exc}"): SETTINGS,
    ("errors.py", "email address"): "looked for in a message of Pydantic, never sent",
    ("errors.py", "Unexpected error on %s %s"): LOG,
    ("services/attempt_limits.py", "Deleting expired attempt rows failed (%s); nothing was deleted."): LOG,
    ("models/base.py", "UTCDateTime needs a timezone-aware datetime (use clock.utcnow())."): PROGRAMMER,
    ("permissions.py", "Unknown kind of record: {kind}"): PROGRAMMER,
    ("permissions.py", "Unknown action: {action} for {object_type}"): PROGRAMMER,
    ("permissions.py", "Not the record of an Activity: {record}"): PROGRAMMER,
    ("services/activity_service.py", "Not the record of an Activity: {record}"): PROGRAMMER,
    ("models/account.py", "<Account id={self.id}>"): PROGRAMMER,
    ("models/activity.py", "<Activity id={self.id}>"): PROGRAMMER,
    ("models/contact.py", "<Contact id={self.id}>"): PROGRAMMER,
    ("models/lead.py", "<Lead id={self.id}>"): PROGRAMMER,
    ("models/opportunity.py", "<Opportunity id={self.id}>"): PROGRAMMER,
    ("models/user.py", "<User id={self.id}>"): PROGRAMMER,
    ("models/contact.py", "SET NULL"): SQL,
    ("models/lead.py", "SET NULL"): SQL,
    ("routers/health.py", "SELECT 1"): SQL,
    ("models/user.py", "User | None"): "a type",
    ("schemas/fields.py", "[A-Za-z0-9 \\-]+"): "a pattern for the postal code",
    ("services/lead_service.py", "{first_name} {last_name}"): "a typed name",
}

# Whole files without a message for a screen.
NOT_A_SCREEN = {
    "config.py": SETTINGS,
    "seed.py": "the setup command stays English (FR-016)",
}

# The places for a number in the messages. tm in translate.js accepts only a number there, and one of the field
# labels in {label}. A new number is added here; a name or another text needs a change of tm first.
NUMBER_PLACES = {"max_len", "max_length", "minutes"}

# ---------------------------------------------------------------------------
# The fixed lists. The names of the groups are in contracts/texts.md.

LISTS = {
    "roles": user.ROLES,
    "industries": account.INDUSTRIES,
    "lead_stages": lead.STAGE_NAMES,
    "lead_sources": lead.SOURCES,
    "not_a_fit_reasons": lead.NOT_A_FIT_REASONS,
    "opportunity_stages": opportunity.STAGE_NAMES,
    "lost_reasons": opportunity.LOST_REASONS,
    "forecasts": opportunity.FORECASTS,
    "activity_types": activity.ACTIVITY_TYPES,
}

# Every other list in the models: (module, name) -> reason.
NO_LIST_OF_ITS_OWN = {
    ("lead", "STAGES"): "the same stages as STAGE_NAMES",
    ("lead", "OPEN_STAGES"): "a part of STAGE_NAMES",
    ("lead", "GROUPS"): "values of an address; the names of the groups are texts of the page",
    ("opportunity", "STAGES"): "the same stages as STAGE_NAMES",
    ("opportunity", "OPEN_STAGES"): "a part of STAGE_NAMES",
    ("opportunity", "CLOSED_STAGES"): "a part of STAGE_NAMES",
    ("opportunity", "PROBABILITY"): "the numbers of STAGE_NAMES",
    ("base", "NAMING_CONVENTION"): "names inside the database",
}


def fixed_lists_in(module) -> set[str]:
    """The names of all lists of the module that hold texts. `from ... import` counts only where the list
    was made: nothing in the models imports a list from another model."""
    return {
        name
        for name, value in vars(module).items()
        if name.isupper()
        and isinstance(value, tuple | list | set | frozenset | dict)
        and any(isinstance(part, str | tuple) for part in value)
    }


def unknown_lists(modules: dict) -> list[str]:
    known = {id(words) for words in LISTS.values()}
    return [
        f"{module_name}.{name}"
        for module_name, module in modules.items()
        for name in sorted(fixed_lists_in(module))
        if id(getattr(module, name)) not in known and (module_name, name) not in NO_LIST_OF_ITS_OWN
    ]


def rights_words() -> dict[str, set[str]]:
    rows = permissions.rights_overview()["rights"]
    return {
        "rights_records": {row["record"] for row in rows},
        "rights_actions": {row["action"] for row in rows},
        "rights_values": {value for row in rows for value in row["values"]},
    }


# ---------------------------------------------------------------------------
# Reading the code


def sentences(source: str) -> set[str]:
    """Every text in the code that looks like a sentence: it has a letter, and a space inside or a full
    stop, colon or other mark at its end. Comments and docstrings are not collected. A text with values is
    one text, with the name of each value: "blocked for {minutes} minutes"."""
    tree = ast.parse(source)
    parts = set()  # docstrings, and the pieces of a text with values
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            parts.add(id(node.value))
        elif isinstance(node, ast.JoinedStr):
            parts.update(id(piece) for piece in node.values)
    found = set()
    for node in ast.walk(tree):
        if id(node) in parts:
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = node.value
        elif isinstance(node, ast.JoinedStr):
            text = "".join(
                piece.value if isinstance(piece, ast.Constant) else f"{{{ast.unparse(piece.value)}}}"
                for piece in node.values
            )
        else:
            continue
        if re.search(r"[^\W\d_]", text) and re.search(r"\S\s+\S|[.:!?…]$", text.strip()):
            found.add(text)
    return found


def label_calls(sources: list[str]) -> set[str]:
    """The labels in the calls that build the length message: of every function that has a parameter
    `label`, the text given for it. A label that is not a plain text cannot be read: ValueError."""
    trees = [ast.parse(source) for source in sources]
    position = {}  # function name -> the place of its parameter `label`
    for tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                names = [arg.arg for arg in node.args.args]
                if "label" in names:
                    position[node.name] = names.index("label")
    labels = set()
    for tree in trees:
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "attr", getattr(node.func, "id", None))
            if name not in position:
                continue
            given = [k.value for k in node.keywords if k.arg == "label"] or node.args[position[name] :][:1]
            if given and isinstance(given[0], ast.Name) and given[0].id == "label":
                continue  # passed on: the caller has the text
            if not (given and isinstance(given[0], ast.Constant) and isinstance(given[0].value, str)):
                raise ValueError(f"The label in line {node.lineno} ({name}) is not a plain text.")
            labels.add(given[0].value)
    return labels


# ---------------------------------------------------------------------------
# The messages of Pydantic

# The kinds of fields for which WRONG_VALUES causes every message that Pydantic has. For a new kind: look which
# messages it can cause, add the values for them, then add the kind.
KNOWN_KINDS = {"Any", "model", "str", "str MaxLen", "int", "bool", "bool Strict"}

# JSON. Each value is sent for every kind.
WRONG_VALUES = [
    *("null", "true", "2", "1.5", "NaN", "1e999", "[]", "{}"),
    *('""', '"x"', '"1.5"', r'"\ud83d"'),  # the last one: half of a character pair
    f'"{"a" * 5000}"',
    f'"{"9" * 5000}"',
]
BROKEN_JSON = '{"value": '


def is_model(kind) -> bool:
    return isinstance(kind, type) and issubclass(kind, BaseModel)


def kind_of(annotation, metadata) -> str:
    """The name of a kind of field: "str" for `str` and `str | None`, "str MaxLen" with a maximum length."""
    is_union = typing.get_origin(annotation) in (typing.Union, types.UnionType)
    parts = [p for p in typing.get_args(annotation) if p is not type(None)] if is_union else [annotation]
    if len(parts) > 1 or typing.get_origin(parts[0]) is not None:
        name = repr(annotation)
    elif is_model(parts[0]):
        name = "model"
    else:
        name = parts[0].__name__
    return " ".join([name, *sorted(type(rule).__name__ for rule in metadata)])


def kinds_of(functions) -> dict[str, tuple]:
    """Every kind of value that these endpoints read from a request, also through Depends and inside the
    request models: its name -> one example (annotation, metadata)."""
    kinds = {}

    def add(annotation, metadata):
        kinds.setdefault(kind_of(annotation, metadata), (annotation, metadata))
        for part in (annotation, *typing.get_args(annotation)):
            if is_model(part):
                for model_field in part.model_fields.values():
                    add(model_field.annotation, model_field.metadata)

    def read(function):
        if isinstance(function, HTTPBearer):
            return  # reads only the header with the token
        hints = typing.get_type_hints(function, include_extras=True)
        for name, parameter in inspect.signature(function).parameters.items():
            if isinstance(parameter.default, params.Depends):
                read(parameter.default.dependency)
            else:
                add(hints[name], getattr(parameter.default, "metadata", []))

    for function in functions:
        read(function)
    return kinds


def endpoints() -> list:
    """The functions of every endpoint, with the dependencies of its router."""
    routes = [
        route
        for info in pkgutil.iter_modules(app.routers.__path__)
        for route in importlib.import_module(f"app.routers.{info.name}").router.routes
    ]
    return [f for route in routes for f in (route.endpoint, *(d.dependency for d in route.dependencies))]


def sent_messages(kinds: dict[str, tuple]) -> set[str]:
    """What a client gets next to a field for wrong values, through the real error handlers. The small app
    has one body with one field of each kind, and one address with one value for each kind that is no body."""
    small_app = FastAPI()
    register_error_handlers(small_app)
    types_of = {
        f"field_{i}": typing.Annotated[annotation, *metadata] if metadata else annotation
        for i, (annotation, metadata) in enumerate(kinds.values())
    }
    Body = create_model("Body", **{name: (kind, ...) for name, kind in types_of.items()})

    def with_body(body: Body): ...

    def with_address(**values): ...

    in_address = {n: t for (n, t), kind in zip(types_of.items(), kinds, strict=True) if kind != "model"}
    with_address.__signature__ = inspect.Signature(
        [inspect.Parameter(n, inspect.Parameter.KEYWORD_ONLY, annotation=t) for n, t in in_address.items()]
    )
    small_app.post("/body")(with_body)
    small_app.get("/address")(with_address)

    messages = set()
    with TestClient(small_app) as client:

        def collect(response):
            if response.status_code != 200:
                messages.update(response.json()["error"]["fields"].values())

        def post(content):
            collect(client.post("/body", content=content, headers={"Content-Type": "application/json"}))

        post(BROKEN_JSON)
        for value in WRONG_VALUES:
            post(value)
            post("{" + ", ".join(f'"{name}": {value}' for name in types_of) + "}")
            text = value.strip('"')
            if "\\" not in text:
                collect(client.get("/address", params=dict.fromkeys(in_address, text)))
    return messages


def fits(message: str, text: str, labels: set[str]) -> bool:
    """Is this message the text with values in its places? The same rule as in translate.js: {label} is one
    of the labels, every other place is a number such as 15 or 1,000."""
    pattern = ""
    for i, part in enumerate(re.split(r"\{([^{}]*)\}", text)):
        if i % 2 == 0:
            pattern += re.escape(part)
        else:
            pattern += f"({'|'.join(map(re.escape, sorted(labels)))})" if part == "label" else "[0-9][0-9,]*"
    return re.fullmatch(pattern, message) is not None


def pydantic_messages(in_code: set[str], labels: set[str]) -> set[str]:
    """The messages a client can get that are not written in backend/app."""
    sent = sent_messages(kinds_of(endpoints()))
    return {message for message in sent if not any(fits(message, text, labels) for text in in_code)}


def _code() -> dict[str, str]:
    return {p.relative_to(APP).as_posix(): p.read_text("utf-8") for p in sorted(APP.rglob("*.py"))}


@dataclass
class Needed:
    """Every text that needs Japanese. `pydantic` is the part of `messages` that is not written in our code;
    only these may stay English, in "technical"."""

    messages: set[str]
    pydantic: set[str]
    lists: dict[str, set[str]]
    labels: set[str]
    rights: dict[str, set[str]]


def needed_texts() -> Needed:
    code = _code()
    lists = {group: set(words) for group, words in LISTS.items()}
    labels = label_calls(list(code.values()))
    rights = rights_words()
    words = set().union(labels, *lists.values(), *rights.values())
    messages = {
        text
        for name, source in code.items()
        if name not in NOT_A_SCREEN
        for text in sentences(source)
        if (name, text) not in NOT_A_MESSAGE and text not in words
    }
    pydantic = pydantic_messages(messages, labels)
    return Needed(messages | pydantic, pydantic, lists, labels, rights)


# ---------------------------------------------------------------------------
# The comparison


def shape(text: str) -> str:
    """The text with every {place} as {}: the name of a place may differ between code and ja.json."""
    return re.sub(r"\{[^{}]*\}", "{}", text)


def unknown_places(text: str) -> list[str]:
    """The places of a message that are neither {label} nor a known number."""
    return [name for name in re.findall(r"\{([^{}]*)\}", text) if name not in NUMBER_PLACES | {"label"}]


def find_problems(ja: dict, needed: Needed) -> list[str]:
    """Every problem as one line that names the text. An empty Japanese text is a missing one."""
    problems = []
    technical = ja["technical"]

    def compare(what: str, words: set[str], japanese: dict, may_miss=()):
        translated = {shape(word) for word, text in japanese.items() if text}
        for word in sorted(words):
            if shape(word) not in translated and word not in may_miss:
                problems.append(f"{what}: no Japanese: {word}")
        shapes = {shape(word) for word in words}
        for word in japanese:
            if shape(word) not in shapes:
                problems.append(f"{what}: in ja.json, but not in the code: {word}")

    compare("message", needed.messages, ja["server"], needed.pydantic & set(technical))
    for message in sorted(needed.messages | set(ja["server"])):
        for place in unknown_places(message):
            problems.append(
                f"message: tm accepts only numbers and labels, and {{{place}}} is not in NUMBER_PLACES: {message}"
            )
    for message, reason in technical.items():
        if message not in needed.pydantic:
            problems.append(f"technical: not a message of Pydantic for our fields: {message}")
        if not (isinstance(reason, str) and reason.strip()):
            problems.append(f"technical: no reason: {message}")
        if message in ja["server"]:
            problems.append(f"technical: also in \"server\": {message}")
    compare("label", needed.labels, ja["labels"])
    for part, groups in (("list", needed.lists), ("rights", needed.rights)):
        for group, words in groups.items():
            compare(f"{part} {group}", words, ja["lists"].get(group, {}))
    for group in ja["lists"]:
        if group not in needed.lists and group not in needed.rights:
            problems.append(f"list: in ja.json, but there is no such group: {group}")
    return problems


# ---------------------------------------------------------------------------
# Tests


@pytest.fixture(scope="module")
def needed() -> Needed:
    return needed_texts()


@pytest.fixture
def complete(needed) -> dict:
    """A ja.json in which every text has Japanese."""
    lists = {**needed.lists, **needed.rights}
    return {
        "server": dict.fromkeys(needed.messages, "あ"),
        "labels": dict.fromkeys(needed.labels, "あ"),
        "lists": {group: dict.fromkeys(words, "あ") for group, words in lists.items()},
        "technical": {},
    }


def test_every_text_of_the_server_has_japanese(needed):
    """US5-1: the real file."""
    ja = json.loads(JA_FILE.read_text("utf-8"))
    assert find_problems(ja, needed) == []


def test_the_code_was_really_read(needed):
    """Guards the collecting itself: one message of each kind, and the size of each part."""
    assert {
        "Please log in.",  # a tuple in errors.py
        "This Account may already exist:",  # ends with a colon
        "Choose an owner from the list.",  # in a service
        "{label} must be at most {max_len} characters.",
        "Too many failed attempts. Login is blocked for {minutes} minutes; please try again later.",
    } <= needed.messages
    assert len(needed.labels) == 18
    assert sum(len(words) for words in needed.lists.values()) == 50


@pytest.mark.parametrize("part", ["server", "labels", "lists"])
def test_each_text_taken_away_is_named(part, complete, needed):
    """US5-2, SC-002: in memory, one after the other; exactly that text is named. An empty text counts as
    taken away."""
    assert find_problems(complete, needed) == []
    groups = complete["lists"] if part == "lists" else {part: complete[part]}
    tried = 0
    for group, entries in groups.items():
        for text in list(entries):
            for change in (lambda e, t: e.pop(t), lambda e, t: e.update({t: ""})):
                changed = copy.deepcopy(complete)
                change(changed["lists"][group] if part == "lists" else changed[part], text)
                (problem,) = find_problems(changed, needed)
                assert problem.endswith(f"no Japanese: {text}")
                assert part != "lists" or group in problem
                tried += 1
    assert tried > 0


def test_a_text_that_is_not_in_the_code_is_named(complete, needed):
    """The other direction: an old message, an old word, an unknown group."""
    complete["server"]["This was removed."] = "あ"
    complete["labels"]["Fax"] = "あ"
    complete["lists"]["roles"]["Guest"] = "あ"
    complete["lists"]["colours"] = {"Red": "あ"}
    assert find_problems(complete, needed) == [
        "message: in ja.json, but not in the code: This was removed.",
        "label: in ja.json, but not in the code: Fax",
        "list roles: in ja.json, but not in the code: Guest",
        "list: in ja.json, but there is no such group: colours",
    ]


def test_a_technical_message_needs_a_reason(complete, needed):
    """US5-5, US5-6: without Japanese it passes with a reason; taken out of the list, or without a reason, it is
    named. So is an entry that Pydantic does not send for our fields, also a message of our own code."""
    message = "Input should be a valid integer"
    del complete["server"][message]
    assert find_problems(complete, needed) == [f"message: no Japanese: {message}"]
    complete["technical"][message] = "a reason"
    assert find_problems(complete, needed) == []
    for no_reason in ("", " ", None):
        complete["technical"][message] = no_reason
        assert find_problems(complete, needed) == [f"technical: no reason: {message}"]
    complete["technical"][message] = "a reason"

    own = "Please log in."
    del complete["server"][own]
    complete["technical"] |= {own: "a reason", "Input should be a valid colour": "a reason"}
    assert find_problems(complete, needed) == [
        f"message: no Japanese: {own}",
        f"technical: not a message of Pydantic for our fields: {own}",
        "technical: not a message of Pydantic for our fields: Input should be a valid colour",
    ]


def test_a_technical_message_has_no_japanese(complete, needed):
    message = "Input should be a valid integer"
    complete["technical"][message] = "a reason"
    assert find_problems(complete, needed) == [f'technical: also in "server": {message}']


def test_the_messages_of_pydantic(needed):
    """They come from Pydantic itself. The two that a screen can cause: a login email that is too long fits the
    text in schemas/auth.py; the one for half of a character pair is not written in our code."""
    sent = sent_messages(kinds_of(endpoints()))
    too_long = "String should have at most 254 characters"
    assert too_long in sent and too_long not in needed.messages
    assert fits(too_long, "String should have at most {max_length} characters", needed.labels)
    assert {
        "Input should be a valid string, unable to parse raw data as a unicode string",
        "Input should be a valid integer",
        "Input should be a valid boolean",
    } <= needed.pydantic


def test_every_kind_of_field_is_known():
    """A new kind of field may have messages that WRONG_VALUES does not cause: look at it, then add it."""

    class Changed(BaseModel):
        colours: list[str]
        size: float | None = None

    def changed(body: Changed, account_id: int): ...

    assert set(kinds_of(endpoints())) == KNOWN_KINDS
    assert set(kinds_of([changed])) - KNOWN_KINDS == {"list[str]", "float"}


def test_the_values_in_a_message(needed):
    """The number and the label of the length message, and the number of a blocked login. The numbers come from
    the message, so every setting is right."""
    length = "{label} must be at most {max_len} characters."
    for label in needed.labels:
        for number in (40, 1000):
            assert fits(length_message(label, number), length, needed.labels)
    assert length_message("Note", 1000) == "Note must be at most 1,000 characters."
    assert not fits(length_message("Fax", 40), length, needed.labels)
    assert fits("Blocked for 7 minutes.", "Blocked for {minutes} minutes.", needed.labels)
    assert not fits("Blocked for ever minutes.", "Blocked for {minutes} minutes.", needed.labels)
    assert not fits("Blocked for 7 minutes. More.", "Blocked for {minutes} minutes.", needed.labels)


def test_a_message_has_only_numbers_and_labels_in_it(complete, needed):
    """A place for something else, such as a name, never fits in tm. So it fails, also with Japanese in ja.json."""
    message = "{name} is already used."
    changed = replace(needed, messages=needed.messages | {message})
    complete["server"][message] = "{name}はすでに使われています。"
    (problem,) = find_problems(complete, changed)
    assert message in problem and "{name}" in problem and "tm accepts only numbers and labels" in problem


def test_the_places_for_numbers_are_accepted(complete, needed):
    message = "{label} needs {minutes} minutes and {max_len} characters."
    changed = replace(needed, messages=needed.messages | {message})
    complete["server"][message] = "あ"
    assert find_problems(complete, changed) == []


def test_every_place_for_a_number_is_still_in_the_code(needed):
    used = {name for text in needed.messages for name in re.findall(r"\{([^{}]*)\}", text)}
    assert used == NUMBER_PLACES | {"label"}


def test_a_new_message_is_collected():
    """What counts as a message, on a small piece of code."""
    source = '''
"""A docstring. Not a message."""
# A comment. Not a message.
CODE = "not_found"
PLAIN = ("x", "This is new.")
SHORT = "Required."
def f(n, name):
    """Another docstring."""
    raise ValueError(f"Wait for {n:,} minutes. {name or 'No name yet'}")
'''
    assert sentences(source) == {
        "This is new.",
        "Required.",
        "Wait for {n} minutes. {name or 'No name yet'}",
        "No name yet",
    }


def test_the_labels_are_read_from_the_calls():
    source = 'def check(value, label): ...\ncheck(v, "Phone")\ncheck(v, label="Fax")\ncheck(v, label)\n'
    assert label_calls([source]) == {"Phone", "Fax"}
    with pytest.raises(ValueError, match="not a plain text"):
        label_calls([source + 'check(v, "a" + b)\n'])


def test_every_fixed_list_of_the_models_is_known():
    """A new fixed list must be added to LISTS (and to contracts/texts.md), or named with a reason."""
    modules = {
        info.name: importlib.import_module(f"app.models.{info.name}")
        for info in pkgutil.iter_modules(app.models.__path__)
    }
    assert unknown_lists(modules) == []
    for module_name, name in NO_LIST_OF_ITS_OWN:
        assert name in fixed_lists_in(modules[module_name]), f"{module_name}.{name} is gone"

    class NewModel:
        COLOURS = ("Red", "Blue")

    assert unknown_lists({"new": NewModel}) == ["new.COLOURS"]


def test_every_exception_is_still_in_the_code():
    code = _code()
    gone = [f"{name}: {text}" for name, text in NOT_A_MESSAGE if text not in sentences(code[name])]
    assert gone == []
    assert set(NOT_A_SCREEN) <= set(code)
    assert all([*NOT_A_MESSAGE.values(), *NOT_A_SCREEN.values(), *NO_LIST_OF_ITS_OWN.values()])
