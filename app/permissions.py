from app.datastore import store
from app.errors import ToolError


def get_allowed_student_ids(caller_id: str, role: str):

    if role == "teen":

        for student in store.students:
            if student["student_id"] == caller_id:
                return {student["student_id"]}

    elif role == "parent":

        for parent in store.parents:
            if parent["parent_id"] == caller_id:
                return set(parent["student_ids"])

    elif role == "coach":

        for coach in store.coaches:
            if coach["coach_id"] == caller_id:
                return set(coach["student_ids"])

    else:
        raise ToolError(
            "invalid_request",
            "Invalid caller role."
        )

    raise ToolError(
        "forbidden",
        "Invalid caller identity for this role."
    )


def require_student_access(
    caller_id: str,
    role: str,
    student_id: str
):

    allowed_ids = get_allowed_student_ids(
        caller_id, role
    )

    if student_id not in allowed_ids:
        raise ToolError(
            "forbidden",
            "You are not authorized to access this student."
        )