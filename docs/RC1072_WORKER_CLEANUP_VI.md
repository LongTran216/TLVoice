# RC1072 Worker Cleanup

POSIX: worker chạy trong process group riêng, dọn group khi rời context kể cả khi root đã thoát. Windows giữ nguyên Job Object. Không thay đổi model hoặc dịch thuật. Kiểm thử tập trung: 16 passed trên Linux. Chưa nghiệm thu Windows, benchmark model thật hoặc toàn bộ RC1072.

Lộ trình: RC1073 ASR/OCR fusion; RC1074 narrative; RC1075 speaker; RC1076 TTS; RC1077 visual/OCR; RC1078 batch/workspace; RC1079 review; RC1080 production. Không mở rộng dịch thuật đa engine.
