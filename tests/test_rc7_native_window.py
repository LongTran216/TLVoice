import ast
from pathlib import Path
from vnvoice.workspace_core import fit_client_to_screen


def test_title_bar_inside_work_area():
    assert fit_client_to_screen((0,0,1920,1080),(0,0,1920,1040),(8,31,8,8)) == (8,31,1904,1001)


def test_negative_monitor_coordinates():
    assert fit_client_to_screen((-3000,-100,1000,700),(-1920,0,1920,1040),(8,31,8,8)) == (-1912,31,1000,700)


def test_high_dpi_small_work_area():
    assert fit_client_to_screen((0,0,1520,920),(0,0,640,360),(8,31,8,8)) == (8,31,624,321)


def test_all_direct_console_process_calls_have_window_flags():
    for path in (Path(__file__).resolve().parents[1]/'src/vnvoice').rglob('*.py'):
        for n in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess' and n.func.attr in ('run','Popen','check_output','check_call'):
                assert any(k.arg=='creationflags' for k in n.keywords), (path,n.lineno)
