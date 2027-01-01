"""The demo data (specs/010-demo-data: FR-001, FR-006, FR-009 to FR-023; data-model.md, research.md R6 to R8).

On the test database, with replace_all of the command. The expected values are written by hand from
data-model.md, never read from demo/records.py.
"""

from collections import Counter
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app import permissions
from app.models import (
    Account,
    Activity,
    AppLock,
    Contact,
    Lead,
    LoginAttempt,
    Opportunity,
    PasswordChangeAttempt,
    User,
)
from app.schemas import fields
from app.schemas.account import AccountCreate
from app.schemas.activity import ActivityCreate
from app.schemas.contact import ContactCreate
from app.schemas.lead import LeadCreate, LeadNotAFit
from app.schemas.opportunity import OpportunityCreate, OpportunityLost
from app.schemas.user import UserCreate
from app.services import duplicates
from app.services.activity_service import _check_next_action
from app.services.expected_revenue_service import get_expected_revenue
from demo import notes, records
from demo.fill import replace_all
from demo.target import Refused

JST = timezone(timedelta(hours=9))
NORMAL_DAY = datetime(2027, 1, 15, 10, 0, tzinfo=JST)
FIRST_DAY = datetime(2027, 3, 1, 0, 5, tzinfo=JST)
LAST_DAY = datetime(2026, 12, 31, 10, 0, tzinfo=JST)
HASH = "h" * 60
ALL_KINDS = (User, Account, Contact, Opportunity, Lead, Activity)
OPEN = ("New", "Discovery", "Proposal", "Negotiation")
SALES_REPS = ("ken", "rin", "taro", "nao")

NUMBERS = {
    "users": 8,
    "accounts": 20,
    "contacts": 30,
    "opportunities": 40,
    "leads": 20,
    "activities": 118,
}

# data-model.md, section 2: email name -> full name, role, manager.
USERS = {
    "aiko": ("青木 愛子", "Administrator", None),
    "sato": ("佐藤 正隆", "CEO", None),
    "mari": ("中村 真理", "Sales Manager", None),
    "jun": ("小林 淳", "Sales Manager", None),
    "ken": ("高橋 健", "Sales Rep", "mari"),
    "rin": ("山本 凛", "Sales Rep", "mari"),
    "taro": ("伊藤 太郎", "Sales Rep", "jun"),
    "nao": ("渡辺 奈央", "Sales Rep", "jun"),
}

# The first table: Accounts, Contacts, Opportunities, Leads, Activities on own records, Activities seen.
OWNERS = {
    "ken": (7, 13, 16, 6, 73, 73),
    "rin": (4, 5, 8, 4, 14, 14),
    "mari": (1, 1, 2, 1, 5, 92),
    "taro": (4, 6, 7, 5, 13, 13),
    "nao": (3, 4, 5, 4, 9, 9),
    "jun": (1, 1, 2, 0, 4, 26),
    "sato": (0, 0, 0, 0, 0, 118),
    "aiko": (0, 0, 0, 0, 0, 118),
}

ACCOUNTS = {
    "A01": "霧坂精工株式会社",
    "A02": "株式会社ひばり野フーズ",
    "A05": "藤波原建工株式会社",
    "A07": "白樺台電子株式会社",
    "A11": "花籠橋リテール株式会社",
    "A12": "株式会社暁橋ホールディングス",
    "A16": "株式会社つむぎ丘不動産",
    "A17": "風見原農産株式会社",
}

# Section 5.
OPPORTUNITIES = {
    "O01": "生産管理システムの刷新",
    "O02": "店舗在庫クラウドの導入",
    "O03": "配送管理システムの導入",
    "O04": "電子カルテ連携基盤の構築",
    "O05": "現場写真管理アプリ",
    "O06": "書店向けPOSの更新",
    "O07": "検査データ管理システム",
    "O08": "倉庫の入退室管理",
    "O09": "年間保守契約の更新",
    "O10": "受発注システムの導入",
    "O11": "勤怠管理クラウドの導入",
    "O12": "会計システムの入れ替え",
    "O13": "全社基幹システムの構想",
    "O14": "分院展開のネットワーク整備",
    "O15": "情報セキュリティ診断",
    "O16": "棚卸し用ハンディ端末",
    "O17": "調剤在庫システムの導入",
    "O18": "運行管理アプリの導入",
    "O19": "学習動画の配信基盤",
    "O20": "会員アプリの開発",
    "O21": "工場向け安全教育プログラム",
    "O22": "服薬指導タブレットの導入",
    "O23": "車両点検の電子化",
    "O24": "教室予約システム",
    "O25": "グループ会計の統合",
    "O26": "経費精算クラウドの導入",
    "O27": "設備保全システムの導入",
    "O28": "開発環境のクラウド移行",
    "O29": "審査業務の電子化",
    "O30": "物件情報ポータルの構築",
    "O31": "部品表管理ツールの導入",
    "O32": "社内チャットの導入",
    "O33": "帳票の電子保管サービス",
    "O34": "選果ラインの管理システム",
    "O35": "Web入稿システムの導入",
    "O36": "予約受付システムの導入",
    "O37": "出荷ラベル発行の自動化",
    "O38": "工場見学の予約サイト",
    "O39": "電力監視システムの構築",
    "O40": "蓄電池の遠隔監視",
}

# Section 10: Overdue, this month, month + 1 to month + 5; after the last month; without an amount.
CHART = {
    "ken": ([5_850_000, 14_600_000, 12_000_000, 4_800_000, 7_500_000, 3_280_000, 1_500_000], 1, 1),
    "mari": ([8_450_000, 22_100_000, 14_700_000, 5_200_000, 8_000_000, 12_280_000, 1_500_000], 1, 2),
    "sato": (
        [9_750_000, 31_975_000, 21_450_000, 15_450_000, 8_000_000, 12_830_000, 16_500_000],
        2,
        2,
    ),
}
CHART["aiko"] = CHART["sato"]


def jst_day(moment: datetime) -> date:
    return moment.astimezone(JST).date()


def rows(db, model, *options):
    return list(db.scalars(select(model).options(*options).order_by(model.id)))


def users_by_name(db) -> dict[str, User]:
    return {user.email.split("@")[0]: user for user in rows(db, User)}


def opportunities(db) -> dict[str, Opportunity]:
    """By the number of data-model.md."""
    by_name = {record.name: record for record in rows(db, Opportunity, joinedload(Opportunity.owner))}
    return {number: by_name[name] for number, name in OPPORTUNITIES.items()}


def accounts(db) -> dict[str, Account]:
    by_name = {record.name: record for record in rows(db, Account)}
    return {number: by_name[name] for number, name in ACCOUNTS.items()}


def owner_name(record) -> str:
    return record.owner.email.split("@")[0]


@pytest.fixture(
    params=[NORMAL_DAY, FIRST_DAY, LAST_DAY], ids=["normal day", "first day 00:05", "last day"]
)
def day(request, db, clock):
    """The full demo data, made on one of the three days. Gives today."""
    clock.now = request.param
    assert replace_all(db, request.param, HASH) == NUMBERS
    return request.param.date()


@pytest.fixture
def filled(db, clock):
    """The full demo data of the normal day."""
    clock.now = NORMAL_DAY
    replace_all(db, NORMAL_DAY, HASH)
    return db


# ---------------------------------------------------------------------------
# Part 1: on three days


def test_users_numbers_and_owners(db, day):
    users = users_by_name(db)
    managers = {user.id: name for name, user in users.items()}
    found = {
        name: (user.full_name, user.role, managers.get(user.manager_id))
        for name, user in users.items()
    }
    assert found == USERS
    assert all(user.is_active and user.password_hash == HASH for user in users.values())
    assert {user.email for user in users.values()} == {f"{name}@example.com" for name in USERS}

    own_activities = Counter(
        (activity.account or activity.opportunity).owner_id for activity in rows(db, Activity)
    )
    for name, expected in OWNERS.items():
        user = users[name]
        owned = [
            db.scalar(select(func.count()).select_from(model).where(model.owner_id == user.id))
            for model in (Account, Contact, Opportunity, Lead)
        ]
        seen = permissions.visible_records(user, "activity", select(Activity.id))
        number_seen = len(db.scalars(seen).all())
        assert (*owned, own_activities[user.id], number_seen) == expected, name


def test_special_opportunities(db, day):
    found = opportunities(db)
    users = users_by_name(db)

    def numbers(condition):
        return {number for number, record in found.items() if condition(record)}

    def is_open(record):
        return record.stage in OPEN

    # FR-013
    overdue = numbers(lambda r: is_open(r) and r.expected_close_date < day)
    assert {number: owner_name(found[number]) for number in overdue} == {
        "O06": "ken",
        "O09": "ken",
        "O19": "rin",
        "O33": "taro",
    }
    team = (users["ken"].id, users["rin"].id, users["mari"].id)
    negotiation = numbers(lambda r: r.stage == "Negotiation" and r.owner_id in team)
    assert {number: int(found[number].amount) for number in negotiation} == {
        "O01": 12_000_000,
        "O17": 7_500_000,
        "O03": 6_400_000,
        "O09": 3_600_000,
        "O18": 3_600_000,
    }
    assert numbers(lambda r: r.amount is None) == {"O08", "O24"}
    assert (owner_name(found["O08"]), owner_name(found["O24"])) == ("ken", "rin")

    limit = day - timedelta(days=30)
    assert numbers(lambda r: r.stage == "Won" and r.closed_date >= limit) == {"O10", "O31"}
    assert numbers(lambda r: r.stage == "Lost" and r.closed_date >= limit) == {"O12", "O26"}
    assert numbers(lambda r: r.stage == "Won" and r.closed_date < limit) == {"O11", "O22", "O37"}
    assert numbers(lambda r: r.stage == "Lost" and r.closed_date < limit) == {"O23", "O32"}

    hidden = found["O21"]
    assert (owner_name(hidden), hidden.account_id) == ("rin", accounts(db)["A01"].id)
    assert owner_name(accounts(db)["A01"]) == "ken"
    visible = permissions.visible_records(users["rin"], "account", select(Account.id))
    assert hidden.account_id not in db.scalars(visible).all()

    # FR-014
    assert found["O02"].forecast == "By stage" and is_open(found["O02"])
    assert numbers(lambda r: r.forecast == "Commit") == {"O01", "O09", "O17", "O34"}
    assert numbers(lambda r: r.forecast == "Not counted") == {"O13", "O38"}
    assert all(found[number].amount > 0 for number in overdue)
    month_start = day.replace(day=1)
    won_now = numbers(lambda r: r.stage == "Won" and r.closed_date >= month_start)
    assert {number: owner_name(found[number]) for number in won_now} == {"O10": "ken", "O31": "taro"}

    # Each stage is there, and every Sales Rep has own open deals.
    assert {record.stage for record in found.values()} == {*OPEN, "Won", "Lost"}


def test_special_dates(db, day):
    """data-model.md, section 10, the last table."""
    dates = {
        date(2027, 1, 15): "2027-01-12 2027-01-09 2027-01-25 2027-01-27 2027-02-20 2027-06-10 2027-07-10",
        date(2027, 3, 1): "2027-03-01 2027-03-01 2027-03-11 2027-03-13 2027-04-20 2027-08-10 2027-09-10",
        date(2026, 12, 31): "2026-12-28 2026-12-25 2026-12-31 2026-12-31 2027-01-20 2027-05-10 2027-06-10",
    }[day]
    found = opportunities(db)
    made = [found["O10"].closed_date, found["O31"].closed_date]
    made += [found[number].expected_close_date for number in ("O03", "O28", "O01", "O15", "O40")]
    assert " ".join(str(value) for value in made) == dates


def test_histories_and_types(db, day):
    activities = rows(db, Activity)
    found = opportunities(db)
    number = Counter(activity.opportunity_id for activity in activities)
    assert [number[found[key].id] for key in ("O01", "O02", "O03", "O04")] == [7, 7, 6, 32]
    assert Counter(activity.type for activity in activities) == {
        "Call": 47,
        "Visit": 36,
        "Email": 24,
        "Note": 11,
    }
    logged = Counter(owner_name(activity) for activity in activities)
    assert logged == {"ken": 68, "rin": 13, "taro": 12, "mari": 11, "nao": 9, "jun": 5}


def test_follow_ups(db, day):
    names = {(Opportunity, record.id): key for key, record in opportunities(db).items()}
    names |= {(Account, record.id): key for key, record in accounts(db).items()}
    groups = {"today": {}, "overdue": {}, "later": {}, "done": {}}
    for activity in rows(db, Activity):
        if activity.next_action is None:
            assert activity.due_date is None and not activity.is_done
            continue
        record = activity.account or activity.opportunity
        days = (activity.due_date - day).days
        if activity.is_done:
            group = "done"
        else:
            group = "today" if days == 0 else "overdue" if days < 0 else "later"
        groups[group][names[type(record), record.id]] = (owner_name(record), days)

    assert groups == {
        "today": {"O01": ("ken", 0), "A02": ("ken", 0), "O17": ("rin", 0), "O28": ("taro", 0)},
        "overdue": {
            "O02": ("ken", -38),
            "O09": ("ken", -3),
            "A05": ("ken", -6),
            "O19": ("rin", -5),
        },
        "later": {
            "O03": ("ken", 3),
            "O04": ("ken", 6),
            "O25": ("mari", 7),
            "A12": ("mari", 10),
            "O27": ("taro", 4),
        },
        "done": {
            "O16": ("ken", -10),
            "A01": ("ken", -20),
            "O31": ("taro", -14),
            "O35": ("nao", -7),
            "A17": ("nao", -15),
        },
    }


def test_quiet_deals(db, day):
    last_activity = {}
    for activity in rows(db, Activity):
        key = activity.opportunity_id
        last_activity[key] = max(last_activity.get(key, activity.activity_date), activity.activity_date)
    quiet = {}
    for number, record in opportunities(db).items():
        changed = jst_day(record.updated_at)
        days = (day - max(changed, last_activity.get(record.id, changed))).days
        if record.stage in OPEN and days >= 14:
            quiet[number] = (owner_name(record), days)
    assert quiet == {
        "O05": ("ken", 30),
        "O06": ("ken", 22),
        "O07": ("ken", 18),
        "O08": ("ken", 15),
        "O33": ("taro", 20),
        "O38": ("nao", 24),
    }


def test_leads(db, day):
    leads = {lead.last_name: lead for lead in rows(db, Lead)}
    stages = {}
    for lead in leads.values():
        stages.setdefault(lead.stage, set()).add(lead.last_name)
    assert stages == {
        "New": {"坂口", "久保", "浜田", "安藤", "武田"},
        "Contacted": {"吉川", "川村", "大塚", "永井", "菅原"},
        "Qualified": {"石田", "桑原", "飯田"},
        "Converted": {"西村", "杉山", "福田"},
        "Not a fit": {"島田", "北川", "松尾", "中島"},
    }
    found_accounts, found = accounts(db), opportunities(db)
    for last_name, account, opportunity in (
        ("西村", "A07", "O07"),
        ("杉山", "A11", "O20"),
        ("福田", "A16", "O30"),
    ):
        lead = leads[last_name]
        contact = db.get(Contact, lead.converted_contact_id)
        assert (contact.last_name, contact.first_name) == (lead.last_name, lead.first_name)
        assert (contact.email, contact.phone, contact.job_title) == (
            lead.email,
            lead.phone,
            lead.job_title,
        )
        assert lead.converted_account_id == contact.account_id == found_accounts[account].id
        assert lead.converted_opportunity_id == found[opportunity].id
        assert lead.converted_by_id == lead.owner_id
        assert found[opportunity].description == lead.description
        made = (found_accounts[account], contact, found[opportunity])
        assert {lead.converted_at, lead.updated_at} == {record.created_at for record in made}


def test_the_chart(db, day):
    users = users_by_name(db)
    for name, (bars, after_last_month, without_amount) in CHART.items():
        chart = get_expected_revenue(db, users[name])
        assert [chart.overdue.total, *(month.total for month in chart.months)] == bars, name
        assert (chart.after_last_month, chart.without_amount) == (after_last_month, without_amount)
    for name in SALES_REPS:
        chart = get_expected_revenue(db, users[name])
        assert sum(month.total for month in chart.months) > 0, name


def test_dates_and_times(db, clock, day):
    now = clock.now
    account_created = {account.id: account.created_at for account in rows(db, Account)}
    for model in ALL_KINDS:
        for record in rows(db, model):
            assert record.created_at <= record.updated_at <= now, record
    for user in rows(db, User):
        assert user.created_at < min(account_created.values())
    for record in (*rows(db, Contact), *rows(db, Opportunity)):
        assert record.created_at >= account_created[record.account_id], record
    for record in rows(db, Opportunity):
        if record.closed_date is not None:
            assert jst_day(record.created_at) <= record.closed_date <= day
            assert record.expected_close_date == record.closed_date
            assert jst_day(record.updated_at) == record.closed_date
    for lead in rows(db, Lead):
        if lead.converted_at is not None:
            assert lead.created_at <= lead.converted_at <= now
    for activity in rows(db, Activity):
        assert (activity.account_id is None) != (activity.opportunity_id is None)
        record = activity.account or activity.opportunity
        assert jst_day(record.created_at) <= activity.activity_date <= day, activity.text
        assert jst_day(activity.created_at) == activity.activity_date


# ---------------------------------------------------------------------------
# Part 2: once each


def same_values(form, record, names) -> None:
    """The form would save exactly what is saved."""
    for name in names:
        assert getattr(form, name) == getattr(record, name), (record, name)


def test_field_rules(filled):
    db = filled
    for user in rows(db, User):
        form = UserCreate(
            full_name=user.full_name, email=user.email, password="long enough", role=user.role
        )
        same_values(form, user, ("full_name", "email", "role"))

    names = ("name", "industry", "phone", "website", "city", "country", "description")
    for account in rows(db, Account):
        same_values(AccountCreate(**{n: getattr(account, n) for n in names}), account, names)
        assert all(getattr(account, n) for n in names)

    names = ("first_name", "last_name", "email", "phone", "job_title", "account_id")
    for contact in rows(db, Contact):
        same_values(ContactCreate(**{n: getattr(contact, n) for n in names}), contact, names)
        assert all(getattr(contact, n) for n in names)

    names = ("first_name", "last_name", "company", "job_title", "email", "phone", "source", "description")
    for lead in rows(db, Lead):
        same_values(LeadCreate(**{n: getattr(lead, n) for n in names}), lead, names)
        assert all(getattr(lead, n) for n in names)
        closing = {n: getattr(lead, n) for n in ("not_a_fit_reason", "not_a_fit_note")}
        same_values(LeadNotAFit(**closing), lead, closing)
        assert fields.is_not_a_fit_reason(lead.not_a_fit_reason) == (lead.stage == "Not a fit")
        assert (lead.not_a_fit_note is not None) == (lead.not_a_fit_reason == "Other")

    names = ("name", "account_id", "forecast", "description")
    for deal in rows(db, Opportunity):
        form = OpportunityCreate(
            **{n: getattr(deal, n) for n in names},
            stage=deal.stage if deal.stage in OPEN else "New",
            amount=None if deal.amount is None else int(deal.amount),
            expected_close_date=deal.expected_close_date.isoformat(),
        )
        same_values(form, deal, (*names, "amount", "expected_close_date"))
        assert deal.description and deal.currency_code == "JPY"
        closing = {n: getattr(deal, n) for n in ("lost_reason", "lost_note")}
        same_values(OpportunityLost(**closing), deal, closing)
        assert fields.is_lost_reason(deal.lost_reason) == (deal.stage == "Lost")
        assert (deal.lost_note is not None) == (deal.lost_reason == "Other")
        assert (deal.closed_date is not None) == (deal.stage in ("Won", "Lost"))
        assert deal.stage != "Won" or deal.amount is not None

    names = ("account_id", "opportunity_id", "type", "text", "next_action")
    texts = []
    for activity in rows(db, Activity):
        form = ActivityCreate(
            **{n: getattr(activity, n) for n in names},
            activity_date=activity.activity_date.isoformat(),
            due_date=activity.due_date.isoformat() if activity.due_date else None,
        )
        same_values(form, activity, (*names, "activity_date", "due_date"))
        _check_next_action(activity.activity_date, activity.next_action, activity.due_date)
        texts.append(activity.text)
    assert len(set(texts)) == 118


def test_only_example_com(filled):
    for model in (User, Contact, Lead):
        for record in rows(filled, model):
            assert record.email.endswith("@example.com"), record
    for account in rows(filled, Account):
        assert account.website.startswith("https://example.com/")


def test_only_one_open_lead_matches(filled):
    db = filled
    users = users_by_name(db)
    for lead in rows(db, Lead, joinedload(Lead.owner)):
        if lead.stage not in ("New", "Contacted", "Qualified"):
            continue
        for user in (lead.owner, users["aiko"]):  # what the owner sees, and all records
            found_accounts = duplicates.account_matches(db, user, lead.company)
            person = {n: getattr(lead, n) for n in ("first_name", "last_name", "email")}
            account_id = found_accounts[0].id if found_accounts else None
            contacts = duplicates.contact_matches(db, user, **person, account_id=account_id)
            others = duplicates.lead_matches(db, user, **person, company=lead.company)
            assert [match.id for match in others] == [lead.id]
            if lead.last_name == "石田":
                assert lead.owner_id == users["ken"].id
                assert [match.name for match in found_accounts] == ["株式会社ひばり野フーズ"]
                assert [(c.last_name, c.first_name) for c in contacts] == [("石田", "美咲")]
                assert contacts[0].account.name == "株式会社ひばり野フーズ"
            else:
                assert (found_accounts, contacts) == ([], []), lead.last_name


def snapshot(db) -> list:
    """Every saved value except the ids. A link is shown by the place of its record in the list of its kind."""
    places = {}
    for model in ALL_KINDS:
        for place, record in enumerate(rows(db, model)):
            places[model.__tablename__, record.id] = place
    result = []
    for model in ALL_KINDS:
        for record in rows(db, model):
            values = {}
            for column in model.__table__.columns:
                value = getattr(record, column.name)
                if column.foreign_keys and value is not None:
                    (key,) = column.foreign_keys
                    value = places[key.column.table.name, value]
                if column.name != "id":
                    values[column.name] = value
            result.append((model.__tablename__, values))
    return result


def test_a_second_run_gives_the_same_records(filled):
    db = filled
    db.add(AppLock(name="user_changes"))
    db.commit()
    before = snapshot(db)

    # Changes by hand, and a blocked user.
    users = users_by_name(db)
    deal = opportunities(db)["O01"]
    deal.name, deal.owner_id = "changed", users["rin"].id
    users["ken"].password_hash = "x" * 60
    db.delete(rows(db, Activity)[0])
    db.add(Account(name="by hand", owner_id=users["ken"].id))
    attempt = {"failed_count": 5, "window_started_at": NORMAL_DAY, "blocked_until": NORMAL_DAY}
    db.add(LoginAttempt(email="ken@example.com", **attempt))
    db.add(PasswordChangeAttempt(user_id=users["ken"].id, **attempt))
    db.commit()
    assert snapshot(db) != before

    assert replace_all(db, NORMAL_DAY, HASH) == NUMBERS

    assert snapshot(db) == before
    assert db.scalars(select(AppLock.name)).all() == ["user_changes"]
    assert db.scalars(select(LoginAttempt.email)).all() == []
    assert db.scalars(select(PasswordChangeAttempt.user_id)).all() == []


def test_only_the_users_and_then_all(db, clock):
    clock.now = NORMAL_DAY
    only_users = dict.fromkeys(NUMBERS, 0) | {"users": 8}
    assert replace_all(db, NORMAL_DAY, HASH, users_only=True) == only_users
    assert [len(rows(db, model)) for model in ALL_KINDS] == [8, 0, 0, 0, 0, 0]
    assert set(users_by_name(db)) == set(USERS)

    assert replace_all(db, NORMAL_DAY, HASH) == NUMBERS
    assert [len(rows(db, model)) for model in ALL_KINDS] == [8, 20, 30, 40, 20, 118]


def test_an_owner_who_may_not_own_it(filled, monkeypatch):
    before = snapshot(filled)
    place = [row.number for row in records.OPPORTUNITIES].index("O12")
    changed = list(records.OPPORTUNITIES)
    changed[place] = changed[place]._replace(owner="Sato")
    monkeypatch.setattr(records, "OPPORTUNITIES", changed)

    with pytest.raises(Refused) as caught:
        replace_all(filled, NORMAL_DAY, HASH)

    assert str(caught.value) == (
        "The demo data is not right: O12, this user may not own it. The old data is still there."
    )
    assert snapshot(filled) == before


def test_an_error_in_the_middle(filled, monkeypatch):
    before = snapshot(filled)
    # The Activities come last: everything else was already sent to the database.
    monkeypatch.setattr(notes, "NOTES", {**notes.NOTES, "O40": {}})

    with pytest.raises(KeyError):
        replace_all(filled, NORMAL_DAY, HASH)
    assert snapshot(filled) == before
