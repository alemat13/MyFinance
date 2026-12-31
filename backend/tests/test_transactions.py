def test_create_transaction(client, sample_account, sample_category, sample_user):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201


def test_create_transaction_without_category(client, sample_account, sample_user):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["category_id"] is None
    assert data["category_name"] is None
    assert data["category_color"] is None
    assert data["category_icon"] is None


def test_get_transactions(client, sample_transaction):
    response = client.post("/api/transactions/search", json={"unpaginated": True})
    assert response.status_code == 200
    data = response.json()["items"]
    assert len(data) == 1


def test_get_transaction_has_names(client, sample_transaction):
    response = client.post("/api/transactions/search", json={"unpaginated": True})
    data = response.json()["items"]
    assert len(data) == 1
    assert data[0]["account_name"] is not None
    assert data[0]["category_name"] is not None


def test_get_single_transaction(client, sample_transaction):
    response = client.get(f"/api/transactions/{sample_transaction.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_transaction.id
    assert data["payee"] == "Test Payee"
    assert data["amount"] == 500.0
    assert data["account_name"] is not None
    assert data["category_name"] is not None


def test_get_single_transaction_not_found(client):
    response = client.get("/api/transactions/999999")
    assert response.status_code == 404


def test_get_single_transaction_filtered_by_user_no_match(client, sample_transaction, sample_user2):
    # sample_transaction's account has no AccountUser row for sample_user2 and
    # no split share for them (its own split goes to sample_user, per the
    # fixture), so it must not be visible via user_id scoping.
    response = client.get(f"/api/transactions/{sample_transaction.id}?user_id={sample_user2.id}")
    assert response.status_code == 404


def test_get_single_transaction_filtered_by_user_visible(
    client, sample_account_with_user, sample_user, sample_category, db
):
    from datetime import date

    from models import Transaction

    t = Transaction(
        date=date(2026, 1, 15),
        payee="User Specific",
        amount=100.0,
        account_id=sample_account_with_user.id,
        category_id=sample_category.id,
    )
    db.add(t)
    db.commit()

    response = client.get(f"/api/transactions/{t.id}?user_id={sample_user.id}")
    assert response.status_code == 200
    assert response.json()["payee"] == "User Specific"


def test_transaction_currency_reflects_account(client, db, sample_category, sample_user):
    from models import Account

    account = Account(name="USD Checking", type="Checking", balance_offset=0.0, currency="USD")
    db.add(account)
    db.commit()

    response = client.post(
        "/api/transactions",
        json={
            "account_id": account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    assert response.json()["currency"] == "USD"


def test_update_transaction(client, sample_transaction):
    response = client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"amount": 999.0},
    )
    assert response.status_code == 200
    assert response.json()["amount"] == 999.0


def test_create_transaction_on_archived_account_422(client, sample_account, sample_category):
    client.put(f"/api/accounts/{sample_account.id}", json={"archived": True})
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
        },
    )
    assert response.status_code == 422


def test_update_transaction_on_archived_account_still_succeeds(client, sample_transaction, db):
    from models import Account

    db.query(Account).filter(Account.id == sample_transaction.account_id).update({"archived": True})
    db.commit()

    response = client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"amount": 999.0},
    )
    assert response.status_code == 200
    assert response.json()["amount"] == 999.0


def test_delete_transaction(client, sample_transaction):
    response = client.delete(f"/api/transactions/{sample_transaction.id}")
    assert response.status_code == 204
    response = client.post("/api/transactions/search", json={"unpaginated": True})
    assert response.json()["items"] == []


def test_update_transaction_404(client):
    response = client.put("/api/transactions/999", json={"amount": 100.0})
    assert response.status_code == 404


def test_delete_transaction_404(client):
    response = client.delete("/api/transactions/999")
    assert response.status_code == 404


def test_create_transaction_defaults_accounting_month_offset_to_zero(
    client, sample_account, sample_category, sample_user
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-03-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["accounting_month_offset"] == 0
    assert data["accounting_month"] == "2026-03"


def test_create_transaction_with_explicit_accounting_month_offset(
    client, sample_account, sample_category, sample_user
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-03-15",
            "payee": "Test",
            "amount": 100.0,
            "accounting_month_offset": 1,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["accounting_month_offset"] == 1
    assert data["accounting_month"] == "2026-04"


def test_create_transaction_accounting_month_offset_year_rollover(
    client, sample_account, sample_category, sample_user
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-12-15",
            "payee": "Test",
            "amount": 100.0,
            "accounting_month_offset": 1,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["accounting_month"] == "2027-01"

    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "accounting_month_offset": -1,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    assert response.json()["accounting_month"] == "2025-12"


def test_create_transaction_accounting_month_offset_out_of_range_422(
    client, sample_account, sample_category
):
    for offset in (-4, 4):
        response = client.post(
            "/api/transactions",
            json={
                "account_id": sample_account.id,
                "category_id": sample_category.id,
                "date": "2026-03-15",
                "payee": "Test",
                "amount": 100.0,
                "accounting_month_offset": offset,
            },
        )
        assert response.status_code == 422


def test_update_transaction_accounting_month_offset(client, sample_transaction):
    response = client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"accounting_month_offset": 2},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["accounting_month_offset"] == 2
    assert data["accounting_month"] == "2026-03"


def test_update_transaction_accounting_month_offset_out_of_range_422(client, sample_transaction):
    response = client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"accounting_month_offset": -4},
    )
    assert response.status_code == 422


def test_update_transaction_accounting_month_offset_recorded_in_history(client, sample_transaction):
    client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"accounting_month_offset": 1},
    )
    response = client.get(f"/api/transactions/{sample_transaction.id}/history")
    assert response.status_code == 200
    entries = response.json()
    updated = [e for e in entries if e["action"] == "updated"]
    assert len(updated) == 1
    assert updated[0]["changes"]["accounting_month_offset"] == {"old": 0, "new": 1}


def test_create_transaction_defaults_reconciled_to_false(
    client, sample_account, sample_category, sample_user
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    assert response.json()["reconciled"] is False


def test_update_transaction_reconciled(client, sample_transaction):
    response = client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"reconciled": True},
    )
    assert response.status_code == 200
    assert response.json()["reconciled"] is True

    response = client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"reconciled": False},
    )
    assert response.status_code == 200
    assert response.json()["reconciled"] is False


def test_update_transaction_reconciled_recorded_in_history(client, sample_transaction):
    client.put(
        f"/api/transactions/{sample_transaction.id}",
        json={"reconciled": True},
    )
    response = client.get(f"/api/transactions/{sample_transaction.id}/history")
    assert response.status_code == 200
    entries = response.json()
    updated = [e for e in entries if e["action"] == "updated"]
    assert len(updated) == 1
    assert updated[0]["changes"]["reconciled"] == {"old": False, "new": True}


def test_get_transactions_filtered_by_user(
    client, sample_account_with_user, sample_user, sample_category, db
):
    from datetime import date

    from models import Transaction

    t = Transaction(
        date=date(2026, 1, 15),
        payee="User Specific",
        amount=100.0,
        account_id=sample_account_with_user.id,
        category_id=sample_category.id,
    )
    db.add(t)
    db.commit()

    response = client.post(
        "/api/transactions/search", json={"user_id": sample_user.id, "unpaginated": True}
    )
    assert response.status_code == 200
    data = response.json()["items"]
    assert len(data) == 1
    assert data[0]["payee"] == "User Specific"


def test_get_transactions_filtered_by_user_no_match(client, sample_user):
    response = client.post(
        "/api/transactions/search", json={"user_id": sample_user.id, "unpaginated": True}
    )
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_get_transactions_visible_via_split_without_ownership(
    client, sample_account, sample_category, sample_user, sample_user2, db
):
    from datetime import date

    from models import AccountUser, Transaction, TransactionSplit

    # sample_account is solely owned by sample_user; sample_user2 owns nothing on it,
    # but has a split share, so it must still show up for them.
    db.add(
        AccountUser(
            account_id=sample_account.id, user_id=sample_user.id, ownership_percentage=100.0
        )
    )
    t = Transaction(
        date=date(2026, 1, 15),
        payee="Shared Bill",
        amount=100.0,
        account_id=sample_account.id,
        category_id=sample_category.id,
    )
    db.add(t)
    db.flush()
    db.add(
        TransactionSplit(
            transaction_id=t.id, user_id=sample_user2.id, share_amount=40.0, source="manual"
        )
    )
    db.commit()

    response = client.post(
        "/api/transactions/search", json={"user_id": sample_user2.id, "unpaginated": True}
    )
    assert response.status_code == 200
    data = response.json()["items"]
    assert len(data) == 1
    assert data[0]["payee"] == "Shared Bill"


def test_create_transaction_no_users_configured_rejected(client, sample_account, sample_category):
    """Splits are mandatory. With zero users in the system there's nothing
    for the account > category > global cascade to resolve, so creation is
    rejected rather than silently producing an unsplit transaction."""
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
        },
    )
    assert response.status_code == 422


def test_create_transaction_omitted_split_weights_auto_resolves_from_tier_config(
    client, sample_account, sample_category, sample_user, db
):
    """Omitting split_weights falls back through the account > category >
    global cascade (same as CSV import already does) rather than leaving the
    transaction unsplit."""
    from models import GlobalSplitWeight

    db.add(GlobalSplitWeight(user_id=sample_user.id, weight=100))
    db.commit()

    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["splits"] == [
        {
            "user_id": sample_user.id,
            "user_name": sample_user.name,
            "weight": 100,
            "share_amount": 100.0,
            "source": "global",
        },
    ]


def test_create_transaction_with_explicit_split_weights_prorates(
    client, sample_account, sample_category, sample_user, sample_user2
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [
                {"user_id": sample_user.id, "weight": 3},
                {"user_id": sample_user2.id, "weight": 1},
            ],
        },
    )
    assert response.status_code == 201
    splits = {s["user_id"]: s for s in response.json()["splits"]}
    assert splits[sample_user.id]["weight"] == 3
    assert splits[sample_user.id]["share_amount"] == 75.0
    assert splits[sample_user.id]["source"] == "custom"
    assert splits[sample_user2.id]["share_amount"] == 25.0


def test_create_transaction_with_split_source_tag(
    client, sample_account, sample_category, sample_user
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
            "split_source": "global",
        },
    )
    assert response.status_code == 201
    assert response.json()["splits"][0]["source"] == "global"


def test_create_transaction_negative_weight_rejected(
    client, sample_account, sample_category, sample_user
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": -1}],
        },
    )
    assert response.status_code == 422


def test_create_transaction_duplicate_user_weight_rejected(
    client, sample_account, sample_category, sample_user
):
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [
                {"user_id": sample_user.id, "weight": 3},
                {"user_id": sample_user.id, "weight": 7},
            ],
        },
    )
    assert response.status_code == 422


def test_create_transaction_single_owner_account_explicit_weights_succeeds(
    client, sample_account_with_user, sample_category, sample_user
):
    """No ownership-based gating exists any more: an explicit weight set
    applies on a single-owner account exactly as given."""
    response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account_with_user.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    assert response.status_code == 201
    splits = response.json()["splits"]
    assert len(splits) == 1
    assert splits[0]["share_amount"] == 100.0


def test_update_transaction_omitted_split_weights_keeps_existing_but_recomputes_share_amount(
    client, sample_account, sample_category, sample_user
):
    """Regression test for the removed manual-freeze 422: an amount change
    with split_weights omitted from the PUT body must succeed and recompute
    share_amount against the transaction's existing stored weight."""
    create_response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    transaction_id = create_response.json()["id"]

    response = client.put(f"/api/transactions/{transaction_id}", json={"amount": 200.0})
    assert response.status_code == 200
    splits = response.json()["splits"]
    assert len(splits) == 1
    assert splits[0]["weight"] == 1
    assert splits[0]["share_amount"] == 200.0


def test_update_transaction_explicit_split_weights_replaces_existing(
    client, sample_account, sample_category, sample_user
):
    create_response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    transaction_id = create_response.json()["id"]

    response = client.put(
        f"/api/transactions/{transaction_id}",
        json={"split_weights": [{"user_id": sample_user.id, "weight": 5}]},
    )
    assert response.status_code == 200
    splits = response.json()["splits"]
    assert splits[0]["weight"] == 5
    assert splits[0]["share_amount"] == 100.0


def test_update_transaction_explicit_empty_split_weights_rejected(
    client, sample_account, sample_category, sample_user
):
    """Splits are mandatory: an explicit empty list can no longer be used to
    clear a transaction's split. Omit the field instead to leave it as-is."""
    create_response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    transaction_id = create_response.json()["id"]

    response = client.put(
        f"/api/transactions/{transaction_id}",
        json={"split_weights": []},
    )
    assert response.status_code == 422


def test_update_transaction_heals_pre_existing_empty_split_via_cascade(
    client, db, sample_account, sample_category, sample_user
):
    """A transaction that somehow has zero split rows (a data artefact
    predating mandatory splits) gets healed via the account > category >
    global cascade on the next edit that omits split_weights, rather than
    staying unsplit forever."""
    from models import GlobalSplitWeight, TransactionSplit

    create_response = client.post(
        "/api/transactions",
        json={
            "account_id": sample_account.id,
            "category_id": sample_category.id,
            "date": "2026-01-15",
            "payee": "Test",
            "amount": 100.0,
            "split_weights": [{"user_id": sample_user.id, "weight": 1}],
        },
    )
    transaction_id = create_response.json()["id"]

    # Simulate the split having been emptied out from under the transaction.
    db.query(TransactionSplit).filter(TransactionSplit.transaction_id == transaction_id).delete()
    db.add(GlobalSplitWeight(user_id=sample_user.id, weight=1))
    db.commit()

    response = client.put(f"/api/transactions/{transaction_id}", json={"payee": "Renamed"})
    assert response.status_code == 200
    data = response.json()
    assert data["payee"] == "Renamed"
    assert data["splits"] == [
        {
            "user_id": sample_user.id,
            "user_name": sample_user.name,
            "weight": 1,
            "share_amount": 100.0,
            "source": "global",
        },
    ]


def test_update_transaction_with_empty_split_and_no_fallback_rejected(
    client, db, sample_account, sample_category
):
    """If a transaction's split is empty and there's genuinely no fallback
    to resolve (no users at all), a normal edit 422s rather than silently
    leaving it unsplit."""
    from datetime import date as date_type

    from models import Transaction

    transaction = Transaction(
        date=date_type(2026, 1, 15),
        payee="Test",
        amount=100.0,
        account_id=sample_account.id,
        category_id=sample_category.id,
    )
    db.add(transaction)
    db.commit()
    transaction_id = transaction.id

    response = client.put(f"/api/transactions/{transaction_id}", json={"payee": "Renamed"})
    assert response.status_code == 422


# ── Transaction search ────────────────────────────────────────────


def _make_transaction(db, account, category, **overrides):
    from datetime import date

    from models import Transaction

    defaults = dict(
        date=date(2026, 1, 15),
        payee="Payee",
        amount=100.0,
        account_id=account.id,
        category_id=category.id,
    )
    defaults.update(overrides)
    t = Transaction(**defaults)
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def test_search_simple_payee_contains(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Amazon Prime")
    _make_transaction(db, sample_account, sample_category, payee="Grocery Store")

    response = client.post("/api/transactions/search", json={"search": "amazon"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["payee"] == "Amazon Prime"


def test_search_simple_memo_contains(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="A", memo="refund for order")
    _make_transaction(db, sample_account, sample_category, payee="B", memo="monthly bill")

    response = client.post("/api/transactions/search", json={"search": "refund"})
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["payee"] == "A"


def test_search_simple_date_range(client, db, sample_account, sample_category):
    from datetime import date

    _make_transaction(db, sample_account, sample_category, date=date(2026, 1, 1))
    _make_transaction(db, sample_account, sample_category, date=date(2026, 6, 1))
    _make_transaction(db, sample_account, sample_category, date=date(2026, 12, 1))

    response = client.post(
        "/api/transactions/search",
        json={
            "date_from": "2026-02-01",
            "date_to": "2026-07-01",
        },
    )
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["date"] == "2026-06-01"


def test_search_simple_account_and_category(client, db, sample_account, sample_category):
    from models import Account, Category

    other_account = Account(name="Other", type="Checking")
    other_category = Category(name="Other Cat", type="Expense")
    db.add_all([other_account, other_category])
    db.commit()

    _make_transaction(db, sample_account, sample_category)
    _make_transaction(db, other_account, other_category)

    response = client.post("/api/transactions/search", json={"account_id": sample_account.id})
    assert response.json()["total"] == 1

    response = client.post("/api/transactions/search", json={"category_id": other_category.id})
    assert response.json()["total"] == 1


def test_search_simple_amount_range(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, amount=10.0)
    _make_transaction(db, sample_account, sample_category, amount=50.0)
    _make_transaction(db, sample_account, sample_category, amount=100.0)

    response = client.post(
        "/api/transactions/search", json={"amount_min": 20.0, "amount_max": 80.0}
    )
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["amount"] == 50.0


def test_search_simple_reconciled_filter(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Checked", reconciled=True)
    _make_transaction(db, sample_account, sample_category, payee="Unchecked", reconciled=False)

    response = client.post("/api/transactions/search", json={"reconciled": True})
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["payee"] == "Checked"

    response = client.post("/api/transactions/search", json={"reconciled": False})
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["payee"] == "Unchecked"

    response = client.post("/api/transactions/search", json={})
    assert response.json()["total"] == 2


def test_search_simple_filters_combine_with_and(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Amazon", amount=10.0)
    _make_transaction(db, sample_account, sample_category, payee="Amazon", amount=100.0)

    response = client.post(
        "/api/transactions/search", json={"search": "amazon", "amount_min": 50.0}
    )
    assert response.json()["total"] == 1


def test_search_advanced_text_operators(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Amazon Prime")

    cases = [
        ("contains", "mazon", True),
        ("contains", "xyz", False),
        ("not_contains", "xyz", True),
        ("not_contains", "MAZON", False),
        ("equals", "amazon prime", True),
        ("equals", "amazon", False),
        ("not_equals", "amazon", True),
        ("starts_with", "amazon", True),
        ("starts_with", "prime", False),
        ("ends_with", "prime", True),
        ("ends_with", "amazon", False),
    ]
    for operator, value, should_match in cases:
        response = client.post(
            "/api/transactions/search",
            json={
                "conditions": [{"field": "payee", "operator": operator, "value": value}],
            },
        )
        assert response.status_code == 200
        total = response.json()["total"]
        assert (total == 1) == should_match, f"{operator} {value!r} expected match={should_match}"


# (operator, value, payees expected to match) over "Amazon Prime", "100% bio", "a_b".
WILDCARD_CASES = [
    ("contains", "ama*pr", {"Amazon Prime"}),
    ("contains", "am?zon", {"Amazon Prime"}),
    ("contains", "%", {"100% bio"}),
    ("contains", "_", {"a_b"}),
    ("contains", "a?b", {"a_b"}),
    ("not_contains", "ama*pr", {"100% bio", "a_b"}),
    ("not_contains", "%", {"Amazon Prime", "a_b"}),
    ("starts_with", "*bio", {"100% bio"}),
    ("starts_with", "?mazon", {"Amazon Prime"}),
    ("ends_with", "pr*", {"Amazon Prime"}),
    ("ends_with", "_?", {"a_b"}),
    ("ends_with", "?", {"Amazon Prime", "100% bio", "a_b"}),
]


def test_search_does_not_contain_matches_an_empty_field(
    client, db, sample_account, sample_category
):
    _make_transaction(db, sample_account, sample_category, payee="A", memo=None)
    _make_transaction(db, sample_account, sample_category, payee="B", memo="Refund June")
    _make_transaction(db, sample_account, sample_category, payee="C", memo="Trip")

    response = client.post(
        "/api/transactions/search",
        json={
            "conditions": [{"field": "memo", "operator": "not_contains", "value": "refund"}],
            "unpaginated": True,
        },
    )
    assert {t["payee"] for t in response.json()["items"]} == {"A", "C"}


def test_search_wildcards_star_and_question_mark(client, db, sample_account, sample_category):
    for payee in ("Amazon Prime", "100% bio", "a_b"):
        _make_transaction(db, sample_account, sample_category, payee=payee)

    for operator, value, expected in WILDCARD_CASES:
        response = client.post(
            "/api/transactions/search",
            json={
                "conditions": [{"field": "payee", "operator": operator, "value": value}],
                "unpaginated": True,
            },
        )
        assert {t["payee"] for t in response.json()["items"]} == expected, f"{operator} {value!r}"

    # The simple filter's search box reads the same syntax.
    response = client.post(
        "/api/transactions/search", json={"search": "ama*me", "unpaginated": True}
    )
    assert [t["payee"] for t in response.json()["items"]] == ["Amazon Prime"]
    response = client.post("/api/transactions/search", json={"search": "0%", "unpaginated": True})
    assert [t["payee"] for t in response.json()["items"]] == ["100% bio"]


def test_search_advanced_numeric_operators(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, amount=50.0)

    cases = [
        ("eq", 50.0, None, True),
        ("eq", 40.0, None, False),
        ("ne", 40.0, None, True),
        ("gt", 40.0, None, True),
        ("gt", 50.0, None, False),
        ("gte", 50.0, None, True),
        ("lt", 60.0, None, True),
        ("lte", 50.0, None, True),
        ("between", 40.0, 60.0, True),
        ("between", 60.0, 70.0, False),
    ]
    for operator, value, value2, should_match in cases:
        body = {"conditions": [{"field": "amount", "operator": operator, "value": value}]}
        if value2 is not None:
            body["conditions"][0]["value2"] = value2
        response = client.post("/api/transactions/search", json=body)
        assert response.status_code == 200
        total = response.json()["total"]
        assert (total == 1) == should_match, f"{operator} {value} expected match={should_match}"


def test_search_advanced_date_operators(client, db, sample_account, sample_category):
    from datetime import date

    _make_transaction(db, sample_account, sample_category, date=date(2026, 6, 15))

    cases = [
        ("on", "2026-06-15", None, True),
        ("on", "2026-06-16", None, False),
        ("before", "2026-06-16", None, True),
        ("before", "2026-06-15", None, False),
        ("after", "2026-06-14", None, True),
        ("between", "2026-06-01", "2026-06-30", True),
        ("between", "2026-07-01", "2026-07-31", False),
    ]
    for operator, value, value2, should_match in cases:
        body = {"conditions": [{"field": "date", "operator": operator, "value": value}]}
        if value2 is not None:
            body["conditions"][0]["value2"] = value2
        response = client.post("/api/transactions/search", json=body)
        assert response.status_code == 200
        total = response.json()["total"]
        assert (total == 1) == should_match, f"{operator} {value} expected match={should_match}"


def _count(client, condition):
    response = client.post("/api/transactions/search", json={"conditions": [condition]})
    assert response.status_code == 200, response.text
    return response.json()["total"]


def test_search_advanced_reconciled(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Checked", reconciled=True)
    _make_transaction(db, sample_account, sample_category, payee="Unchecked", reconciled=False)

    for value, expected in (
        (True, "Checked"),
        (False, "Unchecked"),
        ("true", "Checked"),
        ("false", "Unchecked"),
    ):
        response = client.post(
            "/api/transactions/search",
            json={
                "conditions": [{"field": "reconciled", "operator": "eq", "value": value}],
            },
        )
        assert [t["payee"] for t in response.json()["items"]] == [expected], value


def test_search_advanced_accounting_month_offset(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, accounting_month_offset=1)
    _make_transaction(db, sample_account, sample_category, accounting_month_offset=0)

    assert _count(client, {"field": "accounting_month_offset", "operator": "eq", "value": 1}) == 1
    assert _count(client, {"field": "accounting_month_offset", "operator": "ne", "value": 0}) == 1


def test_search_advanced_raw_fields(client, db, sample_account, sample_category):
    from datetime import date

    t = _make_transaction(db, sample_account, sample_category)
    t.raw_counterparty = "SNCF Voyageurs"
    t.raw_transaction_code = "PMNT-CCRD-POSD"
    t.raw_merchant_category_code = "4112"
    t.raw_merchant_location = "Paris"
    t.raw_initiated_date = date(2026, 6, 14)
    t.raw_booking_date = date(2026, 6, 16)
    _make_transaction(db, sample_account, sample_category)
    db.commit()

    assert (
        _count(client, {"field": "raw_counterparty", "operator": "contains", "value": "sncf"}) == 1
    )
    assert (
        _count(
            client, {"field": "raw_transaction_code", "operator": "starts_with", "value": "PMNT"}
        )
        == 1
    )
    assert (
        _count(
            client, {"field": "raw_merchant_category_code", "operator": "equals", "value": "4112"}
        )
        == 1
    )
    assert (
        _count(client, {"field": "raw_merchant_location", "operator": "equals", "value": "paris"})
        == 1
    )
    assert (
        _count(client, {"field": "raw_initiated_date", "operator": "on", "value": "2026-06-14"})
        == 1
    )
    assert (
        _count(client, {"field": "raw_booking_date", "operator": "after", "value": "2026-06-15"})
        == 1
    )
    # SQL's NULL: the row with no bank data matches neither side.
    assert (
        _count(client, {"field": "raw_counterparty", "operator": "not_equals", "value": "x"}) == 1
    )


def test_search_advanced_created_at_by_day(client, db, sample_account, sample_category):
    from datetime import datetime

    t = _make_transaction(db, sample_account, sample_category)
    t.created_at = datetime(2026, 10, 18, 21, 30)
    db.commit()

    assert _count(client, {"field": "created_at", "operator": "on", "value": "2026-10-18"}) == 1
    assert _count(client, {"field": "created_at", "operator": "before", "value": "2026-10-18"}) == 0
    assert _count(client, {"field": "created_at", "operator": "after", "value": "2026-10-17"}) == 1
    assert (
        _count(
            client,
            {
                "field": "created_at",
                "operator": "between",
                "value": "2026-10-01",
                "value2": "2026-10-31",
            },
        )
        == 1
    )


def test_search_advanced_accounting_month(client, db, sample_account, sample_category):
    from datetime import date

    # Counts toward 2026-01 / 2025-12 (shifted back) / 2026-03 (shifted across a year end too).
    _make_transaction(db, sample_account, sample_category, date=date(2026, 1, 15))
    _make_transaction(
        db, sample_account, sample_category, date=date(2026, 1, 2), accounting_month_offset=-1
    )
    _make_transaction(
        db, sample_account, sample_category, date=date(2025, 12, 20), accounting_month_offset=3
    )

    assert _count(client, {"field": "accounting_month", "operator": "on", "value": "2026-01"}) == 1
    assert _count(client, {"field": "accounting_month", "operator": "on", "value": "2025-12"}) == 1
    assert _count(client, {"field": "accounting_month", "operator": "on", "value": "2026-03"}) == 1
    assert (
        _count(client, {"field": "accounting_month", "operator": "before", "value": "2026-01"}) == 1
    )
    assert (
        _count(client, {"field": "accounting_month", "operator": "after", "value": "2025-12"}) == 2
    )
    assert (
        _count(
            client,
            {
                "field": "accounting_month",
                "operator": "between",
                "value": "2026-02",
                "value2": "2025-12",
            },
        )
        == 2
    )


def test_search_advanced_accounting_month_bad_value_is_422(client):
    body = {"conditions": [{"field": "accounting_month", "operator": "on", "value": "2026-13"}]}
    assert client.post("/api/transactions/search", json=body).status_code == 422


def test_search_between_missing_second_bound_is_422_not_500(client):
    for field, value in (("date", "2026-09-01"), ("amount", 1)):
        body = {"conditions": [{"field": field, "operator": "between", "value": value}]}
        response = client.post("/api/transactions/search", json=body)
        assert response.status_code == 422, (field, response.text)


def test_search_match_mode_all_vs_any(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Alpha", amount=10.0)
    _make_transaction(db, sample_account, sample_category, payee="Beta", amount=999.0)
    _make_transaction(db, sample_account, sample_category, payee="Gamma", amount=500.0)

    conditions = [
        {"field": "payee", "operator": "equals", "value": "alpha"},
        {"field": "amount", "operator": "eq", "value": 999.0},
    ]

    response = client.post(
        "/api/transactions/search", json={"conditions": conditions, "match_mode": "all"}
    )
    assert response.json()["total"] == 0

    response = client.post(
        "/api/transactions/search", json={"conditions": conditions, "match_mode": "any"}
    )
    data = response.json()
    assert data["total"] == 2
    payees = {item["payee"] for item in data["items"]}
    assert payees == {"Alpha", "Beta"}


def test_search_groups_mix_and_with_or(
    client, db, sample_account, sample_account_2, sample_category
):
    """A group is one bracketed condition with its own match mode: "account
    is X AND (payee contains A OR payee contains B)"."""
    _make_transaction(db, sample_account, sample_category, payee="Deliveroo", amount=-20.0)
    _make_transaction(db, sample_account, sample_category, payee="Europcar", amount=-80.0)
    _make_transaction(db, sample_account, sample_category, payee="Carrefour", amount=-30.0)
    other = _make_transaction(db, sample_account, sample_category, payee="Deliveroo", amount=-5.0)
    other.account_id = sample_account_2.id
    db.commit()

    group = {
        "match_mode": "any",
        "conditions": [
            {"field": "payee", "operator": "contains", "value": "deliveroo"},
            {"field": "payee", "operator": "contains", "value": "europcar"},
        ],
    }
    response = client.post(
        "/api/transactions/search",
        json={
            "conditions": [
                {"field": "account_id", "operator": "in", "value": [sample_account.id]},
                group,
            ],
            "match_mode": "all",
        },
    )
    assert response.status_code == 200, response.text
    assert sorted(i["amount"] for i in response.json()["items"]) == [-80.0, -20.0]

    # An empty group, or a bad condition inside one, is refused.
    for bad in (
        {"match_mode": "any", "conditions": []},
        {"conditions": [{"field": "payee", "operator": "gt", "value": 1}]},
    ):
        response = client.post("/api/transactions/search", json={"conditions": [bad]})
        assert response.status_code == 422, response.text


def test_search_advanced_per_user_split_fields(
    client, sample_account_with_user, sample_category, sample_user, sample_user2
):
    # sample_user owns the account outright; the split is 3:1 between the two.
    def make(payee, weights):
        response = client.post(
            "/api/transactions",
            json={
                "account_id": sample_account_with_user.id,
                "category_id": sample_category.id,
                "date": "2026-01-15",
                "payee": payee,
                "amount": -100.0,
                "split_weights": [{"user_id": uid, "weight": w} for uid, w in weights],
            },
        )
        assert response.status_code == 201

    make("Shared", [(sample_user.id, 3), (sample_user2.id, 1)])
    make("Mine only", [(sample_user.id, 1)])

    def payees(field, user, operator, value, value2=None):
        condition = {"field": field, "user_id": user.id, "operator": operator, "value": value}
        if value2 is not None:
            condition["value2"] = value2
        response = client.post("/api/transactions/search", json={"conditions": [condition]})
        assert response.status_code == 200, response.json()
        return {item["payee"] for item in response.json()["items"]}

    assert payees("split_weight", sample_user, "eq", 3) == {"Shared"}
    # Left out of a split reads as a weight and a share of 0.
    assert payees("split_weight", sample_user2, "eq", 0) == {"Mine only"}
    assert payees("split_share", sample_user2, "lt", 0) == {"Shared"}
    assert payees("split_share", sample_user, "between", -80, -70) == {"Shared"}
    # Balance = share - amount x ownership: owner -75 - (-100) = +25, the other one -25.
    assert payees("split_balance", sample_user, "eq", 25) == {"Shared"}
    assert payees("split_balance", sample_user2, "eq", -25) == {"Shared"}
    assert payees("split_balance", sample_user, "eq", 0) == {"Mine only"}
    assert payees("split_balance", sample_user, "gt", 0) == {"Shared"}
    # The (abs) variants read the same figures without their sign.
    assert payees("split_share_abs", sample_user, "eq", 75) == {"Shared"}
    assert payees("split_share_abs", sample_user2, "gt", 20) == {"Shared"}
    assert payees("split_balance_abs", sample_user2, "eq", 25) == {"Shared"}
    assert payees("split_balance_abs", sample_user, "eq", 25) == {"Shared"}
    assert payees("split_balance_abs", sample_user, "lt", 1) == {"Mine only"}


def test_search_advanced_account_and_category_in(client, db, sample_account, sample_category):
    from models import Account, Category

    other_account = Account(name="Other", type="Checking", currency="EUR")
    other_category = Category(name="Other cat", type="Expense")
    db.add_all([other_account, other_category])
    db.commit()
    _make_transaction(db, sample_account, sample_category, payee="A1")
    _make_transaction(db, other_account, other_category, payee="B2")
    _make_transaction(db, other_account, sample_category, payee="B1", category_id=None)

    def payees(field, operator, value):
        response = client.post(
            "/api/transactions/search",
            json={"conditions": [{"field": field, "operator": operator, "value": value}]},
        )
        assert response.status_code == 200, response.json()
        return {item["payee"] for item in response.json()["items"]}

    assert payees("account_id", "in", [sample_account.id, other_account.id]) == {"A1", "B2", "B1"}
    assert payees("account_id", "not_in", [sample_account.id]) == {"B2", "B1"}
    assert payees("category_id", "in", [sample_category.id, other_category.id]) == {"A1", "B2"}
    # A null in the list is "Uncategorized".
    assert payees("category_id", "in", [other_category.id, None]) == {"B2", "B1"}
    assert payees("category_id", "in", [None]) == {"B1"}
    # Like "is not", "not in" leaves out the uncategorized rows unless they are named.
    assert payees("category_id", "not_in", [sample_category.id]) == {"B2"}
    assert payees("category_id", "not_in", [sample_category.id, None]) == {"B2"}
    assert payees("category_id", "not_in", [None]) == {"A1", "B2"}


def test_search_simple_account_and_category_lists(client, db, sample_account, sample_category):
    from models import Account, Category

    other_account = Account(name="Other", type="Checking", currency="EUR")
    third_account = Account(name="Third", type="Checking", currency="EUR")
    other_category = Category(name="Other cat", type="Expense")
    db.add_all([other_account, third_account, other_category])
    db.commit()
    _make_transaction(db, sample_account, sample_category, payee="A1")
    _make_transaction(db, other_account, other_category, payee="B2")
    _make_transaction(db, third_account, sample_category, payee="C0", category_id=None)

    def payees(**body):
        response = client.post("/api/transactions/search", json=body)
        assert response.status_code == 200, response.json()
        return {item["payee"] for item in response.json()["items"]}

    assert payees(account_ids=[sample_account.id, other_account.id]) == {"A1", "B2"}
    assert payees(category_ids=[sample_category.id, other_category.id]) == {"A1", "B2"}
    # Uncategorized ticked with categories: either.
    assert payees(category_ids=[other_category.id], uncategorized=True) == {"B2", "C0"}
    assert payees(uncategorized=True) == {"C0"}
    assert payees(
        account_ids=[third_account.id, sample_account.id], category_ids=[sample_category.id]
    ) == {"A1"}


def test_search_in_operator_needs_a_list_422(client):
    for condition in (
        {"field": "account_id", "operator": "in", "value": 3},
        {"field": "account_id", "operator": "in", "value": []},
        {"field": "account_id", "operator": "eq", "value": [3]},
        {"field": "payee", "operator": "in", "value": [3]},
    ):
        response = client.post("/api/transactions/search", json={"conditions": [condition]})
        assert response.status_code == 422, condition


def test_search_advanced_amount_abs(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Out", amount=-150.0)
    _make_transaction(db, sample_account, sample_category, payee="In", amount=150.0)
    _make_transaction(db, sample_account, sample_category, payee="Small", amount=-20.0)

    def payees(operator, value, value2=None):
        condition = {"field": "amount_abs", "operator": operator, "value": value}
        if value2 is not None:
            condition["value2"] = value2
        response = client.post("/api/transactions/search", json={"conditions": [condition]})
        assert response.status_code == 200, response.json()
        return {item["payee"] for item in response.json()["items"]}

    assert payees("gt", 100) == {"Out", "In"}
    assert payees("eq", 150) == {"Out", "In"}
    assert payees("between", 10, 30) == {"Small"}


def test_search_per_user_field_without_user_422(client):
    response = client.post(
        "/api/transactions/search",
        json={
            "conditions": [{"field": "split_share", "operator": "gt", "value": 0}],
        },
    )
    assert response.status_code == 422


def test_search_invalid_operator_for_field_422(client):
    response = client.post(
        "/api/transactions/search",
        json={
            "conditions": [{"field": "payee", "operator": "gt", "value": "x"}],
        },
    )
    assert response.status_code == 422


def test_search_malformed_amount_value_422(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category)
    response = client.post(
        "/api/transactions/search",
        json={
            "conditions": [{"field": "amount", "operator": "eq", "value": "not-a-number"}],
        },
    )
    assert response.status_code == 422


def test_search_malformed_date_value_422(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category)
    response = client.post(
        "/api/transactions/search",
        json={
            "conditions": [{"field": "date", "operator": "on", "value": "not-a-date"}],
        },
    )
    assert response.status_code == 422


def test_search_pagination(client, db, sample_account, sample_category):
    for i in range(5):
        _make_transaction(db, sample_account, sample_category, payee=f"Payee {i}", amount=float(i))

    response = client.post(
        "/api/transactions/search",
        json={"page": 1, "page_size": 2, "sort_by": "amount", "sort_dir": "asc"},
    )
    data = response.json()
    assert data["total"] == 5
    assert data["total_pages"] == 3
    assert [item["amount"] for item in data["items"]] == [0.0, 1.0]

    response = client.post(
        "/api/transactions/search",
        json={"page": 2, "page_size": 2, "sort_by": "amount", "sort_dir": "asc"},
    )
    data = response.json()
    assert [item["amount"] for item in data["items"]] == [2.0, 3.0]

    response = client.post("/api/transactions/search", json={"page": 10, "page_size": 2})
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 5


def test_search_page_size_clamped_to_max(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category)
    response = client.post("/api/transactions/search", json={"page_size": 500})
    assert response.json()["page_size"] == 200


def test_search_unpaginated_returns_all_matching_rows(client, db, sample_account, sample_category):
    for i in range(5):
        _make_transaction(db, sample_account, sample_category, payee=f"Payee {i}", amount=float(i))

    response = client.post(
        "/api/transactions/search",
        json={
            "page": 2,
            "page_size": 2,
            "unpaginated": True,
            "sort_by": "amount",
            "sort_dir": "asc",
        },
    )
    data = response.json()
    assert data["total"] == 5
    assert data["page"] == 1
    assert data["page_size"] == 5
    assert data["total_pages"] == 1
    assert [item["amount"] for item in data["items"]] == [0.0, 1.0, 2.0, 3.0, 4.0]


def test_search_unpaginated_still_applies_filters(
    client, sample_account_with_user, sample_user, sample_category, db
):
    _make_transaction(db, sample_account_with_user, sample_category, payee="User Specific")

    response = client.post(
        "/api/transactions/search", json={"user_id": sample_user.id, "unpaginated": True}
    )
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["payee"] == "User Specific"


def test_search_sort_by_amount_asc(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="High", amount=100.0)
    _make_transaction(db, sample_account, sample_category, payee="Low", amount=1.0)

    response = client.post(
        "/api/transactions/search", json={"sort_by": "amount", "sort_dir": "asc"}
    )
    data = response.json()
    assert [item["payee"] for item in data["items"]] == ["Low", "High"]


def test_search_date_order_flips_and_breaks_ties_by_id(client, db, sample_account, sample_category):
    from datetime import date

    old = _make_transaction(db, sample_account, sample_category, payee="Old", date=date(2026, 1, 1))
    same_a = _make_transaction(
        db, sample_account, sample_category, payee="Same A", date=date(2026, 6, 1)
    )
    same_b = _make_transaction(
        db, sample_account, sample_category, payee="Same B", date=date(2026, 6, 1)
    )

    def ids(sort_dir, page):
        response = client.post(
            "/api/transactions/search", json={"sort_dir": sort_dir, "page": page, "page_size": 2}
        )
        return [t["id"] for t in response.json()["items"]]

    assert ids("desc", 1) + ids("desc", 2) == [same_b.id, same_a.id, old.id]
    assert ids("asc", 1) + ids("asc", 2) == [old.id, same_a.id, same_b.id]


def test_search_filtered_by_user(
    client, sample_account_with_user, sample_user, sample_category, db
):
    _make_transaction(db, sample_account_with_user, sample_category, payee="User Specific")

    response = client.post("/api/transactions/search", json={"user_id": sample_user.id})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["payee"] == "User Specific"


def test_search_filtered_by_user_no_match(client, sample_user):
    response = client.post("/api/transactions/search", json={"user_id": sample_user.id})
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_search_simple_uncategorized(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Filed")
    _make_transaction(db, sample_account, sample_category, payee="Loose", category_id=None)

    data = client.post("/api/transactions/search", json={"uncategorized": True}).json()
    assert [t["payee"] for t in data["items"]] == ["Loose"]


def test_search_advanced_category_is_none(client, db, sample_account, sample_category):
    _make_transaction(db, sample_account, sample_category, payee="Filed")
    _make_transaction(db, sample_account, sample_category, payee="Loose", category_id=None)

    def payees(operator):
        body = {"conditions": [{"field": "category_id", "operator": operator, "value": None}]}
        return [
            t["payee"] for t in client.post("/api/transactions/search", json=body).json()["items"]
        ]

    assert payees("eq") == ["Loose"]
    assert payees("ne") == ["Filed"]
