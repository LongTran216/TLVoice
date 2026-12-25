"""Explicit offline subtitle translation using the existing managed Qwen CPU runtime."""
from dataclasses import replace
from . import local_ai_runtime as runtime


def local_status():
    if runtime.ready():
        return 'Qwen cục bộ đang sẵn sàng; dịch không lưu checkpoint nếu chưa xác minh model.'
    if runtime.executable(runtime.ROOT).is_file() and runtime.model_path(runtime.ROOT).is_file():
        return 'Đã có tệp Qwen và runtime; sẽ khởi động khi dịch (chưa kiểm tra suy luận).'
    return 'Chưa có Qwen hoặc runtime. Chạy INSTALL_AI.bat và VERIFY_AI.bat.'


class LocalTranslationTruncated(RuntimeError):
    def __init__(self, partial):
        super().__init__('Qwen MAX_TOKENS: đầu ra bị cắt')
        self.partial = partial


def request_translation(payload):
    system=payload['systemInstruction']['parts'][0]['text']
    content=payload['contents'][0]['parts'][0]['text']
    body={'model':runtime.ALIAS,'temperature':0.2,'max_tokens':2500,'stream':False,
          'response_format':{'type':'json_object'},
          'chat_template_kwargs':{'enable_thinking':False},
          'messages':[{'role':'system','content':system+' Trả duy nhất JSON object {"translations": [{"id": 0, "text": "..."}]} với ID thực tế.'},
                      {'role':'user','content':content}]}
    data=runtime.api('/v1/chat/completions',body,timeout=240)
    choice=data['choices'][0]
    text=choice['message']['content']
    if not isinstance(text,str): raise ValueError('Qwen không trả nội dung văn bản.')
    if choice.get('finish_reason') == 'length':
        raise LocalTranslationTruncated(text)
    if choice.get('finish_reason') not in (None, 'stop'):
        raise RuntimeError('Qwen trả trạng thái kết thúc không hợp lệ.')
    return text


def local_translate_cues(cues,source,target,preset='film',custom_prompt='',*,progress=None,cancel=None,reuse_completed=False):
    from .smart_translation import translate
    from .subtitle_ai import GEMINI_PRESETS
    if not cues: return []
    if not target.strip(): raise ValueError('Chưa chọn ngôn ngữ đích')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy dịch offline')
    # Own an immutable-by-convention snapshot; UI changes cannot mix source rows
    # with a checkpoint key created for earlier text or timing.
    cues = tuple(replace(c) for c in cues)
    if progress: progress(0,len(cues),'Xác minh model Qwen cục bộ…')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy dịch offline')
    options={'checkpoint':True,'cancel':cancel}
    identity=runtime.prepare_checkpoint(options)
    with runtime.ManagedSession(cancel) as session:
        def generate(payload,key,model):
            if identity is not None: identity.check()
            if session.ensure_started() is None and identity is not None:
                raise RuntimeError('Dịch vụ Qwen chưa xác minh xuất hiện; chạy lại để tránh trộn checkpoint.')
            if identity is not None: identity.check()
            try:
                result=session.request(request_translation,payload)
            except LocalTranslationTruncated:
                # Partial rows are also cacheable; verify identity before salvage.
                if identity is not None: identity.check()
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy dịch offline')
                raise
            if identity is not None: identity.check()
            return result
        result=translate(cues,source,target,'',runtime.ALIAS,preset,custom_prompt,12,progress,cancel,generate,GEMINI_PRESETS,
                         strategy='batch',reuse_completed=reuse_completed,backend='local',model_identity=identity.key if identity else None,
                         validate_identity=identity.check if identity else None)
        if identity is not None: identity.check()
        return result
