"""Opt-in HY-MT1.5 CPU translation. One cue per request; no cloud fallback.

Model card: https://huggingface.co/tencent/HY-MT1.5-1.8B-GGUF
No arbitrary model prompts, no JSON generation requirement for the model.
"""
from dataclasses import replace
import json
from pathlib import Path
from . import local_ai_runtime as runtime

ALIAS = 'vnvoice-hymt15-18b'
MODEL = 'HY-MT1.5-1.8B-Q4_K_M.gguf'
MODEL_URL = 'https://huggingface.co/tencent/HY-MT1.5-1.8B-GGUF/resolve/0d49e6cb9e01f6c0896186fc3c6f261cac94f9dd/'+MODEL
MODEL_SHA = '4383ac0c3c8e476de98ff979c2a3f069f8c4fb385e7860cf2d28da896cc477c7'
LANGUAGES = {'zh': ('Chinese','中文'), 'vi': ('Vietnamese','越南语'),
             'en': ('English','英语'), 'ja': ('Japanese','日语'),
             'ko': ('Korean','韩语'), 'th': ('Thai','泰语'),
             'fr': ('French','法语'), 'de': ('German','德语'),
             'es': ('Spanish','西班牙语'), 'ru': ('Russian','俄语'),
             'id': ('Indonesian','印尼语')}


def model_path(root):
    return Path(root)/'models'/'ai'/'hy-mt1.5-1.8b'/MODEL


def status():
    if not runtime.executable(runtime.ROOT).is_file() or not model_path(runtime.ROOT).is_file():
        return 'Thiếu GGUF HY-MT hoặc llama-server. Chạy INSTALL_HYMT.bat.'
    return 'Đã có tệp HY-MT và runtime; chạy VERIFY_HYMT.bat để thử suy luận.'


def install(root=None):
    # Explicit opt-in download. Never download Qwen just to use HY-MT.
    import os, shutil
    root=runtime.ROOT if root is None else Path(root)
    if os.name!='nt':raise RuntimeError('Windows x64 runtime installer only')
    if not model_path(root).is_file() and shutil.disk_usage(root).free<2*1024**3:
        raise RuntimeError('Cần ít nhất 2 GiB dung lượng trống để tải HY-MT.')
    runtime.install_runtime(root)
    runtime.download(MODEL_URL,model_path(root),MODEL_SHA)
    print('Đã cài đặt; chạy VERIFY_HYMT.bat',flush=True)
    return 0


class Identity(runtime.CheckpointIdentity):
    def __init__(self,root,cancel=None):
        super().__init__(root,cancel)
        if self.artifact_digests[0]!=(MODEL,MODEL_SHA):
            raise ValueError('SHA-256 HY-MT không khớp bản chính thức; chạy INSTALL_HYMT.bat.')

    def artifacts(self):
        exe = runtime.executable(self.root)
        return (model_path(self.root), exe, *sorted(exe.parent.glob('*.dll')))


class Session(runtime.ManagedSession):
    def _start(self):
        proc = runtime.start(root=runtime.ROOT, cancel=self.cancel,
                             model_file=model_path(runtime.ROOT), alias=ALIAS)
        if proc is None:
            raise RuntimeError('HY-MT yêu cầu tiến trình cục bộ do ứng dụng khởi động.')
        return proc


def language_pair(source, target):
    if source not in LANGUAGES or target not in LANGUAGES or source == target:
        raise ValueError('HY-MT: chọn rõ hai ngôn ngữ khác nhau được hỗ trợ (không dùng Tự động).')


def make_prompt(source, target, text):
    language_pair(source,target)
    # Tencent's plain single-segment prompt, not the Qwen JSON instructions.
    if 'zh' in (source,target):
        return f'将以下文本翻译为{LANGUAGES[target][1]}，注意只需要输出翻译后的结果，不要额外解释：\n\n{text}'
    return f'Translate the following segment into {LANGUAGES[target][0]}, without additional explanation.\n\n{text}'


def request_translation(source, target, payload):
    rows = json.loads(payload['contents'][0]['parts'][0]['text'])['lines']
    if len(rows) != 1:
        raise ValueError('HY-MT yêu cầu đúng một câu mỗi lượt.')
    row = rows[0]
    prompt = make_prompt(source,target,row['text'])
    response = runtime.api('/v1/chat/completions', {
        'model':ALIAS,'temperature':0.7,'top_k':20,'top_p':0.6,
        'repeat_penalty':1.05,'max_tokens':2500,'stream':False,
        'messages':[{'role':'user','content':prompt}]},timeout=240)
    choice = response['choices'][0]
    result = choice['message']['content']
    if choice.get('finish_reason') != 'stop' or not isinstance(result,str) or not result.strip():
        raise RuntimeError('HY-MT trả kết quả rỗng, bị cắt hoặc chưa hoàn tất.')
    return json.dumps([{'id':row['id'],'text':result.strip()}],ensure_ascii=False)


def translate_cues(cues,source,target,*,progress=None,cancel=None,reuse_completed=False):
    from .smart_translation import translate
    language_pair(source,target)
    if not cues:return []
    if cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy dịch HY-MT')
    cues=tuple(replace(c) for c in cues)
    if progress:progress(0,len(cues),'Xác minh model HY-MT cục bộ…')
    identity=Identity(runtime.ROOT,cancel)
    with Session(cancel) as session:
        def generate(payload,key,model):
            identity.check()
            session.ensure_started()
            identity.check()
            result=session.request(request_translation,source,target,payload)
            identity.check()
            return result
        return translate(cues,source,target,'',ALIAS,'film','',1,progress,cancel,generate,
                         {'film':'HY-MT single cue literal translation v1'},strategy='batch',
                         reuse_completed=reuse_completed,backend='local',model_identity=identity.key,
                         validate_identity=identity.check,local_label='HY-MT offline',
                         single_segment_prompt=make_prompt)


def verify():
    from .video_tools import Cue
    from time import monotonic
    start=monotonic()
    output=translate_cues([Cue(0,1000,'你好，谢谢。')],'zh','vi')[0].text
    print(json.dumps({'output':output,'seconds':round(monotonic()-start,3),
                      'note':'Kiểm tra kết nối và đầu ra không rỗng, không chứng nhận chất lượng dịch.'},ensure_ascii=False))
    return 0


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('install','verify'))
    args=parser.parse_args()
    raise SystemExit(install() if args.action=='install' else verify())
