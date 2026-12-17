import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.datastore import ACTION_LOG
from app.registry import TOOL_REGISTRY
from app.errors import ToolError

client = TestClient(app)
DATA = Path(__file__).resolve().parents[1] / 'data'

def load(name):
    return json.loads((DATA / (name + '.json')).read_text(encoding='utf-8'))

@pytest.fixture(autouse=True)
def reset():
    client.post('/reset')
    yield
    client.post('/reset')

def call(tool, caller, role, **args):
    return client.post('/tools/' + tool, json=dict(caller_id=caller, role=role, args=args)).json()

@pytest.mark.parametrize('role,records,key', [('teen',load('students'),'student_id'),('parent',load('parents'),'parent_id'),('coach',load('coaches'),'coach_id')])
def test_all_caller_scopes(role, records, key):
    for record in records:
        caller = record[key]
        allowed = {caller} if role == 'teen' else set(record['student_ids'])
        rows = call('list_students',caller,role)['data']['students']
        assert {r['student_id'] for r in rows} == allowed
        for student in load('students'):
            sid = student['student_id']
            if sid in allowed:
                continue
            for tool, extra in [('get_roadmap',{}),('list_sessions',{}),('get_progress',{}),('escalate_to_coach',{'reason':'help','summary':'help'}),('log_feedback',{'text':'help'})]:
                with pytest.raises(ToolError) as error:
                    entry = TOOL_REGISTRY[tool]
                    entry['function'](caller, role, entry['schema'](student_id=sid, **extra))
                assert error.value.code == 'forbidden'
        for session in load('sessions'):
            if session['student_id'] not in allowed:
                entry = TOOL_REGISTRY['reschedule_session']
                with pytest.raises(ToolError) as error:
                    entry['function'](caller, role, entry['schema'](session_id=session['session_id'],new_datetime='2026-12-28T09:00:00+05:30'))
                assert error.value.code == 'forbidden'
    assert not ACTION_LOG.read_text()

@pytest.mark.parametrize('query,expected',[('postpone my session','F017'),('switch my mentor','F010'),('sibling discounts','F015'),('winter holiday','F016'),('college applications','F024'),('quantum banana',None)])
def test_faq_paraphrases(query,expected):
    rows=call('search_faqs','P001','parent',query=query)['data']['results']
    assert (rows[0]['faq_id'] if rows else None)==expected

def test_short_notice_new_time():
    result=call('reschedule_session','P001','parent',session_id='S001',new_datetime='2026-12-21T10:05:00+05:30')
    assert result['error']['code']=='invalid_request'
    assert not ACTION_LOG.read_text()
    rows=call('list_sessions','P001','parent',student_id='ST001')['data']['sessions']
    assert next(r for r in rows if r['session_id']=='S001')['start']=='2026-12-22T18:00:00+05:30'
