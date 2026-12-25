"""Read-only task dashboard snapshot; never touches Qt widgets."""
from .voice_scan_worker import VoiceScanWorker
from .db import list_jobs
from .config import DATA_DIR
from datetime import datetime
from .job_manager import JobStore


def status_guidance(state, kind='', error_type='', publication=''):
    """Plain-language explanation and next safe user action for task history."""
    state = str(state or '').lower()
    if state == 'needs_review':
        return ('Kết quả đã được tạo nhưng còn điểm cần con người kiểm tra; trạng thái này không tự có nghĩa là tác vụ bị lỗi.',
                'Mở đầu ra/báo cáo, kiểm tra các mục cảnh báo rồi mới phê duyệt hoặc áp dụng kết quả.')
    if state == 'paused':
        if error_type == 'TTSMemoryPause':
            return ('TTS đã tạm dừng để bảo vệ RAM. Các đoạn đã hoàn tất được lưu theo checkpoint; model có thể đã được giải phóng.',
                    'Đóng ứng dụng khác để tăng RAM khả dụng, sau đó quay lại chức năng TTS và chọn tiếp tục/chạy lại để dùng checkpoint. Không xóa thư mục dự án.')
        return ('Tác vụ đã tạm dừng tại một điểm lưu hoặc do yêu cầu dừng; nhật ký này không tự khởi chạy lại tác vụ.',
                'Mở chức năng đã tạo tác vụ, kiểm tra dự án và chọn Tiếp tục nếu chức năng đó hỗ trợ checkpoint; nếu không, xem nhật ký trước khi chạy lại.')
    if state == 'failed':
        return ('Tác vụ kết thúc do lỗi. Nhật ký lịch sử không chứa đủ thông tin để tự xác định nguyên nhân.',
                'Mở nhật ký/chi tiết của chức năng gốc, xử lý lỗi được nêu rồi chạy lại. Không xóa đầu ra hoặc checkpoint trước khi kiểm tra.')
    if state in ('queued', 'validating'):
        return ('Tác vụ đang chờ lượt xử lý hoặc đang kiểm tra đầu vào/tài nguyên.',
                'Chờ tác vụ hiện tại hoàn tất; nếu chờ quá lâu, làm mới trung tâm tác vụ và kiểm tra tài nguyên.')
    if state in ('running', 'retrying'):
        return ('Tác vụ đang thực thi hoặc đang thử lại sau lỗi có thể phục hồi.',
                'Theo dõi tiến trình; không đóng ứng dụng hoặc xóa file tạm khi tác vụ còn chạy.')
    if state == 'completed':
        if publication == 'reported':
            return ('Đã công bố báo cáo. Đây là bản ghi lịch sử, không phải lệnh có thể chạy lại.',
                    'Mở báo cáo/đầu ra trong chức năng gốc để xem kết quả.')
        if publication == 'partial':
            return ('Kết quả mới được áp dụng một phần; cần kiểm tra tính toàn vẹn dữ liệu.',
                    'Mở dự án/đầu ra, xác nhận phần đã áp dụng và hoàn tất phần còn thiếu.')
        if publication == 'not_applied':
            return ('Tác vụ đã tạo kết quả nhưng kết quả chưa được áp dụng vào dự án.',
                    'Mở kết quả, kiểm tra nội dung rồi dùng thao tác Áp dụng trong chức năng gốc nếu phù hợp.')
        return ('Tác vụ đã kết thúc thành công theo trạng thái ghi nhận.',
                'Mở file đầu ra hoặc dự án liên quan để kiểm tra và sử dụng kết quả.')
    if state in ('cancelled', 'interrupted'):
        return ('Tác vụ đã bị dừng hoặc gián đoạn; trạng thái này không đồng nghĩa dữ liệu nguồn bị xóa.',
                'Kiểm tra checkpoint và đầu ra hiện có. Chỉ tiếp tục nếu chức năng gốc hỗ trợ khôi phục.')
    if state == 'incomplete':
        return ('Tác vụ chưa có kết quả cuối cùng cần được xác minh.',
                'Mở báo cáo/chi tiết của chức năng gốc và hoàn tất các mục còn thiếu.')
    return ('Bản ghi lịch sử chưa có giải thích chi tiết cho trạng thái này.',
            'Mở chức năng gốc và kiểm tra nhật ký trước khi thực hiện bước tiếp theo.')

def collect_task_snapshot(export_dir, active):
    from .resource_runtime import memory_snapshot, cpu_budget, disk_snapshot, hardware_memory_tier
    mem = memory_snapshot()
    budget = cpu_budget(snapshot=mem)
    disk = disk_snapshot(export_dir)
    if mem:
        total, rss = mem.get('total'), mem.get('rss')
        total_text = f'/{total/2**30:.1f}' if total is not None else ''
        rss_text = f'{rss/2**30:.2f} GiB' if rss is not None else 'không có dữ liệu'
        details = f'RAM khả dụng: {mem["available"]/2**30:.1f}{total_text} GiB · VNVoice RSS: {rss_text}'
        if active:
            try:
                import psutil
                child_rss = 0
                for proc in psutil.Process().children(recursive=True):
                    try: child_rss += proc.memory_info().rss
                    except psutil.Error: pass
                details += f' · Tiến trình con RSS: {child_rss/2**30:.2f} GiB'
            except Exception: pass
    else:
        details = 'RAM: không có dữ liệu'
    if disk:
        details += f' · Đĩa xuất mặc định còn: {disk["free"]/2**30:.1f} GiB'
    full_details = details + f' · CPU: {budget} luồng (ngân sách) · RAM: {hardware_memory_tier(mem)}'
    try:
        from .tts_memory import policy_summary
        full_details += '\n' + policy_summary(mem)
    except Exception:
        pass
    short_details = (f'RAM còn {mem["available"]/2**30:.1f} GiB' if mem else 'RAM: chưa đo') + f' · CPU: {budget} luồng · TTS ONNX/CPU, xử lý tuần tự'
    from .resource_runtime import resource_warnings
    warnings = resource_warnings(mem, disk)
    records=list_jobs(60)
    path=DATA_DIR/'gui_tasks.sqlite3'
    if path.exists():
        try:
            records=merge_task_history(records,JobStore(path,timeout=.25).list(60))
        except Exception:
            warnings=list(warnings)+['Chưa đọc được lịch sử thực thi; sẽ thử lại.']
    return short_details, full_details, warnings, records

def merge_task_history(outputs,audit):
    labels={'queued':'Đang chờ','running':'Đang xử lý','validating':'Đang chuẩn bị',
            'finalizing':'Chờ áp dụng kết quả','completed':'Hoàn thành','failed':'Lỗi',
            'interrupted':'Bị gián đoạn','cancelled':'Đã dừng','paused':'Tạm dừng',
            'incomplete':'Chưa hoàn thành','needs_review':'Cần duyệt',
            'pausing':'Đang tạm dừng','retrying':'Đang thử lại','cancelling':'Đang dừng'}
    rows=[]
    for row in audit:
        if row.get('payload',{}).get('scope')!='GUI execution audit; not replayable':
            continue
        note='Nhật ký thực thi; không tự chạy lại'
        publication=row.get('checkpoint',{}).get('publication_state')
        if publication=='not_applied': note='Kết quả chưa áp dụng · không tự chạy lại'
        elif publication=='partial': note='Đã áp dụng một phần · kiểm tra lưu dữ liệu'
        elif publication=='reported': note='Đã công bố báo cáo · không tự chạy lại'
        elif publication=='applied': note='Đã áp dụng kết quả · không tự chạy lại'
        if not row.get('volatile'):
            note='Nhật ký cũ/API; chưa xác nhận bước giao diện'
        explanation, next_step = status_guidance(row['state'], row['kind'], row.get('error',''), publication or '')
        rows.append(dict(kind='Tác vụ · '+row['kind'],status=labels.get(row['state'],row['state']),
                         created_at=row['created_at'],output_path=note,
                         explanation=explanation,next_step=next_step,
                         error_type=row.get('error',''),publication_state=publication or ''))
    for row in outputs:
        state = str(row.get('status') or '').lower()
        explanation, next_step = status_guidance(state, row.get('kind',''))
        rows.append(dict(row,kind='Đầu ra · '+str(row.get('kind','')),
                         explanation=explanation,next_step=next_step))
    def timestamp(row):
        try: return datetime.fromisoformat(row.get('created_at','')).timestamp()
        except (TypeError,ValueError,OverflowError,OSError): return 0
    return sorted(rows,key=timestamp,reverse=True)[:60]

class TaskSnapshotWorker:
    """Single flight, discard stale results after a change in snapshot context."""
    def __init__(self, collector=collect_task_snapshot):
        self.worker = VoiceScanWorker(lambda key: collector(*key), normalize=tuple)

    def start(self, key):
        return self.worker.start(tuple(key))

    def poll(self, key):
        return self.worker.poll(tuple(key))


def elapsed_label(started, admitted, now):
    """Measured wall time only; no ETA inferred from weighted phases."""
    def duration(seconds):
        seconds = max(0, int(seconds))
        hours, rest = divmod(seconds, 3600)
        minutes, seconds = divmod(rest, 60)
        return f'{hours}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes:02d}:{seconds:02d}'
    if admitted is None:
        return 'Khởi tạo/chờ ' + duration(now - started)
    return 'Đã xử lý ' + duration(now - admitted)
