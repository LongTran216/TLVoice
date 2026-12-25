"""Read runtime identity without loading a model or importing GUI libraries."""
import ast
import sys
from pathlib import Path


def active_install_report():
    import vnvoice
    path = Path(vnvoice.__file__).resolve()
    loaded = vnvoice.__version__
    lines = [f"Phiên bản đang chạy: {loaded}", f"Mã đang nạp: {path}",
             f"Python: {sys.executable}"]
    if getattr(sys, 'frozen', False):
        lines.append("Chế độ: đóng gói")
    else:
        try:
            tree = ast.parse(path.read_text(encoding='utf-8'))
            versions = [n.value.value for n in tree.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == '__version__' for t in n.targets)
                        and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)]
            if len(versions) != 1: raise ValueError('version')
            disk = versions[0]
            lines.extend([f"Phiên bản trên đĩa: {disk}",
                          "Trạng thái: đồng nhất" if disk == loaded else
                          "Trạng thái: không khớp. Đóng ứng dụng, chạy VERIFY_ACTIVE_INSTALL.py --repair."])
        except (OSError, UnicodeError, SyntaxError, ValueError):
            lines.append("Không đọc được phiên bản trên đĩa.")
    return "\n".join(lines)
