import re
from datetime import date, datetime
from app.datastore import store
from app.permissions import get_allowed_student_ids, require_student_access
from app.errors import ToolError


def pick(record, fields):
    return {key: record[key] for key in fields.split()}


def list_students(caller_id, role, args):
    allowed = get_allowed_student_ids(caller_id, role)
    name = ' '.join((args.name or '').casefold().split())
    students = []
    for student in store.students:
        if student['student_id'] in allowed and name in ' '.join(student['name'].casefold().split()):
            public = pick(student, 'student_id name grade coach_id status')
            public['name'] = public['name'].strip()
            students.append(public)
    return {'students': students}


def get_roadmap(caller_id, role, args):
    require_student_access(caller_id, role, args.student_id)
    for roadmap in store.roadmaps:
        if roadmap['student_id'] == args.student_id:
            return pick(roadmap, 'student_id updated_at goals')
    raise ToolError('not_found', 'No roadmap is available for this student.')


def session_view(session):
    result = pick(session, 'session_id student_id type mentor_name start duration_min status')
    result['summary'] = session.get('summary_for_family') or None
    return result


def list_sessions(caller_id, role, args):
    require_student_access(caller_id, role, args.student_id)
    sessions = []
    for session in store.sessions:
        if session['student_id'] != args.student_id:
            continue
        start = datetime.fromisoformat(session['start'])
        if args.status == 'upcoming' and (start <= store.now or session['status'] != 'scheduled'):
            continue
        if args.status == 'past' and start >= store.now:
            continue
        sessions.append(session)
    return {'sessions': [session_view(s) for s in sorted(sessions, key=lambda s: (datetime.fromisoformat(s['start']), s['session_id']))]}


def parse_date(value, stored=False):
    try:
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
            return date.fromisoformat(value)
        if stored:
            return datetime.strptime(value, '%d/%m/%Y').date()
    except ValueError:
        pass
    raise ToolError('invalid_request', 'Use a valid date in YYYY-MM-DD format.')


def get_progress(caller_id, role, args):
    require_student_access(caller_id, role, args.student_id)
    lower = parse_date(args.from_date) if args.from_date else date.min
    upper = parse_date(args.to_date) if args.to_date else date.max
    if lower > upper:
        raise ToolError('invalid_request', 'from must not be after to.')
    entries = []
    for log in store.progress_logs:
        if log['student_id'].strip().upper() != args.student_id:
            continue
        day = parse_date(log['date'], stored=True)
        if lower <= day <= upper:
            entry = pick(log, 'log_id student_id date text')
            entry.update(student_id=args.student_id, date=day.isoformat())
            entries.append(entry)
    return {'entries': sorted(entries, key=lambda e: (e['date'], e['log_id']))}


STOP = set('a an the is are was were do does did i my we our you your can could would should how what when where which of to for in on at with and or it this that be get me please tell about'.split())
SYNONYMS = {'rescheduling':'reschedule','rescheduled':'reschedule','move':'reschedule','moving':'reschedule','refunds':'refund','duration':'long','length':'long','cost':'fee','fees':'fee','program':'programme','sessions':'session','mentors':'mentor','coaches':'coach','payments':'payment','workshops':'workshop','discounts':'discount','hours':'hour','applications':'application','reports':'report','missed':'misses','miss':'misses','pause':'paused','certificate':'certificate'}


SYNONYMS.update({'rebook':'reschedule','postpone':'reschedule','rescheduling':'reschedule',
                 'switch':'change','replace':'change','cancellation':'refund',
                 'instalments':'payment','installments':'payment','pay':'payment',
                 'siblings':'sibling','brother':'sibling','sister':'sibling',
                 'holiday':'break','holidays':'break','vacation':'break',
                 'university':'university','college':'university','certificates':'certificate',
                 'contacting':'contact','message':'contact','privacy':'protected',
                 'secure':'protected','protection':'protected','tracking':'tracked',
                 'reports':'report','minutes':'long','minute':'long','often':'often'})
STOP.update('know want need possible available regarding details information policy rules allowed many much'.split())


def tokens(text):
    return {SYNONYMS.get(w,w) for w in re.findall(r'[a-z0-9]+', text.casefold()) if w not in STOP}


def search_faqs(caller_id, role, args):
    get_allowed_student_ids(caller_id, role)
    latest = {}
    for faq in store.faqs:
        if faq['audience'] != 'all' and not (role == 'coach' and faq['audience'] == 'internal'):
            continue
        key = faq['question'].strip().casefold()
        if key not in latest or faq['updated_at'] > latest[key]['updated_at']:
            latest[key] = faq
    query = tokens(args.query)
    ranked = []
    for faq in latest.values():
        question = tokens(faq['question'])
        answer = tokens(faq['answer'])
        hits = query & question
        if not hits:
            continue
        coverage = len(hits) / len(query)
        if coverage < .6:
            continue
        score = 4 * coverage + len(hits)/len(question) + .25 * len(query & answer)/len(query)
        ranked.append((score, faq))
    ranked.sort(key=lambda item: (item[0], item[1]['updated_at'], item[1]['faq_id']), reverse=True)
    return {'results': [pick(f, 'faq_id question answer updated_at') for score,f in ranked[:5] if score >= ranked[0][0] - 1.5]}
