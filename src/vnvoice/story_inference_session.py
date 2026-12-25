"""Shared transport/checkpoint transaction for both story AI engines.

Prompt construction and attribution validation belong to each engine. The
session owns only per-run admission, request accounting, and raw reply cache.
No engine imports, no Qt, no model startup or new retry policy.
"""
import sqlite3
from urllib.error import HTTPError, URLError
from .story_ai_checkpoint import Checkpoint, key_for, valid_reply
from .task_outcome import ResourceDeferred, ServiceDeferred, transient_transport


class StoryInferenceSession:
    def __init__(self, *, stats, source_hash, endpoint, model, limit, cancel,
                 request, probe, service_status, check, context_error, budget_error,
                 checkpoint=None, cache_identity=None, prepare_cache=None,
                 has_work=True, cache_factory=Checkpoint):
        self.stats=stats
        self.source_hash=source_hash
        self.endpoint=endpoint
        self.model=model
        self.limit=limit
        self.cancel=cancel
        self.request=request
        self.probe=probe
        self.service_status=service_status
        self.check=check
        self.context_error=context_error
        self.budget_error=budget_error
        self.service_checked=False
        self.service_error=None
        self.cache=None
        if has_work and checkpoint is not None and prepare_cache is not None:
            checkpoint,cache_identity=prepare_cache(checkpoint)
        self.identity=cache_identity
        if checkpoint is not None and cache_identity:
            try:self.cache=cache_factory(checkpoint)
            except (OSError,sqlite3.Error):stats['checkpoint_error']=True

    def reply(self,prompt,verify):
        stats=self.stats
        key=key_for(self.source_hash,self.identity,self.endpoint,self.model,prompt,verify) if self.cache else None
        result=None
        if self.cache:
            try:result=self.cache.get(key)
            except (OSError,sqlite3.Error):
                stats['checkpoint_error']=True
                self.cache=None
        if result is not None:
            stats['cached_calls']+=1
            return result
        if stats['calls']>=self.limit:raise self.budget_error()
        self.check(self.cancel)
        if self.service_error is not None:raise ServiceDeferred(self.service_error)
        if self.probe and not self.service_checked:
            status=self.service_status(self.endpoint,cancel=self.cancel)
            if not status['ready'] and status.get('retryable') is False:raise ValueError(status['message'])
            if not status['ready'] or self.model not in status['models']:
                self.service_error=status['message'] if not status['ready'] else 'Model chưa được nạp.'
                raise ServiceDeferred(self.service_error)
            self.service_checked=True
        stats['calls']+=1
        try:result=self.request(self.endpoint,self.model,prompt,verify=verify)
        except self.context_error:
            stats['calls']-=1
            raise
        except (HTTPError,URLError,TimeoutError,ConnectionError,ResourceDeferred) as exc:
            if not transient_transport(exc):raise
            self.service_error=str(exc)
            stats['service_request_failures']+=1
            raise ServiceDeferred(self.service_error) from exc
        if not valid_reply(result):raise ValueError('Phản hồi AI không đúng cấu trúc')
        if self.cache:
            try:self.cache.put(key,result)
            except (OSError,sqlite3.Error):
                stats['checkpoint_error']=True
                self.cache=None
        return result
