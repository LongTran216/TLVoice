"""Atomic editor replacement for recognized subtitle candidates."""
from contextlib import contextmanager

FIELDS=('_alignment_translation_link','_shared_alignment_evidence','_speech_map_stamp','_pre_dub_audit_stamp')

class PublicationRollbackError(RuntimeError):pass

@contextmanager
def recognition_transaction(editor):
    snapshot=editor._editor_snapshot()
    original={k:(hasattr(editor,k),getattr(editor,k,None)) for k in FIELDS}
    try:
        yield
    except Exception:
        for k,(present,value) in original.items():
            if present:setattr(editor,k,value)
            elif hasattr(editor,k):delattr(editor,k)
        # Restore evidence before UI refresh and session autosave.
        try:editor._editor_restore(snapshot)
        except Exception as exc:raise PublicationRollbackError('Không thể phục hồi bảng cũ') from exc
        raise
