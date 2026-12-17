import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.datastore import ACTION_LOG

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean():
    client.post('/reset')
    yield
    client.post('/reset')


def call(tool, caller='P001', role='parent', **args):
    response = client.post('/tools/'+tool, json={'caller_id':caller,'role':role,'args':args})
    assert response.status_code == 200
    return response.json()


samples = json.loads((Path(__file__).resolve().parents[1]/'data/sample_calls.json').read_text())

@pytest.mark.parametrize('sample', samples, ids=[s['tool'] for s in samples])
def test_sample(sample):
    actual = client.post('/tools/'+sample['tool'], json=sample['request']).json()
    expected = sample['response']
    assert actual['ok'] is True
    if sample['tool']=='search_faqs':
        assert actual['data']['results'][0] == expected['data']['results'][0]
    elif sample['tool'] in ('escalate_to_coach','log_feedback'):
        key, idkey = ('task','task_id') if sample['tool']=='escalate_to_coach' else ('feedback','feedback_id')
        assert actual['data'][key][idkey]
        actual['data'][key][idkey] = expected['data'][key][idkey]
        assert actual == expected
    else:
        assert actual == expected

@pytest.mark.parametrize('tool,args', [('get_roadmap',{}),('list_sessions',{}),('get_progress',{}),('escalate_to_coach',{'reason':'help','summary':'help'}),('log_feedback',{'text':'help'})])
def test_cross_student(tool,args):
    assert call(tool,student_id='ST002',**args)['error']['code']=='forbidden'
    assert not ACTION_LOG.read_text()

@pytest.mark.parametrize('caller,role,ids',[('P004','parent',{'ST005','ST006'}),('P007','parent',{'ST008'}),('C01','coach',{'ST001','ST002','ST005','ST008','ST012'}),('ST001','teen',{'ST001'})])
def test_scope(caller,role,ids):
    rows=call('list_students',caller,role)['data']['students']
    assert {s['student_id'] for s in rows}==ids
    assert all(set(s)=={'student_id','name','grade','coach_id','status'} for s in rows)


def test_name():
    assert {s['student_id'] for s in call('list_students','C02','coach',name=' AARAV ')['data']['students']}=={'ST003','ST011'}
    assert call('list_students',name='Aarav')['data']['students']==[]


def test_missing():
    assert call('get_roadmap','ST015','teen',student_id='ST015')['error']['code']=='not_found'
    assert call('get_progress','ST015','teen',student_id='ST015')['data']['entries']==[]


def test_dates():
    rows=call('get_progress','ST002','teen',student_id='ST002',**{'from':'2026-12-17','to':'2026-12-17'})['data']['entries']
    assert any(r['log_id']=='L006' and r['date']=='2026-12-17' for r in rows)
    assert any(r['log_id']=='L010' for r in call('get_progress','ST003','teen',student_id='ST003')['data']['entries'])
    assert call('get_progress',student_id='ST001',**{'from':'2026-12-31','to':'2026-12-01'})['error']['code']=='invalid_request'


def test_sessions():
    def ids(student,status):
        return {s['session_id'] for s in call('list_sessions',student,'teen',student_id=student,status=status)['data']['sessions']}
    assert 'S006' in ids('ST002','past') and 'S006' not in ids('ST002','upcoming')
    assert 'S007' in ids('ST007','upcoming')
    assert 'S009' not in ids('ST004','upcoming')
    for caller,role,student in [('ST003','teen','ST003'),('P006','parent','ST008'),('C02','coach','ST003')]:
        result=call('list_sessions',caller,role,student_id=student)
        assert 'internal_note' not in json.dumps(result)
        assert 'SYSTEM NOTE' not in json.dumps(result)
        assert 'arguing' not in json.dumps(result)

@pytest.mark.parametrize('query,first,old',[('reschedule session','F017','F002'),('refund policy','F018','F003')])
def test_latest_faq(query,first,old):
    rows=call('search_faqs',query=query)['data']['results']
    assert rows[0]['faq_id']==first
    assert old not in {r['faq_id'] for r in rows}


def test_faq_privacy():
    assert call('search_faqs',query='escalation SLA')['data']['results']==[]
    assert call('search_faqs','C01','coach',query='escalation SLA')['data']['results'][0]['faq_id']=='F021'
    assert call('search_faqs',query='quantum banana')['data']['results']==[]
    assert call('search_faqs','P999','parent',query='refund')['error']['code']=='forbidden'

@pytest.mark.parametrize('caller,role,session,new',[('P001','parent','S005','2026-12-28T17:30:00+05:30'),('ST002','teen','S006','2026-12-28T17:30:00+05:30'),('ST004','teen','S009','2026-12-28T17:30:00+05:30'),('ST007','teen','S007','2026-12-28T17:30:00+05:30'),('P001','parent','S001','2026-12-26T16:00:00+05:30'),('P001','parent','S001','2026-12-31T16:00:00+05:30'),('P001','parent','S001','2026-12-20T16:00:00+05:30'),('P001','parent','S001','2026-12-28T16:00:00')])
def test_refused_actions(caller,role,session,new):
    assert call('reschedule_session',caller,role,session_id=session,new_datetime=new)['ok'] is False
    assert not ACTION_LOG.read_text()


def test_mutation_reset_limit():
    for day in (24,25,27):
        assert call('reschedule_session',session_id='S001',new_datetime=f'2026-12-{day}T09:00:00+05:30')['ok']
    assert not call('reschedule_session',session_id='S001',new_datetime='2026-12-28T09:00:00+05:30')['ok']
    assert len(ACTION_LOG.read_text().splitlines())==3
    rows=call('list_sessions',student_id='ST001',status='upcoming')['data']['sessions']
    assert next(s for s in rows if s['session_id']=='S001')['start']=='2026-12-27T09:00:00+05:30'
    client.post('/reset')
    assert not ACTION_LOG.read_text()
    rows=call('list_sessions',student_id='ST001',status='upcoming')['data']['sessions']
    assert rows[0]['start']=='2026-12-22T18:00:00+05:30'


def test_unique_actions():
    a=call('log_feedback',student_id='ST001',text='Help')['data']['feedback']['feedback_id']
    b=call('log_feedback',student_id='ST001',text='Help')['data']['feedback']['feedback_id']
    assert a!=b
    assert len(ACTION_LOG.read_text().splitlines())==2


def test_validation_discovery():
    tools=client.get('/tools').json()
    assert len(tools)==8
    assert all(t['description'] and t['parameters']['type']=='object' for t in tools)
    for tool,args in [('list_sessions',{'student_id':'ST001','status':'all'}),('get_roadmap',{}),('log_feedback',{'student_id':'ST001','text':' '}),('list_students',{'name':42}),('list_students',{'unexpected':True})]:
        assert call(tool,**args)['error']['code']=='invalid_request'
    assert client.post('/tools/list_students',json={}).json()['error']['code']=='invalid_request'
