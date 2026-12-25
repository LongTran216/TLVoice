"""Headless execution of real callbacks, persisted config and FFmpeg source guards."""
import ast
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import sys
import pytest

from vnvoice import autonomous as a, batch_production as batch, batch_settings as settings
from vnvoice.media_integrity import source_signature
from vnvoice import subtitle_removal as removal

ROOT=Path(__file__).resolve().parents[1]/'src/vnvoice'
TREE=ast.parse((ROOT/'main.py').read_text(encoding='utf-8'))


def method(name, **scope):
    node=next(n for c in TREE.body if isinstance(c,ast.ClassDef) and c.name=='MainWindow' for n in c.body if isinstance(n,ast.FunctionDef) and n.name==name)
    scope=dict(__name__='vnvoice.main',__package__='vnvoice',Path=Path,QMessageBox=Mock(),QPixmap=Mock(),**scope)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'main.py','exec'),scope)
    return scope[name]


def obj_for(src, *, index=2):
    o=NS(remove_src=Mock(),remove_status=Mock(),remove_second=Mock(),remove_seek=Mock(),remove_mode=Mock(),remove_coords=[Mock() for _ in range(4)],_remove_regions=[(2,3,20,30,0,2)],_remove_tool_request=0,_remove_frame_request=1,_remove_source_stamp=source_signature(src),_remove_frame_stamp=source_signature(src),_remove_frame_cache={},remove_preview=Mock(),enqueue=Mock(),_subtitle_balanced_preview_ready=Mock(),_subtitle_remove_analyze_ready=Mock())
    o.remove_src.text.return_value=str(src)
    o.remove_second.value.return_value=1; o.remove_seek.value.return_value=1
    o.remove_mode.currentIndex.return_value=index
    for w,v in zip(o.remove_coords,(2,3,20,30)): w.value.return_value=v
    o._subtitle_region_rows=lambda: list(o._remove_regions)
    o._subtitle_comparison_state=lambda:method('_subtitle_comparison_state')(o)
    return o


@pytest.mark.parametrize('change',['none','source','same_path','time','mode','region','schedule','new_request'])
def test_comparison_discards_obsolete_callbacks(tmp_path,change):
    src=tmp_path/'x.mp4'; src.write_bytes(b'old')
    o=obj_for(src,index=3 if change=='schedule' else 2)
    method('_subtitle_balanced_preview')(o)
    kwargs=o.enqueue.call_args.kwargs
    assert kwargs['expected_source']==source_signature(src)
    if change=='source': o.remove_src.text.return_value='other.mp4'
    if change=='same_path': src.write_bytes(b'replacement')
    if change=='time': o.remove_second.value.return_value=2
    if change=='mode': o.remove_mode.currentIndex.return_value=1
    if change=='region': o.remove_coords[0].value.return_value=4
    if change=='schedule': o._remove_regions[0]=(3,3,20,30,0,2)
    if change=='new_request': o._remove_tool_request+=1
    kwargs['success']((b'a',b'b'))
    if change=='none': o._subtitle_balanced_preview_ready.assert_called_once_with((b'a',b'b'),mode='region')
    else: o._subtitle_balanced_preview_ready.assert_not_called()
    if change!='none':
        o.remove_status.reset_mock(); kwargs['on_error']('late')
        o.remove_status.setText.assert_not_called()


def test_soft_mode_does_not_depend_on_roi(tmp_path):
    src=tmp_path/'x.mp4'; src.write_bytes(b'x')
    o=obj_for(src,index=1); method('_subtitle_balanced_preview')(o)
    kw=o.enqueue.call_args.kwargs
    assert kw['region'] is None and kw['regions'] is None and kw['mode']=='soft'
    o.remove_coords[0].value.return_value=100
    kw['success']((b'a',b'a'))
    o._subtitle_balanced_preview_ready.assert_called_once_with((b'a',b'a'),mode='soft')


@pytest.mark.parametrize('changed',[False,True])
def test_analyze_source_snapshot(tmp_path,changed):
    src=tmp_path/'x.mp4'; src.write_bytes(b'x')
    o=obj_for(src);method('_subtitle_remove_analyze')(o)
    if changed: src.write_bytes(b'changed')
    o.enqueue.call_args.kwargs['success']({'width':42})
    assert o._subtitle_remove_analyze_ready.call_count==int(not changed)


def test_frame_cache_rejects_replaced_same_path(tmp_path):
    src=tmp_path/'x.mp4'; src.write_bytes(b'x')
    o=obj_for(src); o._remove_frame_cache[(str(src),1.,source_signature(src))]=b'old'
    src.write_bytes(b'new contents'); o._subtitle_frame_ready=Mock(); o._remove_frame_pool=Mock()
    method('_subtitle_request_frame')(o)
    assert not o._remove_frame_cache
    o._subtitle_frame_ready.assert_not_called();o._remove_frame_pool.start.assert_not_called()


def test_frame_completion_rejects_changed_source(tmp_path):
    src=tmp_path/'x.mp4'; src.write_bytes(b'x')
    o=obj_for(src);src.write_bytes(b'new contents')
    method('_subtitle_frame_ready')(o,1,str(src),1.,b'old','')
    assert not o._remove_frame_cache
    assert 'đã đổi' in o.remove_status.setText.call_args.args[0]


def test_ffmpeg_comparison_rejects_stale_before_launch(tmp_path,monkeypatch):
    src=tmp_path/'x.mp4'; src.write_bytes(b'old'); stamp=source_signature(src);src.write_bytes(b'new source')
    run=Mock();monkeypatch.setattr(removal.subprocess,'run',run)
    with pytest.raises(RuntimeError,match='thay đổi'): removal.preview_ffmpeg_comparison(src,mode='soft',expected_source=stamp)
    run.assert_not_called()


@pytest.mark.parametrize('mode',['soft','region'])
def test_ffmpeg_comparison_rejects_mutation_between_decodes(tmp_path,monkeypatch,mode):
    src=tmp_path/'x.mp4';src.write_bytes(b'old');stamp=source_signature(src)
    monkeypatch.setattr(removal,'require_executable',lambda _: 'ffmpeg')
    monkeypatch.setattr(removal,'probe_source',lambda _: {'streams':[{'codec_type':'video','width':100,'height':100}]})
    calls=[]
    def run(*args,**kw):
        calls.append(1);src.write_bytes(b'new source')
        return NS(returncode=0,stdout=b'png',stderr=b'')
    monkeypatch.setattr(removal.subprocess,'run',run)
    with pytest.raises(RuntimeError,match='thay đổi'): removal.preview_ffmpeg_comparison(src,region=(1,2,20,20),mode=mode,expected_source=stamp)
    assert len(calls)==1


@pytest.mark.parametrize('value',[None,0,1,'false'])
def test_motion_option_requires_bool(value):
    with pytest.raises(ValueError,match='bù chuyển động'): settings.validate_options({'burn':True,'remove_motion_aware':value})


def test_motion_policy_changes_only_effective_pro_signature():
    cfg=a.Production('a','b',dub=False)
    assert cfg.remove_motion_aware is True
    assert batch.config_signature(cfg)==batch.config_signature(replace(cfg,remove_motion_aware=False))
    ffmpeg=replace(cfg,remove=True,region=(1,2,30,20))
    assert batch.config_signature(ffmpeg)==batch.config_signature(replace(ffmpeg,remove_motion_aware=False))
    pro=replace(ffmpeg,removal_method='pro')
    assert batch.config_signature(pro)!=batch.config_signature(replace(pro,remove_motion_aware=False))
    data=asdict(pro);a.apply_removal_motion_identity(pro,data)
    assert data['removal_motion_policy']==1057 and data['remove_motion_aware'] is True
    data=asdict(cfg);a.apply_removal_motion_identity(cfg,data)
    assert 'remove_motion_aware' not in data and 'removal_motion_policy' not in data


def test_batch_roundtrip_motion_flag(tmp_path):
    src=tmp_path/'x.mp4';src.write_bytes(b'x')
    cfg=a.Production(str(src),str(tmp_path),dub=False,remove=True,region=(1,2,30,20),removal_method='pro',remove_motion_aware=False)
    path=tmp_path/'queue.json';batch.create_batch(path,[cfg]);seen=[]
    def run(c,**kw): seen.append(c);return str(src)
    assert batch.run_batch(path,runner=run)['completed']==1
    assert seen[0].remove_motion_aware is False
    assert batch.run_batch(path,runner=run)['completed']==1 and len(seen)==1


def test_pro_export_passes_motion_flag():
    tree=ast.parse((ROOT/'autonomous.py').read_text(encoding='utf-8'))
    call=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='remove_balanced')
    assert any(k.arg=='motion_aware' and ast.unparse(k.value)=='config.remove_motion_aware' for k in call.keywords)


def test_compact_grouped_layout_and_retained_selection():
    code=(ROOT/'batch_settings.py').read_text(encoding='utf-8')
    assert all(f"page('{n}')" in code for n in ('Nhận dạng & Dịch','Phân vai & Giọng','Xử lý & Xuất'))
    assert 'root.addWidget(buttons)' in code and 'motion.setVisible' in code
    assert 'initial=initial or load_production_preset(\'video\')' in (ROOT/'main.py').read_text(encoding='utf-8')
    assert 'setRegionEditingEnabled(not soft)' in (ROOT/'main.py').read_text(encoding='utf-8')


def test_real_configure_batch_callback_roundtrip(monkeypatch):
    """Run dialog construction and acceptance with minimal signal-aware widget doubles."""
    import inspect
    from types import ModuleType
    class Signal:
        def __init__(self): self.callbacks=[]
        def connect(self,fn): self.callbacks.append(fn)
        def emit(self,value=None):
            for fn in self.callbacks:
                if inspect.signature(fn).parameters: fn(value)
                else: fn()
    controls={}; pages=[]; rows=[]
    class Widget:
        def __init__(self,*args): self._items=[]; self._index=0;self._checked=False;self._value=0;self._text=args[0] if args and isinstance(args[0],str) else '';self.enabled=True;self.visible=True;self.currentIndexChanged=Signal();self.toggled=Signal();self.valueChanged=Signal()
        def __getattr__(self,name):
            if name.startswith('set') or name in ('addWidget','setWidget','resize'): return lambda *a:None
            raise AttributeError(name)
        def addItem(self,label,value): self._items.append((label,value))
        def count(self): return len(self._items)
        def findData(self,value): return next((i for i,(_,v) in enumerate(self._items) if v==value),-1)
        def setCurrentIndex(self,i): self._index=i;self.currentIndexChanged.emit(i)
        def currentData(self): return self._items[self._index][1]
        def setChecked(self,value): self._checked=bool(value); self.toggled.emit(value)
        def isChecked(self): return self._checked
        def setText(self,text): self._text=text
        def text(self): return self._text
        def setValue(self,v): self._value=v;self.valueChanged.emit(v)
        def value(self): return self._value
        def setEnabled(self,v): self.enabled=bool(v)
        def setVisible(self,v): self.visible=bool(v)
    class Form(Widget):
        WrapLongRows=1;AllNonFixedFieldsGrow=2
        def addRow(self,*args):
            name=args[0] if len(args)==2 else args[0].text()
            controls[name]=args[-1];rows.append(name)
    class Tabs(Widget):
        def addTab(self,w,title): pages.append(title)
    class Dialog(Widget):
        Accepted=1
        def exec(self):
            motion=controls['Bù chuyển động nền (Pro)']; method=controls['Phương pháp xóa']
            assert motion.visible and motion.enabled and not motion.isChecked()
            method.setCurrentIndex(method.findData('balanced'))
            assert not motion.visible and not motion.enabled
            method.setCurrentIndex(method.findData('pro'))
            assert motion.visible and motion.enabled and not motion.isChecked()
            return self.Accepted
        def accept(self): pass
        def reject(self): pass
    class Buttons(Widget):
        Ok=1;Cancel=2
        def __init__(self,*a): self.accepted=Signal();self.rejected=Signal()
    qt=ModuleType('PySide6.QtWidgets')
    for name,cls in {'QDialog':Dialog,'QFormLayout':Form,'QComboBox':Widget,'QLineEdit':Widget,'QDialogButtonBox':Buttons,'QMessageBox':NS(warning=lambda *a:pytest.fail(str(a))),'QSpinBox':Widget,'QWidget':Widget,'QVBoxLayout':Widget,'QTabWidget':Tabs,'QScrollArea':Widget,'QFrame':NS(NoFrame=0)}.items(): setattr(qt,name,cls)
    monkeypatch.setitem(sys.modules,'PySide6.QtWidgets',qt)
    fake_widgets=ModuleType('vnvoice.studio_checkbox');fake_widgets.StudioCheckBox=Widget
    monkeypatch.setitem(sys.modules,'vnvoice.studio_checkbox',fake_widgets)
    parent=NS(_load_gemini_key=lambda:'key')
    initial=dict(language='zh',target='vi',model_size='medium',asr_glossary='Lâm Phong',burn=True,dub=True,speakers=True,speaker_mode='gender',speaker_count=2,voice='A',voice_map={'Nam (ước lượng)':'B'},remove=True,removal_method='pro',region=(2,3,40,20),remove_motion_aware=False,encoding='quality')
    result=settings.configure_batch(parent,[{'name':'A'},{'name':'B'}],initial=initial)
    assert pages==['Nhận dạng & Dịch','Phân vai & Giọng','Xử lý & Xuất']
    assert len(rows)==len(set(rows))
    for key,value in initial.items(): assert result[key]==value, key


def test_native_preview_matches_existing_source(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg required')
    src=tmp_path/'x.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=160x120:d=2:r=5','-c:v','libx264',str(src)],check=True)
    stamp=source_signature(src)
    before,after=removal.preview_ffmpeg_comparison(src,mode='soft',second=1,expected_source=stamp)
    assert before==after and before.startswith(b'\x89PNG')
    before,after=removal.preview_ffmpeg_comparison(src,mode='region',second=1,region=(20,30,50,30),expected_source=stamp)
    assert before.startswith(b'\x89PNG') and after.startswith(b'\x89PNG') and before!=after
