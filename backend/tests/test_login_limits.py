import pytest
from pydantic import ValidationError

from app.services.login_limits import LoginLimits


@pytest.mark.parametrize(
    "value", [{"idle_hours": 1, "max_days": 1}, {"idle_hours": 24, "max_days": 30}]
)
def test_limits_within_range_are_accepted(value: dict[str, int]) -> None:
    assert LoginLimits.model_validate(value).model_dump() == value


@pytest.mark.parametrize(
    "value", [{"idle_hours": 0}, {"idle_hours": 25}, {"max_days": 0}, {"max_days": 31}]
)
def test_limits_out_of_range_are_rejected(value: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        LoginLimits.model_validate(value)
