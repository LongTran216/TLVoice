"""Session-bound FIFO with durable audit tickets, never persisted callables."""
from pathlib import Path
import logging
from .job_manager import JobStore

def task_kind(fn):
    name = getattr(fn, '__name__', 'task')
    return name if isinstance(name, str) and len(name)<=160 and (name.isidentifier() or name=='<lambda>') else 'task'

class GuiAuditTicket:
    def __init__(self, root, store, kind):
        self.root, self.store, self.kind = Path(root).resolve(), store, kind
        self.job, self.owner = store.reserve_volatile(kind)

    def start(self, kind, root):
        if self.kind != kind or self.root != Path(root).resolve():
            raise ValueError('GUI ticket context changed')
        self.store.start_volatile(self.job,self.owner,kind)

    def stage(self, state, data, progress):
        self.store.stage_volatile(self.job,self.owner,state,data,progress)

    def publish(self, state=None, *, receipt=None, applied=None):
        if not self.store.finish_volatile(self.job,self.owner,state,publication=True,receipt=receipt,applied=applied):
            raise RuntimeError('Không thể xác nhận công bố kết quả tác vụ')

    def finish(self,state,error_type=''):
        return self.store.finish_volatile(self.job,self.owner,state,error_type=error_type)

def finish_ticket(ticket,state,error_type=''):
    if ticket is None: return
    try: ticket.finish(state,error_type)
    except Exception: logging.exception('GUI task audit exit not saved')

class GuiAuditQueue:
    def __init__(self,root):
        self.root=Path(root)
        self._items=[]
        self._store=None
        self.active_ticket=None

    def __len__(self): return len(self._items)
    def __iter__(self): return (item for item,_ in self._items)
    def __getitem__(self,i): return self._items[i][0]

    def append(self,item):
        if self._store is None:
            self._store=JobStore(self.root/'gui_tasks.sqlite3',timeout=.25)
        ticket=GuiAuditTicket(self.root,self._store,task_kind(item[0]))
        self._items.append((item,ticket))

    def pop(self,i=0):
        item,self.active_ticket=self._items.pop(i)
        return item

    def clear(self):
        # Keep UI and database consistent even if one reservation is stale.
        if self._items:
            self._store.cancel_volatile_batch([(t.job,t.owner) for _,t in self._items])
            self._items.clear()
