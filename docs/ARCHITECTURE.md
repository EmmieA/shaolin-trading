# Architecture

Desktop app: Excel quantities -> review in a PyQt6 tab -> orders to Schwab -> tracked in local SQLite. Anchors are `file::symbol`; the code is the source of truth.

## Components

| Piece | Role | Code |
|---|---|---|
| Excel reader | Reads the matrix (accounts x symbols) and SELL markers via xlwings | `src/excel_reader_matrix.py` (see `EXCEL_FORMAT.md`) |
| Order builder / validator | Builds and validates pydantic `Order`s | `src/order_builder.py`, `src/utils/validator.py` |
| Schwab client | OAuth, order submit/cancel/status, positions, quotes (via `schwab-py`) | `src/schwab_client.py::SchwabClient` |
| Local DB | Audit trail, replacement chains, batch grouping | `src/database/db.py::OrderDatabase`, `models.py` (`TrackedOrder`, `OrderStatus`) |
| GUI | Buy, Sell, Active Orders, History, Settings tabs | `src/gui_pyqt/`, wired in `main_window.py` |

**Source of truth:** Schwab owns order status; the local DB owns grouping, replacement history and what the user intended. Status is synced into the DB on demand: `active_orders_tab.py::refresh(sync_with_schwab=True)` loads active orders from the DB, then calls `SchwabClient.get_order_status` per order. The app only shows orders recorded in its own DB (orders placed elsewhere, e.g. ThinkOrSwim, are not imported).

## Order flow

1. `buy_tab.py` / `sell_tab.py` load Excel, user edits order type, duration, prices, and ticks symbols.
2. On submit, only orders whose symbol is checked in the Include column **and** whose account is not unchecked in its column header are kept (`orders_common.py::filter_orders`). The header checkboxes (`OrderTableManager.toggle_account_column`) exclude an account for every symbol; they reset on a fresh Load and persist across Reload. `submit_orders` sends to Schwab (`SchwabClient.submit_orders`). `PAPER_TRADING=True` simulates instead (`_simulate_orders`) and stores status `SIMULATED`; real submits store `SUBMITTED`.
3. One `batch_id = uuid4()` is generated per submission and saved on every `TrackedOrder` in it.
4. Active Orders groups by `(symbol, action, batch_id)`, so two submissions of the same symbol stay separate groups. Orders without a `batch_id` (legacy rows) group under `None`.
5. Cancel & Replace (`active_orders_tab.py::cancel_and_replace_group`): re-reads Excel using the group's selected order type and duration. For SELL it re-applies the ORO logic first (see Design decisions). Replacement orders are limited to the accounts that were in the group being replaced, so an account excluded at submit time does not get an order back. Replacement orders get a **new** `batch_id` (uuid4) and are linked with `OrderDatabase.mark_replaced(old_id, new_id)`, so a replaced group's history stays under the old batch.

See `SELL_FEATURE.md` for the SELL rules.

## Database

Single table `orders` in `data/orders.db` (created automatically if missing; schema in `OrderDatabase._initialize_db`). Columns: `id`, `schwab_order_id`, `account`, `symbol`, `quantity`, `action`, `order_type`, `limit_price`, `stop_price`, `duration`, `status`, `submitted_at`, `filled_at`, `filled_quantity`, `filled_price`, `notes`, `replaced_by`, `replaces`, `batch_id`.

- At startup `_migrate_add_batch_id` also backfills rows with no `batch_id`, grouping them by `(symbol, action, order_type, minute of submitted_at)`. Legacy groups are therefore approximate, and two submissions within the same minute can merge.
- Schema changes are inline migrations run at startup (`_migrate_add_batch_id` is the pattern); there is no migration framework. Run migrations before creating indexes on the new column.
- `mark_replaced` sets the old row's status to `REPLACED` (not `CANCELLED`) and links both rows via `replaced_by` / `replaces`.
- `OrderStatus` mixes internal values (`PENDING`, `SUBMITTED`, `SIMULATED`) with Schwab's (`WORKING`, `FILLED`, `PARTIALLY_FILLED`, `CANCELED`/`CANCELLED`, `REJECTED`, ...). Schwab spells it `CANCELED`; both exist, so compare against both.
- The DB and `tokens/` are git-ignored. Deleting `data/orders.db` is safe for Schwab (orders live there) but loses history, replacement chains and batch grouping.

## Design decisions

### One shared Schwab client
`main_window.py` creates the only `SchwabClient()` (verified: no other instantiation in `src/`) and passes it to every tab. Tabs must never create a fallback client: each instance has its own in-memory token, and they race on `tokens/schwab_token.json`. A client that refreshed would leave another holding a stale access token, producing 401s that "authenticated" logs do not explain. If a tab has no client it shows an error (for example `sell_tab.py::_apply_oro_logic`) rather than building one.

### Token lifecycle
- **Startup** (`SchwabClient.authenticate`): load `tokens/schwab_token.json` with `auth.client_from_token_file(..., asyncio=False)`, then validate with a real call (`get_account_numbers`), because loading does not check that the access token is still valid. On any failure it runs `_manual_token_refresh()` once and reloads. If that fails too, `client` is `None`, `authenticate()` returns `False`, and the user re-authenticates in Settings (refresh tokens last about 7 days; access tokens 30 minutes).
- **Runtime:** `schwab-py` with `asyncio=False` refreshes and retries on 401 by itself. Do not add manual refresh or 401 interception in API methods: refreshing from the token *file* reuses a refresh token schwab-py already spent and Schwab answers 400 "refresh_token was already used". `_refresh_token_if_needed` is still defined but has no callers (dead code).
- `Schwab401Error` is still raised in `submit_orders` and the refresh helper and caught in `active_orders_tab.py`; it is not raised from position lookups.

### Cancel & Replace re-applies the ORO logic for SELL
Replacement quantities must come from the same rules as the original load. Re-reading raw Excel after a SELL ALL load would replace Schwab-derived quantities with the smaller Excel ones. `active_orders_tab.py::_apply_oro_logic_for_symbol` re-queries Schwab positions and applies the same equal / less / greater rules as `sell_tab.py::_apply_oro_logic`. These are **two separate implementations**; change both together (see `SELL_FEATURE.md`).

## Out of scope today
- Importing orders placed outside the app
- Auto-refresh timers and desktop notifications
- Multi-computer sync (each machine has its own `data/orders.db`; copy the file manually if needed)
- eTrade: attempted and removed (commit `def667b`, 2025-11-21); only Schwab is supported. The earlier client and notes are recoverable from git at `def667b^`.
