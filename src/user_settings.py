"""
User preferences that can be changed in the Settings tab and must survive restarts.

Stored as JSON in ``data/user_settings.json`` (relative to the working directory, like
``data/orders.db``). Values are read on every call, so a change applies immediately to
the next SELL load or Cancel & Replace without restarting the app.
"""
import json
import os
from pathlib import Path

from loguru import logger

SETTINGS_PATH = Path("data/user_settings.json")

DEFAULT_CONTROL_ACCOUNT = "ORO"


def _load(path: Path) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        logger.warning(f"Could not read {path} ({e}); using defaults")
        return {}


def get_control_account(path: Path = None) -> str:
    """Return the control account name (upper case). Never empty: falls back to ORO."""
    value = _load(path or SETTINGS_PATH).get("control_account")
    if isinstance(value, str) and value.strip():
        return value.strip().upper()
    return DEFAULT_CONTROL_ACCOUNT


def set_control_account(name: str, path: Path = None) -> None:
    """Persist the control account. Raises ValueError for an empty name."""
    name = (name or "").strip().upper()
    if not name:
        raise ValueError("Control account cannot be empty")
    path = path or SETTINGS_PATH
    data = _load(path)
    data["control_account"] = name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)  # atomic: a crash can't leave a half-written file
    logger.info(f"Control account set to {name}")


def drop_symbol_rows(excel_data: dict, symbol: str) -> None:
    """
    Remove every row for ``symbol`` from ``excel_data`` in place, so no account gets an order for it.

    ``excel_data`` holds parallel lists (accounts, symbols, quantities, ...); each list that is the
    same length as ``symbols`` is filtered by the same indices to keep them aligned.
    """
    n = len(excel_data["symbols"])
    keep = [i for i in range(n) if excel_data["symbols"][i] != symbol]
    for key, value in excel_data.items():
        if isinstance(value, list) and len(value) == n:
            value[:] = [value[i] for i in keep]


def find_control_key(accounts, control_account: str):
    """Return the entry in ``accounts`` matching the control account (case-insensitive), or None."""
    target = control_account.strip().upper()
    for account in accounts:
        if account.strip().upper() == target:
            return account
    return None
