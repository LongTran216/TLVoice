from pathlib import Path
import ast
TEXT=(Path(__file__).resolve().parents[1]/"src/vnvoice/main.py").read_text(encoding="utf-8")
def test_command_groups():
    for group in ("recognize, ai_review","self.asr_refresh_models, self.asr_install_models","speaker_btn","unified_btn, review_methods","key_save, key_delete","discover, quota_button, usage_button","translate, check_engine","web_export, web_open, web_import","production_button, sample_button, export_button"):
        assert "_CompactCommandBar("+group+")" in TEXT
def test_preserve_distinct_routes():
    for route in ("_video_ai_text_review","_video_check_translate","_video_web_translation_import","_video_web_translation_export","_video_start_production","_video_render"):
        assert "clicked.connect(self."+route+")" in TEXT
def test_visibility_and_mixed_widgets():
    assert "retry_btn =" not in TEXT
    assert "retry.setEnabled(bool(eligible_retry_rows(cues, checked, locked))" in TEXT
    assert "speaker_strip.reflow()" in TEXT
    assert "casting_strip = actions(" in TEXT
    assert "self.gemini_tools = actions(" in TEXT
    assert "api_layout.addWidget(self._gemini_key_status)" in TEXT
    assert "visible == self._placed" in TEXT
    ast.parse(TEXT)

def test_explicit_hidden_controls_only():
    from types import SimpleNamespace as NS
    node=next(n for n in ast.walk(ast.parse(TEXT)) if isinstance(n,ast.FunctionDef) and n.name=="_visible_commands")
    env={"Qt":NS(WA_WState_ExplicitShowHide=1)}
    exec(compile(ast.Module(body=[node],type_ignores=[]),"<test>","exec"),env)
    def btn(hidden,explicit):
        return NS(isHidden=lambda:hidden,testAttribute=lambda _:explicit)
    a,b,c=btn(False,True),btn(True,False),btn(True,True)
    bar=NS(buttons=(a,b,c),_placed=None)
    assert env["_visible_commands"](bar)==(a,b,c)
    bar._placed=(a,b,c)
    assert env["_visible_commands"](bar)==(a,b)
