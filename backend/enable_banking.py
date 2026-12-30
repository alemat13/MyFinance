"""Bank transaction sync through Enable Banking's PSD2 aggregation API.

Flow, end to end: we authenticate *ourselves* with a short-lived RS256 JWT
signed from ENABLE_BANKING_PRIVATE_KEY (there is no OAuth token exchange and
nothing bank-issued to store) → POST /auth returns a consent URL we redirect
the browser to → the user authenticates at their bank and comes back to our
callback with a code → POST /sessions turns that code into a session plus the
list of accounts the consent covers → GET /accounts/{uid}/transactions pulls
the rows.

Why no webhook: Enable Banking never calls us. The only inbound hop is the
bank redirecting the user's *own browser* back to our callback, which
therefore carries their IAP cookie like any other page load — so none of this
needs a publicly reachable endpoint.

Importing itself deliberately mirrors the CSV import path (routers/imports.py):
same resolve_default_weights() cascade, same audit rows, same cache
invalidation — a synced transaction is an ordinary transaction that happens to
carry an external_id.
"""

import hmac
import logging
import os
import time
import uuid
from datetime import UTC, date, datetime, timedelta

import httpx
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

import audit
import auto_categorize
import bank_transactions
import cache_service
import checkpoints
import pending_transactions
import split_engine
import transaction_rules
from audit import record_transaction_history, splits_created_changes
from bank_transactions import (  # noqa: F401  (re-exported)
    DISPLAY_DATE_FIELDS,
    FINGERPRINT_DATE_FIELDS,
    RAW_SOURCE,
    clean_label,
    normalize_transactions,
)
from models import BankAccountLink, BankConnection, Transaction

logger = logging.getLogger(__name__)

API_BASE = "https://api.enablebanking.com"
JWT_ISSUER = "enablebanking.com"
JWT_AUDIENCE = "api.enablebanking.com"
_JWT_TTL_SECONDS = 3600

# What we ask a bank to grant when the ASPSP doesn't publish a shorter cap.
# French ASPSPs top out at 90 days; re-consenting is a fresh authorization,
# never a token refresh.
DEFAULT_CONSENT_DAYS = 90
# How far back the very first sync of a freshly mapped link may reach when no
# sync_from_date was set.
DEFAULT_INITIAL_HISTORY_DAYS = 90
# Every sync re-fetches this much already-seen history, so a transaction the
# bank booked late still gets picked up. Cheap, because external_id makes the
# re-fetched rows no-ops.
SYNC_OVERLAP_DAYS = 7
# Hard cap on how many rows one link may import in a single run. The point is
# not the API's limits but Postgres's: a mass import once held a transaction
# open long enough to take production down, so a run that would exceed this
# stops early and the next run picks up where it left off.
MAX_ROWS_PER_SYNC = 2000
# Banks rate-limit account endpoints down to 4 calls per day, so there is no
# value in syncing more often than this.
MIN_SYNC_INTERVAL_HOURS = 6
# Slack on that interval. The scheduler ticks exactly every 6 hours, but a
# link's last_synced_at is stamped a few seconds into the previous tick (cold
# start, the links synced before it), so the next tick found it 5 h 59 min
# old and skipped it: one sync in two was lost (MYF-93). A duplicate tick
# still lands within minutes of the claim, far inside this.
SYNC_INTERVAL_SLACK = timedelta(minutes=30)
# What Transaction.raw_source records for rows this module imports. The other
# writer of those columns is the Linxo GDPR export backfill, which uses its
# own value — the two vocabularies don't overlap.


class EnableBankingError(Exception):
    """Any failed Enable Banking call. Message text is safe to persist
    verbatim to BankConnection.last_error / BankAccountLink.last_sync_error."""


# ── Authentication ────────────────────────────────────────────────────


def _application_id() -> str:
    application_id = os.environ.get("ENABLE_BANKING_APPLICATION_ID")
    if not application_id:
        raise EnableBankingError("ENABLE_BANKING_APPLICATION_ID is not configured")
    return application_id


def _private_key() -> str:
    key = os.environ.get("ENABLE_BANKING_PRIVATE_KEY")
    if not key:
        raise EnableBankingError("ENABLE_BANKING_PRIVATE_KEY is not configured")
    # Secret Manager and shell env vars both tend to flatten a PEM's newlines
    # into a literal backslash-n, which the RSA loader won't take.
    return key.replace("\\n", "\n").strip()


def build_jwt(now: int | None = None) -> str:
    """A request-scoped RS256 JWT. Enable Banking has no token endpoint: the
    application id is the `kid`, and the signature over a fresh iat/exp is the
    whole credential, so these are minted per call rather than cached."""
    issued_at = now if now is not None else int(time.time())
    try:
        return jwt.encode(
            {
                "iss": JWT_ISSUER,
                "aud": JWT_AUDIENCE,
                "iat": issued_at,
                "exp": issued_at + _JWT_TTL_SECONDS,
            },
            _private_key(),
            algorithm="RS256",
            headers={"kid": _application_id()},
        )
    except EnableBankingError:
        raise
    except Exception as exc:
        raise EnableBankingError(f"Failed to sign the Enable Banking request: {exc}")


def _request(method: str, path: str, **kwargs) -> dict:
    headers = {"Authorization": f"Bearer {build_jwt()}", "Accept": "application/json"}
    try:
        response = httpx.request(
            method, f"{API_BASE}{path}", headers=headers, timeout=60.0, **kwargs
        )
    except httpx.HTTPError as exc:
        raise EnableBankingError(f"Enable Banking is unreachable: {exc}")
    if response.status_code >= 400:
        raise EnableBankingError(
            f"Enable Banking {method} {path} failed ({response.status_code}): {response.text}"
        )
    if not response.content:
        return {}
    return response.json()


# ── API calls ─────────────────────────────────────────────────────────


def list_aspsps(country: str = "FR") -> list[dict]:
    return _request("GET", "/aspsps", params={"country": country}).get("aspsps", [])


def _consent_valid_until(aspsp_name: str, country: str) -> datetime:
    """The longest consent the bank will actually grant, capped at our own
    default. Asking for more than an ASPSP's maximum_consent_validity is
    rejected outright, so it's read from the catalogue rather than guessed."""
    requested = timedelta(days=DEFAULT_CONSENT_DAYS)
    try:
        for aspsp in list_aspsps(country):
            if aspsp.get("name") == aspsp_name:
                maximum = aspsp.get("maximum_consent_validity")
                if maximum:
                    requested = min(requested, timedelta(seconds=int(maximum)))
                break
    except EnableBankingError:
        # The catalogue is only an optimisation here — if it's unavailable,
        # fall back to the default and let /auth reject it if it must.
        pass
    return datetime.now(UTC) + requested


def start_authorization(
    aspsp_name: str, country: str, state: str, redirect_url: str, language: str = "fr"
) -> dict:
    valid_until = _consent_valid_until(aspsp_name, country)
    return _request(
        "POST",
        "/auth",
        json={
            "access": {
                "valid_until": valid_until.replace(microsecond=0).isoformat().replace("+00:00", "Z")
            },
            "aspsp": {"name": aspsp_name, "country": country},
            "state": state,
            "redirect_url": redirect_url,
            "psu_type": "personal",
            "language": language,
        },
    )


def create_session(code: str) -> dict:
    return _request("POST", "/sessions", json={"code": code})


def fetch_session(session_id: str) -> dict:
    """The same payload POST /sessions returned, re-read for an existing
    consent. Lets a connection whose accounts never landed be repaired
    without a fresh authorization the bank would have to prompt for."""
    return _request("GET", f"/sessions/{session_id}")


def fetch_account_details(account_uid: str) -> dict:
    return _request("GET", f"/accounts/{account_uid}/details")


def delete_session(session_id: str) -> None:
    _request("DELETE", f"/sessions/{session_id}")


def fetch_transactions(
    account_uid: str,
    date_from: date,
    date_to: date | None,
    transaction_status: str | None = "BOOK",
) -> list[dict]:
    """Every transaction of that status in the window (booked by default),
    following continuation_key until the bank stops handing one back. A None
    end date or status leaves that filter to the bank (pending probe only)."""
    params = {"date_from": date_from.isoformat()}
    if date_to is not None:
        params["date_to"] = date_to.isoformat()
    if transaction_status is not None:
        params["transaction_status"] = transaction_status
    collected: list[dict] = []
    continuation_key = None
    while True:
        page_params = dict(params)
        if continuation_key:
            page_params["continuation_key"] = continuation_key
        page = _request("GET", f"/accounts/{account_uid}/transactions", params=page_params)
        collected.extend(page.get("transactions", []))
        continuation_key = page.get("continuation_key")
        if not continuation_key or len(collected) >= MAX_ROWS_PER_SYNC:
            return collected


# ── Pending rows (MYF-82) ─────────────────────────────────────────

# Statuses imported as transactions. A row with no status at all is booked:
# that is what every bank returned while the call asked for BOOK only.
BOOKED_STATUSES = {"BOOK", None}


def fetch_booked_and_pending(
    account_uid: str, date_from: date, date_to: date
) -> tuple[list[dict], list[dict] | None]:
    """One call for every status, split into booked and pending rows, so
    pending rows cost nothing against the daily cap. A bank that refuses an
    unfiltered call is asked for booked rows alone, as before: pending is
    then None (unknown), which leaves the link's pending rows as they were."""
    try:
        rows = fetch_transactions(account_uid, date_from, date_to, None)
    except EnableBankingError:
        return fetch_transactions(account_uid, date_from, date_to), None
    booked = [r for r in rows if r.get("status") in BOOKED_STATUSES]
    pending = [r for r in rows if r.get("status") == "PDNG"]
    return booked, pending


def reload_pending_quietly(db: Session, link: BankAccountLink, raw_pending: list[dict]) -> None:
    """The booked import has already happened, and pending rows are a
    convenience: a failure here costs them, never the sync."""
    try:
        with db.begin_nested():
            pending_transactions.reload(db, link, normalize_transactions(raw_pending))
        db.commit()
    except Exception:
        logger.exception("Reloading pending rows failed; booked rows were imported")


# ── Pending probe (MYF-82) ────────────────────────────────────────

# How far either side of today the probe asks for pending rows: upcoming
# direct debits are announced a few days to a few weeks ahead.
PENDING_PROBE_PAST_DAYS = 14
PENDING_PROBE_FUTURE_DAYS = 60
PENDING_PROBE_SAMPLE_SIZE = 10


def probe_pending(
    link: BankAccountLink,
    today: date | None = None,
    end: str = "future",
    status: str = "PDNG",
) -> dict:
    """Read-only: asks the bank for this account's pending rows and describes
    them, storing nothing. Answers whether a bank sends upcoming debits
    through open banking at all before anything is built on them.

    One call per probe (account endpoints can be capped at 4 a day), shaped
    by `end` ("future": up to PENDING_PROBE_FUTURE_DAYS ahead, "today", or
    "none": no end date, left to the bank) and `status` (one ISO status such
    as "PDNG" or "INFO", or "all": no status filter). Banks differ on what they accept, so each variant is
    a separate, deliberate call; a refusal comes back as a note."""
    today = today or datetime.now(UTC).date()
    date_from = today - timedelta(days=PENDING_PROBE_PAST_DAYS)
    date_to = {
        "future": today + timedelta(days=PENDING_PROBE_FUTURE_DAYS),
        "today": today,
        "none": None,
    }[end]
    notes: list[str] = []
    try:
        raw = fetch_transactions(
            link.remote_account_uid, date_from, date_to, None if status == "all" else status
        )
    except EnableBankingError as exc:
        notes.append(f"Refused by the bank: {str(exc)[:500]}")
        raw = []

    statuses: dict[str, int] = {}
    fields: set[str] = set()
    dates: list[date] = []
    future = 0
    samples: list[dict] = []
    for row in raw:
        row_status = str(row.get("status") or "none")
        statuses[row_status] = statuses.get(row_status, 0) + 1
        fields.update(k for k, v in row.items() if v not in (None, "", [], {}))
        row_date = bank_transactions._parse_date(row)
        if row_date is not None:
            dates.append(row_date)
            if row_date > today:
                future += 1
        if len(samples) < PENDING_PROBE_SAMPLE_SIZE:
            indicator = row.get("credit_debit_indicator")
            amount = (
                bank_transactions._parse_amount(row.get("transaction_amount") or {}, indicator)
                if indicator in ("CRDT", "DBIT")
                else None
            )
            remittance = bank_transactions._remittance(row)
            samples.append(
                {
                    "status": row.get("status"),
                    "entry_reference": (
                        str(row["entry_reference"])[:120] if row.get("entry_reference") else None
                    ),
                    "transaction_date": row.get("transaction_date"),
                    "booking_date": row.get("booking_date"),
                    "value_date": row.get("value_date"),
                    "amount": amount,
                    "payee": bank_transactions._payee(row, indicator, remittance)[:80],
                    "has_entry_reference": bool(row.get("entry_reference")),
                    "has_transaction_id": bool(row.get("transaction_id")),
                }
            )
    return {
        "link_id": link.id,
        "remote_name": link.remote_name,
        "date_from": date_from,
        "date_to": date_to,
        "end": end,
        "status_filter": status,
        "pending_count": len(raw),
        "future_dated_count": future,
        "earliest_date": min(dates) if dates else None,
        "latest_date": max(dates) if dates else None,
        "statuses": statuses,
        "fields_present": sorted(fields),
        "samples": samples,
        "notes": notes,
    }


# ── Sync ──────────────────────────────────────────────────────────────


def _legacy_duplicate_counts(
    db: Session, account_id: int, date_from: date, date_to: date
) -> dict[tuple[date, float], int]:
    """How many pre-existing rows in the window carry no external_id, per
    (date, amount).

    These are transactions this sync could not have created — hand entry, CSV
    import, the migrated ledger — and the bank will happily hand them back
    again with an identifier we've never seen. Matching on date+amount is
    coarse, so it's deliberately a *count* that gets decremented: two genuine
    same-day, same-amount transactions are not both swallowed by one existing
    row. Repeat syncs don't rely on this at all; external_id already covers
    them.
    """
    counts: dict[tuple[date, float], int] = {}
    rows = db.execute(
        select(Transaction.date, Transaction.amount).where(
            Transaction.account_id == account_id,
            Transaction.external_id.is_(None),
            # A checkpoint is the account's value, not something the bank
            # could hand back: it must never swallow a real row.
            Transaction.checkpoint_value.is_(None),
            Transaction.date >= date_from,
            Transaction.date <= date_to,
        )
    ).all()
    for row_date, amount in rows:
        key = (row_date, round(amount, 2))
        counts[key] = counts.get(key, 0) + 1
    return counts


def _last_success(link: BankAccountLink) -> datetime | None:
    """When this link last synced successfully. last_synced_at can't say: it
    is stamped on failure too. It stands in only for a link restored from an
    archive older than last_success_at, whose last run was a success."""
    if link.last_success_at is None and link.last_sync_status == "success":
        return link.last_synced_at
    return link.last_success_at


def sync_window(link: BankAccountLink, today: date | None = None) -> tuple[date, date]:
    """The date range one run of this link should ask the bank for: from the
    last successful sync, however many failed since (an expired consent fails
    for days), less the overlap. Restarting from sync_from_date instead would
    re-read months of rows, some of which carry no external_id to match."""
    today = today or datetime.now(UTC).date()
    last_success = _last_success(link)
    if last_success is not None:
        start = last_success.date() - timedelta(days=SYNC_OVERLAP_DAYS)
    elif link.sync_from_date is not None:
        start = link.sync_from_date
    else:
        start = today - timedelta(days=DEFAULT_INITIAL_HISTORY_DAYS)
    if link.sync_from_date is not None:
        start = max(start, link.sync_from_date)
    return min(start, today), today


def is_sync_due(link: BankAccountLink, now: datetime | None = None) -> bool:
    if not link.sync_enabled or link.account_id is None:
        return False
    if link.connection is not None and link.connection.status != "linked":
        return False
    if link.last_synced_at is None:
        return True
    now = now or datetime.now(UTC)
    last = link.last_synced_at
    if last.tzinfo is None:
        last = last.replace(tzinfo=UTC)
    return now - last >= timedelta(hours=MIN_SYNC_INTERVAL_HOURS) - SYNC_INTERVAL_SLACK


@audit.batched
def import_transactions(
    db: Session, link: BankAccountLink, rows: list[dict], date_from: date, date_to: date
) -> int:
    """Insert the rows this account hasn't already got, resolving each one's
    split through the normal cascade. Commits once, at the end — the row cap
    in fetch/normalize is what keeps that single transaction short."""
    existing_external_ids = set(
        db.scalars(
            select(Transaction.external_id).where(
                Transaction.account_id == link.account_id, Transaction.external_id.isnot(None)
            )
        ).all()
    )
    # Widened by the overlap: the window is asked of the bank by booking date,
    # and a row's own date (when it was made) can fall a few days before it.
    legacy_counts = _legacy_duplicate_counts(
        db,
        link.account_id,
        date_from - timedelta(days=SYNC_OVERLAP_DAYS),
        date_to,
    )

    source, weights = split_engine.resolve_default_weights(db, None, link.account_id)
    if not weights:
        raise EnableBankingError(
            "No split weights could be resolved for this account, so imported "
            "transactions would have no split. Configure the global split weights first."
        )

    created = 0
    imported: list[Transaction] = []
    for row in rows:
        if created >= MAX_ROWS_PER_SYNC:
            break
        if row["external_id"] in existing_external_ids:
            continue
        legacy_key = (row["date"], round(row["amount"], 2))
        if legacy_counts.get(legacy_key):
            legacy_counts[legacy_key] -= 1
            continue

        transaction = Transaction(
            date=row["date"],
            payee=row["payee"],
            memo=row["memo"],
            amount=row["amount"],
            account_id=link.account_id,
            category_id=None,
            external_id=row["external_id"],
            # .get(), unlike the keys above: these are optional metadata a
            # caller may legitimately not carry, not part of what makes a
            # transaction a transaction.
            raw_source=row.get("raw_source"),
            raw_label=row.get("raw_label"),
            raw_counterparty=row.get("raw_counterparty"),
            raw_transaction_code=row.get("raw_transaction_code"),
            raw_merchant_category_code=row.get("raw_merchant_category_code"),
            raw_initiated_date=row.get("raw_initiated_date"),
            raw_booking_date=row.get("raw_booking_date"),
        )
        db.add(transaction)
        db.flush()
        split_engine.apply_split(db, transaction, weights, source or "custom")
        record_transaction_history(
            db,
            transaction,
            "created",
            None,
            source="bank_sync",
            changes=splits_created_changes(weights, source or "custom"),
        )
        existing_external_ids.add(row["external_id"])
        imported.append(transaction)
        created += 1

    # Silently, and only ever on these brand-new rows: nothing comes back from
    # the bank to argue with, raw_label keeps the original wording whatever the
    # model renames the payee to, and the rows are left unreconciled so they
    # show up for review. A sync with no active model imports as before.
    auto_categorize.file_rows_quietly(db, imported)
    # Then the automatic rules, every enabled one, systematically: after the
    # model, so a rule — the household's explicit choice — wins over a guess.
    transaction_rules.apply_quietly(db, imported, fresh=True)

    if created:
        checkpoints.recompute(db, [link.account_id])
        cache_service.invalidate(db, "balances", "charts", "account_totals", "category_usage")
    db.commit()
    return created


def sync_link(db: Session, link: BankAccountLink) -> int:
    """One link's full cycle, recording success/failure on the link rather
    than raising — both the manual button and the scheduler endpoint call this
    and always want a clean response.

    last_synced_at is stamped *before* the bank calls, the way OneDrive's
    backup does, so a duplicate scheduler tick sees the run as already claimed
    (see is_sync_due). It's written on failure too, which is deliberate:
    banks cut account endpoints off at 4 calls a day, so retrying a broken
    link every minute would burn the day's quota for nothing.
    """
    started_at = datetime.now(UTC)
    link.last_success_at = _last_success(link)
    link.last_synced_at = started_at
    db.commit()
    try:
        if link.account_id is None:
            raise EnableBankingError("This bank account is not linked to a MyFinance account yet")
        date_from, date_to = sync_window(link, started_at.date())
        booked, pending = fetch_booked_and_pending(link.remote_account_uid, date_from, date_to)
        created = import_transactions(db, link, normalize_transactions(booked), date_from, date_to)
        if pending is not None:
            reload_pending_quietly(db, link, pending)
        link.last_success_at = started_at
        link.last_sync_status = "success"
        link.last_sync_error = None
        link.last_imported_count = created
        link.consecutive_failures = 0
        link.failure_alerted_at = None
    except Exception as exc:
        db.rollback()
        link.last_synced_at = started_at
        link.last_sync_status = "failed"
        link.last_sync_error = str(exc)[:2000]
        link.last_imported_count = 0
        link.consecutive_failures = (link.consecutive_failures or 0) + 1
        created = 0
    db.commit()
    return created


def resync_link_period(db: Session, link: BankAccountLink, date_from: date, date_to: date) -> int:
    """Admin mode: ask the bank again for one explicit period, to refill a gap
    the normal window (last sync - SYNC_OVERLAP_DAYS) can no longer reach.
    Rows already present are skipped by the same deduplication as a normal
    sync. Unlike sync_link it leaves the link's last_synced_at and status
    alone, so the scheduled syncs carry on exactly as before; a failure
    raises EnableBankingError instead of being recorded on the link."""
    if link.account_id is None:
        raise EnableBankingError("This bank account is not linked to a MyFinance account yet")
    try:
        raw = fetch_transactions(link.remote_account_uid, date_from, date_to)
        return import_transactions(db, link, normalize_transactions(raw), date_from, date_to)
    except Exception:
        db.rollback()
        raise


def run_due_syncs(db: Session) -> tuple[int, int]:
    """Sync every link that's due. Returns (links synced, transactions
    created). Each link commits on its own, so one bank being down can't
    strand another's work in an open transaction."""
    links = db.scalars(
        select(BankAccountLink).where(
            BankAccountLink.sync_enabled.is_(True),
            BankAccountLink.account_id.isnot(None),
        )
    ).all()
    synced = 0
    created = 0
    for link in links:
        if not is_sync_due(link):
            continue
        created += sync_link(db, link)
        synced += 1
    return synced, created


# ── Connections ───────────────────────────────────────────────────────


def redirect_url() -> str:
    return os.environ.get(
        "ENABLE_BANKING_REDIRECT_URL", "http://localhost:8000/api/bank-sync/callback"
    )


def create_connection(
    db: Session, aspsp_name: str, country: str, language: str = "fr"
) -> tuple[BankConnection, str]:
    """Registers a pending connection and returns the consent URL to send the
    browser to. The row exists before the redirect so the callback has
    something to match its `state` against."""
    connection = BankConnection(
        aspsp_name=aspsp_name,
        aspsp_country=country,
        state=uuid.uuid4().hex,
        status="pending",
    )
    db.add(connection)
    db.commit()
    db.refresh(connection)
    try:
        result = start_authorization(
            aspsp_name, country, connection.state, redirect_url(), language
        )
    except EnableBankingError:
        db.delete(connection)
        db.commit()
        raise
    connection.authorization_id = result.get("authorization_id")
    db.commit()
    return connection, result["url"]


def reconnect(db: Session, connection: BankConnection, language: str = "fr") -> str:
    """Starts renewing this connection's consent and returns the consent URL.
    The row keeps its session, status and links meanwhile, so walking away
    from the bank's screen costs nothing; the callback finds it by its new
    `state` and complete_connection() re-points the links."""
    state = uuid.uuid4().hex
    result = start_authorization(
        connection.aspsp_name, connection.aspsp_country, state, redirect_url(), language
    )
    connection.state = state
    connection.authorization_id = result.get("authorization_id")
    connection.last_error = None
    db.commit()
    return result["url"]


def _parse_valid_until(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return (
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            .astimezone(UTC)
            .replace(tzinfo=None)
        )
    except ValueError:
        return None


def _session_accounts(session: dict) -> list[dict]:
    """The accounts a session covers, keyed by uid, whatever shape the bank
    put them in. Most ASPSPs fill `accounts` with whole account objects, but
    the field is also specified as a list of bare uid strings, and some put
    the uids in `accounts_data` instead — BoursoBank returned an empty
    `accounts` for a consent it had genuinely granted. Both fields are read
    and merged so one shape never hides the other."""
    by_uid: dict[str, dict] = {}
    for entry in list(session.get("accounts") or []) + list(session.get("accounts_data") or []):
        if isinstance(entry, str):
            uid, details = entry, {}
        elif isinstance(entry, dict):
            uid, details = entry.get("uid"), entry
        else:
            continue
        if not isinstance(uid, str) or not uid:
            continue
        by_uid.setdefault(uid, {}).update(details)
    return [{**details, "uid": uid} for uid, details in by_uid.items()]


def _describe_empty_session(session: dict) -> str:
    """What came back when no account did, so the next look starts from
    evidence rather than a guess. Counts and status only — no account data."""
    return (
        "The bank granted the consent but named no account "
        f"(accounts: {len(session.get('accounts') or [])}, "
        f"accounts_data: {len(session.get('accounts_data') or [])}, "
        f"session status: {session.get('status') or 'unknown'}). "
        "A restricted-mode Enable Banking application only ever sees accounts "
        "linked to it in its Control Panel, under their current IBAN, so check "
        "this bank's are there, then press Reconnect."
    )


def _with_details(account: dict) -> dict:
    """A session that names only uids carries no IBAN, holder name or
    currency; those take their own call. A bank that refuses it still leaves
    a mappable account rather than nothing at all."""
    if account.get("account_id") or account.get("name"):
        return account
    try:
        return {**fetch_account_details(account["uid"]), "uid": account["uid"]}
    except EnableBankingError:
        return account


def _account_iban(account: dict) -> str | None:
    return (account.get("account_id") or {}).get("iban")


def _account_number(iban: str | None) -> str | None:
    """The bank code and account number inside a French IBAN, without the
    branch code and key, which a bank can change for an existing account."""
    compact = (iban or "").replace(" ", "").upper()
    return (
        compact[4:9] + compact[14:25] if compact.startswith("FR") and len(compact) == 27 else None
    )


def _same_currency(a: str | None, b: str | None) -> bool:
    # "XXX" is ISO 4217 for "no currency", which BoursoBank answers.
    unknown = (None, "", "XXX")
    return a in unknown or b in unknown or a == b


def _match_links(links: list[BankAccountLink], accounts: list[dict]) -> dict[str, BankAccountLink]:
    """Which existing link each of a session's accounts belongs to, by uid.
    One link answers for one account at most: a multi-currency account hands
    back several accounts under one IBAN."""
    by_uid = {link.remote_account_uid: link for link in links}
    matched = {a["uid"]: by_uid[a["uid"]] for a in accounts if a["uid"] in by_uid}
    free = [link for link in links if link not in matched.values()]
    for account in accounts:
        uid = account["uid"]
        current = matched.get(uid)
        # A link recorded while the bank refused the account's details is a
        # placeholder: once its IBAN is known, the older link takes over.
        if current is not None and (current.iban or current.account_id is not None):
            continue
        iban = _account_iban(account)
        name = account.get("name") or account.get("product")
        if iban:
            candidates = [
                link
                for link in free
                if link.iban == iban and _same_currency(link.currency, account.get("currency"))
            ]
            # An exact currency first, then the link that feeds an account.
            candidates.sort(
                key=lambda link: (link.currency != account.get("currency"), link.account_id is None)
            )
        else:
            # Cards have no IBAN. Their name only counts when it is unique.
            candidates = [
                link for link in free if name and not link.iban and link.remote_name == name
            ]
            if len(candidates) > 1:
                candidates = []
        if candidates:
            matched[uid] = candidates[0]
            free.remove(candidates[0])

    # CCF moved an account to another branch code in December 2026: new IBAN,
    # same account number.
    # Only once every exact match is made, and only between a single account
    # and a single link: a wrong guess would feed the wrong account.
    def unplaced(account: dict) -> bool:
        link = matched.get(account["uid"])
        return link is None or not (link.iban or link.account_id is not None)

    left = [account for account in accounts if unplaced(account)]
    for account in left:
        number = _account_number(_account_iban(account))
        if number is None:
            continue
        rivals = [a for a in left if _account_number(_account_iban(a)) == number]
        candidates = [link for link in free if _account_number(link.iban) == number]
        if (
            len(rivals) == len(candidates) == 1
            and candidates[0].remote_account_uid not in {a["uid"] for a in accounts}
            and _same_currency(candidates[0].currency, account.get("currency"))
        ):
            matched[account["uid"]] = candidates[0]
            free.remove(candidates[0])
    return matched


def _link_label(link: BankAccountLink) -> str:
    return link.account.name if link.account is not None else (link.remote_name or "Account")


def _record_session_accounts(db: Session, connection: BankConnection, session: dict) -> int:
    """Records the accounts a session covers. Re-consenting to a bank hands
    back new remote uids for the same real accounts, so an existing link is
    re-pointed (see _match_links) — that's what keeps the account mapping,
    pending rows and sync history across a renewal."""
    renewed = bool(connection.session_id) and connection.session_id != session.get("session_id")
    accounts = [_with_details(account) for account in _session_accounts(session)]
    links = list(connection.account_links)
    matched = _match_links(links, accounts)
    kept = list(matched.values())
    feeding = [link for link in links if link.account_id is not None]
    lost = [link for link in feeding if link not in kept]
    if renewed and accounts and feeding and len(lost) == len(feeding):
        # Raised before anything is changed: the previous consent stays.
        raise EnableBankingError(
            "The bank returned none of the accounts linked here "
            f"({', '.join(_link_label(link) for link in lost)}). "
            "Reconnect with the same bank login as before, and select the same accounts."
        )

    connection.session_id = session.get("session_id") or connection.session_id
    valid_until = _parse_valid_until((session.get("access") or {}).get("valid_until"))
    if valid_until:
        connection.access_valid_until = valid_until
    connection.status = "linked"
    connection.last_error = None

    for account in accounts:
        uid = account["uid"]
        link = matched.get(uid)
        if link is None:
            link = BankAccountLink(remote_account_uid=uid)
            connection.account_links.append(link)
        link.remote_account_uid = uid
        link.iban = _account_iban(account) or link.iban
        link.remote_name = account.get("name") or account.get("product") or link.remote_name
        link.currency = account.get("currency") or link.currency

    uids = {account["uid"] for account in accounts}
    for link in links:
        # Feeds nothing and is out of date: a placeholder another link took
        # over, or an account the renewed consent no longer covers.
        superseded = link.remote_account_uid in uids or renewed
        if accounts and link not in kept and link.account_id is None and superseded:
            connection.account_links.remove(link)

    if not accounts:
        connection.last_error = _describe_empty_session(session)
    elif lost:
        connection.last_error = (
            f"The access granted doesn't cover {', '.join(_link_label(link) for link in lost)}. "
            "Reconnect and select that account at the bank to keep it syncing."
        )
    db.commit()
    return len(accounts)


def _delete_session_quietly(session_id: str) -> None:
    try:
        delete_session(session_id)
    except EnableBankingError:
        # Usually expired or already revoked, which is what was wanted.
        pass


def complete_connection(db: Session, connection: BankConnection, code: str) -> int:
    """Turns the callback's code into a session, records its accounts and
    returns how many it names. On a renewal, whichever of the two sessions
    isn't kept is then revoked."""
    previous_id = connection.session_id
    session = create_session(code)
    session_id = session.get("session_id")
    try:
        count = _record_session_accounts(db, connection, session)
    except EnableBankingError:
        if session_id and session_id != previous_id:
            _delete_session_quietly(session_id)
        raise
    if count and previous_id and session_id and session_id != previous_id:
        _delete_session_quietly(previous_id)
    return count


def refresh_connection_accounts(db: Session, connection: BankConnection) -> int:
    """Re-reads an existing consent's accounts. The consent itself is
    untouched, so a connection whose accounts never landed is repaired
    without sending the user back to their bank."""
    if not connection.session_id:
        raise EnableBankingError("This bank connection has no session to refresh")
    return _record_session_accounts(db, connection, fetch_session(connection.session_id))


def disconnect(db: Session, connection: BankConnection) -> None:
    """Revokes the consent at the bank, then drops the connection and its
    links. Already-imported transactions are left alone — they're ordinary
    MyFinance rows."""
    if connection.session_id:
        # An expired or already-revoked session still has to disappear from
        # our side, or the UI would be stuck showing a dead bank.
        _delete_session_quietly(connection.session_id)
    db.delete(connection)
    db.commit()


def verify_scheduler_secret(provided: str | None) -> bool:
    expected = os.environ.get("BANK_SYNC_SCHEDULER_SECRET")
    if not expected or not provided:
        return False
    return hmac.compare_digest(provided, expected)
