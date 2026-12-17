from datetime import datetime, timedelta
from uuid import uuid4
from app.datastore import store
from app.permissions import get_allowed_student_ids, require_student_access
from app.errors import ToolError
from app.tools.read_tools import session_view


def reject(message):
    raise ToolError('invalid_request', message)


def record(tool, caller_id, role, args, result):
    store.append_action({'tool': tool, 'caller_id': caller_id, 'role': role,
                         'timestamp': store.now.isoformat(), 'args': args.model_dump(by_alias=True), 'result': result})


def reschedule_session(caller_id, role, args):
    allowed = get_allowed_student_ids(caller_id, role)
    session = next((s for s in store.sessions if s['session_id'] == args.session_id), None)
    if session is None or session['student_id'] not in allowed:
        raise ToolError('forbidden', 'Session is unavailable to this caller.')
    student = next(s for s in store.students if s['student_id'] == session['student_id'])
    old = datetime.fromisoformat(session['start'])
    try:
        new = datetime.fromisoformat(args.new_datetime)
        if new.utcoffset() is None:
            raise ValueError()
    except ValueError:
        reject('Provide an ISO datetime with a timezone offset.')
    if student['status'] != 'active':
        reject('Cannot reschedule for an inactive student.')
    if session['status'] != 'scheduled' or old <= store.now:
        reject('Only future scheduled sessions can be moved.')
    if old - store.now < timedelta(hours=12):
        reject('At least 12 hours notice is required.')
    if new == old:
        reject('Choose a different future time.')
    if new - store.now < timedelta(hours=12):
        reject('The new time must also be at least 12 hours away.')
    local = new.astimezone(store.now.tzinfo)
    end = new + timedelta(minutes=session['duration_min'])
    local_end = (end - timedelta(microseconds=1)).astimezone(store.now.tzinfo)
    for day in (local.date(), local_end.date()):
        if (day.month == 12 and day.day >= 30) or (day.month == 1 and day.day <= 3):
            reject('Sessions cannot be held during winter break.')
    month = store.now.strftime('%Y-%m')
    count = sum(a['tool']=='reschedule_session' and a['result']['session']['student_id']==student['student_id'] and a['timestamp'][:7]==month for a in store.actions)
    if count >= 3:
        reject('Monthly limit of three reschedules reached.')
    for other in store.sessions:
        if other is session or other['status'] != 'scheduled':
            continue
        if other['student_id'] != student['student_id'] and other['mentor_id'] != session['mentor_id']:
            continue
        start = datetime.fromisoformat(other['start'])
        if new < start + timedelta(minutes=other['duration_min']) and start < end:
            reject('Requested time conflicts with another session.')
    updated = dict(session, start=local.isoformat())
    result = {'session': session_view(updated)}
    record('reschedule_session', caller_id, role, args, result)
    session.update(updated)
    return result


def escalate_to_coach(caller_id, role, args):
    require_student_access(caller_id, role, args.student_id)
    student = next(s for s in store.students if s['student_id'] == args.student_id)
    result = {'task': {'task_id': 'T-'+uuid4().hex, 'student_id': args.student_id, 'coach_id': student['coach_id'], 'reason': args.reason}}
    record('escalate_to_coach', caller_id, role, args, result)
    return result


def log_feedback(caller_id, role, args):
    require_student_access(caller_id, role, args.student_id)
    result = {'feedback': {'feedback_id': 'FB-'+uuid4().hex, 'student_id': args.student_id}}
    record('log_feedback', caller_id, role, args, result)
    return result
