from app import schemas as s
from app.tools import read_tools as r, action_tools as a


def entry(function, schema, description):
    return {'function': function, 'schema': schema, 'description': description}


TOOL_REGISTRY = {
    'list_students': entry(r.list_students, s.ListStudentsArgs, 'Discover authorized student IDs; optional case-insensitive partial name. If multiple matches, ask which student before continuing. Empty list means no authorized match.'),
    'get_roadmap': entry(r.get_roadmap, s.StudentArgs, 'Read recorded goals and milestones for an exact authorized student_id. Missing roadmap is not_found; do not infer completion from other records.'),
    'list_sessions': entry(r.list_sessions, s.SessionsArgs, 'Read family-visible sessions for an authorized student_id, earliest first. upcoming means future scheduled; past means earlier than dataset now; omit status for all. Null summary means unavailable.'),
    'get_progress': entry(r.get_progress, s.ProgressArgs, 'Read dated progress entries for an authorized student_id. Optional from and to are inclusive YYYY-MM-DD dates. Empty entries mean no records in range, not no progress.'),
    'search_faqs': entry(r.search_faqs, s.FAQArgs, 'Search current role-visible programme policies using a specific natural-language query. Latest duplicate policy wins. Empty results mean no supported match; do not guess.'),
    'reschedule_session': entry(a.reschedule_session, s.RescheduleArgs, 'Mutates a future scheduled session. Discover exact session_id with list_sessions and confirm the requested timezone-aware ISO datetime with the user first. Refuses conflicts, less than 12 hours notice on either time, winter break and monthly limit; never claim success on error.'),
    'escalate_to_coach': entry(a.escalate_to_coach, s.EscalateArgs, 'Record a coach task for an exact authorized student_id, nonempty reason and factual summary. Confirm intent first. Does not send a message; returns task ID.'),
    'log_feedback': entry(a.log_feedback, s.FeedbackArgs, 'Record feedback for an exact authorized student_id and nonempty text. Confirm intent first; returns feedback ID, not a delivery confirmation.'),
}
