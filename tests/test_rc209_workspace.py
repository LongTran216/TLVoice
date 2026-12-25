import ast
from pathlib import Path
from types import SimpleNamespace
import pytest

SOURCE=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')

@pytest.mark.parametrize('rows,choice,ok,expected', [
    ([1,3],0,True,[('selected',[1,3])]),
    ([1,3],1,True,[('all',)]),
    ([],0,True,[('all',)]),
    ([1],0,False,[]),
])
def test_scope_dispatch(rows,choice,ok,expected):
    node=next(n for n in ast.walk(ast.parse(SOURCE)) if isinstance(n,ast.FunctionDef) and n.name=='_video_choose_shift_scope')
    calls=[]
    def choose(parent,title,label,choices,*args):
        assert choices[-1]=='Toàn bộ (5 câu)'
        assert len(choices)==(2 if rows else 1)
        return choices[choice],ok
    ns={'QInputDialog':SimpleNamespace(getItem=choose)}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<scope>','exec'),ns)
    table=SimpleNamespace(rowCount=lambda:5,selectionModel=lambda:SimpleNamespace(selectedRows=lambda:[SimpleNamespace(row=lambda r=r:r) for r in rows]))
    obj=SimpleNamespace(video_cues=table,_video_apply_timing_offset=lambda:calls.append(('all',)),_video_shift_selection=lambda rows:calls.append(('selected',rows)))
    ns[node.name](obj)
    assert calls==expected


def test_single_entries_and_history():
    assert "menu.addAction('Kiểm tra & báo cáo…', self._video_audit_subtitles)" in SOURCE
    assert "menu.addAction('Trung tâm báo cáo chất lượng'" not in SOURCE
    assert "timing_menu.addAction('Sửa chồng lấn nhỏ…', self._video_repair_small_overlaps)" in SOURCE
    assert "edit_menu.addAction('Liên kết phụ đề gốc…', self._video_link_original_subtitles)" in SOURCE
    method=SOURCE.split('    def _video_audit_subtitles(self):')[1].split('    def ')[0] # nested functions have greater indentation
    assert 'self._quality_center_dialog()' in method
    assert 'history = QPushButton' in SOURCE
    assert 'export_sub = QToolButton' not in SOURCE


def test_word_review_cache_skips_model(tmp_path,monkeypatch):
    import sys,wave,shutil
    from vnvoice import region_asr, model_manager, decoded_audio_cache, region_model_cache
    src=tmp_path/'source.wav'
    with wave.open(str(src),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*4))
    model=tmp_path/'model'; model.mkdir(); (model/'config.json').write_text('{}')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(model)))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda source,target,**kw:shutil.copyfile(source,target))
    calls=[]
    class Fake:
        def transcribe(self,audio,**kw):
            calls.append('infer')
            return [SimpleNamespace(start=.1,end=.8,text='hello',words=[SimpleNamespace(start=.1,end=.8,word='hello',probability=.9)],avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.)],SimpleNamespace(language='en')
    monkeypatch.setitem(sys.modules,'faster_whisper',SimpleNamespace(WhisperModel=Fake))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(calls.append('model') or Fake(),False))
    monkeypatch.setattr(region_model_cache,'release',lambda:calls.append('release'))
    run=region_asr.recognize_word_regions.__wrapped__
    args=(src,[(0,1000),(2000,3000)],'en','small')
    first=run(*args,checkpoint_dir=tmp_path/'cache')
    assert len(first)==2 and calls==['model','infer','infer','release']
    calls.clear()
    assert run(*args,checkpoint_dir=tmp_path/'cache')==first
    assert calls==[]
