"""Automatic rules: conditions to match a transaction, actions to apply to it.

Business logic only; the endpoints live in routers/transaction_rules.py. (Not
to be confused with `rules.py`, which holds input validation.)

A rule is the Transactions screen's advanced filter plus a bulk edit, run on
its own, the way a mail client's rules are. **Conditions** are
`FilterCondition`s — the very objects the advanced filter sends — combined by
the rule's `match_mode`, some of them possibly bracketed in a `ConditionGroup`
with a match mode of its own ("account is X AND (payee contains A OR B)"). **Actions** (`RuleActions`) are the bulk edit's
fields plus a payee rename; moving to another account and deleting are left
out on purpose, since nothing should do either unseen.

**Applied in three places**, like the categorisation model: bank sync,
silently and systematically on the rows it just created (after the model, so
a rule wins over it); the CSV/QIF import preview, which shows what the rules
would change and applies it unless switched off; and a selection on the
Transactions screen, with a before/after per row.

How several rules combine: every enabled rule runs, in `position` order, and
each one's conditions are read against the row *as the earlier rules left
it*, so a later rule wins on a field both set and one rule can build on
another's rename. A rule leaves `reconciled` alone unless one of its actions
sets it: renaming an already-reconciled row must not send it back to review
(new rows from a sync or an import arrive unreconciled anyway).

Conditions have to be evaluated in Python rather than in SQL, since the
import preview runs them on rows that exist only in a CSV. `_matches` mirrors
`filtering.build_condition_expr` operator for operator, including SQL's
treatment of NULL: a condition on an empty field never matches, not even
"not equals"; only "does not contain" does, an empty field containing nothing.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import date, datetime

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

import cache_service
import split_engine
import tags as tag_service
from audit import TRACKED_FIELDS, _jsonify, diff_splits, record_transaction_history
from filtering import coerce_bool, month_index
from models import (
    AccountSplitWeight,
    Category,
    CategorySplit,
    GlobalSplitWeight,
    Tag,
    Transaction,
    TransactionRule,
    TransactionSplit,
    User,
)
from schemas import (
    BOOL_FIELDS,
    DATE_FIELDS,
    MONTH_FIELDS,
    TAG_FIELDS,
    TEXT_FIELDS,
    ConditionGroup,
    ConditionItem,
    FilterCondition,
    RuleActions,
    RuleOutcomeOut,
)

logger = logging.getLogger(__name__)

# What the history rows written here record as their source.
HISTORY_SOURCE = "rule"

# The row attributes a condition can read or an action can write.
_STATE_FIELDS = (
    "payee",
    "memo",
    "raw_label",
    "amount",
    "date",
    "account_id",
    "category_id",
    "accounting_month_offset",
    "reconciled",
    "raw_counterparty",
    "raw_transaction_code",
    "raw_merchant_category_code",
    "raw_merchant_location",
    "raw_initiated_date",
    "raw_booking_date",
)


@dataclass
class Outcome:
    """What the rules would do to one row: the fields that end up different,
    the split a rule set (if any), and which rules matched."""

    fields: dict = field(default_factory=dict)
    split_weights: dict[int, int] | None = None
    split_source: str | None = None
    # Tags a rule adds that the row did not carry, in the order added.
    add_tag_ids: list[int] = field(default_factory=list)
    rule_ids: list[int] = field(default_factory=list)
    rule_names: list[str] = field(default_factory=list)

    @property
    def changes_anything(self) -> bool:
        return bool(self.fields) or self.split_weights is not None or bool(self.add_tag_ids)


def load_rules(db: Session, rule_ids: list[int] | None = None) -> list[TransactionRule]:
    """The rules to run, in their order: every enabled one, or exactly the
    given ones (enabled or not) when a person picked them by hand."""
    query = select(TransactionRule)
    if rule_ids is None:
        query = query.where(TransactionRule.enabled.is_(True))
    else:
        query = query.where(TransactionRule.id.in_(rule_ids))
    return list(db.scalars(query.order_by(TransactionRule.position, TransactionRule.id)).all())


def _coerce_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _wildcard_regex(value: str) -> str:
    """Regex for a text condition's value, mirroring filtering.like_pattern():
    `*` is any run of characters, `?` exactly one, everything else literal."""
    return re.escape(value).replace(r"\*", ".*").replace(r"\?", ".")


def _matches(condition: FilterCondition, state: dict) -> bool:
    if condition.field in TAG_FIELDS:
        # Mirrors filtering.build_condition_expr(): with no tag named, "is"
        # means "carries no tag" and "is not" "carries some tag".
        tag_ids = state.get("tag_ids") or set()
        if condition.value in (None, ""):
            return bool(tag_ids) == (condition.operator == "ne")
        return (int(float(condition.value)) in tag_ids) == (condition.operator == "eq")
    current = state.get(condition.field)
    if condition.field in MONTH_FIELDS:
        # Mirrors filtering._month_expr() on the row's date + offset.
        if state.get("date") is None:
            return False
        d = _coerce_date(state["date"])
        current = d.year * 12 + d.month - 1 + int(state.get("accounting_month_offset") or 0)
        value = month_index(condition.value)
        if condition.operator == "between":
            low, high = sorted((value, month_index(condition.value2)))
            return low <= current <= high
        return {"on": current == value, "before": current < value, "after": current > value}[
            condition.operator
        ]
    if condition.field == "amount_abs":
        current = None if state.get("amount") is None else abs(float(state["amount"]))
    if condition.operator in ("in", "not_in"):
        # Mirrors filtering._list_expr(): None in the list is "no value";
        # "not in" never matches a row with no value.
        ids = {int(v) for v in condition.value if v is not None}
        if condition.operator == "in":
            return (current is None and None in condition.value) or (
                current is not None and int(current) in ids
            )
        return current is not None and int(current) not in ids
    if (
        condition.field == "category_id"
        and condition.value is None
        and condition.operator in ("eq", "ne")
    ):
        # Mirrors filtering.build_condition_expr(): no category named means
        # "is uncategorized" / "has a category".
        return (current is None) == (condition.operator == "eq")
    op = condition.operator
    if current is None:
        return op == "not_contains"
    if condition.field in BOOL_FIELDS:
        return bool(current) == coerce_bool(condition.value)
    if condition.field in TEXT_FIELDS:
        text, value = str(current).lower(), str(condition.value).lower()
        if op in ("equals", "not_equals"):
            return (text == value) == (op == "equals")
        pattern = _wildcard_regex(value)
        return bool(
            {
                "contains": re.search(pattern, text, re.DOTALL),
                "not_contains": not re.search(pattern, text, re.DOTALL),
                "starts_with": re.match(pattern, text, re.DOTALL),
                "ends_with": re.search(f"(?:{pattern})\\Z", text, re.DOTALL),
            }[op]
        )
    if condition.field in DATE_FIELDS:
        current = _coerce_date(current)
        value = _coerce_date(condition.value)
        if op == "between":
            low, high = sorted((value, _coerce_date(condition.value2)))
            return low <= current <= high
        return {"on": current == value, "before": current < value, "after": current > value}[op]
    current, value = float(current), float(condition.value)
    if op == "between":
        low, high = sorted((value, float(condition.value2)))
        return low <= current <= high
    return {
        "eq": current == value,
        "ne": current != value,
        "gt": current > value,
        "gte": current >= value,
        "lt": current < value,
        "lte": current <= value,
    }[op]


def rule_matches(rule: TransactionRule, state: dict) -> bool:
    conditions = _CONDITIONS.validate_python(rule.conditions or [])
    if not conditions:
        # Refused on save; an archive could still carry one. A rule with no
        # condition would rewrite every transaction, so it matches nothing.
        return False
    return _items_match(conditions, rule.match_mode, state)


_CONDITIONS = TypeAdapter(list[ConditionItem])


def _items_match(
    items: list[FilterCondition | ConditionGroup], match_mode: str, state: dict
) -> bool:
    """Mirrors filtering.build_where_clause(): a group is one bracketed
    condition, joined inside by its own match mode."""
    results = (
        _items_match(c.conditions, c.match_mode, state)
        if isinstance(c, ConditionGroup)
        else _matches(c, state)
        for c in items
    )
    return all(results) if match_mode == "all" else any(results)


@dataclass
class Tiers:
    """The three split-weight tiers as they stand now, read once per batch so
    a rule naming a tier follows whatever the tier says today."""

    global_weights: dict[int, int] = field(default_factory=dict)
    by_account: dict[int, dict[int, int]] = field(default_factory=dict)
    by_category: dict[int, dict[int, int]] = field(default_factory=dict)

    @classmethod
    def load(cls, db: Session) -> "Tiers":
        tiers = cls()
        for w in db.scalars(select(GlobalSplitWeight).where(GlobalSplitWeight.weight > 0)).all():
            tiers.global_weights[w.user_id] = w.weight
        for w in db.scalars(select(AccountSplitWeight).where(AccountSplitWeight.weight > 0)).all():
            tiers.by_account.setdefault(w.account_id, {})[w.user_id] = w.weight
        for w in db.scalars(select(CategorySplit).where(CategorySplit.weight > 0)).all():
            tiers.by_category.setdefault(w.category_id, {})[w.user_id] = w.weight
        return tiers

    def resolve(
        self, tier: str, account_id: int | None, category_id: int | None
    ) -> tuple[str, dict[int, int]]:
        """(source, weights) for a tier on a row; empty weights when that tier
        is not configured for it. "default" mirrors
        split_engine.resolve_default_weights()."""
        account = self.by_account.get(account_id, {}) if account_id is not None else {}
        category = self.by_category.get(category_id, {}) if category_id is not None else {}
        if tier == "account":
            return "account", account
        if tier == "category":
            return "category", category
        if tier == "global":
            return "global", self.global_weights
        if account:
            return "account", account
        if category:
            return "category", category
        return "global", self.global_weights


def evaluate(
    rules: list[TransactionRule],
    row,
    *,
    known_categories: set[int],
    known_users: set[int],
    tiers: Tiers | None = None,
    known_tags: set[int] | None = None,
) -> Outcome:
    """Run the rules over one row (a Transaction or anything carrying the same
    attributes) without touching it.

    An action naming a category or user that has since been deleted is
    skipped rather than written, so a stale rule cannot break a sync. A split
    named by tier is resolved once every rule has run, against the row's final
    account and category, and skipped if that tier is not configured for it.
    """
    original = {f: getattr(row, f, None) for f in _STATE_FIELDS}
    state = dict(original)
    # A row read from a file (the import preview) carries no tag yet.
    original_tags = {t.id for t in getattr(row, "tags", None) or []}
    state["tag_ids"] = set(original_tags)
    outcome = Outcome()
    split_tier = None
    for rule in rules:
        if not rule_matches(rule, state):
            continue
        actions = RuleActions.model_validate(rule.actions or {})
        if actions.payee is not None:
            state["payee"] = actions.payee
        if actions.category_id is not None and actions.category_id in known_categories:
            state["category_id"] = actions.category_id
        if actions.accounting_month_offset is not None:
            state["accounting_month_offset"] = actions.accounting_month_offset
        if actions.reconciled is not None:
            state["reconciled"] = actions.reconciled
        if actions.split_weights:
            weights = {
                w.user_id: w.weight for w in actions.split_weights if w.user_id in known_users
            }
            if weights and sum(weights.values()) > 0:
                outcome.split_weights = weights
                outcome.split_source = actions.split_source or "custom"
                split_tier = None
        if actions.split_tier is not None:
            split_tier = actions.split_tier
            outcome.split_weights, outcome.split_source = None, None
        for tag_id in actions.add_tag_ids or []:
            if (known_tags is None or tag_id in known_tags) and tag_id not in state["tag_ids"]:
                state["tag_ids"].add(tag_id)
                outcome.add_tag_ids.append(tag_id)
        outcome.rule_ids.append(rule.id)
        outcome.rule_names.append(rule.name)

    if split_tier is not None and tiers is not None:
        source, weights = tiers.resolve(split_tier, state["account_id"], state["category_id"])
        weights = {uid: w for uid, w in weights.items() if uid in known_users}
        if weights:
            outcome.split_weights, outcome.split_source = dict(weights), source

    outcome.fields = {
        f: state[f]
        for f in ("payee", "category_id", "accounting_month_offset", "reconciled")
        if state[f] != original[f]
    }
    return outcome


def evaluate_many(db: Session, rules: list[TransactionRule], rows: list) -> list[Outcome]:
    known_categories = set(db.scalars(select(Category.id)).all())
    known_users = set(db.scalars(select(User.id)).all())
    known_tags = set(db.scalars(select(Tag.id)).all())
    tiers = Tiers.load(db)
    return [
        evaluate(
            rules,
            row,
            known_categories=known_categories,
            known_users=known_users,
            tiers=tiers,
            known_tags=known_tags,
        )
        for row in rows
    ]


def tag_names(db: Session) -> dict[int, str]:
    return {t.id: t.name for t in db.scalars(select(Tag)).all()}


def outcome_out(
    outcome: Outcome, category_names: dict[int, str], tag_names: dict[int, str] | None = None
) -> RuleOutcomeOut | None:
    """An outcome as the API reports it, or None when it changes nothing."""
    if not outcome.changes_anything:
        return None
    category_id = outcome.fields.get("category_id")
    return RuleOutcomeOut(
        rule_ids=outcome.rule_ids,
        rule_names=outcome.rule_names,
        payee=outcome.fields.get("payee"),
        category_id=category_id,
        category_name=category_names.get(category_id) if category_id is not None else None,
        accounting_month_offset=outcome.fields.get("accounting_month_offset"),
        reconciled=outcome.fields.get("reconciled"),
        split_weights=(
            [{"user_id": uid, "weight": w} for uid, w in sorted(outcome.split_weights.items())]
            if outcome.split_weights is not None
            else None
        ),
        split_source=outcome.split_source,
        add_tag_ids=list(outcome.add_tag_ids) or None,
        add_tag_names=[(tag_names or {}).get(t, str(t)) for t in outcome.add_tag_ids] or None,
    )


def write(
    db: Session,
    transaction: Transaction,
    outcome: Outcome,
    actor_user_id: int | None,
    *,
    fresh: bool = False,
) -> bool:
    """Apply one outcome to a transaction and record a history row. Returns
    whether anything changed. `reconciled` changes only if a rule set it.

    `fresh` marks a row the caller has just created with a split resolved
    before any category was known (the bank sync): when a rule files it under
    a category without setting a split itself, the split is resolved again
    through the usual cascade, which is what a row created with that category
    would have had.
    """
    if not outcome.changes_anything:
        return False
    fields = dict(outcome.fields)

    before = {f: getattr(transaction, f) for f in fields if f in TRACKED_FIELDS}
    for name, value in fields.items():
        setattr(transaction, name, value)
    changes = {
        f: {"old": _jsonify(old), "new": _jsonify(getattr(transaction, f))}
        for f, old in before.items()
        if old != getattr(transaction, f)
    }

    weights, source = outcome.split_weights, outcome.split_source
    if weights is None and fresh and "category_id" in outcome.fields:
        resolved_source, resolved = split_engine.resolve_default_weights(
            db, transaction.category_id, transaction.account_id
        )
        if resolved:
            weights, source = resolved, resolved_source or "custom"
    if weights is not None:
        # Read from the table rather than the relationship, which a caller
        # that has just written the row's first split may hold stale — and
        # flushed first, since that split may not even be in the table yet.
        db.flush()
        existing = {
            s.user_id: (s.weight, s.source)
            for s in db.scalars(
                select(TransactionSplit).where(TransactionSplit.transaction_id == transaction.id)
            ).all()
        }
        splits_diff = diff_splits(existing, {uid: (w, source) for uid, w in weights.items()})
        if splits_diff:
            changes["splits"] = splits_diff
            split_engine.apply_split(db, transaction, weights, source)

    if outcome.add_tag_ids:
        tags_change = tag_service.add_remove_tags(
            transaction, tag_service.load_tags(db, outcome.add_tag_ids), []
        )
        if tags_change:
            changes["tags"] = tags_change

    if not changes:
        return False
    record_transaction_history(
        db, transaction, "updated", actor_user_id, source=HISTORY_SOURCE, changes=changes
    )
    return True


def apply_to(
    db: Session,
    transactions: list[Transaction],
    rules: list[TransactionRule],
    *,
    actor_user_id: int | None = None,
    fresh: bool = False,
) -> list[int]:
    """Run the rules over the given transactions and write what they change.
    Returns the ids changed. Does not commit; invalidates the aggregate cache
    when something changed, so it lands with the caller's commit."""
    if not rules or not transactions:
        return []
    changed = []
    for transaction, outcome in zip(transactions, evaluate_many(db, rules, transactions)):
        if write(db, transaction, outcome, actor_user_id, fresh=fresh):
            changed.append(transaction.id)
    if changed:
        cache_service.invalidate(db, "balances", "charts", "account_totals", "category_usage")
    return changed


def apply_quietly(db: Session, transactions: list[Transaction], *, fresh: bool = False) -> int:
    """`apply_to` with every enabled rule, for a feed that must not fail
    because of a rule (the bank sync): the rows are already imported, and an
    unfiled row beats a sync reported as failed.

    Everything that can realistically fail (reading the rules, evaluating
    them) happens before anything is written, so a failure leaves nothing
    half-applied.
    """
    try:
        rules = load_rules(db)
        if not rules or not transactions:
            return 0
        outcomes = evaluate_many(db, rules, transactions)
    except Exception:
        logger.exception("Automatic rules failed; rows were imported without them")
        return 0
    changed = 0
    for transaction, outcome in zip(transactions, outcomes):
        if write(db, transaction, outcome, None, fresh=fresh):
            changed += 1
    if changed:
        cache_service.invalidate(db, "balances", "charts", "account_totals", "category_usage")
    return changed
