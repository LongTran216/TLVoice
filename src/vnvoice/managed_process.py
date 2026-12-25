"""Own Windows process trees with kill-on-close Job Objects.

Create suspended, attach to the job, then resume the sole initial thread. No
third-party dependency beyond existing psutil. Fail closed on Windows if job
assignment or thread resume fails; never start an uncontained model worker.
On POSIX own a separate process group for cleanup (not crash containment).
"""
from contextlib import contextmanager
import os
import subprocess
import signal


class _WindowsJob:
    def __init__(self):
        import ctypes as c
        from ctypes import wintypes as w

        class BasicLimits(c.Structure):
            _fields_ = [('PerProcessUserTimeLimit', c.c_longlong),
                        ('PerJobUserTimeLimit', c.c_longlong), ('LimitFlags', w.DWORD),
                        ('MinimumWorkingSetSize', c.c_size_t), ('MaximumWorkingSetSize', c.c_size_t),
                        ('ActiveProcessLimit', w.DWORD), ('Affinity', c.c_size_t),
                        ('PriorityClass', w.DWORD), ('SchedulingClass', w.DWORD)]

        class IOCounters(c.Structure):
            _fields_ = [(name, c.c_ulonglong) for name in ('ReadOperationCount', 'WriteOperationCount',
                        'OtherOperationCount', 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]

        class ExtendedLimits(c.Structure):
            _fields_ = [('BasicLimitInformation', BasicLimits), ('IoInfo', IOCounters),
                        ('ProcessMemoryLimit', c.c_size_t), ('JobMemoryLimit', c.c_size_t),
                        ('PeakProcessMemoryUsed', c.c_size_t), ('PeakJobMemoryUsed', c.c_size_t)]

        api = c.WinDLL('kernel32', use_last_error=True)
        api.CreateJobObjectW.argtypes = [c.c_void_p, w.LPCWSTR]
        api.CreateJobObjectW.restype = w.HANDLE
        api.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
        api.SetInformationJobObject.restype = w.BOOL
        api.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        api.AssignProcessToJobObject.restype = w.BOOL
        api.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        api.OpenProcess.restype = w.HANDLE
        api.OpenThread.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        api.OpenThread.restype = w.HANDLE
        api.ResumeThread.argtypes = [w.HANDLE]
        api.ResumeThread.restype = w.DWORD
        api.CloseHandle.argtypes = [w.HANDLE]
        api.CloseHandle.restype = w.BOOL
        self.api, self.c = api, c
        self.handle = api.CreateJobObjectW(None, None)  # non-inheritable, unnamed
        if not self.handle:
            raise c.WinError(c.get_last_error())
        limits = ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not api.SetInformationJobObject(self.handle, 9, c.byref(limits), c.sizeof(limits)):
            error = c.WinError(c.get_last_error()); self.close(); raise error

    def attach_and_resume(self, proc):
        import psutil
        api, c = self.api, self.c
        # PROCESS_SET_QUOTA | PROCESS_TERMINATE; no blanket access rights.
        process = api.OpenProcess(0x0100 | 0x0001, False, proc.pid)
        if not process:
            raise c.WinError(c.get_last_error())
        try:
            if not api.AssignProcessToJobObject(self.handle, process):
                raise c.WinError(c.get_last_error())
            threads = psutil.Process(proc.pid).threads()
            if len(threads) != 1:
                raise RuntimeError('Worker tạm dừng không có đúng một luồng khởi tạo.')
            thread = api.OpenThread(0x0002, False, threads[0].id)  # THREAD_SUSPEND_RESUME
            if not thread:
                raise c.WinError(c.get_last_error())
            try:
                count = api.ResumeThread(thread)
                if count != 1:
                    if count == 0xffffffff:
                        raise c.WinError(c.get_last_error())
                    raise RuntimeError('Trạng thái tạm dừng worker không hợp lệ.')
            finally:
                api.CloseHandle(thread)
        finally:
            api.CloseHandle(process)

    def close(self):
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None


def _on_windows():
    return os.name == 'nt'


@contextmanager
def managed_popen(command, **kwargs):
    """Keep the job handle in the launching process, including during errors."""
    job = None
    proc = None
    flags = kwargs.pop('creationflags', 0) | getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    try:
        if _on_windows():
            job = _WindowsJob()
            flags |= 0x00000004  # CREATE_SUSPENDED
        else:
            if kwargs.get("process_group") not in (None, -1):
                raise ValueError("Managed worker requires its own process group")
            kwargs["start_new_session"] = True
        proc = subprocess.Popen(command, creationflags=flags, **kwargs)
        if job is not None:
            try:
                job.attach_and_resume(proc)
            except BaseException as exc:
                # It has not been allowed to run without containment.
                raise RuntimeError('Không thể đặt worker vào Windows Job Object; kiểm tra quyền hoặc môi trường chạy.') from exc
        yield proc
    finally:
        # Closes even after root exited: descendants do not survive a job close.
        if job is not None:
            job.close()
        if proc is not None:
            if job is None and not _on_windows():
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)
