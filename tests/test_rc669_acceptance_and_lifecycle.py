from types import SimpleNamespace as S
from vnvoice.asr_checkpoint import save_stage,load_stage,rows_digest
from vnvoice.mixed_review import MixedReview,should_recollect
from vnvoice.review_workspace import ReviewRow
from vnvoice.video_tools import Cue


def test_zero_duration_word_roundtrip(tmp_path):
    rows=[S(start=0.,end=2.,text='你好。',words=[S(start=0.,end=1.,word='你好',probability=.9),S(start=1.,end=1.,word='。',probability=.8)])]
    save_stage(tmp_path,'primary',rows,'zh',2.)
    got,_=load_stage(tmp_path,'primary',2.)
    assert got[0].text==rows[0].text
    assert [vars(w) for w in got[0].words]==[vars(w) for w in rows[0].words]
    assert rows_digest(got,2.)==rows_digest(rows,2.)


def test_invalid_word_does_not_overwrite_checkpoint(tmp_path):
    row=S(start=0.,end=2.,text='a',words=[S(start=.1,end=.2,word='a',probability=.8)])
    save_stage(tmp_path,'primary',[row],'vi',2.)
    original=(tmp_path/'primary.json').read_bytes()
    row.words[0].end=-1
    save_stage(tmp_path,'primary',[row],'vi',2.)
    assert (tmp_path/'primary.json').read_bytes()==original
    assert rows_digest([row],2.) is None


def test_recollect_only_after_full_approval_and_progress():
    p=MixedReview('x'); p.auto_recheck_remaining=1
    p.stage('x','addition',[Cue(0,100,'a')],[ReviewRow(0,100,'','a')])
    p.stage('x','timing',[],[]); p.stage('x','content',[],[])
    before={'total_ms':1000,'missing_ms':500}; after={'total_ms':1000,'missing_ms':300}
    assert should_recollect(p,[0],before,after)
    assert not should_recollect(p,[],before,after)
    assert not should_recollect(p,[0],before,before)
    assert not should_recollect(p,[0],before,{'total_ms':1000,'missing_ms':0})
    assert not should_recollect(p,[0],before,{'total_ms':2000,'missing_ms':300})
    p.auto_recheck_remaining=0
    assert not should_recollect(p,[0],before,after)
