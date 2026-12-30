"""Email when a bank fails to sync twice in a row (MYF-100).

`enable_banking.sync_link()` counts each link's failures since its last
success (`consecutive_failures`). Once a link reaches FAILURES_BEFORE_ALERT,
everyone who ticked "Bank sync problems" on the Email alerts screen gets one
email naming the bank, the accounts, the reason and what to do. One failure
alone says nothing (banks have hiccups, and the next sync is 8 hours away);
the second one means someone has to look.

One email per streak: `failure_alerted_at` marks a link as reported until a
sync works again. It covers every bank of the household, whoever owns the
account, since one person usually looks after the connections; the Bank Sync
screen shows them all to everyone anyway.
"""

import html
import logging
import os
from datetime import UTC, datetime
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

import email_alerts
from models import BankAccountLink, BankConnection, EmailAlert, User

logger = logging.getLogger(__name__)

FAILURES_BEFORE_ALERT = 2
# A bank's raw answer can be a whole page; the Bank Sync screen has it all.
MAX_ERROR_LENGTH = 300


def failing_links(db: Session) -> list[BankAccountLink]:
    """Links whose current streak of failures is long enough and hasn't been
    reported yet, by bank."""
    return list(
        db.scalars(
            select(BankAccountLink)
            .options(joinedload(BankAccountLink.connection), joinedload(BankAccountLink.account))
            .where(
                BankAccountLink.sync_enabled.is_(True),
                BankAccountLink.account_id.isnot(None),
                BankAccountLink.consecutive_failures >= FAILURES_BEFORE_ALERT,
                BankAccountLink.failure_alerted_at.is_(None),
            )
            .order_by(BankAccountLink.connection_id, BankAccountLink.id)
        )
    )


def _local(moment: datetime) -> datetime:
    return moment.replace(tzinfo=UTC).astimezone(email_alerts.LOCAL_TZ)


def _advice(connection: BankConnection, now: datetime) -> str:
    expires = connection.access_valid_until
    if expires is not None and expires <= now:
        return (
            f"The access expired on {_local(expires).strftime('%d/%m/%Y')}. "
            "Press Reconnect on this bank's card to resume syncing."
        )
    return (
        "MyFinance tries again at the next sync. If it keeps failing, "
        "press Reconnect on this bank's card."
    )


def _account_name(link: BankAccountLink) -> str:
    return link.account.name if link.account is not None else (link.remote_name or "Account")


def _last_success(link: BankAccountLink) -> str:
    if link.last_success_at is None:
        return "never synced"
    return f"last synced on {_local(link.last_success_at).strftime('%d/%m/%Y at %H:%M')}"


def _error(link: BankAccountLink) -> str:
    text = " ".join((link.last_sync_error or "Unknown error").split())
    return text if len(text) <= MAX_ERROR_LENGTH else text[:MAX_ERROR_LENGTH] + "…"


def build_message(
    user: User, address: str, links: list[BankAccountLink], now: datetime
) -> EmailMessage:
    banks: dict[int, tuple[BankConnection, list[BankAccountLink]]] = {}
    for link in links:
        banks.setdefault(link.connection_id, (link.connection, []))[1].append(link)

    names = list(dict.fromkeys(connection.aspsp_name for connection, _ in banks.values()))
    who = " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
    subject = f"MyFinance – {who} failed to sync"
    intro = f"{who} failed to sync at least {FAILURES_BEFORE_ALERT} times in a row."
    outro = "New transactions from the accounts below don't reach MyFinance until this is fixed."
    footer = (
        "You get this once, until the sync works again. To stop these emails: More → Email alerts."
    )
    base = os.environ.get("FRONTEND_BASE_URL", "").rstrip("/")
    url = f"{base}/?view=bank-sync" if base else ""
    esc = html.escape

    text = [f"Hello {user.name},", "", intro, outro]
    cards = ""
    for connection, group in banks.values():
        advice = _advice(connection, now)
        text += ["", f"== {connection.aspsp_name} ==", advice]
        rows = ""
        for link in group:
            text += [f"- {_account_name(link)}: {_last_success(link)}", f"    {_error(link)}"]
            rows += (
                '<div style="margin-top:10px;padding-top:10px;border-top:1px solid #e2e8f0;">'
                f'<div style="font-weight:600;">{esc(_account_name(link))}</div>'
                f'<div style="font-size:12px;color:#64748b;">{esc(_last_success(link).capitalize())}</div>'
                '<div style="font-size:12px;color:#94a3b8;padding-top:4px;word-break:break-word;">'
                f"{esc(_error(link))}</div></div>"
            )
        cards += (
            '<tr><td style="padding:12px 0 0 0;"><table role="presentation" width="100%" '
            'cellpadding="0" cellspacing="0" style="background:#ffffff;border:1px solid #e2e8f0;'
            'border-radius:12px;border-collapse:separate;"><tr><td style="padding:14px 16px;'
            'color:#0f172a;font-size:14px;">'
            f'<div style="font-size:15px;font-weight:700;">{esc(connection.aspsp_name)}</div>'
            f'<div style="padding-top:4px;color:{email_alerts.DEBIT_COLOR};">{esc(advice)}</div>'
            f"{rows}</td></tr></table></td></tr>"
        )
    if url:
        text += ["", f"Open Bank Sync: {url}"]
    text += ["", footer]
    button = (
        f'<tr><td align="center" style="padding:16px 0 4px 0;"><a href="{esc(url)}" '
        'style="display:inline-block;background:#4f46e5;color:#ffffff;text-decoration:none;'
        'font-weight:600;font-size:14px;padding:10px 20px;border-radius:8px;">Open Bank Sync</a></td></tr>'
        if url
        else ""
    )
    font = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;"
    # Tables and inline styles only, like the transaction alerts.
    html_body = f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"></head>
<body style="margin:0;padding:0;background:#f1f5f9;{font}">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#f1f5f9" style="background:#f1f5f9;">
<tr><td align="center" style="padding:16px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;{font}">
<tr><td style="padding:0 4px 12px 4px;font-size:18px;font-weight:700;color:#4f46e5;">MyFinance</td></tr>
<tr><td style="background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;padding:14px 16px;color:#0f172a;font-size:14px;">
Hello {esc(user.name)},<br><strong>{esc(intro)}</strong><br>{esc(outro)}</td></tr>
{cards}{button}
<tr><td style="padding:16px 4px 0 4px;color:#94a3b8;font-size:12px;">{esc(footer)}</td></tr>
</table></td></tr></table></body></html>"""

    sender = email_alerts.from_address()
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr(("MyFinance", sender))
    message["To"] = address
    message["Message-ID"] = make_msgid(domain=sender.rpartition("@")[2] or None)
    message.set_content("\n".join(text))
    message.add_alternative(html_body, subtype="html")
    return message


def run(db: Session, now: datetime | None = None) -> int:
    """Reports the streaks not reported yet. Returns the emails sent. When
    none could be sent (nobody ticked the box, or SMTP is down) the links stay
    unreported, so the next sync tries again; one delivery is enough to mark
    them, or a single bad address would have everyone else emailed forever."""
    now = now or email_alerts._utcnow()
    links = failing_links(db)
    if not links:
        return 0
    recipients = db.execute(
        select(EmailAlert, User)
        .join(User, User.id == EmailAlert.user_id)
        .where(EmailAlert.sync_failures.is_(True), EmailAlert.email.isnot(None))
    ).all()
    sent = 0
    for alert, user in recipients:
        try:
            email_alerts.send_message(build_message(user, alert.email, links, now))
            sent += 1
            alert.last_status = "success"
            alert.last_error = None
        except Exception as exc:
            logger.exception("Bank sync alert could not be sent")
            alert.last_status = "failed"
            alert.last_error = f"Bank sync alert: {exc}"[:2000]
    if sent:
        for link in links:
            link.failure_alerted_at = now
    db.commit()
    return sent


def run_quietly(db: Session) -> None:
    """After a sync, before the transaction alerts: never fails either."""
    if not email_alerts.smtp_configured():
        return
    try:
        run(db)
    except Exception:
        db.rollback()
        logger.exception("Bank sync alerts failed after a bank sync")
