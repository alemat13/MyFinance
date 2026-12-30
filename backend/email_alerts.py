"""Email alerts on new transactions.

Each user can ask for a daily, weekly and/or monthly email listing the
transactions that reached MyFinance since the last alert of that frequency,
on the accounts they own (ownership > 0, the same visibility rule as the
user-scoped screens). "New" is `transactions.created_at`, the moment a row
was synced, imported or typed in, not its `date`: a bank reports a card
payment days after it was made, and an alert keyed on `date` would miss it.

Sending is plain SMTP (smtplib, no new dependency), so any transactional
email provider works; `SMTP_HOST`/`SMTP_PORT`/`SMTP_USERNAME`/`SMTP_PASSWORD`
say which, `ALERT_FROM_ADDRESS` is the sender.

Nothing runs on a timer of its own: alerts ride the bank sync, so an email
never goes out just before the transactions it should have listed arrive.
`POST /api/bank-sync/run-due` (Cloud Scheduler, 0h/6h/12h/18h Paris) calls
`run_quietly(db)` once its links have synced, and `due_frequencies()` decides
what that call sends: the daily alert once a day (the 6h sync), the weekly
one on Sunday evening (the 18h sync), the monthly one on the last day of the
month (the 18h sync). A sync started by hand calls `run_quietly(db,
manual=True)`, which also sends the daily alert of whoever has something new
since their last one, whatever the time.

Beyond their own accounts, an alert also lists what was shared with the user
(MYF-73): a row new in the window on an account they don't own that carries a
share for them, and any row whose split changed for them in the window (a
rule, a bulk edit or a hand edit, found in `transaction_history`), on any
account they own or that now carries a share for them. Those rows show under
their account marked "shared with you", with the user's share, never the
owner's account balance.

Pending transactions (MYF-83): the ones a synced bank first reported in the
window, still pending, on an account the user owns, are listed under their
account after its booked rows, greyed under a "Pending" heading. They are in
no balance or total, and they alone are enough for an email to go out. The
same row shows again, as a new transaction, in the alert after the bank
books it.
"""

import base64
import html
import json
import logging
import os
import re
import smtplib
import ssl
import struct
import zlib
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import exists, select
from sqlalchemy.orm import Session, joinedload, selectinload

import account_totals
import cache_service
import split_engine
from models import (
    Account,
    AccountUser,
    Category,
    EmailAlert,
    PendingTransaction,
    Transaction,
    TransactionHistory,
    TransactionSplit,
    User,
)

logger = logging.getLogger(__name__)

FREQUENCIES = ("daily", "weekly", "monthly")
# Alerts follow the household's own clock, in Paris whatever Cloud Run's UTC
# says. Each frequency falls due at a boundary: every day at DAILY_AT, every
# Sunday at PERIOD_END_AT, and the last day of every month at PERIOD_END_AT.
# Half an hour ahead of the 6h and 18h syncs that should send them, so a
# scheduler call landing a few seconds early still counts.
LOCAL_TZ = ZoneInfo("Europe/Paris")
DAILY_AT = time(5, 30)
PERIOD_END_AT = time(17, 30)
# Period a first alert covers, when that frequency has never been sent.
FIRST_WINDOW = {
    "daily": timedelta(days=1),
    "weekly": timedelta(days=7),
    "monthly": timedelta(days=31),
}
# An email lists at most this many rows (the most recent first) and counts
# the rest: an overwrite restore or a big import can make thousands of rows
# "new" at once, and nobody reads a 30 000-line email.
MAX_LISTED = 100

FREQUENCY_LABELS = {"daily": "Daily", "weekly": "Weekly", "monthly": "Monthly"}


class AlertConfigError(RuntimeError):
    """Raised when sending is attempted without SMTP configured."""


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def smtp_configured() -> bool:
    return bool(os.environ.get("SMTP_HOST"))


def from_address() -> str:
    return os.environ.get("ALERT_FROM_ADDRESS", "myfinance@olivex.fr")


def get_or_create(db: Session, user: User) -> EmailAlert:
    alert = db.get(EmailAlert, user.id)
    if alert is None:
        # Not added to the session: reading the settings of a user who never
        # opened the screen must not write anything.
        alert = EmailAlert(
            user_id=user.id,
            email=user.email,
            daily=False,
            weekly=False,
            monthly=False,
            sync_failures=False,
        )
    return alert


# ── Scheduling ────────────────────────────────────────────────────────


def _last_day_of_month(day: date) -> date:
    following = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
    return following - timedelta(days=1)


def last_boundary(frequency: str, now: datetime) -> datetime:
    """The latest moment at or before `now` (naive UTC) at which
    `frequency` fell due, as naive UTC."""
    local_now = now.replace(tzinfo=UTC).astimezone(LOCAL_TZ)
    today = local_now.date()

    def at(day: date, hour: time) -> datetime:
        return datetime.combine(day, hour, LOCAL_TZ)

    if frequency == "daily":
        boundary = at(today, DAILY_AT)
        if boundary > local_now:
            boundary = at(today - timedelta(days=1), DAILY_AT)
    elif frequency == "weekly":
        sunday = today - timedelta(days=(today.weekday() + 1) % 7)
        boundary = at(sunday, PERIOD_END_AT)
        if boundary > local_now:
            boundary = at(sunday - timedelta(days=7), PERIOD_END_AT)
    else:
        boundary = at(_last_day_of_month(today), PERIOD_END_AT)
        if boundary > local_now:
            boundary = at(
                _last_day_of_month(today.replace(day=1) - timedelta(days=1)), PERIOD_END_AT
            )
    return boundary.astimezone(UTC).replace(tzinfo=None)


def is_due(frequency: str, last_sent_at: datetime | None, now: datetime) -> bool:
    """Due when a boundary has passed since the last alert of that
    frequency. A sync that comes later (the scheduler was down) still sends
    it, once, covering everything since the last one."""
    return last_sent_at is None or last_sent_at < last_boundary(frequency, now)


def due_frequencies(alert: EmailAlert, now: datetime, manual: bool = False) -> list[str]:
    """`manual` (a sync started by hand) makes the daily alert due whatever
    the time: that is when the person wants to hear about what just came
    in. Weekly and monthly keep to their boundaries."""
    if not alert.email:
        return []
    return [
        f
        for f in FREQUENCIES
        if getattr(alert, f)
        and ((manual and f == "daily") or is_due(f, getattr(alert, f"last_{f}_sent_at"), now))
    ]


# ── Content ───────────────────────────────────────────────────────────


def _owned_accounts(db: Session, user_id: int) -> set[int]:
    return set(
        db.scalars(
            select(AccountUser.account_id).where(
                AccountUser.user_id == user_id, AccountUser.ownership_percentage > 0
            )
        )
    )


def _weight(snapshot: list[dict] | None, user_id: int) -> int:
    return next((s.get("weight") or 0 for s in snapshot or [] if s.get("user_id") == user_id), 0)


def resplit_transaction_ids(db: Session, user_id: int, start: datetime, end: datetime) -> set[int]:
    """Rows whose split weight for `user_id` changed in the window, from the
    history every split edit leaves (`changes["splits"]`, old and new). A
    change of source alone, the same weights, doesn't count."""
    rows = db.execute(
        select(TransactionHistory.transaction_id, TransactionHistory.changes).where(
            TransactionHistory.action == "updated",
            TransactionHistory.changed_at > start,
            TransactionHistory.changed_at <= end,
        )
    ).all()
    ids = set()
    for transaction_id, changes in rows:
        splits = (changes or {}).get("splits") if isinstance(changes, dict) else None
        if isinstance(splits, dict) and _weight(splits.get("old"), user_id) != _weight(
            splits.get("new"), user_id
        ):
            ids.add(transaction_id)
    return ids


def new_transactions(
    db: Session, user_id: int, start: datetime, end: datetime
) -> list[Transaction]:
    """What an alert over (start, end] lists: rows new on the user's own
    accounts, rows new elsewhere that carry a share for them, and rows whose
    split changed for them (see the module docstring)."""
    owned = _owned_accounts(db, user_id)
    has_share = exists().where(
        TransactionSplit.transaction_id == Transaction.id,
        TransactionSplit.user_id == user_id,
        TransactionSplit.share_amount != 0,
    )
    options = (
        joinedload(Transaction.account),
        joinedload(Transaction.category),
        selectinload(Transaction.splits),
    )
    created = db.scalars(
        select(Transaction)
        .options(*options)
        .where(
            Transaction.created_at > start,
            Transaction.created_at <= end,
            Transaction.account_id.in_(owned) | has_share,
        )
    ).all()
    seen = {t.id for t in created}
    resplit_ids = resplit_transaction_ids(db, user_id, start, end) - seen
    resplit = (
        db.scalars(
            select(Transaction)
            .options(*options)
            .where(
                Transaction.id.in_(resplit_ids),
                Transaction.account_id.in_(owned) | has_share,
            )
        ).all()
        if resplit_ids
        else []
    )
    return sorted([*created, *resplit], key=lambda t: (t.date, t.id), reverse=True)


@dataclass
class PendingItem:
    """A pending transaction as an email lists it: the user's own payee and
    category when they set one, else the bank's."""

    id: int
    account_id: int
    account: Account | None
    category: Category | None
    date: date
    payee: str
    amount: float
    memo: str | None


def new_pending(db: Session, user_id: int, start: datetime, end: datetime) -> list[PendingItem]:
    """Pending transactions first reported in (start, end], still pending,
    on the user's own accounts, most recent first."""
    owned = _owned_accounts(db, user_id)
    if not owned:
        return []
    rows = db.scalars(
        select(PendingTransaction).where(
            PendingTransaction.status == "pending",
            PendingTransaction.first_seen_at > start,
            PendingTransaction.first_seen_at <= end,
            PendingTransaction.account_id.in_(owned),
        )
    ).all()
    accounts = {
        a.id: a
        for a in db.scalars(select(Account).where(Account.id.in_({r.account_id for r in rows})))
    }
    # The user's payee/category, else what the model and rules suggest (MYF-88).
    category_of = {r.id: r.user_category_id or r.suggested_category_id for r in rows}
    category_ids = {c for c in category_of.values() if c is not None}
    categories = (
        {c.id: c for c in db.scalars(select(Category).where(Category.id.in_(category_ids)))}
        if category_ids
        else {}
    )
    items = [
        PendingItem(
            id=r.id,
            account_id=r.account_id,
            account=accounts.get(r.account_id),
            category=categories.get(category_of[r.id]) if category_of[r.id] is not None else None,
            date=r.date,
            payee=r.user_payee or r.suggested_payee or r.payee,
            amount=r.amount,
            memo=r.memo,
        )
        for r in rows
    ]
    return sorted(items, key=lambda p: (p.date, p.id), reverse=True)


def _money(amount: float, currency: str) -> str:
    sign = "-" if amount < 0 else "+" if amount > 0 else ""
    whole, cents = f"{abs(amount):,.2f}".split(".")
    return f"{sign}{whole.replace(',', ' ')},{cents} {'€' if currency == 'EUR' else currency}"


# Colours of the app (Tailwind): green-600/red-600 for amounts, as in the
# Transactions list; slate for text; utils/categoryColors.ts for categories.
CREDIT_COLOR = "#16a34a"
DEBIT_COLOR = "#dc2626"
UNCATEGORIZED_COLOR = "#94a3b8"
DEFAULT_CATEGORY_COLOR = "#64748b"
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_ICONS: dict | None = None


def _icon_masks() -> dict:
    """Alpha masks of the category icons, rasterised from the app's own
    lucide icons by frontend/scripts/build-email-icons.mjs: email clients
    don't render SVG, so each icon goes out as a small PNG."""
    global _ICONS
    if _ICONS is None:
        with open(Path(__file__).with_name("email_icons.json"), encoding="utf-8") as f:
            _ICONS = json.load(f)
    return _ICONS


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def icon_png(icon: str | None, color: str) -> bytes:
    """The category icon drawn in `color` on a transparent background, as a
    PNG (written by hand with zlib: no imaging library in the image)."""
    masks = _icon_masks()
    size = masks["size"]
    alpha = zlib.decompress(
        base64.b64decode(masks["icons"].get(icon or "") or masks["icons"][masks["default"]])
    )
    r, g, b = _rgb(color)
    raw = b"".join(
        b"\x00" + b"".join(bytes((r, g, b, a)) for a in alpha[y * size : (y + 1) * size])
        for y in range(size)
    )

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def _tint(color: str) -> str:
    """`color` at 15% over white: the background of the app's category
    badge (`${color}26`), flattened since email clients ignore #rrggbbaa."""
    return "#" + "".join(
        f"{round(c * 0x26 / 255 + 255 * (1 - 0x26 / 255)):02x}" for c in _rgb(color)
    )


def _category_style(t: Transaction | PendingItem) -> tuple[str, str | None, str]:
    """(name, icon, colour) as the app's CategoryBadge shows them."""
    if t.category is None:
        return "Uncategorized", None, UNCATEGORIZED_COLOR
    own = t.category.effective_color
    color = own if own and _HEX.match(own) else DEFAULT_CATEGORY_COLOR
    return t.category.name, t.category.icon, color


def _amount_color(amount: float) -> str:
    return CREDIT_COLOR if amount >= 0 else DEBIT_COLOR


def _by_account(
    rows: list[Transaction], pending: list[PendingItem] | None = None
) -> list[tuple[int | None, str, str, list[Transaction], list[PendingItem]]]:
    """(account id, account name, currency, rows, pending rows) per account,
    by account name, each keeping the rows' own order (most recent first)."""
    groups: dict[int | None, tuple[list[Transaction], list[PendingItem]]] = {}
    accounts: dict[int | None, Account | None] = {}
    for t in rows:
        groups.setdefault(t.account_id, ([], []))[0].append(t)
        accounts.setdefault(t.account_id, t.account)
    for p in pending or []:
        groups.setdefault(p.account_id, ([], []))[1].append(p)
        accounts.setdefault(p.account_id, p.account)
    out = [
        (
            aid,
            accounts[aid].name if accounts[aid] else "",
            accounts[aid].currency if accounts[aid] else "EUR",
            booked,
            waiting,
        )
        for aid, (booked, waiting) in groups.items()
    ]
    return sorted(out, key=lambda item: item[1].lower())


def account_balances(
    db: Session,
    rows: list[Transaction] | list[PendingItem],
    shared_accounts: set[int] = frozenset(),
) -> dict[int, float]:
    """Today's balance of every account `rows` touch, as the app shows it
    (offset + all its transactions, not only the new ones). Not for an
    account the user doesn't own: that balance is the owner's business."""
    totals = account_totals.get_transaction_totals(db)
    accounts = {
        t.account_id: t.account
        for t in rows
        if t.account is not None and t.account_id not in shared_accounts
    }
    return {
        aid: account_totals.account_balance(a, totals.get(aid, 0.0)) for aid, a in accounts.items()
    }


@dataclass
class AlertFigures:
    """The balances an email shows beside what it lists."""

    accounts: dict[int, float] = field(default_factory=dict)  # account id -> balance
    transactions: dict[int, float] = field(
        default_factory=dict
    )  # transaction id -> the user's balance
    overall: list[tuple[str, float]] = field(default_factory=list)  # (currency, net position)
    # Accounts among the rows that the user doesn't own: their rows are listed
    # because they carry a share for the user ("shared with you").
    shared_accounts: set[int] = field(default_factory=set)
    # Rows listed because their split changed for the user in the window,
    # not because they are new.
    resplit: set[int] = field(default_factory=set)


def transaction_balances(db: Session, user_id: int, rows: list[Transaction]) -> dict[int, float]:
    """The user's balance on each row, as the Transactions screen shows it
    (utils/transactions.ts's balanceFor()): their share minus the part of the
    amount their ownership of the account pays."""
    ownership = dict(
        db.execute(
            select(AccountUser.account_id, AccountUser.ownership_percentage).where(
                AccountUser.user_id == user_id,
                AccountUser.account_id.in_({t.account_id for t in rows}),
            )
        ).all()
    )
    return {
        t.id: round(
            sum(s.share_amount for s in t.splits if s.user_id == user_id)
            - t.amount * (ownership.get(t.account_id) or 0.0) / 100,
            2,
        )
        for t in rows
    }


def overall_balances(db: Session, user_id: int) -> list[tuple[str, float]]:
    """The user's net position per currency, the Dashboard's figure (same
    cache entry)."""
    rows = cache_service.get_or_compute(
        db,
        "balances",
        {"user_id": user_id},
        lambda: split_engine.compute_balances(db, user_id=user_id),
    )
    return sorted((currency, net) for uid, _, currency, net in rows if uid == user_id)


def alert_figures(
    db: Session,
    user: User,
    rows: list[Transaction],
    start: datetime | None = None,
    pending: list[PendingItem] | None = None,
) -> AlertFigures:
    """`start` is the window's start: a listed row created at or before it
    is there because its split changed for the user."""
    owned = _owned_accounts(db, user.id)
    shared = {t.account_id for t in rows if t.account_id not in owned}
    return AlertFigures(
        accounts={
            **account_balances(db, pending or []),
            **account_balances(db, rows, shared),
        },
        transactions=transaction_balances(db, user.id, rows),
        overall=overall_balances(db, user.id),
        shared_accounts=shared,
        resplit=(
            {t.id for t in rows if t.created_at is not None and t.created_at <= start}
            if start is not None
            else set()
        ),
    )


def _balance(amount: float, currency: str) -> str:
    """A balance as the dashboard shows one: a sign only when negative."""
    return _money(amount, currency).lstrip("+")


def build_message(
    user: User,
    alert: EmailAlert,
    frequency: str,
    rows: list[Transaction],
    figures: AlertFigures | None = None,
    pending: list[PendingItem] | None = None,
) -> EmailMessage:
    """`figures` adds the balances: each account's under its heading, the
    user's own on each row and overall at the top. Whatever it leaves out
    is not shown. `pending` are the pending transactions to list, greyed,
    in no total."""
    figures = figures or AlertFigures()
    pending = pending or []
    balances = figures.accounts
    shared_accounts = figures.shared_accounts
    resplit = figures.resplit
    # Rows new on the user's own accounts, and the rest: shared with them
    # (on someone else's account, or re-split for them in the window).
    own = [t for t in rows if t.account_id not in shared_accounts and t.id not in resplit]
    shared = [t for t in rows if t.account_id in shared_accounts or t.id in resplit]
    count = len(own)
    label = FREQUENCY_LABELS[frequency]
    noun = "transaction" if count == 1 else "transactions"
    parts = [f"{count} new {noun}"] if count or not (shared or pending) else []
    if shared:
        parts.append(f"{len(shared)} shared with you")
    if pending:
        parts.append(f"{len(pending)} pending")
    subject = f"MyFinance – {', '.join(parts)} ({label.lower()} alert)"
    shared_noun = "transaction" if len(shared) == 1 else "transactions"
    intro = (
        f"{count} new {noun} reached MyFinance on your accounts."
        if count or not (shared or pending)
        else ""
    )
    pending_noun = "transaction" if len(pending) == 1 else "transactions"
    pending_intro = (
        f"{len(pending)} pending {pending_noun}, not booked yet by the bank (in no balance)."
        if pending
        else ""
    )
    shared_intro = (
        f"{len(shared)} {shared_noun} shared with you (your share of the split)." if shared else ""
    )
    shares: dict[str, float] = {}
    for t in shared:
        if t.id in figures.transactions:
            currency = t.account.currency if t.account else "EUR"
            shares[currency] = shares.get(currency, 0.0) + figures.transactions[t.id]

    totals: dict[str, tuple[float, float]] = {}
    for t in own:
        currency = t.account.currency if t.account else "EUR"
        income, spent = totals.get(currency, (0.0, 0.0))
        if t.amount >= 0:
            income += t.amount
        else:
            spent += t.amount
        totals[currency] = (income, spent)

    listed = rows[:MAX_LISTED]
    listed_pending = pending[: max(0, MAX_LISTED - len(listed))]
    hidden = len(rows) - len(listed) + len(pending) - len(listed_pending)
    groups = _by_account(listed, listed_pending)
    app_url = os.environ.get("FRONTEND_BASE_URL", "")
    esc = html.escape

    # ── Plain text ──
    text = [f"Hello {user.name},", ""]
    text += [f"Your balance: {_money(net, cur)}" for cur, net in figures.overall]
    if intro:
        text += [intro]
        text += [
            f"In {_money(i, cur)} · Out {_money(o, cur)}" for cur, (i, o) in sorted(totals.items())
        ]
    if shared_intro:
        text += [shared_intro]
        text += [f"Your share: {_money(v, cur)}" for cur, v in sorted(shares.items())]
    if pending_intro:
        text += [pending_intro]
    for account_id, name, currency, group, waiting in groups:
        heading = f"{name} (shared with you)" if account_id in shared_accounts else name
        text += ["", f"== {heading} =="]
        if account_id in balances:
            text.append(f"Balance: {_balance(balances[account_id], currency)}")
        for t in group:
            category = _category_style(t)[0]
            line = f"{t.date.strftime('%d/%m/%Y')}  {t.payee}  {category}  {_money(t.amount, currency)}"
            if t.id in figures.transactions:
                what = "your share" if account_id in shared_accounts else "your balance"
                line += f" ({what} {_money(figures.transactions[t.id], currency)})"
            if t.id in resplit:
                line += " [split changed]"
            text.append(line)
            if t.memo:
                text.append(f"    {t.memo}")
        if waiting:
            text.append("-- Pending --")
        for p in waiting:
            category = _category_style(p)[0]
            text.append(
                f"{p.date.strftime('%d/%m/%Y')}  {p.payee}  {category}  {_money(p.amount, currency)}  [pending]"
            )
    if hidden:
        text += ["", f"… and {hidden} more."]
    if app_url:
        text += ["", f"Open MyFinance: {app_url}"]
    text += ["", "You can change or stop these alerts in MyFinance, More → Email alerts."]

    # ── HTML: cards like the app's Transactions list on a phone, grouped by
    # account. Tables and inline styles only, which is what email clients
    # (Gmail first) keep. ──
    images: dict[tuple[str | None, str], str] = {}

    def icon_cid(icon: str | None, color: str) -> str:
        key = (icon, color)
        if key not in images:
            images[key] = make_msgid(domain="myfinance")[1:-1]
        return images[key]

    font = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;"

    def money_span(amount: float, currency: str, weight: int = 600) -> str:
        return (
            f'<span style="color:{_amount_color(amount)};font-weight:{weight};white-space:nowrap;">'
            f"{esc(_money(amount, currency))}</span>"
        )

    def card(t: Transaction, currency: str) -> str:
        name, icon, color = _category_style(t)
        name_style = "color:#94a3b8;font-style:italic;" if t.category is None else "color:#334155;"
        memo = (
            f'<tr><td colspan="2" style="padding-top:6px;font-size:12px;color:#64748b;">{esc(t.memo)}</td></tr>'
            if t.memo
            else ""
        )
        mine = (
            f'<div style="font-size:11px;color:#94a3b8;padding-top:2px;white-space:nowrap;">'
            f"{'Your share' if t.account_id in shared_accounts else 'Balance'} "
            f'<span style="color:{_amount_color(figures.transactions[t.id])};">'
            f"{esc(_money(figures.transactions[t.id], currency))}</span></div>"
            if t.id in figures.transactions
            else ""
        )
        changed = (
            '<td style="padding-left:8px;"><span style="font-size:11px;color:#4f46e5;'
            'background:#eef2ff;border-radius:6px;padding:2px 6px;white-space:nowrap;">'
            "Split changed</span></td>"
            if t.id in resplit
            else ""
        )
        # Opens the row's detail panel, the same deep link as the WhatsApp share.
        payee = (
            f'<a href="{esc(app_url.rstrip("/"))}/?view=transactions&amp;transaction={t.id}" '
            f'style="color:#0f172a;text-decoration:none;">{esc(t.payee)}</a>'
            if app_url
            else esc(t.payee)
        )
        return f"""<tr><td style="padding:0 0 8px 0;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;border-collapse:separate;">
<tr><td style="padding:12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">
<tr><td valign="top" style="font-size:15px;font-weight:600;color:#0f172a;word-break:break-word;">{payee}</td>
<td align="right" valign="top" style="font-size:15px;padding-left:8px;">{money_span(t.amount, currency)}</td></tr>
<tr><td style="font-size:12px;color:#64748b;padding-top:2px;">{t.date.strftime("%d/%m/%Y")}</td>
<td align="right" valign="top" style="padding-left:8px;">{mine}</td></tr>
<tr><td colspan="2" style="padding-top:8px;">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td width="20" height="20" align="center" valign="middle" bgcolor="{_tint(color)}" style="width:20px;height:20px;background:{_tint(color)};border-radius:6px;line-height:0;">
<img src="cid:{icon_cid(icon, color)}" width="12" height="12" alt="" style="display:block;border:0;width:12px;height:12px;"></td>
<td style="padding-left:6px;font-size:13px;{name_style}">{esc(name)}</td>{changed}
</tr></table></td></tr>{memo}
</table></td></tr></table></td></tr>"""

    def pending_card(p: PendingItem, currency: str) -> str:
        name, icon, color = _category_style(p)
        memo = (
            f'<tr><td colspan="2" style="padding-top:6px;font-size:12px;color:#94a3b8;">{esc(p.memo)}</td></tr>'
            if p.memo
            else ""
        )
        return f"""<tr><td style="padding:0 0 8px 0;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc;border:1px dashed #cbd5e1;border-radius:12px;border-collapse:separate;">
<tr><td style="padding:12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">
<tr><td valign="top" style="font-size:15px;font-weight:600;color:#475569;word-break:break-word;">{esc(p.payee)}</td>
<td align="right" valign="top" style="font-size:15px;padding-left:8px;font-weight:600;color:#64748b;white-space:nowrap;">{esc(_money(p.amount, currency))}</td></tr>
<tr><td style="font-size:12px;color:#94a3b8;padding-top:2px;">{p.date.strftime("%d/%m/%Y")}</td>
<td align="right" valign="top" style="padding-left:8px;"><span style="font-size:11px;color:#475569;background:#e2e8f0;border-radius:6px;padding:2px 6px;white-space:nowrap;">Pending</span></td></tr>
<tr><td colspan="2" style="padding-top:8px;">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td width="20" height="20" align="center" valign="middle" bgcolor="{_tint(color)}" style="width:20px;height:20px;background:{_tint(color)};border-radius:6px;line-height:0;">
<img src="cid:{icon_cid(icon, color)}" width="12" height="12" alt="" style="display:block;border:0;width:12px;height:12px;"></td>
<td style="padding-left:6px;font-size:13px;color:#64748b;{"font-style:italic;" if p.category is None else ""}">{esc(name)}</td>
</tr></table></td></tr>{memo}
</table></td></tr></table></td></tr>"""

    def section(
        account_id: int | None,
        name: str,
        currency: str,
        group: list[Transaction],
        waiting: list[PendingItem],
    ) -> str:
        net = sum(t.amount for t in group)
        n = len(group)
        waiting_html = (
            '<tr><td style="padding:4px 4px 8px 4px;font-size:12px;font-weight:600;color:#64748b;">'
            f"Pending · {len(waiting)} not booked yet</td></tr>"
            + "".join(pending_card(p, currency) for p in waiting)
            if waiting
            else ""
        )
        count_html = (
            f'<span style="font-weight:400;color:#64748b;font-size:12px;">&nbsp;· {n} {"transaction" if n == 1 else "transactions"}</span>'
            if n
            else ""
        )
        net_html = money_span(net, currency, 600) if n else ""
        tag = (
            '<span style="font-weight:400;color:#4f46e5;font-size:12px;">&nbsp;· shared with you</span>'
            if account_id in shared_accounts
            else ""
        )
        balance = (
            f'<tr><td colspan="2" style="font-size:12px;color:#64748b;padding-top:2px;">Balance '
            f'<span style="color:{"#0f172a" if balances[account_id] >= 0 else DEBIT_COLOR};font-weight:600;'
            f'white-space:nowrap;">{esc(_balance(balances[account_id], currency))}</span></td></tr>'
            if account_id in balances
            else ""
        )
        return f"""<tr><td style="padding:16px 4px 8px 4px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td style="font-size:14px;font-weight:700;color:#0f172a;">{esc(name)}{tag}
{count_html}</td>
<td align="right" style="font-size:13px;">{net_html}</td>
</tr>{balance}</table></td></tr>{"".join(card(t, currency) for t in group)}{waiting_html}"""

    summary = "".join(
        f'<div style="margin-top:6px;font-size:14px;">In {money_span(i, cur)}'
        f'<span style="color:#94a3b8;"> &nbsp;·&nbsp; </span>Out {money_span(o, cur)}</div>'
        for cur, (i, o) in sorted(totals.items())
    )
    share_summary = "".join(
        f'<div style="margin-top:6px;font-size:14px;">Your share {money_span(v, cur)}</div>'
        for cur, v in sorted(shares.items())
    )
    overall = "".join(
        f'<div style="font-size:13px;color:#64748b;">Your balance{f" ({cur})" if len(figures.overall) > 1 else ""}</div>'
        f'<div style="font-size:24px;font-weight:700;padding-bottom:10px;">{money_span(net, cur, 700)}</div>'
        for cur, net in figures.overall
    )
    more = (
        f'<tr><td style="padding:4px;font-size:13px;color:#64748b;">… and {hidden} more.</td></tr>'
        if hidden
        else ""
    )
    button = (
        f'<tr><td align="center" style="padding:16px 0 4px 0;"><a href="{esc(app_url)}" '
        f'style="display:inline-block;background:#4f46e5;color:#ffffff;text-decoration:none;font-weight:600;'
        f'font-size:14px;padding:10px 20px;border-radius:8px;">Open MyFinance</a></td></tr>'
        if app_url
        else ""
    )
    own_html = (
        f"<br><strong>{count} new {noun}</strong> reached MyFinance on your accounts.{summary}"
        if intro
        else ""
    )
    shared_html = (
        f'<div style="margin-top:{10 if intro else 0}px;"><strong>{len(shared)} {shared_noun}</strong> '
        f"shared with you (your share of the split).{share_summary}</div>"
        if shared
        else ""
    )
    if shared and not intro:
        shared_html = "<br>" + shared_html
    pending_html = (
        f'<div style="margin-top:{10 if intro or shared else 0}px;color:#64748b;">'
        f"<strong>{len(pending)} pending {pending_noun}</strong>, not booked yet by the bank (in no balance).</div>"
        if pending
        else ""
    )
    if pending and not (intro or shared):
        pending_html = "<br>" + pending_html
    html_body = f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"></head>
<body style="margin:0;padding:0;background:#f1f5f9;{font}">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#f1f5f9" style="background:#f1f5f9;">
<tr><td align="center" style="padding:16px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;{font}">
<tr><td style="padding:0 4px 12px 4px;font-size:18px;font-weight:700;color:#4f46e5;">MyFinance</td></tr>
<tr><td style="background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;padding:14px 16px;color:#0f172a;font-size:14px;">
{overall}Hello {esc(user.name)},{own_html}{shared_html}{pending_html}</td></tr>
{"".join(section(*g) for g in groups)}{more}{button}
<tr><td style="padding:16px 4px 0 4px;color:#94a3b8;font-size:12px;">You can change or stop these alerts in MyFinance, More → Email alerts.</td></tr>
</table></td></tr></table></body></html>"""

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr(("MyFinance", from_address()))
    message["To"] = alert.email
    message["Message-ID"] = make_msgid(domain=from_address().rpartition("@")[2] or None)
    message.set_content("\n".join(text))
    message.add_alternative(html_body, subtype="html")
    html_part = message.get_payload()[1]
    for (icon, color), cid in images.items():
        html_part.add_related(
            icon_png(icon, color), "image", "png", cid=f"<{cid}>", filename=f"{icon or 'none'}.png"
        )
    return message


# ── Sending ───────────────────────────────────────────────────────────


def send_message(message: EmailMessage) -> None:
    host = os.environ.get("SMTP_HOST")
    if not host:
        raise AlertConfigError(
            "Email sending is not configured on the server (SMTP_HOST is not set)"
        )
    port = int(os.environ.get("SMTP_PORT", "587"))
    username = os.environ.get("SMTP_USERNAME")
    password = os.environ.get("SMTP_PASSWORD")
    context = ssl.create_default_context()
    # 465 is TLS from the first byte; anything else (587) upgrades with
    # STARTTLS. Cloud Run blocks outbound port 25, so neither uses it.
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, context=context, timeout=30)
    else:
        server = smtplib.SMTP(host, port, timeout=30)
    with server:
        if port != 465:
            server.starttls(context=context)
        if username and password:
            server.login(username, password)
        server.send_message(message)


def send_alert(db: Session, user: User, alert: EmailAlert, frequency: str, now: datetime) -> bool:
    """Sends one frequency's alert and moves its window on. Returns whether
    an email went out: a window with nothing new sends nothing but still
    moves on, so the next email doesn't re-cover an empty day."""
    last = getattr(alert, f"last_{frequency}_sent_at")
    start = last or now - FIRST_WINDOW[frequency]
    rows = new_transactions(db, user.id, start, now)
    pending = new_pending(db, user.id, start, now)
    sent = False
    if rows or pending:
        send_message(
            build_message(
                user,
                alert,
                frequency,
                rows,
                alert_figures(db, user, rows, start, pending),
                pending,
            )
        )
        sent = True
    setattr(alert, f"last_{frequency}_sent_at", now)
    return sent


def run_due_alerts(
    db: Session, now: datetime | None = None, manual: bool = False
) -> tuple[int, int]:
    """Sends every alert that's due. Returns (emails sent, alerts failed).
    Each user commits on their own, so one bad address can't stop the
    others; a failure leaves that window where it was, for the next call."""
    now = now or _utcnow()
    sent = 0
    failed = 0
    alerts = db.scalars(select(EmailAlert)).all()
    for alert in alerts:
        frequencies = due_frequencies(alert, now, manual)
        if not frequencies:
            continue
        user = db.get(User, alert.user_id)
        if user is None:
            continue
        for frequency in frequencies:
            try:
                if send_alert(db, user, alert, frequency, now):
                    sent += 1
                alert.last_status = "success"
                alert.last_error = None
            except Exception as exc:
                db.rollback()
                alert = db.get(EmailAlert, user.id)
                alert.last_status = "failed"
                alert.last_error = f"{FREQUENCY_LABELS[frequency]} alert: {exc}"[:2000]
                failed += 1
            db.commit()
    return sent, failed


def run_quietly(db: Session, manual: bool = False) -> None:
    """For the bank sync: an alert that can't go out must never fail the
    sync that triggered it, the same rule as the categorizer and the rules.
    Without SMTP configured there is nothing to try."""
    if not smtp_configured():
        return
    try:
        run_due_alerts(db, manual=manual)
    except Exception:
        db.rollback()
        logger.exception("Email alerts failed after a bank sync")


def send_test(db: Session, user: User, alert: EmailAlert, now: datetime | None = None) -> int:
    """Sends right now what a weekly alert would hold (the last 7 days),
    whether or not that list is empty, without moving any window. Returns
    the number of transactions listed."""
    now = now or _utcnow()
    start = now - FIRST_WINDOW["weekly"]
    rows = new_transactions(db, user.id, start, now)
    message = build_message(user, alert, "weekly", rows, alert_figures(db, user, rows, start))
    message.replace_header("Subject", f"[Test] {message['Subject']}")
    send_message(message)
    return len(rows)
