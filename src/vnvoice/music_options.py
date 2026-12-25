"""Offline planning heuristics for the music workspace (not model predictions)."""
import math
import re

# label, prompt, BPM, instrumental bars, vocal units per beat
PRESETS = {
    'custom': ('Tự nhập', '', 90, 32, 1.5),
    'ballad': ('Pop Ballad', 'Gentle pop ballad, warm piano and strings', 76, 32, 1.3),
    'pop': ('Pop hiện đại', 'Modern pop, catchy melody, polished production', 110, 48, 1.7),
    'ancient': ('Cổ phong', 'Chinese traditional music, guzheng, bamboo flute, erhu', 80, 48, 1.3),
    'xianxia': ('Tiên hiệp', 'Epic xianxia cinematic soundtrack, mystical orchestra', 90, 64, 1.4),
    'ambient': ('Ambient / thư giãn', 'Soft ambient soundscape, slow atmospheric pads', 65, 48, 1.0),
    'cinematic': ('Điện ảnh', 'Cinematic orchestral score, dramatic dynamic arc', 100, 64, 1.4),
    'dance': ('Dance / EDM', 'Energetic electronic dance music, driving beat', 128, 64, 1.8),
    'lofi': ('Lo-fi', 'Relaxed lo-fi hip hop, mellow keys, soft drums', 82, 48, 1.4),
}

def estimate_duration(song, lyrics, bpm, preset='custom', structure='standard', language='vi'):
    if not 30 <= bpm <= 240: raise ValueError('BPM không hợp lệ')
    _,_,_,bars,rate=PRESETS[preset]
    factor={'short':.5,'standard':1.,'extended':2.}[structure]
    plain=re.sub(r'\[[^\]]*\]', ' ', lyrics)
    # CJK text often has no whitespace between sung units.
    cjk=re.findall(r'[\u3400-\u9fff\u3040-\u30ff]',plain)
    rest=re.sub(r'[\u3400-\u9fff\u3040-\u30ff]', ' ',plain)
    units=len(cjk)+len(re.findall(r'[^\W_]+',rest,re.UNICODE))
    sections=len(re.findall(r'\[(?:verse|chorus|bridge|pre-chorus|outro|intro|điệp khúc|đoạn)[^\]]*\]',lyrics,re.I))
    if song and units:
        vocal_bars=math.ceil(units/(rate*4))
        # Never shorten the supplied lyrics for the short arrangement.
        bars=max(8, vocal_bars+max(4,sections*2)+{'short':0,'standard':4,'extended':16}[structure])
    else: bars=max(4,math.ceil(bars*factor))
    bars=math.ceil(bars/4)*4
    seconds=max(15, math.ceil(bars*240/bpm))
    return {'seconds':seconds,'bars':bars,'units':units,'sections':sections}

def production_options(mode, available_gib, duration):
    """Safe native defaults; low-memory experiment remains opt-in."""
    if mode=='manual': return None
    if mode not in ('auto','safe','detail'): raise ValueError('Chế độ không hợp lệ')
    limit=30 if mode=='safe' or available_gib<8 else 60
    return dict(segment_limit=limit, overlap=1 if duration<=60 else 2, profile='safe', low_memory=False, steps=12 if mode=='detail' else 8)

def summary(duration, segment_limit, overlap):
    count=max(1, (duration-overlap+segment_limit-overlap-1)//(segment_limit-overlap))
    longest=(duration+(count-1)*overlap+count-1)//count
    return {'segments':count,'longest':longest,'wav_mib':duration*48000*4/1024**2}
