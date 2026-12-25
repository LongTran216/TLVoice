from vnvoice.text_tools import normalize_vietnamese, split_text, parse_conversation, make_srt

def test_normalize():
    assert normalize_vietnamese("  Xin   chào\r\n\r\n\r\nbạn ") == "Xin chào\n\nbạn"

def test_split():
    chunks = split_text("Xin chào. " * 100, max_chars=80)
    assert all(len(x) <= 100 for x in chunks)

def test_conversation():
    assert parse_conversation("Lan: Chào.\nNam: Xin chào.") == [
        ("Lan", "Chào."), ("Nam", "Xin chào.")
    ]

def test_srt():
    result = make_srt("Xin chào. Hẹn gặp lại.")
    assert "00:00:00,000 -->" in result
    assert "Hẹn gặp lại." in result
