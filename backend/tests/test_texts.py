"""Does every text of the server have Japanese? (specs/015-japanese FR-009, FR-010, FR-019, SC-002, US5-1,
US5-2; research.md §7, contracts/texts.md.)

The server answers in English; the frontend shows the Japanese from frontend/src/i18n/ja.json. This test
compares that file with the CODE of backend/app, so a new message or a new word in a fixed list is found
without telling the test about it. The screens are checked by `npm run texts:check` in frontend.

What is compared:
- messages: every text in the code that looks like a sentence (`sentences`) -> "server" in ja.json;
- fixed lists: the tuples of the models -> "lists", in both directions;
- field labels: the label inside "... must be at most N characters." -> "labels", in both directions;
- the words of "Who can do what": rights_overview() -> "lists", in both directions.

NOT_YET names what has no Japanese yet, in the same four parts. An entry that has Japanese must leave it, so
it only gets shorter; phase 5 deletes it.
"""

import ast
import copy
import importlib
import json
import pkgutil
import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest

import app.models
from app import permissions
from app.models import account, activity, lead, opportunity, user

APP = Path(app.models.__file__).parents[1]
JA_FILE = APP.parents[1] / "frontend" / "src" / "i18n" / "ja.json"

# ---------------------------------------------------------------------------
# What has no Japanese yet


@dataclass
class NotYet:
    messages: set[str] = field(default_factory=set)
    lists: set[str] = field(default_factory=set)  # names of groups
    labels: set[str] = field(default_factory=set)
    rights: set[str] = field(default_factory=set)  # names of groups


NOT_YET = NotYet(
    messages={
        "A Won Opportunity must have an amount.",
        "Account name is required.",
        "Administrators cannot remove their own access.",
        "Amount must be a whole number of yen, 0 or more.",
        "Amount must be at most 999,999,999,999 yen.",
        "At least one active administrator must remain.",
        "Choose All or My Opportunities.",
        "Choose a Contact from the list.",
        "Choose a Contact.",
        "Choose a group from the list.",
        "Choose a lost reason.",
        "Choose a reason.",
        "Choose a role.",
        "Choose a source from the list.",
        "Choose a stage from the list.",
        "Choose a type from the list.",
        "Choose an Account from the list.",
        "Choose an Account.",
        "Choose an active Sales Manager as manager.",
        "Choose an industry from the list.",
        "Choose an open stage.",
        "Choose an owner from the list.",
        "Choose one Account or one Opportunity.",
        "Company is required.",
        "Current password is incorrect.",
        "Date cannot be in the future.",
        "Date is required.",
        "Due date cannot be before the date of the Activity.",
        "Email or password is incorrect.",
        "Enter a due date for the next action.",
        "Enter a valid date.",
        "Enter a valid email address.",
        "Enter a web address starting with http:// or https://.",
        "Enter an amount before marking this Opportunity as Won.",
        "Enter an email or a phone number.",
        "Enter the next action.",
        "Expected close date is required.",
        "Full name must be 1 to 100 characters.",
        "JPY is the only currency available.",
        "Last name is required.",
        "Only a Sales Rep has a manager.",
        "Opportunity name is required.",
        "Password must be at least 8 characters.",
        "Password must be at most 72 bytes (fewer if it has non-English characters).",
        "Phone may contain only digits, spaces and + - ( ).",
        "Please log in.",
        "Postal code may contain only letters, digits, spaces and hyphens.",
        "Reopen this Lead before converting it.",
        "Reopen this Opportunity before marking it as Lost.",
        "Reopen this Opportunity before marking it as Won.",
        "Some fields are not valid.",
        "Someone else changed these records at the same moment. Please try again.",
        "Something went wrong, please try again.",
        "String should have at most {max_length} characters",
        "Text is required.",
        "The requested item was not found.",
        "This Account has Opportunities. Delete them or move them to another Account first.",
        "This Account may already exist:",
        "This Activity has no next action.",
        "This Contact may already exist:",
        "This Lead has already been converted.",
        "This Lead has been converted and can no longer be changed.",
        "This Lead is already Not a fit.",
        "This Lead is already Not a fit. Reopen it to change its stage.",
        "This Lead is already open.",
        "This Lead may already exist:",
        "This Lead was reopened by someone else. Open it again to edit it.",
        "This Opportunity is already Lost.",
        "This Opportunity is already Won.",
        "This Opportunity is already closed. Reopen it to change its stage.",
        "This Opportunity is already open.",
        "This Opportunity was reopened by someone else. Open it again to edit it.",
        "This Sales Manager still has a team. Give the team another manager first.",
        "This email is already used by another user.",
        "This field cannot be empty.",
        "This field is required.",
        "This text contains a character that cannot be saved.",
        "Too many failed attempts. Login is blocked for {minutes} minutes; please try again later.",
        "Too many wrong attempts. Changing your password is blocked for {minutes} minutes; please try again later.",
        "Write a note to explain the reason.",
        "You do not have permission to do this.",
        "You have been logged out. Please log in again.",
        "Your session has expired. Please log in again.",
        "{label} must be at most {max_len} characters.",
    },
    lists={
        "roles",
        "industries",
        "lead_stages",
        "lead_sources",
        "not_a_fit_reasons",
        "opportunity_stages",
        "lost_reasons",
        "activity_types",
    },
    labels={
        "Account name",
        "City",
        "Company",
        "Country",
        "Description",
        "Email",
        "First name",
        "Job title",
        "Last name",
        "Next action",
        "Note",
        "Opportunity name",
        "Phone",
        "Postal code",
        "Prefecture/State",
        "Street",
        "Text",
        "Website",
    },
    rights={"rights_records", "rights_actions", "rights_values"},
)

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


def _code() -> dict[str, str]:
    return {p.relative_to(APP).as_posix(): p.read_text("utf-8") for p in sorted(APP.rglob("*.py"))}


@dataclass
class Needed:
    """Every text that needs Japanese."""

    messages: set[str]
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
    return Needed(messages, lists, labels, rights)


# ---------------------------------------------------------------------------
# The comparison


def shape(text: str) -> str:
    """The text with every {place} as {}: the name of a place may differ between code and ja.json."""
    return re.sub(r"\{[^{}]*\}", "{}", text)


def find_problems(ja: dict, needed: Needed, not_yet: NotYet) -> list[str]:
    """Every problem as one line that names the text. An empty Japanese text is a missing one."""
    problems = []

    def compare(what: str, words: set[str], japanese: dict, still_open: set[str]):
        translated = {shape(word) for word, text in japanese.items() if text}
        for word in sorted(words):
            if shape(word) in translated:
                if word in still_open:
                    problems.append(f"{what}: in NOT_YET, but it has Japanese: {word}")
            elif word not in still_open:
                problems.append(f"{what}: no Japanese: {word}")
        shapes = {shape(word) for word in words}
        for word in japanese:
            if shape(word) not in shapes:
                problems.append(f"{what}: in ja.json, but not in the code: {word}")
        for word in sorted(still_open - words):
            problems.append(f"{what}: in NOT_YET, but not in the code: {word}")

    compare("message", needed.messages, ja["server"], not_yet.messages)
    compare("label", needed.labels, ja["labels"], not_yet.labels)
    for part, groups, open_groups in (
        ("list", needed.lists, not_yet.lists),
        ("rights", needed.rights, not_yet.rights),
    ):
        for group, words in groups.items():
            still_open = words if group in open_groups else set()
            compare(f"{part} {group}", words, ja["lists"].get(group, {}), still_open)
        for group in sorted(open_groups - set(groups)):
            problems.append(f"{part}: in NOT_YET, but there is no such group: {group}")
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
    }


def test_every_text_of_the_server_has_japanese(needed):
    """US5-1: the real file. Without NOT_YET it would name every text that is still open."""
    ja = json.loads(JA_FILE.read_text("utf-8"))
    assert find_problems(ja, needed, NOT_YET) == []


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
    assert sum(len(words) for words in needed.lists.values()) == 47


@pytest.mark.parametrize("part", ["server", "labels", "lists"])
def test_each_text_taken_away_is_named(part, complete, needed):
    """US5-2, SC-002: in memory, one after the other; exactly that text is named. An empty text counts as
    taken away."""
    assert find_problems(complete, needed, NotYet()) == []
    groups = complete["lists"] if part == "lists" else {part: complete[part]}
    tried = 0
    for group, entries in groups.items():
        for text in list(entries):
            for change in (lambda e, t: e.pop(t), lambda e, t: e.update({t: ""})):
                changed = copy.deepcopy(complete)
                change(changed["lists"][group] if part == "lists" else changed[part], text)
                (problem,) = find_problems(changed, needed, NotYet())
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
    assert find_problems(complete, needed, NotYet()) == [
        "message: in ja.json, but not in the code: This was removed.",
        "label: in ja.json, but not in the code: Fax",
        "list roles: in ja.json, but not in the code: Guest",
        "list: in ja.json, but there is no such group: colours",
    ]


def test_not_yet_only_gets_shorter(complete, needed):
    """An open entry of each of the four parts passes without Japanese and fails with it. An entry that is
    not in the code fails too."""
    open_parts = {
        "messages": ("server", "Please log in."),
        "labels": ("labels", "Phone"),
        "lists": ("lists", "roles"),
        "rights": ("lists", "rights_values"),
    }
    for part, (section, entry) in open_parts.items():
        with_japanese = find_problems(complete, needed, NotYet(**{part: {entry}}))
        assert with_japanese and all("in NOT_YET, but it has Japanese" in p for p in with_japanese)
        without = copy.deepcopy(complete)
        del without[section][entry]
        assert find_problems(without, needed, NotYet(**{part: {entry}})) == []
        assert len(find_problems(complete, needed, NotYet(**{part: {"Nothing"}}))) == 1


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
