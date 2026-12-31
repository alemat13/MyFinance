# MyFinance User Guide

This guide walks through every screen in MyFinance and how to use it. It's written for
people *using* the app to track household finances — for schema/database details, see
[`data-model.md`](./data-model.md) instead.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Dashboard](#dashboard)
3. [Accounts](#accounts)
4. [Categories](#categories)
5. [Tags](#tags)
6. [Transactions](#transactions)
7. [History](#history)
8. [Users](#users)
9. [Split Weights](#split-weights)
10. [Import](#import)
11. [Bank Sync](#bank-sync)
12. [Auto-categorization](#auto-categorization)
13. [Rules](#rules)
14. [Email alerts](#email-alerts)
15. [Backup & Restore](#backup--restore)
16. [Charts](#charts)
17. [Admin mode](#admin-mode)
18. [Appendix: Validation Rules & Tips](#appendix-validation-rules--tips)

## Getting Started

### First launch

The first time you open MyFinance, a prompt appears asking you to pick who you are from
the list of users. This prompt can't be dismissed without choosing — MyFinance needs to
know which person is "you" so it can filter and personalize views. Your choice is
remembered between visits.

### The header bar

Every screen shares the same header:

- **User selector** — a dropdown showing "All Users" or a specific person. This is the
  single most important control in the app: it decides which accounts, transactions,
  and balances you see everywhere else. Switching users (or back to "All Users") is
  instant and remembered the next time you open the app.
- **Theme toggle** — switches between light and dark mode.

### Navigation

MyFinance shows four primary destinations — **Dashboard**, **Transactions**,
**Accounts**, and **Charts** — plus a **More** button for everything else (Categories,
Tags, History, Users, Split Weights, Import, Bank Sync, Auto-categorization, Rules, Email alerts, Backup &
Restore, and Help). On a phone, the primary
destinations sit in a tab bar fixed to the bottom of the screen and **More** opens a
sheet that slides up from the bottom; on a wider screen, the same buttons sit in a bar
under the header, with **More** opening a panel from the right instead. Either way, the
current screen is reflected in the page URL, so you can bookmark or share a link to a
specific view.

The browser's back button, and Android's back button or edge swipe in the installed app,
work like in a native app: going back closes the open dialog or sheet (a transaction's
detail, **More**, a confirmation) if there is one, and otherwise returns to the previous
screen. It only leaves MyFinance from the first screen you opened.

### Installing MyFinance on your phone

MyFinance can be installed like a native app. On iOS Safari, use **Share → Add to Home
Screen**; on Android Chrome, use the **Install app** prompt (or **⋮ menu → Install
app**). Once installed, it opens in its own window without browser address bars or
tabs, using the icon and name set here.

Opening it with no connection loads the app but no data — every figure comes from the
server, so you get empty screens until you're back online.

### The "Filtering by" banner

Whenever a specific user (not "All Users") is selected, a banner appears at the top of
the active view reading "Filtering by: *Name* · Clear". Click **Clear** to switch back
to "All Users" without opening the dropdown. When a specific user is selected:

- **Accounts** and **Dashboard** only show accounts that person has an ownership share in.
- **Transactions** only shows transactions on an account they own, or where they're
  entitled to a split share, and adds **My share** and **Balance** columns for that
  person (see [Finding transactions](#finding-transactions)).

Every other screen (except Dashboard, which *is* the home screen) also has a **Back**
link to return to the Dashboard.

## Dashboard

The Dashboard is the home screen and gives an at-a-glance summary:

- **Balance widget** — who owes whom. With exactly two users in the household, this
  reads as a plain sentence: "*Alice* owes *Bob* $42.50" (or "All settled up" if the
  net is zero). With more than two users, it instead lists each person's net position
  (green if the household owes them, red if they owe the household), grouped by
  currency for households with accounts in more than one currency.
- **Account cards** — one card per visible account, showing its name, type, and current
  balance (colored green for positive, red for negative), plus, in small grey text
  underneath, the date of its latest transaction ("Last transaction Sep 23", with the
  year added when it isn't the current one), so a bank that stopped syncing stands out.
  An account with no transactions shows no date. Clicking a card (or focusing
  it and pressing Enter or Space) jumps to the **Transactions** screen with the account
  filter already set to that account, so you go straight from a balance to the
  transactions behind it. Any filter left over from an earlier visit to Transactions is
  cleared, so you see that account and nothing else.
- **Recent transactions** — the last 10 transactions across your visible accounts,
  showing date, payee, category, account, amount, and memo if present, as a table on
  wider screens or a list of cards on a phone. Category is shown as a colored icon
  badge (or a gray "Uncategorized" badge if none is set), not just a plain label. A
  transaction split between multiple people shows a "Shared · your share: $X" badge
  when a specific user is selected, so you can tell at a glance what your actual
  liability is versus the transaction's full amount.
- **Net worth** — at the very bottom, what the selected person owns: each open account's
  balance times their ownership percentage (an account they don't own is left out;
  with no one selected, the whole household at 100%), grouped by account type, in the order
  set on the Accounts screen (**Reorder types**; types never placed come after, largest
  first), each with its total and its share of the accounts total. Click a type to
  fold it, click an account to open its transactions. A shared account shows the
  percentage and full balance under its name ("50% of €1,000.00"); an account at zero
  is counted at the bottom instead of listed. Under the accounts total comes the
  person's **Balance** with the rest of the household (what they're owed, or what they
  owe), and the sum of both is the **Net worth**. An investment account counts at its
  balance, which its latest checkpoint keeps at its real value. Archived accounts are
  left out, and each currency gets its own card (no conversion).

## Accounts

Manage your checking accounts, savings accounts, credit cards, and so on.

The accounts table lists **Name, Balance, Currency, Owners, Split weights,** and row
actions, grouped under one collapsible header per account **Type** (with the number of
accounts; click a header to fold it). Accounts are alphabetical inside their group.

The groups show in the order you choose: **Reorder types** (next to **+ New Account**,
shown once there are at least two types) opens a list of every type with up and down
arrows; **Save order** keeps it for the whole household, on every device. The same
order applies wherever accounts are grouped by type: this screen, the account picker
(Transactions, import, bank sync, charts) and the dashboard's **Net worth**. A type you
never placed (a new one, for instance) comes after the placed ones, alphabetically here
and in the picker, largest first in Net worth. With **Show archived** checked, archived accounts appear together under
one **Archived** header at the bottom, sorted by type then name with a small heading
per type.

- The **Owners** column shows each owner as "Name (percentage%)".
- The **Split weights** column shows the account's own split-weight tier, each person
  as "Name weight · share%" (e.g. "Alexandre 3 · 60%"). **Default** means the account
  has none, so new transactions on it are prefilled from the category, then global,
  weights.
- On a phone the table becomes one card per account (name and balance, then owners
  and split weights, then the actions), keeping the same groups; **Edit** opens the
  form inside the card.

- **+ New Account** opens an inline form: name, type, current balance, and currency
  (pick from a curated list of common currencies, or choose "Other…" to type any
  3-letter code).
- **Balance is the account's balance right now**, and it moves on its own: it goes up
  and down as you add, edit, import, or delete transactions on that account. The
  number you type when creating the account is what it's worth at that moment, not a
  figure frozen at creation time.
- If the displayed balance ever drifts from what your bank shows (a missing
  transaction, an import you didn't reconcile), just **Edit** the account and type the
  real balance. That restates the account from today onward and leaves every
  transaction untouched; the balance keeps tracking activity from there.
- For an account whose value moves on its own (investments), record its value with
  a [checkpoint](#checkpoints-account-value) instead: the difference becomes a dated,
  visible gain or loss. Once an account has a checkpoint, its balance can no longer be
  typed here.
- Every account has two independent sub-tables when you add or edit it:
  - An **ownership** sub-table where you add one or more owners and set each one's
    ownership percentage. This is what determines who an account (and its balance)
    shows up for when a specific user is selected, and it drives who's on the hook for
    the "paid" side of the household balance. **The percentages across all owners must
    add up to exactly 100%** before you can save — the form validates this for you.
  - A **Split Weight** sub-table — an optional, separate integer weight per person,
    used only to prefill the split on new transactions for this account (see
    [Split Weights](#split-weights) for how the three weight tiers work together).
    This has nothing to do with ownership: a single-owner account can still have a
    split weight configured, and changing one never affects the other.
- **Edit** turns the row's cells into editable inputs in place; **Delete** asks for
  confirmation first.
- You can't delete an account that still has transactions on it — remove or reassign
  its transactions first.
- **Archive** (once an account is closed) hides it from the Dashboard and from the
  account dropdown when creating a new transaction, without deleting anything — its
  existing transactions, balances, and charts are unaffected. Archived accounts are
  hidden from this list by default; check **Show archived** to see them again and
  click **Unarchive** to bring one back into active use.

### Picking an account

Every account dropdown in the app (the transaction form, the Transactions filters and
advanced conditions, the Auto-categorization selections, Import's default account and
per-row account, and Bank Sync's **Feeds MyFinance account**) is the same picker:

- Accounts are grouped into collapsible sub-menus, one per account **Type** (the
  free-text type on the account form; types differing only by case or trailing spaces
  share a sub-menu), with sub-menus and accounts in alphabetical order. The sub-menu
  holding the current account opens by itself.
- Archived accounts sit together at the bottom in one **Archived** sub-menu, sorted by
  type and then by name, with a small header separating each type. Where archived
  accounts can't be picked (a new transaction, Bank Sync) that sub-menu isn't shown.
- The search box at the top filters across every sub-menu, archived included,
  matching the account's name or its type; **Enter** picks the first match.

## Categories

Categories classify transactions (e.g. Groceries, Rent, Salary). A category can
optionally have **subcategories** — one extra level of grouping (e.g. "Housing" as a
parent with "Rent" and "Home Insurance" underneath). Only two levels are allowed: a
subcategory can't itself have subcategories.

The table lists **Name, Type, Default Split,** and row actions. A category with
subcategories shows a count ("N subcategories") and an expand/collapse arrow; clicking
it reveals the subcategories indented underneath, along with a **+ Add subcategory**
action that opens the New Category form pre-filled with that parent.

Categories are listed most used first, here and in every category dropdown: top-level
categories by how many transactions they hold (their subcategories' included), and
under each one its subcategories by their own count. Equal counts fall back to
alphabetical order.

- **+ New Category** (and Edit) lets you set a name, a type picked from
  **Income**, **Expense** or **Transfer, other** (the Charts page counts only Income and
  Expense; a Transfer, other category stays out of its income and expense figures), an optional **parent category**, a **color** and an
  **icon** (pick from a curated set of finance-themed icons), and an optional
  **default split weight**: a set of per-user integer weights used to prefill the
  split on any new transaction in this category — this is the middle of the three
  weight tiers (see [Split Weights](#split-weights)): an account's own split weight
  beats it, and it beats the household's global split weight. If you don't set one for
  a category, new transactions in it fall back to the global split weight instead.
- Picking a parent category **locks the type field** to match the parent's — a
  subcategory always shares its parent's type. Only a top-level category can be
  chosen as a parent (no 3-level nesting).
- A category that already has subcategories can't be turned into a subcategory
  itself, and its type can't be changed while it still has subcategories.
- Both a parent category and its subcategories can be assigned directly to a
  transaction — picking the most specific one is never required.
- The color and icon show up as a small colored badge wherever the category appears —
  in this table, on Transactions rows, and in the Dashboard's recent transactions.
- **Only a top-level category has a color.** A subcategory always takes its parent's:
  its form has no color picker, and changing the
  parent's color changes all of its subcategories at once. A subcategory moved to the
  top level keeps the color it was showing, which you can then change.
- Weights just need to be zero or greater, with at least one greater than zero — unlike
  ownership, there's no requirement that they add up to any particular total, since
  they're a ratio (e.g. 2:1) rather than a percentage. A subcategory does **not**
  inherit its parent's default split weight — each category's weight tier (if any) is
  its own.
- You can't delete a category that still has transactions assigned to it, or one that
  still has subcategories — delete or reassign those first.

## Tags

Tags are free labels you put on transactions — a trip, a project, a refund to chase —
to find them again later. Unlike a category, a transaction can carry **several tags**,
and a tag means nothing to balances, charts or splits. Tags show as small coloured
`#name` pills under the payee in the Transactions list (on a phone, at the bottom of
each card).

**More → Tags** lists every tag with how many transactions carry it (click the count to
open Transactions filtered on that tag). From there you add a tag, pick its colour,
rename it, or delete it. Deleting a tag removes it from every transaction carrying it,
each one getting a line in its history; the transactions themselves stay. Tag names are
unique (ignoring upper/lower case) and can't contain `,`, `;` or `|`.

Tags are put on transactions in the transaction form, in bulk with Bulk Edit, and by
[rules](#rules); the Tag box in each of them also creates a tag that doesn't exist yet
(type its name and press Enter, or pick **Create tag "…"**).

## Transactions

The most detailed screen in the app — this is where you record and review individual
transactions.

### Finding transactions

Two filtering modes are available:

- **Simple filters**: free-text search over payee/memo, a date range, account and
  category lists where you tick as many as you like (nothing ticked means all; the
  transactions in any ticked account and any ticked category are listed; the category
  list also offers **Uncategorized** for the transactions with no category, which can be
  ticked alongside categories), a **Tag** dropdown
  (**All tags**, **No tag** for the transactions without any, or one tag), a min/max amount range, and a **Reconciled** filter (Any /
  Reconciled only / Unreconciled only — see [Reconciling transactions](#reconciling-transactions)
  below). **Clear** resets all of these.
- **Advanced filters**: build arbitrary AND/OR conditions across payee, memo, amount,
  date, account, or category, each with its own operator (contains, does not contain, equals, between,
  greater/less than, etc.). **+ Add group** adds a group of conditions in brackets with its
  own ALL / ANY, to mix the two: Match ALL with "Account is Compte perso" and an ANY group
  "Payee contains Deliveroo / Payee contains Uber Eats" finds the Deliveroo or Uber Eats
  transactions of that account only. A group goes one level deep, an empty group is
  ignored, and a saved filter or a link keeps its groups. In **contains**, **does not contain**, **starts with** and **ends with** (and in
  the simple filter's search box), `*` stands for any run of characters and `?` for
  exactly one: "Payee contains carte*sncf" finds "CARTE 12/09 SNCF". Every other
  character, `%` and `_` included, is matched as itself. **Account** and **Category** use **is in** / **is not in**
  with a list where you tick as many accounts or categories as you like (the menu stays
  open while you tick; "Category is in Groceries, Restaurants" lists both). Ticking
  **Uncategorized** in a category list stands for the transactions with no category, so
  "Category is in Uncategorized" lists those and "Category is not in Uncategorized" the
  ones that have one. As with every "not" condition, "Category is not in Groceries"
  leaves out the uncategorized transactions unless Uncategorized is ticked too, which
  then excludes them anyway. Likewise "Tag is
  #trip" / "Tag is not #trip", and "Tag is **No tag**" for the untagged transactions, "Tag
  is not No tag" for the ones carrying at least one — useful for more precise or compound searches than the
  simple filters allow. Also offered: **Reconciled** is Yes / No; **Linked** is Yes / No
  (see [Linking transactions](#linking-transactions)); **Accounting month
  shift** (the −3…+3 months set on a transaction, so "≠ 0" lists every shifted one);
  **Accounting month**, the month a transaction counts toward (its date shifted by that
  shift, the way the charts count it), picked as a month;
  **Added on**, the day the transaction reached MyFinance (a bank sync, an import or
  by hand), which is not its own date; and the bank's fields from the "As reported by
  the bank" section: **Original label**, **Counterparty**, **Bank transaction code /
  type**, **Merchant category code**, **Merchant location**, **Purchase date** and
  **Booking date**. A condition on a field the transaction leaves empty never matches,
  not even "not equals"; the one exception is **does not contain**, so "Memo does not
  contain refund" also lists the transactions with no memo. Three conditions read one person's own
  figures on a transaction, picked from a second dropdown: **Split weight of**,
  **Share of** and **Balance of** (share minus the part of the amount that person's
  ownership of the account pays, the same Balance as in the list), with =, ≠, <, >,
  ≤, ≥ or between. **Amount (abs)**, **Share of (abs)** and **Balance of (abs)** read the
  same figures without their sign, so "Amount (abs) > 100" catches a −150 € expense as
  well as a +150 € income. A person left out of a transaction's split counts as weight 0 and
  share 0, so "Split weight of Olivia = 0" lists the transactions she has no part in.
  They work in saved filters too.

**Saved filters.** Once a filter (simple or advanced) is set the way you like, click
**Save filter** and give it a name: it becomes a button right after **Simple** and
**Advanced**, and one click on it puts that filter back, date order (**Newest first** /
**Oldest first**) included. Saved filters are kept by the app
itself, so the same buttons show on your phone and your computer, and they're part of the
backup. The button of the saved filter currently on screen is highlighted, with a pencil to
rename it and a bin to delete it (deleting a saved filter never touches any transaction).
Saving under a name that already exists replaces that filter with the one on screen. On a
computer, drag a saved filter's button onto another to reorder them.

Results are sorted by date, newest first by default. The **Newest first** / **Oldest first**
button at the right of the Simple/Advanced buttons flips the order. An order only goes with a
filter: as soon as no filter is left (**Clear**, or the last advanced condition removed), the
list goes back to newest first, and opening Transactions always starts newest first. Exports and "Select all N" bulk actions cover the
same rows whichever order is shown. Results are paginated (25, 50, or 100 rows per page).
Your filters, sort order, and page are all kept in the page URL, so you can bookmark
or share a specific search.

The results are grouped by date. On a phone, they're shown as a list of cards (payee,
amount, category, account, reconciled toggle, and — when a specific user is selected —
My share/Balance) instead of the table described below, since an eight-column table
doesn't fit a narrow screen; on wider screens it's the table. Either way, tapping or
clicking a transaction opens the same **History** panel: a full audit trail of who
created or edited the transaction and when, and what fields changed. A line that
wasn't somebody typing says so next to the action — `created · bank sync`,
`created · CSV`, `updated · auto` for a change the automatic categorization made,
`updated · rule` for one an [automatic rule](#rules) made,
`updated · divide` — so a category you didn't choose yourself is always traceable to
what put it there. Changes to the transaction's own split weights — set on
creation or edited later — are tracked here too, shown as each involved user's weight
before and after the change, and the same applies to reconciled status changes and to
tags (`tags added: …`, `tags removed: …`, whether by hand, in bulk, by a rule or by
deleting the tag).

When a specific user is selected (not "All Users"), the table adds two columns after
**Amount**:

- **My share** — that person's own share of the transaction, from its split.
- **Balance** — what they actually owe (shown negative) or are owed (shown positive)
  on that one transaction, once account ownership is factored in: their share minus
  the portion of the amount their ownership percentage on that account already covers.
  For example, a €100 joint purchase split 55/45 on an account owned 50/50 leaves a
  Balance of −€5 (they owe €5 to their co-owner); the same purchase paid from an
  account they own 100% leaves a Balance of +€45 (they're owed that back).

These two columns are hidden when "All Users" is selected, since "my share" has no
meaning without a specific person chosen. A bold **Total** row at the bottom of the
table sums Amount, My share, and Balance for the rows currently displayed — it reflects
only the current page, not every result matching your filters across all pages.

### Exporting your transactions

The **Export** button, next to **+ New Transaction** at the top of the page, opens a
menu with **CSV** and **Excel** choices. Either one downloads every transaction
matching your **current filters** — simple or advanced — across **all pages**, not
just the one currently shown (unlike the Total row above). There's no separate export
dialog: it always exports exactly what your current search would return, and both
formats contain identical data — only the file format differs.

The downloaded file (named `myfinance-transactions-<timestamp>.csv` or
`myfinance-transactions-<timestamp>.xlsx` depending on which you pick) includes every
transaction field — ID, Date, Payee, Memo, Amount, Currency, Account, Category,
Accounting Month, Reconciled, Divide Group ID, Tags (the transaction's tag names,
separated by commas) — plus three columns per household
user, always present regardless of which user (or "All Users") is currently selected
in the page's user switcher:

- **Weight `<name>`** — that person's integer split weight on the transaction, blank
  if they're not part of its split at all.
- **Share `<name>`** — their euro share of the transaction, same as **My share**
  above.
- **Balance `<name>`** — what they owe or are owed on that one transaction, same
  formula as **Balance** above (their share minus what their account ownership
  already covers).

In the Excel file, **Date** and **Accounting Month** are real Excel dates (shown as
`dd/mm/yyyy` and `mm/yyyy`), so you can sort, filter and group by them, and amounts
are real numbers. The CSV keeps them as `YYYY-MM-DD` / `YYYY-MM` text.

#### Quick edits on the row

On a wider screen, two fields can be changed straight from the table, without opening
the transaction:

- **Payee**: hover over a row and click the ✏️ pencil next to the payee. It turns into
  a text box: **Enter** (or clicking elsewhere) saves, **Escape** gives up. A blank or
  unchanged payee saves nothing.
- **Category**: click the category on the row to open the category picker (with its
  search box) and choose another one, or *Uncategorized*. The split is kept as it was,
  as when you change the category in the transaction's panel.

The row updates at once and the change shows in its History like any other edit. If
it can't be saved, the list reloads and a message says why. A row edited this way stays
on screen until the list reloads, even if your filter no longer matches it (for
example after filing an uncategorized row). On a phone, tapping the category on a card opens the
same picker (the rest of the card still opens the transaction); the payee is changed
in the transaction's panel.

### Adding or editing a transaction

Clicking **+ New Transaction** or an existing row both open the same panel. The form
captures:

- **Payee** and an optional **memo**, each in a full-width box (the memo wraps long
  text; drag its corner to make it taller).
  Typing at least two characters in **Payee**, or clicking in it when it already
  holds two or more, lists the most recent transactions whose payee, memo or
  original bank label contains that text, newest first, one line per payee and
  category (with that transaction's date and amount, the memo or bank label it
  matched when the payee itself doesn't, and the category it was filed under,
  "Uncategorized" included). The transaction you have open is never suggested.
  Clicking a line, or picking it with the arrow keys and Enter, fills in both the
  payee and the category; Escape closes the list. Keep typing to ignore it.
- Its **category** — picking a category is
  optional; leaving it as "Uncategorized" (the default) is a valid, final choice, and
  such transactions display with a gray "Uncategorized" badge instead of a category
  name. The category field is a searchable dropdown: subcategories are grouped and
  indented under their parent, the parent itself is also selectable, and typing in the
  search box filters the list by category or parent name. The same picker is used for
  the Transactions screen's category filters.
- Its **tags**, in the box under that line: start typing to pick an existing tag, or
  press Enter to create a new one; the × on a tag removes it. See [Tags](#tags).
- An **accounting month**, last on that line — normally a transaction counts toward
  the reporting month it's dated in, but you can shift it up to 3 months earlier or
  later (e.g. a paycheck dated the last day of the month that should count toward next
  month).
- The **date**, the **amount** (negative for an expense, positive for income) and the
  **account** it belongs to. On an existing transaction these three are what the bank
  or the file reported, so they show as one line of plain text at the top of the panel
  and can't be changed. They're editable when creating a transaction, and in
  [admin mode](#admin-mode), where they get their own "Date, amount and account
  (admin)" section just above the split.
- A **Split** section, always visible — no separate "customize" step, and **required**:
  a transaction can't be saved with nobody in the split. It shows one integer
  **weight** per involved person, with a read-only euro amount next to each that
  updates live as you type (each person's share is that person's weight divided by
  the total weight, times the transaction amount, rounded to the cent — any rounding
  remainder goes to the last person so the shares always add up exactly).
  - When you pick a category and account, the weights are prefilled automatically
    from whichever tier applies first: the **category's** default split weight, then
    the **account's**, then the household's **global** weight (see
    [Split Weights](#split-weights)) — the global tier always has at least one
    person in it by default, so a brand-new transaction is never left with an empty
    split even before you configure anything.
  - **Quick-fill buttons** let you pull in weights at any time, overwriting
    whatever's currently in the fields: Global, Account, and Category pull in a
    specific tier's weights (disabled if that tier has nothing configured);
    **Split Evenly** sets weight 1 for every user; and a button per user (named
    after them) assigns weight 1 to that user alone, with no one else in the split.
  - You can also just type your own weight for anyone directly — there's no
    requirement that the numbers add up to anything in particular, or match any tier —
    but you can't remove every row and save; at least one person must remain.
  - Editing an **existing** transaction always starts from its own previously-saved
    weights, never re-prefilled from the category/account/global config as it
    currently stands — the quick-fill buttons are the only way to pull a tier's
    *current* weights into an existing transaction.

The **Delete** button and the **History** panel only appear once the transaction
already exists — there's nothing to delete or show history for while you're still
filling in a new one. Deleting a transaction asks for confirmation first.

#### Checkpoints (account value)

For an account whose value moves on its own (an investment, a life-insurance
policy, a PEA), you don't record every gain or loss: you record what the account
is worth from time to time, from its statement. That's a **checkpoint**.

- To add one, click **+ New Transaction**, pick the account and the date, tick
  **Checkpoint: enter what the account is worth on this date**, and type the
  **Account value** instead of an amount. Give it a payee (e.g. "Valuation") and a
  category as for any transaction: whether it counts as income or expense in the
  charts depends on the category you choose.
- Its **amount** is worked out for you: the value you typed minus the account's
  balance just before that date. A positive amount is a gain, a negative one a loss.
  Transactions dated the same day count as before the checkpoint. So the account's
  balance on that date is exactly the value you typed, and the balance shown on
  Accounts and the Dashboard is the latest checkpoint plus whatever came after it.
- Next to the flag, the list says which period the gain or loss covers: "since"
  the date of the account's previous checkpoint, or "since the account opened" for
  its first one. The detail panel says the same.
- It's marked with a flag next to its payee in the list. Its detail panel has a
  **Checkpoint** section where you can change the value; the amount itself is never
  editable (not even in admin mode), and a checkpoint can't be divided.
- Whenever a transaction dated before a checkpoint is added, changed, moved or
  deleted on that account (by hand, by an import or by the bank sync), the
  checkpoints after it recompute their amounts so that their values still hold.
  The change appears in their history as "updated · checkpoint".
- An import or the bank sync never takes a real transaction for a duplicate of a
  checkpoint, even with the same date and amount.
- On an account that has checkpoints, its balance can't be typed on the Accounts
  screen any more: add a checkpoint instead.

Editing an existing transaction also shows a **Reconciled** checkbox between the
category field and the accounting month — see the next section for what it means. It's not shown while
creating a new transaction, since a transaction is always created unreconciled.

#### "As reported by the bank"

Transactions that came in through **Bank Sync** or **Import** carry a collapsed **As reported by
the bank** section near the bottom of the panel. Expand it to see what the source
actually said, before you renamed anything:

- **Original label** — the label the bank sent, word for word (for a CSV import, the
  file's payee column as it was read). The Payee field is yours to rewrite; this is
  not, so the original wording is still there months later.
- **Counterparty** — who the bank named on the other side. Empty when it named nobody.
- **Bank transaction code** — the bank's own classification of the payment.
- **Merchant category code** — the merchant's MCC, when the bank supplies one.
- **Merchant location** and **Purchase date** — where the purchase happened, and the
  day it happened, which is often a few days before the bank booked it.
- **Booking date** — the day the bank posted the entry. A bank-synced transaction is dated
  by the day it was made, so a transfer sent on a Saturday shows that Saturday as its date
  and the following Monday here. Transactions synced before 25 September 2026 leave it empty.

Outside [admin mode](#admin-mode) none of these can be edited: they are a record of what
the source said, not fields of your own. In admin mode the section is always shown, even
empty, with an **Edit bank fields** button: every field above, plus the source, becomes an
input. **Save bank fields** sends only what you changed (an emptied field is cleared) and
adds an "updated · admin" line to the transaction's History. It changes nothing else: not
the payee, date, amount, split or any balance. A row is simply left out when the source didn't
supply it, and the whole section is hidden for a transaction that has none of them —
anything you typed in by hand, for instance. A CSV import only ever fills in the
**Original label**, since a CSV carries none of the rest. The badge next to the heading
says where the values came from.

### Sharing a transaction on WhatsApp

An existing transaction shows a green WhatsApp icon next to its name at the top of the
panel. Clicking it opens WhatsApp (the app on a phone, WhatsApp Web or Desktop on a
computer) with a message ready to send: the payee in bold, then the date, the amount
(bold), the account, the category, the accounting month when it is shifted, the memo
(in italics, left out when it repeats the payee), the tags, each person's share and
whether it is reconciled, and finally a link that opens this transaction in MyFinance.
You choose the chat in WhatsApp. The message describes the transaction as it was last
saved, so save your edits first if you want them in it.

To share a whole list instead, use **Share on WhatsApp** at the bottom of the
Transactions screen. It takes every transaction the current filters match (all pages,
not only the one shown), lists the first 30 with their date, payee, category and
amount, says how many more there are, gives the total per currency, and ends with a
link that opens the Transactions screen with the same filters.

### Dividing a transaction

**Divide** is a different feature from the **Split** section above, even though both
involve dividing up an amount — don't confuse them:

- **Split** divides a transaction's amount *among the people in your household*. The
  transaction itself still stays as one row, one category, one date.
- **Divide** breaks *one transaction* into *several separate transactions*, each with
  its own amount, category, date, and memo. Use it when a single purchase actually
  covers more than one thing — e.g. a 50€ shopping trip that was really 20€ of party
  supplies and 30€ of groceries — or when part of a transaction's amount should
  really be accounted in a different month.

Open an existing transaction and click **Divide** (next to Delete — it's only
available once the transaction has been saved) to open the Divide panel. It starts
with two parts, pre-filled from the transaction you're dividing: the first part
keeps the full original amount, the second starts at 0. Each part has its own date,
accounting-month offset, payee, memo, amount, and category, editable independently
— so parts can differ by category, by date, by both, or (with matching category and
date) simply peel an amount off into its own row.

- **Add part** appends another row; each row (once there are more than two) can be
  removed again, down to a minimum of two.
- A running **Remaining to allocate** total shows the gap between what's currently
  assigned across all parts and the original transaction's amount, turning red until
  it reaches zero — the parts' amounts must add up exactly to the original amount,
  and every part needs a non-zero amount and a payee before **Divide** is enabled.
- Confirming replaces the original transaction with the parts: the first part reuses
  the original transaction's own id (so its History trail and any bookmarked link to
  it keep working), and the rest become new transactions, each carrying the original
  transaction's tags. Each part's own
  person-split (see [Split Weights](#split-weights)) is filled in automatically from
  the usual category/account/global cascade — open any part afterward to fine-tune it
  like any other transaction.
- Once divided, every part shows a **Divided transaction** section linking to its
  sibling parts, so you can jump between them. A part can be divided again to add
  more siblings to the same group; but if you open one of the *other* parts, its
  Divide button won't appear — divide the original part instead.
- Deleting a part keeps the total right: its amount goes back to the original part
  (shown in that part's History), so the parts still add up to what the bank reported.
  Once no other part remains, the original part is an ordinary transaction again.
  The original part itself can't be deleted while other parts remain; delete those
  first. Bulk delete in admin mode follows the same rules, and removes a group whose
  parts are all selected.

### Linking transactions

Some transactions belong together although each one stays its own row: a transfer
between two of your accounts (−500 € on one, +500 € on the other), a doctor's bill and
what the CPAM and the mutuelle paid back, a shared dinner and what the others refunded.
**Link** groups them so each one shows the others and what they add up to.

- Tick two or more transactions in the list; a **Link** button appears in the selection
  bar. It opens a short window listing them with their **Net** (their amounts added up,
  per currency) and an optional **Name** (e.g. "Dentist March"), then **Link**. The name
  starts filled in with the words every selected payee shares (e.g. "Virement" for
  "Virement vers Livret A" and "Virement depuis Joint Checking"), empty when they share
  none; change or clear it as you like.
- A linked transaction shows a small link icon next to its payee, in the list and on
  the phone's cards.
- Opening one shows a **Linked transactions** section (under the Save button): every
  transaction of the group with its date, account and amount, the group's **Net**
  (with a user selected, **My share** under it in smaller text: that user's split share
  of each transaction, added up), and a click on any of them opens it. The pencil renames the group. **Unlink this one**
  takes the open transaction out; **Unlink all** dissolves the group. A group needs two
  transactions, so taking one out of a group of two dissolves it, and so does deleting
  one of them.
- To add a transaction to an existing group, tick it together with any transaction
  already in that group and press **Link**: it joins the group. Ticking transactions
  from two different groups merges them into one.
- A transaction belongs to one group at most. Linking changes nothing else: amounts,
  categories, splits, balances and charts stay exactly as they were (a refund filed
  under the same category as the expense already reduces it in the charts, and a
  transfer filed as "Transfer, other" already counts for nothing).
- Every link and unlink shows in the transaction's History (and on the History screen,
  origin **Links**). The advanced filter's **Linked** is Yes / No condition lists the
  linked transactions, or the ones still on their own.

Linking is a different thing from [Dividing a transaction](#dividing-a-transaction),
which turns one transaction into several new ones.

### Pending transactions

When a [synced bank](#bank-sync) reports transactions it hasn't booked yet (a card payment
from yesterday, today's incoming transfer, a card pre-authorisation such as a rental
deposit), they appear in a **Pending** box above the transaction list, hatched and greyed.
They are not booked yet: they count in **no balance**, chart or split, and they
are refreshed at every sync. With a single account in the account filter, the box also
shows the **Projected balance**: the account's balance plus what is still pending.

Some banks don't hand their scheduled direct debits to open banking at all, even when
their own app shows them as upcoming, so the box shows only what the bank sends.

Click a pending transaction to set its **payee**, **category** and **split** ahead of time
(the split works as on any transaction: quick-fill buttons, weights per person, each
person's share shown; left alone, it follows the category).

If you use [automatic categorisation](#auto-categorization) or automatic rules, a pending
transaction already shows what they suggest (payee, category, split), marked with a small
sparkle. A suggestion is only a preview: what you change in the window is yours and wins;
what you leave as suggested is worked out again on the booked transaction, whose bank wording
is often cleaner. When the
bank books it, MyFinance finds the booked transaction it became and applies your changes there
(they show in [History](#history) as *Pending transaction*):

- by the bank's identifier when the bank keeps the same one, even if the amount moved
  (a fuel pre-authorisation booked at what you actually spent);
- otherwise by the same amount within a week, provided exactly one new transaction fits.

When it can't tell for sure, the pending transaction stays in the box marked **To reconcile**:
open it, adjust the payee, category or split if needed, then pick the right transaction
with **This one**, or **Dismiss** it if it was
cancelled. One left alone disappears after two weeks. A pending transaction you never
edited simply disappears once the bank stops reporting it, whether it was booked or
cancelled (a released deposit, for example).

[Email alerts](#email-alerts) also list the new pending transactions, greyed, after the
booked ones of their account.

### Reconciling transactions

"Reconciled" marks a transaction as reviewed and validated by you — for example,
after checking it against your bank statement. It's purely manual: MyFinance never
sets or clears it on its own. Every new transaction, whether entered by hand or
brought in via [CSV or QIF import](#import), starts out **unreconciled**.

There are three ways to mark a transaction reconciled (or un-reconciled again):

- Click the small circle icon next to a transaction's payee in the results table —
  a filled green check means reconciled, an empty outline means not. Clicking it
  toggles that one transaction immediately, without opening its detail panel.
  Reconciled rows are also shown slightly dimmed, so the transactions still needing
  review stand out.
- Open the transaction and check/uncheck **Reconciled**, alongside its other fields.
- Use **Bulk Edit** (below) to mark many transactions at once.

Tip: if your filter is set to "Unreconciled only" and you mark the matching
transactions as reconciled (via the inline icon or Bulk Edit), they'll disappear
from the list as soon as the change applies, since they no longer match the filter.

### Bulk editing transactions

Select multiple transactions using the checkboxes in the results table — a checkbox
in the header selects or deselects every transaction currently shown on the page
(selection is per-page; it doesn't carry over when you change page or filters). On a
phone, where the list is a stack of cards rather than a table, there's no header row:
tick one card first, then use the **Select all** button that appears in the selection
bar to extend it to every transaction on the page. Once
at least one row is selected, a bar appears above the table showing how many are
selected, with **Bulk Edit**, **Categorize**, **Apply rules** and **Clear selection** buttons, plus
**Delete selected** in [admin mode](#admin-mode).

**Bulk Edit** opens a dialog with six independent, optional changes you can apply
together in a single save. When every transaction on the page is selected and the
current filters match more than one page, the dialog shows **Select all N
transactions** next to the selected count: click it to apply the edit to every
transaction the filters match, on every page, not just the ones shown (**Select only
the 50** goes back). If the number of matching transactions changes before you save
(a bank sync just brought new ones in), the save is refused and you're asked to reload
the list, so nothing you didn't see counted gets edited.

- **Category** — leave this off to keep each transaction's own category unchanged;
  turn it on to set every selected transaction to the same category (including
  explicitly choosing "Uncategorized").
- **Rename** — leave this off to keep each transaction's own payee; turn it on and
  type a new payee to give every selected transaction that same name (for example to
  turn a batch of `CARTE 12/09 SNCF`, `PRLV SNCF CONNECT`… into plain `SNCF`). Only
  the payee changes: memos and the original bank label are kept, and the change shows
  in each transaction's history. The name can't be left blank. Three buttons above
  the text pick what it does: **Replace** (the default) sets it as the payee;
  **Prepend** adds it in front of each transaction's own payee and **Append** after
  it, so each one keeps its own name (`SNCF` with `Pro - ` prepended becomes
  `Pro - SNCF`). The text is added exactly as typed, so include the space you want
  between it and the payee; a line under the box shows the result on the first
  selected transaction. The whole edit is refused if it would make any payee longer
  than 200 characters.
  In admin mode (see "Admin mode") a fourth button, **Regex**, rewrites each payee
  with a regular expression: type a **Pattern** and a **Replacement**, where `$1`,
  `$2`… insert a captured group and `$&` the whole match (leave it empty to delete
  what matches), and tick **Ignore case** if needed. Every match in a payee is
  replaced, spaces left at either end are trimmed, and transactions the pattern
  doesn't match keep their payee (for example `^PRLV SEPA (.*)$` → `$1` turns
  `PRLV SEPA FREE MOBILE` into `FREE MOBILE`). An invalid pattern is shown in red and
  blocks Apply; a line shows the result on the first selected transaction it changes;
  the whole edit is refused if it would leave any payee empty. Under it, **Need help
  with your regex?** opens Gemini, Claude or ChatGPT with a ready-made prompt that
  explains how the app applies the regex and lists some of the selected payees: you
  only describe the result you want. Gemini can't receive a prompt through a link, so
  for it the prompt is copied and you paste it.
- **Tags** — choose **Add** or **Remove** in the drop-down, then pick the tags; every
  selected transaction keeps its other tags. With **Add**, a tag that doesn't exist yet
  can be created from the box. Like the other changes, it works with **Select all N transactions**.
- **Accounting month** — leave this off to keep each transaction's own accounting
  month; turn it on to shift all of them by the same offset (e.g. +1 month). Because
  the shift is relative to each transaction's own date, transactions with different
  dates each land on their own correct target month, not necessarily the same
  calendar month as each other.
- **Split** — leave this off to keep each transaction's own existing split
  untouched; turn it on to enter one set of per-person weights that gets applied to
  every selected transaction. Each transaction still gets its own share amounts,
  proportioned against its own amount — the weights are shared, but the euro amounts
  are not.
- **Mark as reconciled / unreconciled** — leave this off to keep each transaction's
  own reconciled status unchanged; turn it on and choose "Reconciled" or "Not
  reconciled" to apply that status to every selected transaction in one action —
  the quickest way to point a whole batch of imported or reviewed transactions at
  once.

In [admin mode](#admin-mode) the dialog has a seventh change, **Move to another
account**: every selected transaction moves to the account you pick, each keeping its
own split. A bank-synced transaction moved away from its account can come back on the
old account at the next sync if it is less than a week old, since that sync asks the
bank for the last week again. A move that would put two copies of the same bank
transaction on one account is refused.

At least one of them must be turned on to save. After saving, you'll see a
confirmation, the list refreshes, and the selection is cleared. If your current
filter is "Unreconciled only" and you bulk-mark the selection as reconciled, those
rows will no longer match the filter and will disappear from the list once the
change applies.

**Categorize** asks the active categorization model what it would file each selected
transaction under, shows you the before and after per row, and writes only what you keep
— see [Where the suggestions are
applied](#where-the-suggestions-are-applied). It needs a model to have been trained and
activated first.

**Apply rules** runs your [automatic rules](#rules) on the selected transactions and
shows, per row, what they would change before anything is written — see
[Running rules on a selection](#running-rules-on-a-selection).

**Delete selected** (admin mode only) permanently removes every selected transaction
(and its splits) after a confirmation prompt — there's no undo. Like Bulk Edit, with the
whole page ticked it offers **Select all N transactions** to delete everything the
filters match on every page, and it's refused if that number changed in the meantime.
After deleting, the list refreshes and the selection is cleared.

## History

**More → History** lists every change made to a transaction, newest first, grouped by
day: what changed, when, by whom and how (by hand, Bulk Edit, a rule, the
auto-categorization, an import, a bank sync, a divide, admin mode). Two drop-downs narrow
it to one origin (**By hand**, **Bulk edit**, **Rules**…) or one kind of change
(**Created**, **Updated**, **Deleted**). **Show older changes** at the bottom loads the
next ones.

A single change shows the transaction (date, payee, amount, account) and what moved, for
example `category: Uncategorized → Groceries`; click the transaction to open it.

Everything one action changed at once — a Bulk Edit, applying rules or suggestions to a
selection, an import, one account's bank sync, a bulk delete — is **one line** saying how
many transactions it touched and what they have in common (`category → Groceries`, or
`payee changed` when each got its own new payee). On that line:

- **Show transactions** lists them under it, 50 at a time, each with its own before/after
  (deleted ones included); click one to open it.
- **Open in Transactions** opens the Transactions screen on exactly those transactions,
  with a banner saying so and a **Show all transactions** button to go back to the full
  list. Every filter and the bulk actions work on top of it, so a bulk edit can be checked
  or redone from there.

Changes made before this screen existed have no record of which action they came from, so
for those, History puts together the changes made by the same person, of the same kind,
setting the same values, less than a minute apart. That is nearly always one bulk edit,
but two identical bulk edits run one right after the other show as a single line.

## Users

Manage the people in your household.

The table lists **Name, Email,** and row actions. **+ New User** / **Edit** capture a
name and an optional email address. Clicking a user's name anywhere in this table sets
them as the currently selected user (same effect as picking them from the header
dropdown).

You can't delete a user who still owns a share of any account — remove their ownership
from those accounts first (or delete the accounts). If the user you're deleting is the
only person in some transaction's split, deleting them re-splits that transaction using
the same category/account/global fallback described in [Split Weights](#split-weights)
— you'll only be blocked if no other user has a usable weight to fall back to.

## Split Weights

Every transaction's split is driven by its own per-user integer **weight** — see
[Adding or editing a transaction](#adding-or-editing-a-transaction). Rather than typing
those weights from scratch every time, MyFinance lets you configure three fallback
tiers that prefill sensible defaults, checked in this order (first match wins):

1. **Account** — set per-account on the [Accounts](#accounts) screen, in a sub-table
   that's completely separate from ownership. Highest priority: useful when one
   particular account should always default the same way whatever the category — say,
   a personal account whose spending only ever concerns its owner.
2. **Category** — set per-category on the [Categories](#categories) screen, and used
   when the account has no weight configured: e.g. "Rent" can default to 1:1 on any
   account that doesn't set its own.
3. **Global** — set on this screen, and used whenever neither the account nor the
   category has a weight configured. For example, weights proportional to each person's
   income can be used so shared expenses default to splitting proportionally rather
   than 50/50. Unlike the other two tiers, the global one is **mandatory**: every new
   person you add starts with a weight of 1 here automatically, and this screen won't
   let you save a state where everyone is at 0 — it's the guaranteed fallback that
   makes every transaction's split possible in the first place.

All three are just relative weights, zero or greater — there's no requirement that they
add up to 100 or any other total, since it's a ratio (e.g. 2:1), not a percentage. The
category and account tiers may legitimately be left unconfigured (in which case they're
simply skipped in favor of the next tier down); the global tier may not — it always
needs at least one person with a weight greater than zero.

**These tiers only ever prefill.** Once a transaction is saved, its own weights are
what's used going forward — editing a tier later never reaches back and changes an
already-saved transaction. The Global/Account/Category quick-fill buttons on the
transaction form are the only way to pull a tier's *current* weights into an existing
transaction.

## Import

Bulk-load transactions from a bank or credit card export (CSV or QIF file) instead of entering them by
hand. It's a four-step wizard:

1. **Upload & account** — choose the CSV or QIF file and a default account. This account is used
   for every row unless the file has its own account-name column (see below), in which
   case it's only the fallback for rows whose account name doesn't match one of yours.
   Files are capped at 5,000 rows per import; for larger exports, split the file and
   import it in batches.
2. **Format detection** — MyFinance auto-detects the file's encoding, delimiter, date
   format, decimal separator, and which column maps to which field (date, payee, amount,
   category, etc.), showing a preview of a few sample rows. You can correct any of these
   before continuing. If the file has a column naming an account per row (e.g. Linxo
   exports' "Nom du compte"), it's auto-detected too — rows are then routed to the
   matching account instead of the single default one.
3. **Review** — every row is shown with a status badge: **OK**, **Needs category**
   (non-blocking — it can still be imported without one), **Possible duplicate** (a
   transaction with the same account, date and amount already exists, whatever its payee
   has since been renamed to; such rows start unticked, so they are left out unless you
   tick them back), or **Error**. Below the table, **Balance after import** shows, for
   each account the file's rows go to, its current balance, what the ticked rows add, and
   the resulting balance; it updates as you tick, untick or move rows. A row whose account name didn't
   match any existing account additionally shows an **Account not matched** notice — it
   falls back to the default account but you can pick the right one from a dropdown. You
   can override the category or account per row, or check a box to skip importing that
   row entirely. When a categorization model is active, a **Suggested** column appears
   with what it would file each row under, which you can take row by row or in one go —
   see [Where the suggestions are applied](#where-the-suggestions-are-applied). When an
   enabled [rule](#rules) matches some rows, an **Apply automatic rules** switch appears
   above the table, on by default: a payee or category a rule changes is highlighted
   and says what the file had, and a **Rules** column shows the rest (accounting month,
   split, reconciled) with the rule's name. A row a rule files gets no suggestion, since
   a rule wins over the model. Switch it off to import the file as it is.
4. **Commit** — imports everything that isn't skipped or erroring, and confirms when done.

**QIF files** (Quicken Interchange Format, offered by many French banks' download page)
go through the same four steps. MyFinance reads the file's bank and credit card records
(`!Type:Bank`, `CCard`, `Cash`, `Oth A`, `Oth L`) as five columns: **Date**, **Payee**,
**Amount**, **Memo** and **Category**, and skips everything else in the file (account
lists, category lists, investment records). A few QIF specifics:

- Dates are read as written, day-first or month-first, so check the detected date format
  on step 2; two-digit years (`05/01/98`, `1/ 5'98`) become 1970 to 2069.
- A record with no payee uses its memo as the payee.
- A `Parent:Child` category matches a MyFinance category named like the whole thing or
  like the part after the colon; a transfer (`[Account name]`) and a class (`/Class`) are
  ignored, and a split transaction is imported as one transaction for its total.

Each imported transaction keeps the file's label as its **Original label** (see
["As reported by the bank"](#as-reported-by-the-bank)), so it survives however you
rename the payee afterwards. Imported transactions are tagged as such, and show up in a transaction's
[History](#adding-or-editing-a-transaction) panel later. Their split is resolved the
same way as a manually-entered transaction's: the account > category > global cascade
described in [Split Weights](#split-weights), since imported transactions must be
split too. Like any newly-created transaction, every imported row starts out
**unreconciled** — see [Reconciling transactions](#reconciling-transactions).

## Bank Sync

Connects a bank directly so its transactions arrive on their own, instead of exporting a
CSV and importing it by hand. It covers any bank reachable through open banking, which in
practice means current accounts and cards — a life-insurance or brokerage contract is not
a payment account and can't be connected this way.

**Connecting a bank.** Pick your bank from the list and press **Connect**. You're sent to
your bank's own site to log in and approve access; MyFinance never sees your banking
credentials. When you come back, the bank appears on this screen with every account the
approval covers.

**When a bank shows no account.** Occasionally a bank approves the access but no account
appears under it. Press **Refresh accounts** first: the approval you already gave is
still valid, so this just asks your bank again and doesn't send you back through its
login screen.

If it still comes back empty, the usual cause isn't the bank at all. An Enable Banking
application running in restricted mode only ever sees the accounts explicitly linked to
it in Enable Banking's own Control Panel — every other account is filtered out and the
list arrives empty. The same happens when the bank changes an account's IBAN: the Control
Panel still knows the old one. Link the account there, under its current IBAN, then press
**Reconnect** here: the access already given stays empty, so refreshing isn't enough.

**Linking an account.** A connected bank account does nothing until you tell it which
MyFinance account it feeds, using the **Feeds MyFinance account** dropdown. Only one bank
account may feed a given MyFinance account, and archived accounts can't be picked.
**Import from** sets how far back the first sync reaches — it defaults to the day you
link the account, so connecting a bank doesn't re-import years of history you already
entered another way. Move it earlier if you do want older transactions.

**Syncing.** Once linked, an account syncs on its own a few times a day, and **Sync now**
runs one immediately. Each sync also re-reads the last few days, so a transaction your
bank posted late still gets picked up. Re-reading never creates duplicates: MyFinance
remembers the identifier the bank gave each transaction. Transactions that were already
in MyFinance before you connected the bank are left alone too, matched on their date and
amount. The last sync's result — how many transactions came in, or what went wrong — is
shown under each account. To hear about it without opening this screen, tick **Sync
problems** in [Email alerts](#email-alerts).

**What an imported transaction looks like.** It arrives dated the day the operation was made
(a transfer sent on a Saturday keeps that Saturday, even though the bank only books it on
Monday; a bank that reports only its booking date gives that one), with the bank's own
label and amount, minus the mechanical parts of the bank's wording — card, transfer and
direct-debit prefixes, card-number and date suffixes — so the payee shows just the
merchant, while the memo and **As reported by the bank** keep the bank's full wording. The
split is resolved through the usual account > global cascade described in
[Split Weights](#split-weights).

Its category depends on whether you have an active categorization model. With one, the
row is categorized on arrival — see [Where the suggestions are
applied](#where-the-suggestions-are-applied). Without one it arrives with **no category**,
to be categorized exactly as you would a transaction you typed yourself. Then every
enabled [rule](#rules) runs on it, with no prompt, and wins over the model. Either way it
starts out **unreconciled** (unless a rule marks it reconciled) — see
[Reconciling transactions](#reconciling-transactions) — and the
[History](#adding-or-editing-a-transaction) panel shows it as having come from a bank
sync, with a further line for the model or a rule if one changed it.

**Consent expiry.** Banks grant access for a limited time, typically 90 days. The screen
shows the expiry date for each bank and warns you in the last week. To renew it, press
**Reconnect** on that bank's card, before or after the expiry, and approve the access at
your bank with the same login and the same accounts. Your account links, their settings
and your edits on pending transactions are kept. When you come back, the linked accounts
sync at once, starting from the last sync that worked, so nothing is missed and older
transactions aren't read again.

If you give up at the bank, or sign in with a login that sees none of the linked accounts,
nothing changes and the bank's card says why. If the renewed access leaves out one linked
account, the card names it: press **Reconnect** again and select it at the bank. If the
bank renews the access but names no account at all, your links wait: see **When a bank
shows no account** above, then press **Reconnect** again.

Don't use **Connect a bank** to renew: it adds a second card for the same bank, meant for
another person's login, with accounts linked to nothing.

**Disconnecting.** **Disconnect** revokes the access at your bank and stops future syncs.
The account links and the bank's pending transactions go with it.
Transactions already imported stay exactly where they are; they're ordinary MyFinance
transactions.

Bank connections are part of a backup: restoring one in **Overwrite** mode brings back
each connected bank and which MyFinance account each of its accounts feeds, so you don't
have to grant access at your bank again. A consent that has lapsed since the backup was
taken still needs renewing, as usual. A backup exported before bank connections were
included restores with no bank connected, and a **Partial restore** never touches them.

**Re-sync a period** (admin mode only). Each mapped account gets a From/To form that asks
the bank for that period again, for when a gap is older than what a normal sync reaches
(it only goes back a week before the last sync). Transactions already in MyFinance are
skipped, including ones restored without a bank id that have the same date and amount,
and the account's last sync date doesn't change, so the scheduled syncs carry on as
before. Banks allow about four calls a day per account and often only 90 days of
history; at most 2 000 transactions come in per run, so split a longer period.

## Auto-categorization

Learns from the transactions you have already filed, so it can propose a category for the
ones you have not. It learns from your own history and nothing leaves the app. To rename
payees, use [Rules](#rules).

**Nothing on this screen changes a transaction.** Training produces a model, scores it,
and leaves it to you to decide whether to use it. Once a model is active it is used in
three places, described under [Where the suggestions are
applied](#where-the-suggestions-are-applied) below.

The screen works in three steps, then shows you a score.

**1. What to learn from.** The transactions whose categories you trust, chosen with the
same conditions as the Transactions screen's Advanced filter, all of them (Tag and the
per-person Split weight / Share / Balance included). It opens on everything
older than twelve months. This is not just a date range on purpose: rows nobody has
curated carry *wrong* labels rather than missing ones, so training on an account that is
never kept up to date teaches the model those omissions. Leaving such an account out —
with an "Account is not …" condition — usually scores better than including it. Only rows
that have both a category and an original label can be learned from, and at least 50 of
them are needed.

**2. What to score it on.** A period you have already filed, which must *not* overlap the
first selection; it opens on the last twelve months. The overlap rule is the point of the
whole screen: a model scored on the rows it learned from reports a precision it does not
have, and that number is exactly what you are about to base a decision on. If the two
selections share even one transaction, training is refused and says how many.

Neither selection is affected by the user selector in the header. There is one model for
the household, so it learns from everyone's filing.

**3. Settings.** An optional note to remind you later what was different about this run.

**Training** takes about a minute on a full history — leave the page open. Only one training run
can be in flight at a time.

**Reading the score.** Four figures are shown side by side:

- **Right category** — how often it picked exactly the right category, on transactions it
  never saw.
- **Right parent category** — the same, counting a subcategory as its parent. Higher than
  the first, and the more useful number if you mostly care that groceries don't land
  under travel.
- **In its top 3 guesses** — how often the right category was among its three best.
- **Simple merchant rule** — what you would get by always reusing the category a merchant
  was given most often. This is the figure the model has to beat; if it doesn't, there is
  no reason to use it.

Below that, a table shows how it does when it is *confident*: at each confidence level,
the share of transactions it speaks about at all and how often it is right about them.
This is how you choose where to trust it blindly and where to review.

**Using a model.** A freshly trained model is *inactive*: it sits there with its score
until you press **Use this model**. Activating a model deactivates whichever one was
active before. The five most recent models are kept, so if a new one scores worse than
the one it replaced you can go back by activating the older one again. A model can be
deleted once it is not the active one; its score goes with it, and training a fresh one
takes about a minute. If a training run fails, its row says so and shows the
error instead of a score.

### Where the suggestions are applied

Nothing happens until a model is active. Once one is, it is used in three places, and in
all three a row it writes is left **not reconciled** — that is how you find it again. A
category you set yourself is never replaced unless you explicitly ask for it.

**When a bank sync brings in new rows**, they are categorized as they arrive, with no
prompt. There is nothing to compare against — the bank sends no category — and the bank's
own wording is kept in the transaction's Original label whatever the payee becomes, so
nothing is lost. A row filed this way also gets its split from the category (or the account,
if the account has its own split weights), exactly as if it had arrived with that category. Rows synced before you activated a model keep whatever they had; use the bulk action
below on them.

**When you import a file**, the Review step shows a **Suggested** column next to the
file's own category, with the model's confidence. Nothing is applied until you say so,
with one of two buttons: **Use where the file has none** fills in the rows the file left
blank, and **Use for every row** replaces the file's categories too. A row whose category
changed is highlighted and says what it was, so you can see exactly what you are about to
commit. **Back to the file's categories** undoes the lot.

**On transactions you pick yourself**, select rows on the Transactions screen and press
**Categorize**. A panel lists each one with what it is filed under now and what the model
proposes, and its confidence. Rows where it would change something start ticked and rows
it already agrees with start unticked; untick anything you disagree with. A switch at the
top lets the model replace categories that are already set — off by default. The button says how many transactions will actually be written. If no model has
been activated yet, the panel says so and offers a way to this screen.

### Cleaning up bank wording

Separately from the model, synced transactions have the mechanical parts of a bank label
stripped from their payee: card prefixes (`CARTE 06/10/26 `, `PAIEMENT CARTE 18/09 18/09 `),
transfer and direct-debit prefixes (`VIR SEPA `, `PRLV SEPA RECU RCUR `), card-number and
trailing-date suffixes (` CB*4325`). The memo and the Original label always keep the
bank's full wording, and existing transactions are never rewritten — only rows arriving
from now on.

## Rules

A rule is a filter plus a bulk edit that runs on its own, like the rules of a mail
client: **when** a transaction matches its conditions, **then** it changes it. Rules live
on their own screen, under **More → Rules**.

**Conditions** are the same as the Transactions screen's Advanced filter — payee, memo,
amount, date, account, category, tag, reconciled, accounting month shift and the bank's
fields — except the per-person ones, **Added on** and **Linked** (a transaction being
imported has not been added, nor linked, yet). The most useful is **Original label**, the bank's (or the file's)
own wording before any cleanup or renaming, which is the steadiest way to recognise a
merchant. Combine them with **ALL** or **ANY**, and use **+ Add group** to mix the two:
a group is a set of conditions in brackets with its own ALL / ANY, counting as one
condition. "Account is Compte perso" and a group "ANY: Payee contains Deliveroo, Payee
contains Uber Eats, Payee contains Europcar" makes one rule for "my own account AND
(Deliveroo OR Uber Eats OR Europcar)"; the rules list shows it as such, with the
brackets. Groups go one level deep (a group holds plain conditions). As you type, the editor says how many
existing transactions match today, the quickest check that a condition says what you
meant. A condition on an empty field never matches (a transaction with no memo is not
caught by "Memo is not …").

**Starting from the Transactions screen.** Filter the list until it shows the
transactions you have in mind, then click **Create rule** (next to **Clear** in the Simple
filter, under the conditions in the Advanced one). The Rules screen opens on a new rule
whose conditions are the filters you set; you add the actions and save. From the Simple
filter, the search box becomes "Payee contains" (a rule can't say "payee or memo"), and
the Reconciled filter is left out, since a rule has no such condition; so are the
Advanced filter's per-person Split weight, Share and Balance conditions. A rule built this
way keeps any date filter you had set, so remove it if the rule should also catch future
transactions. The button is greyed out until at least one filter is set.

**Actions** are one or more of: **Rename payee**, **Set category**, **Add tags** (added to
the tags the transaction already has; a rule never removes a tag), **Shift accounting
month**, **Set split**, and **Mark as reconciled / not reconciled**. A rule can test a tag an
earlier rule added. On the Import screen, the tags rules add are written with the imported
transactions. **Set split** offers
the **Global split**, the **Default split** (the account's split, else the category's, else
the global one), the **account's** or the **category's** split, or **Fixed weights** (the
same weights editor as Bulk Edit). The first four are looked up each time the rule runs,
not copied into the rule, so changing the global split in Split Weights changes what every
rule using it applies; when that split isn't set for the transaction (an account with no
split of its own, say), the rule leaves the split as it is. A rule can't move a transaction to another account or delete it: those
stay hand-only. A rule doesn't touch whether a transaction is reconciled unless it has the
**Mark as reconciled / not reconciled** action: renaming a transaction you already
reconciled leaves it reconciled.

**Where rules run.** Every enabled rule runs:

- **on each bank sync**, on the transactions it brings in, with no prompt. It runs after
  automatic categorization, so a rule wins over the model. When a rule files a new
  transaction under a category and doesn't set a split itself, the split is resolved
  again for that category, as if the transaction had been created with it;
- **on the Import screen**, where the Review step shows what they change and lets you
  switch them off — see [Import](#import);
- **on a selection** you make on the Transactions screen, below.

**Order.** Rules run top to bottom (the arrows move one up or down), each one reading the
transaction as the rules above left it. So one rule can rename `PRLV SEPA SFR` to `SFR`
and another, further down, can match the payee `SFR`; and when two rules change the same
thing, the lower one wins.

**On / off.** An off rule never runs by itself at a sync or an import, but you can still
tick it when running rules on a selection, which is how to try a new rule on real
transactions before turning it on. Deleting a rule leaves the transactions it already
changed as they are.

Rules are part of a backup and come back with an **Overwrite** restore; a **Partial
restore** leaves them alone, and a backup taken before rules existed restores with none.

### Running rules on a selection

Select transactions on the Transactions screen and press **Apply rules**. Every enabled
rule starts ticked at the top of the panel; untick one, or tick an off one, and the
preview updates. Each row shows what it is filed under now and what the rules would
change, with the names of the rules that matched. Rows the rules change start ticked;
rows they leave alone are listed but can't be ticked. The button says how many
transactions will actually be written. With no rule yet, the panel offers a way to the
Rules screen.

## Email alerts

**More → Email alerts** lets each person get an email listing the transactions that
arrived in MyFinance on their own accounts (the accounts where they have an ownership
share), whether they came from Bank Sync, an import or were typed in. The screen shows one
card per person, or only the person picked in the header.

On a card:

- **Send to**: the address the alerts go to. It starts as the person's email from the
  Users screen and can be any address.
- **Daily**: every morning, right after the 6:00 bank sync, what arrived since the last one. Pressing **Sync now** on the Bank Sync screen also sends it, during the day, to whoever has something new.
- **Weekly**: Sunday evening, right after the 22:00 bank sync, what arrived during the week.
- **Monthly**: on the last day of the month, right after the 22:00 bank sync, what arrived during the month.

- **Sync problems**: an email when a connected bank fails to sync twice in a row (see below).

Tick any combination and press **Save**. A frequency counts from the moment you switch it
on: the first email only holds what arrives after that, never your whole history. When
nothing new arrived, no email is sent. Each email starts with your balance (the same figure as on the Dashboard), then the
number of new transactions and the money in and out, then up to 100 of them (the most recent first) grouped by account, each
account with its own count, net amount and current balance (the same figure as on the
Accounts screen, in red when negative). Every transaction is a card like on the
Transactions screen of a phone: payee, date, the category with its icon and colour, the memo
if any, and the amount in green for money in and red for money out, with your own balance on that
transaction in small under it (your share minus what your accounts paid, as in the Balance
column of the Transactions screen). Tapping the payee opens that transaction in MyFinance.

The email also lists what was **shared with you** on someone else's account: a new
expense on another person's account whose split gives you a part (by a rule, the default
weights or a hand edit) shows under that account, marked "shared with you", with **your
share** under the amount instead of the account's balance (that balance stays its owner's
business). An expense whose split changes for you later, for example re-split by hand a few
days after the bank sync, shows in the next email too, with a **Split changed** label: on
someone else's account as long as it still gives you a part, and on your own accounts
whatever the change. Each of these shows once, in the first email after the change, and
the top of the email counts them apart ("2 shared with you") with your total share.

**Sync problems** covers every bank connected to MyFinance, whoever owns the account. One
failure sends nothing, since the next sync often works. At the second failure in a row, you
get an email naming the bank and the accounts, when each last synced, what the bank
answered, and what to do (for an expired access, press **Reconnect**), with a button to the
Bank Sync screen. **Sync now** counts like a scheduled sync. You get one email per problem,
not one per sync; once a sync works again, a new problem sends a new email.

[Pending transactions](#pending-transactions) the bank reported since the last email show
too, after the booked transactions of their account, under a greyed **Pending** heading:
dashed cards with a **Pending** badge and the payee and category you set, if any. They count
in no total, and one alone is enough for an email to go out. Once the bank books it, the
same transaction comes back in the next email as a new one.

**Send a test email** sends, right away, what a weekly alert would hold (the last 7
days), so you can check the address and see what it looks like. It doesn't change when the
next real alert goes out. Save your changes first: the button waits until you have.

Under the buttons, each active frequency shows the moment it is counting from. If an
email couldn't be sent, the reason shows in red and the same alert is tried again with the next
bank sync. If sending hasn't been set up on the server, a yellow notice says so: the settings
can still be saved but nothing goes out.

Alert settings are part of a backup and come back with an **Overwrite** restore. Deleting
a person deletes their alerts.

## Backup & Restore

- **Export Backup** downloads a zip file containing a full JSON snapshot of your data —
  keep this somewhere safe before making risky changes, or as a periodic backup.
- **Import Backup** (admin mode only; outside it the page says so) uploads a previously
  exported zip file, in one of two modes, each asking you to confirm first:
  - **Overwrite** replaces all existing data with the backup's contents. This is
    destructive.
  - **Partial restore** adds the backup's accounts, categories and transactions next to
    what's already there, without changing or removing anything. Every one gets a new
    ID. A transaction's account (or category) is the one from the backup when the backup
    contains it, recreated alongside; otherwise the existing one with the same ID. If
    neither exists, or a split names a user who doesn't exist here, nothing at all is
    restored and the error says which. A category whose name already exists is reused
    rather than recreated. The new accounts and categories keep their owners and split
    weights, each transaction keeps its split, and the transactions' history comes
    along. Users, global split weights and bank connections are never touched. Restoring
    a whole export this way therefore creates a second copy of every account in it.
- A backup includes your tags and which transactions carry them. A **Partial restore**
  brings them along with its transactions, reusing a tag of the same name when one exists.
- A backup includes your bank connections (see [Bank sync](#bank-sync)) but never the
  OneDrive connection below, and restoring one leaves the OneDrive connection as it was.

### OneDrive Automatic Backup

Connects a OneDrive account so a backup (the same archive **Export Backup** produces) is
uploaded automatically once a day, without you having to remember to export one
yourself. There's no restore-from-OneDrive feature — if you ever need to restore one of
these backups, download it from OneDrive yourself and use **Import Backup** above, same
as any other backup file.

- **Connect OneDrive** starts a Microsoft sign-in flow; once approved, the connected
  account's email is shown.
- **Folder path** is where backups are uploaded (e.g. `/MyFinance Backups`) — it's
  created automatically if it doesn't already exist.
- **Backups to keep** works like snapshots on a NAS, with four counts: **Daily**,
  **Weekly**, **Monthly** and **Yearly** (8, 5, 13 and 10 by default). After each
  successful backup, the app keeps the newest backup of each of the last 8 days, the last
  5 weeks, the last 13 months and the last 10 years, and deletes the other backups it
  created. A backup can count for several of them (the last one of a month can also be
  that week's and that day's), so far fewer files are kept than the four counts added
  up. Set a count to 0 to turn that level off; at least one must be above 0. Only the
  app's own backup files (`myfinance-backup-….zip`) are ever deleted — anything else you
  put in the folder is left alone, and if the folder can't be read, nothing is deleted.
- **Backup Now** runs a backup immediately, without waiting for the schedule — useful to
  confirm the connection and folder are working.
- The last backup's time and outcome (success or failed, with an error message) are
  shown once connected.
- **Disconnect** stops future scheduled backups and forgets the connection. It doesn't
  delete any backup files already uploaded to OneDrive.

## Charts

Visual summaries of spending and income. This screen requires a specific user to be
selected (not "All Users") — it's your own view of the household's finances.

A "From"/"To" month-range filter at the top of the screen scopes both charts below to a
period, defaulting to the trailing 12 months on first load. If your accounts span more
than one currency, a currency selector also appears, letting you switch which currency's
transactions the charts summarize (amounts across currencies are never combined into one
number).

Two charts are shown:

- **Spending per month** — a stacked bar chart, one bar per month, with one segment per
  top-level expense category (plus a gray "Uncategorized" segment for any uncategorized
  transactions, so they're never silently left out of the totals) and a black line
  tracing each month's total spend. Spending is shown as a positive amount; money coming
  back on an expense category (a tax overpayment refunded, a reimbursement) is drawn
  below zero and lowers the month's total. Income doesn't appear in this chart. The
  tooltip lists the month's categories biggest first, then the total.
  Click a category, in the legend or on its segment of a bar, to drill into it: the chart
  then shows its subcategories for the same date range, plus a "(directly)" segment for
  the transactions filed on the category itself, each in its own shade of the
  category's color (the biggest darkest, the smallest palest). A breadcrumb appears above the chart,
  and clicking "Overview" in it returns to the top-level view. In that drilled-down view,
  clicking a subcategory (or the "(directly)" one) opens the Transactions screen on
  exactly the transactions it adds up: that category, by accounting month (the date
  shifted by its accounting month shift, as the chart counts it), over the chart's whole
  range from the legend or just that month from a bar, the ones you have a share in,
  and the chart's currency when there are several. "Uncategorized" opens its
  transactions the same way straight from the overview. The filter arrives as advanced
  conditions you can then change.
  On a phone, tapping a month shows its tooltip; tap the same month again, tap anywhere
  outside the chart or scroll the page to close it. This works the same on all three charts.
- **Net income per month** — green income bars and red expense bars per month, plus a
  black line tracing the net (income minus expense) per month.
  Click a bar to open the Transactions screen on exactly the transactions it adds up:
  every Income category (subcategories included) for a green bar, every Expense
  category for a red one, the uncategorized ones for a gray one, by accounting month
  for that month, the ones you have a share in, and the chart's currency when there
  are several. A click on Income, Expense or Uncategorized in the legend does the same
  over the chart's whole range.
  Under the chart, a summary table lists each month's income, expense and net (plus an
  Uncategorized column when some month has uncategorized transactions), with an
  **Average** row at the bottom. The average is taken over every month of the range, a
  month with no transactions counting as zero. 🏅 marks the month with the best net and
  🔻 the one with the worst (no marker when every month's net is the same). On a phone the
  table rounds to whole units so every column fits.
- **Value per account** — at the bottom of the page, pick accounts in the selector
  (only accounts you own a part of are offered); one card per account shows what it is
  worth today, and a chart of its value (blue line, set by its checkpoints) against the
  money paid in (yellow line: every other transaction, deposits minus withdrawals, plus
  the balance it started with). Above the chart, **Paid in** and **Gain / loss** (the
  checkpoints' gains and losses) over the period picked under it: **1M**, **6M**,
  **1Y** or **All** (since the account opened). Under Gain / loss, **avg … / month** is
  that gain spread evenly over the months the period covers (since the account opened
  for All; a period shorter than a month counts as one month). On a joint account every figure is
  your share of it by default; the **My share 50% / Total** switch at the top right of
  its card shows the whole account instead (value, Paid in, Gain / loss, avg / month and
  the chart), for that card only and until you leave the page. An account you own alone
  has no switch. An account with no checkpoint draws both lines
  on top of each other. The selection is remembered per user on that device; this
  chart ignores the From/To range and currency above.

## Admin mode

Some features can delete or move many transactions at once, so they are hidden unless
you add `admin` to the address yourself, e.g. `https://…/?admin` (or `&admin` after the
other parameters). A red warning banner then stays at the top of every page. It lasts
while you move around the app; reload without `admin` in the address to leave it.

What it shows:

- **Delete selected** and **Move to another account** on the Transactions screen (see
  [Bulk editing transactions](#bulk-editing-transactions)).
- **Import Backup**, including the **Partial restore** mode (see [Backup &
  Restore](#backup--restore)).
- **Re-sync a period** on each mapped bank account (see [Bank Sync](#bank-sync)).
- Editing an existing transaction's **date, amount and account**, which are otherwise
  shown as read-only text (see [Adding or editing a
  transaction](#adding-or-editing-a-transaction)).
- Editing a transaction's **As reported by the bank** fields (see ["As reported by the
  bank"](#as-reported-by-the-bank)).

Admin mode only hides these screens; it isn't a separate permission. Export a backup
before using any of them.

## Appendix: Validation Rules & Tips

**Typing numbers**: every number field (amounts, balances, weights, percentages, retention counts, numeric filter values) takes either `.` or `,` as the decimal separator, so a French numeric keypad's `.` works as well as the keyboard's `,`, and spaces are ignored (`1 250,50`). A prefilled `0` can be deleted, leaving the field empty, which counts as 0. Weights, month shifts and retention counts are whole numbers and refuse a separator; only amounts, balances and amount filters accept a leading `-`.

A quick reference for the rules the app enforces:

| Rule | Where it applies |
|------|-------------------|
| Ownership percentages must sum to exactly 100% | Account owners |
| Split weights must be ≥ 0, with at least one > 0 — no sum requirement | Category, Account, and Global split weights; a transaction's own split |
| A transaction's split can't be empty, and the Global split-weight tier can't be left with every weight at 0 | Global split weights; a transaction's own split |
| Currency must be a 3-letter code (e.g. `EUR`, `USD`) | Accounts |
| Can't delete an account with existing transactions | Accounts |
| Can't create a new transaction on an archived account | Accounts, Transactions |
| Can't delete a category with existing transactions | Categories |
| Can't delete a category with existing subcategories | Categories |
| A subcategory's type must match its parent's, and only 2 levels of categories are allowed | Categories |
| Can't delete a user who still owns a share of an account | Users |
| Can't delete a user who's the only person in some transaction's split, unless another user has a fallback weight to re-split it with | Users |
| OneDrive backup folder path can't be empty | Backup & Restore (OneDrive) |
| OneDrive "Backups to keep" counts must each be between 0 and 365, and not all 0 | Backup & Restore (OneDrive) |

Split-weight prefill priority, from highest to lowest: a transaction's **account**
weight beats its **category** weight, which beats the household's **global** weight.
Every transaction is always split — the global tier is a guaranteed fallback (every
person defaults to a weight of 1 there), so even with no category or account weight
configured and no custom weights typed in, a transaction still resolves a split rather
than being left unsplit. Ownership is a separate concept entirely — it never determines
a split, only who an account is visible to and who's on the hook for the "paid" side of
the household balance.
