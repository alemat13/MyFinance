from datetime import datetime

import pytest

import bank_sync_alerts
import email_alerts
import enable_banking
from models import BankAccountLink, BankConnection, EmailAlert, GlobalSplitWeight

SECRET = {"X-Bank-Sync-Scheduler-Secret": "s3cret"}


@pytest.fixture()
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(email_alerts, "send_message", lambda message: sent.append(message))
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://finance.example.com")
    monkeypatch.setenv("BANK_SYNC_SCHEDULER_SECRET", "s3cret")
    return sent


@pytest.fixture()
def bank(monkeypatch):
    """The bank's behaviour: set `bank["error"]` to a message or None."""
    state = {"error": "Enable Banking GET /transactions failed (401): EXPIRED_SESSION"}

    def _fetch(uid, date_from, date_to, status="BOOK"):
        if state["error"]:
            raise enable_banking.EnableBankingError(state["error"])
        return []

    monkeypatch.setattr(enable_banking, "fetch_transactions", _fetch)
    return state


@pytest.fixture()
def link(db, sample_account_with_user, sample_user):
    connection = BankConnection(
        aspsp_name="BoursoBank",
        state="s",
        session_id="x",
        status="linked",
        access_valid_until=datetime(2020, 12, 19, 12, 0),
    )
    db.add(connection)
    db.flush()
    row = BankAccountLink(
        connection_id=connection.id,
        remote_account_uid="uid-1",
        account_id=sample_account_with_user.id,
        last_success_at=datetime(2020, 12, 19, 5, 0),
        last_sync_status="success",
    )
    db.add(row)
    # Without a default split, even a sync that reads nothing fails.
    db.merge(GlobalSplitWeight(user_id=sample_user.id, weight=1))
    db.add(EmailAlert(user_id=sample_user.id, email="me@olivex.fr", sync_failures=True))
    db.commit()
    return row


def _tick(client, db, link):
    """One scheduled sync, the previous one being long enough ago."""
    link.last_synced_at = None
    db.commit()
    response = client.post("/api/bank-sync/run-due", headers=SECRET)
    assert response.status_code == 200
    db.expire_all()


def test_second_failure_in_a_row_sends_one_email(client, db, link, bank, outbox):
    _tick(client, db, link)
    assert link.consecutive_failures == 1
    assert outbox == []

    _tick(client, db, link)
    assert len(outbox) == 1
    assert outbox[0]["To"] == "me@olivex.fr"
    assert outbox[0]["Subject"] == "MyFinance – BoursoBank failed to sync"
    text, page = (part.get_content() for part in outbox[0].iter_parts())
    for body in (text, page):
        assert "The access expired on 19/12/2020" in body
        assert link.account.name in body
        assert "ast synced on 19/12/2020 at 06:00" in body
        assert "EXPIRED_SESSION" in body
        assert "https://finance.example.com/?view=bank-sync" in body

    _tick(client, db, link)
    assert link.consecutive_failures == 3
    assert len(outbox) == 1


def test_a_success_ends_the_streak(client, db, link, bank, outbox):
    error = bank["error"]
    _tick(client, db, link)
    bank["error"] = None
    _tick(client, db, link)
    assert link.consecutive_failures == 0
    bank["error"] = error
    _tick(client, db, link)
    assert outbox == []
    _tick(client, db, link)
    assert len(outbox) == 1

    bank["error"] = None
    _tick(client, db, link)
    assert link.failure_alerted_at is None
    bank["error"] = error
    _tick(client, db, link)
    _tick(client, db, link)
    assert len(outbox) == 2


def test_sync_now_counts_too(client, db, link, bank, outbox):
    for _ in range(2):
        response = client.post(f"/api/bank-sync/links/{link.id}/sync")
        assert response.json()["status"] == "failed"
    assert len(outbox) == 1


def test_accounts_failing_together_share_one_email(db, link, outbox, sample_account):
    link.consecutive_failures = 2
    other = BankConnection(aspsp_name="CCF", state="t", session_id="y", status="linked")
    db.add(other)
    db.flush()
    db.add(
        BankAccountLink(
            connection_id=other.id,
            remote_account_uid="uid-2",
            account_id=sample_account.id,
            consecutive_failures=2,
            last_sync_error="<b>down</b> " + "x" * 500,
        )
    )
    db.commit()
    assert bank_sync_alerts.run(db) == 1
    assert outbox[0]["Subject"] == "MyFinance – BoursoBank and CCF failed to sync"
    text, page = (part.get_content() for part in outbox[0].iter_parts())
    assert "MyFinance tries again at the next sync" in text
    assert "never synced" in text
    assert "&lt;b&gt;down" in page
    assert "x" * 400 not in text


def test_paused_link_is_not_reported(db, link, outbox):
    link.consecutive_failures = 5
    link.sync_enabled = False
    db.commit()
    assert bank_sync_alerts.run(db) == 0


def test_nobody_subscribed_leaves_the_streak_to_report(db, link, outbox, sample_user):
    link.consecutive_failures = 2
    db.get(EmailAlert, sample_user.id).sync_failures = False
    db.commit()
    assert bank_sync_alerts.run(db) == 0
    assert link.failure_alerted_at is None
    db.get(EmailAlert, sample_user.id).sync_failures = True
    db.commit()
    assert bank_sync_alerts.run(db) == 1


def test_an_email_that_cannot_go_out_is_retried(client, db, link, bank, outbox, monkeypatch):
    def _down(message):
        raise OSError("connection refused")

    working = email_alerts.send_message
    monkeypatch.setattr(email_alerts, "send_message", _down)
    _tick(client, db, link)
    _tick(client, db, link)
    alert = db.query(EmailAlert).one()
    assert alert.last_error == "Bank sync alert: connection refused"
    assert link.failure_alerted_at is None

    monkeypatch.setattr(email_alerts, "send_message", working)
    _tick(client, db, link)
    assert len(outbox) == 1


def test_setting_is_saved_and_kept_when_left_out(client, sample_user):
    url = f"/api/alerts/users/{sample_user.id}"
    assert client.get(url).json()["sync_failures"] is False
    assert client.put(url, json={"email": "", "sync_failures": True}).status_code == 422
    saved = client.put(url, json={"email": "a@b.fr", "sync_failures": True})
    assert saved.json()["sync_failures"] is True
    # An app still open on the previous version doesn't know the field.
    assert client.put(url, json={"email": "a@b.fr", "daily": True}).json()["sync_failures"] is True
