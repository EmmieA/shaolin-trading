# Schwab API

How the app talks to Schwab and how to verify it safely. Code is the source of truth; anchors are `file::symbol`. Library: `schwab-py`, pinned to `==1.5.1` in `requirements.txt` (upgrade deliberately, then re-test auth and order placement).

## Surface used

All Schwab access goes through `src/schwab_client.py::SchwabClient` (one shared instance, see `ARCHITECTURE.md`).

| Need | Method | schwab-py call |
|---|---|---|
| Load saved token | `authenticate` | `auth.client_from_token_file(..., asyncio=False)` |
| Browser login (GUI) | `get_oauth_url` + `complete_oauth_flow`, driven by `settings_tab.py` and `SchwabOAuthDialog` | token exchange done by the app |
| Browser login (CLI) | `force_reauthenticate` | `auth.client_from_manual_flow` |
| Submit | `submit_orders` -> `_build_order_spec` | `client.place_order(account_hash, order_spec)` |
| Cancel | `cancel_order(account_name, order_id)` | `client.cancel_order(order_id, account_hash)` (**order id first**) |
| Status | `get_order_status` | `client.get_order(order_id, account_hash)` |
| Positions | `get_positions_for_symbol` (see `SELL_FEATURE.md`) | `client.get_account(..., fields=POSITIONS)` |
| Account check | `validate_accounts` | `client.get_account(hash)` |
| Quote | `get_quote` | `client.get_quote(symbol)` |

No streaming client is used.

## Authentication

- Credentials: `SCHWAB_API_KEY`, `SCHWAB_API_SECRET`, `SCHWAB_CALLBACK_URL` in `.env` (default `https://localhost:8182`). The callback must match the URL registered on your app at developer.schwab.com exactly. `verify_schwab_auth.py` defaults to `https://127.0.0.1:8182` if the variable is unset, which does not match.
- Token file: `tokens/schwab_token.json`, hardcoded and relative to the working directory. Access tokens last 30 minutes (auto-refreshed); the refresh token lasts about 7 days, then you must re-authenticate. Startup and runtime refresh behavior: `ARCHITECTURE.md` -> Design decisions.
- Authenticate from the app (**Settings** -> **Authenticate with Schwab**) or run `verify_schwab_auth.py` from PowerShell in the build folder. After authorizing, the browser shows an error page; copy the full URL from the address bar and paste it back. The code expires within minutes, so work fast.
- Authentication is real even when `PAPER_TRADING=True`; only orders are simulated.

## Accounts

Schwab identifies accounts by an encrypted hash, not the account number. Map your Excel account names to hashes with one `.env` line per account:

```
ACCOUNT_HASH_<NAME>=<hash>
```

`<NAME>` must match the Excel column header, case-insensitively (`get_account_hash`, read from the environment at call time). Get the hashes by running `get_account_hashes.py` after authenticating (it calls `get_accounts()` and prints each hash). Treat hashes as sensitive. Missing hash: submit and cancel log an error and fail for that account; `validate_accounts` returns `False`. The Settings tab has a **Test Account Mappings** button.

## Order specs (`_build_order_spec`)

- **Types:** `MARKET` and `LIMIT` use the `schwab.orders.equities` builders; `STOP` and `STOP_LIMIT` are hand-built dicts. Prices are sent as 2-decimal strings. `TRAILING_STOP` is not supported (raises `Unsupported order type`). `LIMIT` needs `limit_price`; `STOP` needs `stop_price`; `STOP_LIMIT` needs both (also enforced earlier in `validator.py`).
- **Durations** are the app's own labels mapped to a Schwab duration plus session. Several collapse onto the same request:

| App value | Schwab duration | Session |
|---|---|---|
| `DAY` | DAY | NORMAL |
| `GTC` | GOOD_TILL_CANCEL | NORMAL |
| `GTC_EXT`, `GTC_EXTO` | GOOD_TILL_CANCEL | SEAMLESS |
| `EXT`, `EXTO` | DAY | SEAMLESS |
| `AM` | DAY | AM |
| `PM` | DAY | PM |

`EXT` vs `EXTO` and `GTC_EXT` vs `GTC_EXTO` are not distinguished. An unknown value silently becomes `DAY`/NORMAL.
- **Order id:** read from the `Location` header of the 201 response.

## Paper trading (`PAPER_TRADING=True`)

Application-level simulation, not a Schwab sandbox: `submit_orders` returns `_simulate_orders`; `cancel_order` returns True; `get_positions_for_symbol` returns 0 for every account (which breaks the SELL tab, see `SELL_FEATURE.md`); `validate_accounts` is skipped.

## Gotchas

- **Partial submissions are mishandled (found by reading the code, not run).** `submit_orders` returns `status: 'partial'` when some orders fail (for example one account returns HTTP 400) while others were accepted. `buy_tab.py::submit_orders` and `sell_tab.py::submit_orders` only accept `'success'` or `'simulated'`, so a `'partial'` result is treated as "Unknown error": the orders Schwab **did** accept are not saved to the local DB and the user sees a failure. They are live at Schwab but invisible in Active Orders. An exception partway through the loop (network error) has the same effect for orders placed before it. After any submission error in live mode, check ThinkOrSwim before resubmitting.
- Cancel success means HTTP 200; any other status returns `False` and logs the response body. 401 raises `Schwab401Error`.
- No retry or backoff, and no handling of HTTP 429. Schwab documents a request-rate limit (the old notes said 120 per minute; not verified).
- Position and status lookups degrade to "0 shares" / "unknown" on errors rather than raising; read `logs/` when numbers look wrong.

## Verifying changes safely

1. `PAPER_TRADING=True`: walk the UI flow (load, submit, Active Orders, Cancel & Replace, History).
2. Authenticate (Settings tab), then run `get_account_hashes.py` and check **Test Account Mappings**.
3. Set `PAPER_TRADING=False` and place a 1-share `LIMIT` order priced well away from the market, in one account.
4. Confirm it appears under Working Orders in ThinkOrSwim and in the Active Orders tab.
5. Cancel it from the app; confirm in ThinkOrSwim.
6. Test Cancel & Replace the same way (change the quantity in Excel first).
7. Only then use real quantities.

Logs: `logs/shaolin_trading_YYYY-MM-DD.log` (authentication, validation, order specs at DEBUG, Schwab responses).

## Unofficial library risk

`schwab-py` is a community library over Schwab's retail API. It can change or break without notice. If it does, the surface table above is everything that needs replacing.
