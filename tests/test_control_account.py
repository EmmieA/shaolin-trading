"""Tests for the persisted SELL control account setting."""
import pytest

from src.user_settings import (
    DEFAULT_CONTROL_ACCOUNT, find_control_key, get_control_account, set_control_account,
)


def test_defaults_to_oro_when_no_file(tmp_path):
    assert get_control_account(tmp_path / "s.json") == DEFAULT_CONTROL_ACCOUNT == "ORO"


def test_persists_and_normalizes(tmp_path):
    p = tmp_path / "data" / "s.json"
    set_control_account(" m ira ", p)
    assert get_control_account(p) == "M IRA"


@pytest.mark.parametrize("bad", ["", "   ", None])
def test_empty_selection_rejected(tmp_path, bad):
    p = tmp_path / "s.json"
    with pytest.raises(ValueError):
        set_control_account(bad, p)
    assert get_control_account(p) == "ORO"


@pytest.mark.parametrize("content", ["{not json", "[]", '{"control_account": ""}', '{"control_account": 5}'])
def test_corrupt_or_blank_file_falls_back(tmp_path, content):
    p = tmp_path / "s.json"
    p.write_text(content)
    assert get_control_account(p) == "ORO"


def test_other_keys_preserved(tmp_path):
    p = tmp_path / "s.json"
    p.write_text('{"other": 1}')
    set_control_account("IRA", p)
    assert '"other": 1' in p.read_text()


def test_find_control_key_is_case_insensitive():
    assert find_control_key({"Oro", "IRA"}, "ORO") == "Oro"
    assert find_control_key({"IRA"}, "ORO") is None
