from vnvoice.character_director import Segment
from vnvoice.story_scene_ai import scene_review, scene_windows

def fixture():
    items=[('narration','La Thiên nhìn Mã Thống.\n'),('dialogue','“Còn việc gì không?”'),('narration','\nLa Thiên chờ câu trả lời.\n'),('dialogue','“Đi cắt cỏ.”'),('narration','\nLa Thiên nghe vậy gật đầu.')]
    rows=[]; p=0
    for kind,t in items:
        rows.append(Segment(p,p+len(t),t,kind,'Người kể chuyện' if kind=='narration' else 'La Thiên','rule' if kind=='narration' else 'context-continuation','confirmed' if kind=='narration' else 'suggested'));p+=len(t)
    return ''.join(r.text for r in rows),rows

def reply(name='Mã Thống',quote='La Thiên nhìn Mã Thống.'):
    return {'results':[{'id':3,'speaker':name,'evidence':[{'id':0,'quote':quote},{'id':4,'quote':'La Thiên nghe vậy gật đầu.'}]}]}

def run(fn,rows=None):
    text,original=fixture();return scene_review(text,rows or original,endpoint='x',model='x',request=fn,probe=False)

def test_revises_weak_role():
    rows,stats=run(lambda *a,**k:reply());assert rows[3].speaker=='Mã Thống' and stats['changed']==1 and stats['calls']==2 and rows[3].review=='suggested'
def test_fabricated_quote():
    rows,stats=run(lambda *a,**k:reply(quote='Mã Thống nói'));assert stats['accepted']==0

def test_disagreement():
    rows,stats=run(lambda *a,**k:reply('La Thiên' if k['verify'] else 'Mã Thống'));assert stats['accepted']==0

def test_confirmed():
    _,rows=fixture();rows[3].review='confirmed';out,stats=run(lambda *a,**k:reply(),rows);assert out[3].speaker=='La Thiên'
def test_service_failure():
    def fail(*a,**k):raise OSError('offline')
    rows,stats=run(fail);assert stats['failed'] and rows[3].speaker=='La Thiên'
def test_scene_boundary():
    _,rows=fixture();rows[2].text='***';assert all(not (a<2<b) for a,b,_ in scene_windows(rows))
def test_duplicate():
    r=reply();r['results']*=2;rows,stats=run(lambda *a,**k:r);assert stats['accepted']==0
