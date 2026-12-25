"""Frame-exact PCM16 session checks and rollback of related exports."""
import json
import os
import wave
from hashlib import sha256
from pathlib import Path
from .pipeline import Cancelled
from .subtitle_dubbing import validate_pcm_extent
from .voice_reference_quality import reference_signature, reference_unchanged


def check(cancel):
    if cancel is not None and cancel.is_set():
        raise Cancelled('Đã dừng audiobook. Chạy lại cùng cấu hình để tiếp tục.')


def inspect_pcm(path, cancel=None, *, merged_hash=None, writer=None):
    import numpy as np
    check(cancel)
    stamp=reference_signature(path)
    digest=sha256()
    peak=0
    with wave.open(str(path),'rb') as stream:
        rate=stream.getframerate()
        frames=stream.getnframes()
        if (stream.getnchannels()!=1 or stream.getsampwidth()!=2 or
                not 8000<=rate<=192000 or frames<1):
            raise ValueError('Cần giọng WAV PCM16 mono có dữ liệu.')
        validate_pcm_extent(path,frames)
        remaining=frames
        while remaining:
            check(cancel)
            n=min(remaining,65536)
            block=stream.readframes(n)
            if len(block)!=n*2: raise ValueError('Thiếu mẫu âm thanh.')
            samples=np.frombuffer(block,dtype='<i2')
            peak=max(peak,int(samples.max()),-int(samples.min()))
            digest.update(block)
            if merged_hash is not None: merged_hash.update(block)
            if writer is not None: writer.writeframesraw(block)
            remaining-=n
    if peak<4: raise ValueError('Đoạn giọng không có tín hiệu đủ nghe.')
    if not reference_unchanged(path,stamp):
        raise RuntimeError('Tệp giọng thay đổi trong khi đọc.')
    return dict(frames=frames,rate=rate,pcm_sha256=digest.hexdigest()),stamp


def cached_pcm(wav, receipt, key, cancel):
    if wav.is_symlink() or receipt.is_symlink(): return None
    try:
        if receipt.stat().st_size>4096: return None
        data=json.loads(receipt.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('key')!=key: return None
        info,stamp=inspect_pcm(wav,cancel)
        if data.get('pcm')==info: return info,stamp
    except (OSError,ValueError,EOFError,wave.Error):
        pass
    return None


def require_current(paths, stamps, cancel):
    for path,stamp in zip(paths,stamps,strict=True):
        check(cancel)
        if not reference_unchanged(path,stamp):
            raise RuntimeError('Tệp giọng đã đổi. Giữ bản xuất cũ.')


def merge_checked(paths, segments, staged, cancel):
    rate=segments[0]['rate']
    expected=sum(s['frames'] for s in segments)
    if 2*expected+36>0xffffffff:
        raise ValueError('WAV vượt giới hạn RIFF 4 GiB. Hãy chia thành nhiều chương.')
    h=sha256()
    with wave.open(str(staged),'wb') as out:
        out.setparams((1,2,rate,expected,'NONE',''))
        for path,row in zip(paths,segments,strict=True):
            info,_=inspect_pcm(path,cancel,merged_hash=h,writer=out)
            if any(row[k]!=v for k,v in info.items()):
                raise RuntimeError(f"Âm thanh câu {row['index']} thay đổi khi ghép.")
    proof,_=inspect_pcm(staged,cancel)
    if proof!=dict(frames=expected,rate=rate,pcm_sha256=h.hexdigest()):
        raise RuntimeError('WAV ghép sai dữ liệu hoặc số mẫu. Giữ bản xuất cũ.')
    return proof


def publish(files, project):
    """Rollback an ordinary failed rename. Backups stay on disk if restore fails."""
    import uuid
    backups=[]
    installed=[]
    try:
        for staged in files:
            target=project/staged.name
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise ValueError('Đích xuất không phải tệp thông thường.')
            if target.exists():
                backup=project/('.prev-'+uuid.uuid4().hex+'-'+target.name)
                os.replace(target,backup)
                backups.append((backup,target))
            os.replace(staged,target)
            installed.append(target)
    except BaseException:
        for target in reversed(installed):
            try: target.unlink(missing_ok=True)
            except OSError: pass
        errors=[]
        for backup,target in reversed(backups):
            try: os.replace(backup,target)
            except OSError: errors.append(str(backup))
        if errors: raise RuntimeError('Giữ bản sao để phục hồi: '+', '.join(errors))
        raise
    for backup,_ in backups:
        try: backup.unlink(missing_ok=True)
        except OSError: pass


class ClipEvidence:
    """Compare decoded clips before summation, not positions or file names."""
    def __init__(self):
        self.last={}
        self.pairs=[]

    def record(self, digest, row, text, start, end):
        previous=self.last.get(digest)
        if previous:
            j,source,lo,hi=previous
            if source!=text or start<hi:
                self.pairs.append(dict(first=j,second=row,different_text=source!=text,
                                       overlap_frames=max(0,min(end,hi)-max(start,lo))))
        self.last[digest]=(row,text,start,end)
