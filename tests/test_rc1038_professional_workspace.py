"""Headless regression of the actual Qt callback bodies and pure geometry."""
import ast
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from vnvoice import frame_preview_geometry as geo, portrait_caption as portrait
from vnvoice.composer_overview import duration_text

ROOT=Path(__file__).resolve().parents[1]/'src/vnvoice'

def method(file, cls, name, **scope):
    tree=ast.parse((ROOT/file).read_text(encoding='utf-8'))
    node=next(n for c in tree.body if isinstance(c,ast.ClassDef) and c.name==cls for n in c.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[node],type_ignores=[]),file,'exec'),scope)
    return scope[name]

def composer(name, **scope):
    return method('long_video_workspace.py','LongVideoWorkspace',name,**scope)

@pytest.mark.parametrize('change', ['none','color','position','duration','font','preset','auto_fit','motion'])
def test_portrait_projection_cache(monkeypatch,change):
    from vnvoice.frame_preview_geometry import _project_portrait
    _project_portrait.cache_clear()
    orig=portrait.safe_horizontal_caption
    calls=[]
    def wrapped(*args,**kwargs):
        calls.append(1); return orig(*args,**kwargs)
    monkeypatch.setattr(portrait,'safe_horizontal_caption',wrapped)
    style={'font_size':54,'color':'white','portrait_auto_fit':True}
    text='Đạo hữu, xin dừng bước. Hôm nay chúng ta có việc quan trọng.'
    first=geo.project_caption_position(960,970,(720,1280),text,style,2000)
    x,duration=960,2000
    if change=='color': style['color']='yellow'
    if change=='position': x=400
    if change=='duration': duration=3000
    if change=='font': style['font_size']=80
    if change=='preset': style['portrait_safe_preset']='wide'
    if change=='auto_fit': style['portrait_auto_fit']=False
    if change=='motion': style['motion']='rise'
    actual=geo.project_caption_position(x,970,(1080,1920),text,style,duration)
    assert len(calls)==(1 if change in ('none','color') else 2)
    fitted,size,_=portrait.portrait_fit(text,style,duration)
    a,b=orig(fitted,round(x*608/1920),970,size,style.get('outline',3),style.get('shadow',1),style.get('motion','none'),style.get('motion_strength',100),duration,style.get('surface','none'),style.get('portrait_safe_preset','social'))
    assert actual==(a/608,b/1080)
    if change in ('none','color'): assert actual==first
    _project_portrait.cache_clear()

def test_cache_bounded_and_large_text_not_retained():
    from vnvoice.frame_preview_geometry import _project_portrait
    _project_portrait.cache_clear()
    for i in range(270): geo.project_caption_position(960,950,(720,1280),str(i))
    assert _project_portrait.cache_info().currsize==256
    before=_project_portrait.cache_info()
    geo.project_caption_position(960,950,(720,1280),'x'*4097)
    assert _project_portrait.cache_info()==before
    _project_portrait.cache_clear()

def test_clock_only_updates_changed_label():
    player=Mock(); player.duration.return_value=5000
    label=Mock(); state=['00:00 / 00:00']; label.text.side_effect=lambda:state[0]
    label.setText.side_effect=lambda v:state.__setitem__(0,v)
    o=NS(_preview_player=player,_preview_path='a',preview_time=label)
    fn=composer('show_preview_time',duration_text=duration_text)
    for pos in range(0,5000,100):
        player.position.return_value=pos; fn(o)
    assert label.setText.call_count==5
    assert state[0]=='00:04 / 00:05'
    o._preview_path=''; fn(o); assert label.setText.call_count==5

@pytest.mark.parametrize('path,drag,old,pos,expected', [('a',False,10,10,None),('a',True,10,500,None),('',False,10,500,None),('a',False,10,500,500),('a',False,10,2000,1000),('a',False,10,-1,0)])
def test_position_updates_only_active_changed_slider(path,drag,old,pos,expected):
    slider=Mock();slider.isSliderDown.return_value=drag;slider.value.return_value=old;slider.maximum.return_value=1000;slider.blockSignals.return_value=True
    o=NS(_preview_path=path,preview_seek=slider)
    composer('_preview_position_changed')(o,pos)
    if expected is None:
        slider.setValue.assert_not_called(); slider.blockSignals.assert_not_called()
    else:
        slider.setValue.assert_called_once_with(expected)
        assert [c.args for c in slider.blockSignals.call_args_list]==[(True,),(True,)]

def test_duration_ignores_stopped_and_unchanged_source():
    o=NS(_preview_path='',preview_seek=Mock());o.preview_seek.maximum.return_value=1000
    fn=composer('_preview_duration_changed');fn(o,10000);o.preview_seek.setRange.assert_not_called()
    o._preview_path='a';fn(o,1000);o.preview_seek.setRange.assert_not_called()
    fn(o,2000);o.preview_seek.setRange.assert_called_once_with(0,2000)

def test_preview_replay_restarts_at_zero(monkeypatch):
    import sys
    player=Mock();player.source().isEmpty.return_value=False;player.playbackState.return_value=0;player.mediaStatus.return_value=7
    monkeypatch.setitem(sys.modules,'PySide6.QtMultimedia',NS(QMediaPlayer=NS(PlayingState=1,EndOfMedia=7)))
    o=NS(_preview_player=player,preview_available=lambda:True,preview_mode=NS(currentIndex=lambda:0))
    composer('toggle_preview')(o)
    player.setPosition.assert_called_once_with(0);player.play.assert_called_once_with()
    assert player.method_calls.index(('setPosition',(0,),{}))<player.method_calls.index(('play',(),{}))

@pytest.mark.parametrize('complete', [0,1,4])
def test_timeline_completion_batches_repaint(complete):
    slots=('_detail_future','_future','_narration_future','_voice_detail_future')
    data=([(1,b'a')],[.1]), ([(0,b'b')],[.2]), [.3], [.4]
    o=NS(canvas=NS(update=Mock()),_detail_running_key=('x',1,0,100,1),_media_key=('x',1,100),_voice_detail_key=('v',1,0,100),_tokens={},_poll=Mock())
    for i,(slot,value) in enumerate(zip(slots,data)):
        f=Future();setattr(o,slot,f);o._tokens[slot]=object()
        if i<complete:f.set_result(value)
    method('pro_timeline.py','ProTimeline','_poll_media',QImage=NS(fromData=lambda b:b))(o)
    assert o.canvas.update.call_count==int(complete>0)
    assert len(o._tokens)==4-complete
    assert o._poll.stop.call_count==int(complete==4)
    if complete==4: assert o.canvas.detail_thumbs==[(1,b'a')] and o.canvas.narration_detail==[.4]
