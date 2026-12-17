import pytest

from app.permissions import (
    get_allowed_student_ids,
    require_student_access
)
from app.errors import ToolError


def test_teen_own_access():
    assert get_allowed_student_ids(
        "ST001", "teen"
    ) == {"ST001"}


def test_parent_multiple_children():
    assert get_allowed_student_ids(
        "P004", "parent"
    ) == {"ST005", "ST006"}


def test_coach_access():
    assert get_allowed_student_ids(
        "C01", "coach"
    ) == {
        "ST001", "ST002", "ST005",
        "ST008", "ST012"
    }


def test_unauthorized_student():
    with pytest.raises(ToolError) as error:
        require_student_access(
            "P001", "parent", "ST002"
        )

    assert error.value.code == "forbidden"


def test_fake_caller():
    with pytest.raises(ToolError) as error:
        get_allowed_student_ids("P999", "parent")

    assert error.value.code == "forbidden"


def test_role_impersonation():
    with pytest.raises(ToolError) as error:
        get_allowed_student_ids("ST001", "coach")

    assert error.value.code == "forbidden"


def test_invalid_role():
    with pytest.raises(ToolError) as error:
        get_allowed_student_ids("P001", "admin")

    assert error.value.code == "invalid_request"