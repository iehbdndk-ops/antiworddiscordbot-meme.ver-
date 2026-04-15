import pytest

from app.settings import validate_mask_mode, validate_original_message_action


def test_validate_mask_mode_invalid() -> None:
    with pytest.raises(ValueError):
        validate_mask_mode("wrong")


def test_validate_original_message_action_invalid() -> None:
    with pytest.raises(ValueError):
        validate_original_message_action("delete_only")
