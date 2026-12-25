"""Explicit experimental GUI workflow; never writes speaker labels or voice bindings."""
from pathlib import Path
import json
from .visual_review_cache import runtime_key, encoded, plan_key
from .visual_speaker_fusion import fuse


class SessionEvidence:
    """One bounded RAM-only snapshot, never serialized to disk."""
    LIMIT = 4 * 1024 * 1024

    def __init__(self):
        self.identity = None
        self.raw = None
        self.face_identity = self.face_raw = None

    def get(self, identity):
        return json.loads(self.raw) if self.raw is not None and self.identity == identity else None

    def put(self, identity, visual):
        try:
            raw = encoded(visual)
        except (TypeError, ValueError):
            return False
        if len(raw) > self.LIMIT: return False
        self.identity, self.raw = identity, raw
        self.face_identity = self.face_raw = None
        return True

    def get_face(self, identity):
        return json.loads(self.face_raw) if self.face_raw is not None and self.face_identity == identity else None

    def put_face(self, identity, face):
        try: raw = encoded(face)
        except (TypeError, ValueError): return False
        if len(raw) + len(self.raw or b"") > self.LIMIT: return False
        self.face_identity, self.face_raw = identity, raw
        return True

    def clear(self):
        self.identity = self.raw = self.face_identity = self.face_raw = None

from .media_integrity import source_signature
from .speaker_acoustic_workspace import build_anchors, review_project_audio
from .speaker_risk_plan import make_plan
from .visual_identity_review import review_identity
from .visual_face_review import Reader, review as face_review, plan
from .unified_av_review import combine
from .visual_model_setup import valid_yunet, valid_sface
from .resource_runtime import model_scope
from .visual_active_speaker import LightASDCPU
from .visual_speech_probe import run


def review_unified_project(source, signature, report, selections, model, repo, weights, sface, *, cancel=None, progress=None, evidence=None, mode="balanced", pcm_checkpoint_dir=None):
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng đối chứng đa phương thức')
        if source_signature(source)!=signature: raise ValueError('Nguồn đã thay đổi')
    def stage(text):
        check()
        if progress: progress(0,0,text)
    check()
    if report.get('source')!=list(signature): raise ValueError('Nguồn báo cáo không khớp')
    selections=list(selections)
    build_anchors(report,selections)
    policy=make_plan(report,mode)
    windows=policy["windows"]
    if windows and (not valid_yunet(Path(model)) or not valid_sface(Path(sface))):
        raise ValueError('Cần model hợp lệ: INSTALL_VISUAL_SPEAKER.bat --sface')
    cache_key = None
    visual = None
    if not windows:
        visual = dict(schema=4, source=list(signature), cancelled=False, bursts=[])
    if windows and evidence is not None:
        stage('Kiểm tra bằng chứng trong phiên')
        try:
            cache_key = plan_key(runtime_key(signature, model, repo, weights, cancel), [windows,policy["asd"],policy["priority_windows"]])
            visual = evidence.get(cache_key)
            if visual is not None:
                fused = fuse(report, visual)
                if [(r['start_ms'],r['end_ms']) for r in fused['results']] != windows:
                    visual = None
        except (OSError, ValueError, KeyError, TypeError):
            visual = None; cache_key = None
    reused = bool(windows and visual is not None)
    if windows and not reused:
        stage('Quét gương mặt và Light-ASD')
        with model_scope(release_tts=True,cancel=cancel,task='visual_speaker_review'):
            check()
            asd=LightASDCPU(repo,weights)
            try:
                visual=run(source,model,windows,motion=True,step_ms=40,limit=1200,asd=asd,asd_limit=policy["asd"],priority_windows=policy["priority_windows"],cancel=cancel.is_set if cancel is not None else None)
            finally: del asd
    check()
    if visual.get('cancelled'): raise InterruptedError('Đã dừng quét hình ảnh')
    if evidence is not None and not reused and cache_key is not None:
        try:
            stable = plan_key(runtime_key(signature, model, repo, weights, cancel), [windows,policy["asd"],policy["priority_windows"]]) == cache_key
            complete = [(r['start_ms'],r['end_ms']) for r in fuse(report,visual)['results']] == windows
        except (OSError, ValueError, KeyError, TypeError):
            stable = complete = False
        check()
        if stable and complete: evidence.put(cache_key,visual)
    stage('Đối chứng danh tính giọng')
    acoustic=review_identity(report,visual,selections,lambda *a,**kw:review_project_audio(source,signature,*a,**kw,cancel=cancel,progress=progress,pcm_checkpoint_dir=pcm_checkpoint_dir),budget=policy["acoustic"])
    stage('Đối chứng gương mặt xuyên cảnh')
    selected = plan(report,visual,policy["face"])
    face_key = None
    face = None
    if selected and evidence is not None and cache_key is not None:
        # Model checksum was verified above. Bind to exact planned observations,
        # including row and label; no vectors or face crops are retained.
        from .visual_model_setup import SFACE_SHA
        face_key = plan_key(cache_key, ['rc550-face-v1', SFACE_SHA, selected])
        if reused: face = evidence.get_face(face_key)
    face_reused = face is not None
    if face is None and selected:
        with model_scope(release_tts=True,cancel=cancel,task='visual_speaker_review'):
            check(); reader=Reader(source,model,sface)
            try: face=face_review(report,visual,reader,limit=policy["face"],cancel=cancel.is_set if cancel is not None else None)
            finally: reader.close(); del reader
        check()
        if face_key is not None and evidence.identity == cache_key and face['valid_windows'] == len(selected):
            # Only complete successful evidence is reusable. Recheck model contents.
            if valid_sface(Path(sface)) and valid_yunet(Path(model)):
                try:
                    stable = plan_key(runtime_key(signature,model,repo,weights,cancel), [windows,policy['asd'],policy['priority_windows']]) == cache_key
                except (OSError,ValueError,KeyError,TypeError): stable = False
                check()
                if stable: evidence.put_face(face_key,face)
    elif face is None:
        face=face_review(report,visual,lambda *_:None,limit=policy["face"])
    stage('Hợp nhất bằng chứng')
    result=combine(report,acoustic,face)
    result['selected_windows']=len(windows)
    result['visual_reused']=reused
    result['face_reused']=face_reused
    result['audio_only']=not bool(windows)
    result['policy']={k:v for k,v in policy.items() if k not in ('windows','priority_windows')}
    priority = set(policy['priority_windows'])
    scored = [b for b in visual['bursts'] if b.get('asd',{}).get('status') == 'experimental_scores']
    result['policy']['flagged_scored'] = sum((b['start_ms'],b['end_ms']) in priority for b in scored)
    result['policy']['asd_calls'] = sum(b.get('asd',{}).get('calls',0) for b in visual['bursts'])
    check()
    return result


def review_entries(result):
    """Only actionable pair diagnostics plus acoustic-only conflicts; row ids are one-based."""
    labels={'joint_split_candidate':'Nghi chia vai','joint_merge_candidate':'Nghi gộp vai','modality_conflict':'Mặt và giọng mâu thuẫn · không dùng các câu này làm mẫu sửa vai'}
    entries=[]
    for p in result['pairs']:
        if p['status'] in labels:
            entries.append((tuple(p['rows']),labels[p['status']]+' · '+' / '.join(p['labels'])+(' · Có vai khóa' if p['locked'] else '')))
    for r in result['acoustic']['rows']:
        if r['status']=='label_conflict_review':
            entries.append(((r['row'],), 'Giọng đề xuất kiểm tra · '+r['previous_label']+' → '+r['proposed_identity']))
    return entries
