"""Searchable offline user manual for the desktop workspaces."""
from html import escape
import unicodedata

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLineEdit, QComboBox, QTextBrowser

# Each topic describes inputs, operator actions, expected outputs and recovery.
TOPICS = (
    ('Bắt đầu và cài đặt trên Windows', (
        'Giải nén ZIP vào một thư mục mới. Mở thư mục VNVoice, chạy INSTALL.bat để chuẩn bị môi trường rồi chạy VERIFY.bat để kiểm tra. Lần cài đầu có thể cần mạng.',
        'Chạy INSTALL_MODELS.bat để chuẩn bị model. Mở START_VNVOICE.vbs để chạy ẩn console. Khi cần đọc lỗi khởi động, mở PowerShell tại thư mục VNVoice và chạy .\\RUN.bat.',
        'Trong Cài đặt, kiểm tra thư mục model, thư mục xuất và FFmpeg. Trên máy CPU 16 GB, thử một đoạn ngắn trước khi xử lý cả video.')),
    ('Clone và thư viện giọng', (
        'Trong Clone & Thư viện, chọn mẫu thu một người nói, ít nhạc nền. Kiểm tra mẫu, nhập lời tương ứng khi chức năng yêu cầu, rồi thử một câu mới trước khi lưu giọng.',
        'Trong Thư viện giọng, Quét lại thư mục để xem trạng thái nguồn. Đồng bộ đường dẫn có thể sửa nguồn trùng tên file; kiểm tra lại mẫu. Chọn mục mất nguồn hoặc gỡ tất cả, xác nhận để chỉ xóa hồ sơ và nhãn; dự án cũ có thể cần gán lại giọng. Không xóa file audio.',
        'Dùng giọng đã lưu trong Sách & Tài liệu hoặc gán theo nhân vật khi lồng tiếng. Nếu thiếu model VieNeu, kiểm tra trạng thái model trước khi chạy lại.')),
    ('Sách, tài liệu và đạo diễn truyện', (
        'Trong Sách & Tài liệu, nhập tài liệu và kiểm tra nội dung trích xuất. Với PDF ảnh, dùng OCR tài liệu và chọn ngôn ngữ phù hợp. Kiểm tra lại dấu tiếng Việt trước khi tạo giọng.',
        'Chia chương, chọn giọng và xuất âm thanh theo chương. Dùng chức năng phụ đề theo audio khi cần phụ đề đi cùng bản đọc.',
        'Trong Đạo diễn truyện, rà từng đoạn thoại, sửa tên nhân vật và gán giọng. Nghe thử đoạn có hai người nói liên tiếp rồi mới tổng hợp toàn bộ.')),
    ('Ghép video & audio · Truyện dài', (
        'Thêm một hoặc nhiều clip, sắp xếp thứ tự, chọn một audio lời đọc. Mặc định bỏ audio gốc của clip và lặp chu kỳ hình đến hết lời đọc.',
        'Chọn cấu hình 480p/15fps nếu cảnh ít chuyển động, 720p/24fps cân bằng, hoặc 1080p/30fps cho chất lượng cao. H.265 nén mạnh hơn nhưng chậm và ít tương thích hơn H.264.',
        'Kiểm tra nguồn, xuất thử 20 giây để xem chất lượng, sau đó xuất MP4. Nút Dừng tác vụ dùng chung; file chưa hoàn chỉnh không được công bố.')),
    ('Nhập video, SRT và phụ đề mềm', (
        'Mở Video & Lồng tiếng → Biên tập video. Chọn video nguồn, mở preview rồi nhập SRT nếu đã có. Kiểm tra thời gian ở câu đầu và câu cuối.',
        'Với video có phụ đề mềm, chọn luồng văn bản cần trích. Nếu chỉ có chữ ghi cứng trong hình, dùng Nhận dạng & Dịch để lấy lời nói hoặc dùng Xóa phụ đề gốc để xử lý hình.',
        'Khi thay nguồn hoặc sửa bảng trong lúc tác vụ nền đang chạy, ứng dụng có thể bỏ kết quả cũ. Kiểm tra đúng nguồn rồi chạy lại.')),
    ('Nhận dạng, phân vai và dịch', (
        'Trong Nhận dạng & Dịch, chọn ngôn ngữ nguồn và model Whisper đã cài. Bắt đầu nhận dạng, rồi rà các câu bị đánh dấu và đoạn có nhạc nền.',
        'RC97: dùng Timeline để chọn câu, nhấn Sửa câu chọn để mở Inspector; Danh sách câu mặc định ẩn. Tìm theo chữ hoặc #số câu; Nghe câu gốc và Duyệt vai / giọng dùng đoạn audio nguồn. Mở Các lớp → Vai theo câu để xem màu nhãn đã gán, không phải bản đồ VAD độc lập.',
        'RC96: mỗi câu có ID riêng (rê chuột vào thông tin câu trong inspector). Bản tự lưu giữ ID; chỉnh chữ bản dịch không làm mất liên kết nguyên ngữ nếu timecode giữ nguyên. Khi lời thoại hoặc giọng đã đổi, xuất video có thể cảnh báo track TTS đã tạo trong phiên cần làm lại.',
        'RC95: Speech-First tự kiểm tra dấu câu và ranh giới người nói khi đủ timestamp từng từ. Kiểm tra / Căn chỉnh → Nhận dạng lại câu được chọn (nguyên ngữ) cho một câu chưa gán vai, 0,2–25 giây, chọn ngôn ngữ cụ thể và Whisper; duyệt trước khi sửa chữ, giữ timecode.',
        'RC94: chọn Chất lượng → Speech-First · vùng lời nói để quét VAD trước, hoặc Speech-First · thêm phân vai nếu đã cài Sherpa. Cụm nhận dạng tối đa 25 giây, giữ mốc gốc; bật kiểm tra lời thoại bị bỏ sót. Xem Trung tâm báo cáo chất lượng; coverage.json trong cache ASR và startup.log ghi vùng nghi vấn, không phải lỗi chắc chắn. Khi bật cache, các cụm đã hoàn tất được lưu để tiếp tục. Chế độ Chính xác cũ vẫn có để so sánh.',
        'RC83: ASR + OCR kiểm tra tối đa 16 vùng nghi thiếu câu bằng SenseVoice và Paraformer đã cài. Chỉ chọn đề xuất sau khi nghe nguồn; câu mới dùng mốc OCR tạm, cần căn lại.',
        'RC82: Với video tiếng Trung giản thể có phụ đề cứng, dùng ASR + OCR…; chọn Tự động tìm hoặc Khoanh vùng, chỉnh khung vàng, thử OCR mẫu và lưu JSON. Chỉ ghép khi khớp chữ đầy đủ; chọn từng sửa 1:1 khi chắc chắn. Đọc các vùng needs_review trong JSON và nghe nguồn để sửa câu thiếu. Chạy phân vai sau khi hoàn thiện nguyên ngữ.',
        'Trong Phân vai, dùng Sherpa-ONNX để tách người nói. Đặt số người nếu đã biết. Chế độ Nam/Nữ cần model phân loại riêng. Nghe câu chưa rõ, sửa nhãn và khóa các dòng đã xác nhận trước khi chạy lại.',
        'Mở Duyệt & khóa vai để lọc câu chưa rõ. Nhấp đúp một dòng để nghe tiếng gốc. Chọn vai hoặc nhập tên mới, chọn giọng TTS và lưu. Giọng áp dụng cho mọi câu cùng vai. Khóa bảo vệ nhãn câu khi phân tích lại. Thử lại dòng chọn dùng chế độ chỉ Nam/Nữ.',
        'Batch RC59 dùng quy tắc phân vai bảo thủ giống giao diện; xem speaker_audit.json trong thư mục dự án để rà câu chưa rõ. Batch Nam/Nữ dùng ước lượng cao độ, không phải model ONNX trực tiếp.',
        'Chọn ngôn ngữ nguồn, đích, phong cách và phương thức API (Tự động / Toàn bộ / Phân lô). Gemini API cần khóa và mạng. Khi gặp quota, giữ nguyên nguồn và chạy lại để tiếp tục các ID còn thiếu. Hoặc Xuất file cho Gemini Web, đính kèm JSON/ASS, dán prompt đã sao chép, tải kết quả và chọn Nhập bản dịch Web. JSON kiểm tra định danh nguồn; ASS/SRT kiểm tra timecode. Dịch offline đã ngừng hỗ trợ. Xuất bản gốc trước khi thay nội dung.')),
    ('Đối chứng ASR và phân vai & gán giọng', (
        'SenseVoice vẫn dùng để đối chứng lời nhận dạng nếu đã cài. Không dùng để tạo cảm xúc lồng tiếng.',
        'RC207: mở Nhận dạng & Dịch → Phân vai & gán giọng. Bảng nhân vật và giọng tự cập nhật sau khi phân vai hoặc thay đổi nhãn. Chọn giọng trong bảng, nghe đối chiếu và duyệt vai trước khi lồng tiếng.',
        'Mở Công cụ nâng cao để đổi tên, gộp vai, lưu hồ sơ hoặc khóa câu. Tính năng cảm xúc lời thoại và bám cường độ đã ngừng hỗ trợ; các file báo cáo cũ không bị xóa.')),
    ('RC66 – Đối chứng nội dung TTS', (
        'Bật Đối chứng nội dung TTS bằng Whisper khi kiểm tra trong Lồng tiếng. Cần Whisper Medium, Turbo hoặc Small đã cài. Chạy Kiểm tra thời lượng TTS.',
        'Báo cáo hiển thị CER và lời Whisper nhận dạng từ audio tiếng Việt trước căn khớp. Sai khác chỉ là nghi vấn; dùng Đi tới câu để kiểm tra và Lưu báo cáo JSON để lưu kết quả. Không tự thay thế audio.',
        'Tắt đối chứng nếu chỉ cần kiểm tra thời lượng nhanh. Chức năng chưa kiểm tra track sau phối âm.')),
    ('Timeline, xem trước và chỉnh timecode', (
        'Bấm thanh Dòng thời gian để thu gọn hoặc mở lại. Trạng thái được ghi nhớ; các chỉnh sửa và mức zoom không bị xóa khi thu gọn.',
        'Chọn dòng trong bảng để xem khối tương ứng trên timeline. Khi video đang tạm dừng, chọn câu sẽ tua tới đầu câu. Khi đang phát, việc phát tiếp diễn cho đến khi bạn kéo chỉnh.',
        'Kéo thân khối để di chuyển cả câu. Kéo mép trái hoặc phải để đổi thời điểm bắt đầu hoặc kết thúc. Shift + kéo luôn di chuyển cả khối. Khi kéo, xem mốc mới và khung hình tại biên đang chỉnh.',
        'Thả chuột để ghi một lần chỉnh sửa. Esc bỏ lượt kéo. Phím trái/phải dịch 100 ms, giữ Shift dịch 1 giây. Khóa timeline để tránh sửa nhầm. Ctrl + lăn chuột để zoom.',
        'Trong Kiểm tra / Căn chỉnh, chọn căn theo lời thoại bằng Whisper. Với bản dịch, liên kết phụ đề nguyên ngữ. Nghe mốc cũ và mới, tích các dòng muốn sửa rồi Áp dụng. Có thể hoàn tác cả nhóm.')),
    ('Lồng tiếng và kiểm tra thời lượng TTS', (
        'Nạp phụ đề, xác nhận giọng mặc định và giọng từng vai. Chọn chế độ căn thời lượng phù hợp rồi chạy Kiểm tra thời lượng TTS thực tế trong menu Kiểm tra / Căn chỉnh.',
        'Với dòng báo vượt khung, dùng Đi tới câu, nghe nguồn rồi sửa lời dịch hoặc timecode. Kiểm tra lại trước khi tạo WAV thuyết minh.',
        'RC60: khi chỉ xuất audio, các câu trùng mốc bắt đầu được đọc tuần tự; khi có video, bật căn khớp để tránh chồng tiếng. Sau khi tạo WAV, kiểm tra mục thuyết minh của video, nghe ở đầu, giữa và cuối. Nếu video gốc đã có cùng giọng đọc, chọn thay âm thanh hoặc giảm tiếng gốc để tránh nghe lặp.')),
    ('Xóa phụ đề gốc và lịch nhiều vùng', (
        'Trong Video & Lồng tiếng → Xóa phụ đề gốc, chọn video và phân tích nguồn. Luồng phụ đề mềm có thể bỏ khi xuất. Với chữ cứng, chọn vùng trên hình.',
        'Kéo khung vàng để di chuyển, kéo các điểm ở mép để đổi kích thước. Với nhiều vùng, mở Lịch vùng xử lý, đặt thời điểm đầu và cuối rồi thêm từng vùng. Thu gọn lịch để dành chỗ cho khung xem.',
        'Dùng xem thử trước/sau ở vài khung hình, nhất là khi chữ di chuyển. Kiểm tra lịch tìm tự động trước khi áp dụng rồi chọn file đầu ra.')),
    ('Phối âm, xuất MP4 và kiểm tra kết quả', (
        'Trong Biên tập video, mở Thiết kế · Âm thanh · Phụ đề, chọn một trong ba tab Âm thanh, Phụ đề, Xuất video. Quản lý giọng tại Nhận dạng & Dịch → Phân vai & gán giọng.',
        'Chọn thay tiếng gốc hoặc trộn với thuyết minh. Bật Mixer Pro khi cần nhạc nền, mute/solo, giảm nền theo lời hoặc chuẩn hóa âm lượng. Kiểm tra âm lượng từng lớp bằng nghe trước.',
        'Bật ghi phụ đề khi cần chữ xuất hiện trong hình. Nhấn Xuất video MP4. Mở file kết quả, nghe thử đoạn cuối và kiểm tra phụ đề có khớp lời.')),
    ('Studio âm thanh và tạo nhạc AI', (
        'Trong Studio âm thanh, mở nhóm Tạo nhạc AI, chọn cấu hình engine đã chuẩn bị, phong cách và thời lượng. Chế độ tự động hỗ trợ ước lượng từ nội dung.',
        'Với bài dài, kiểm tra phân đoạn và checkpoint trước khi chạy. Theo dõi RAM và tiến độ ở Tác vụ. Mở Thư viện âm nhạc để nghe, sau đó dùng bản đã chọn làm nhạc nền trong Mixer Pro.')),
    ('Đo hiệu năng và tài nguyên', (
        'Mở Tác vụ → Hiệu năng → Đọc báo cáo hiệu năng để xem thời gian và RAM lấy mẫu mỗi giây của VNVoice cùng tiến trình con.',
        'So sánh cùng video, model, cấu hình, ổ đĩa và trạng thái cache. Báo cáo RC56 cũ không có RAM đỉnh; dấu gạch nghĩa là chưa đo.',
        'RC57 trở lên chỉ nạp Whisper khi cần nhận dạng hoặc phục hồi câu chưa có checkpoint; không thay đổi model đã chọn.',
        'RC58 giữ mốc câu ASR nếu dữ liệu thời gian từ bị thiếu hoặc đảo thứ tự. Tinh chỉnh OCR cần ít nhất hai mẫu xác nhận mỗi phía của chuyển cảnh.',
        'RC62 giữ thiết kế không hoạt ảnh; Cài đặt → Giao diện → Hiệu ứng bề mặt có 12 kiểu, áp dụng cả nút, tab và điều hướng. Matte hoặc cường độ 0% để giảm hiệu ứng. Chế độ Tiết kiệm giải phóng VieNeu sau tác vụ; các chế độ khác chỉ giải phóng khi RAM khả dụng dưới 4 GiB.')),
    ('Hàng đợi, dự án và khôi phục', (
        'Trong Tác vụ → Hàng đợi, xem số tác vụ chờ và giai đoạn đang chạy. Mục tài nguyên hiển thị RAM khả dụng, RAM tiến trình, dung lượng đĩa xuất còn trống và ngân sách luồng CPU. Thanh tiến độ chuyển sang phần trăm khi engine cung cấp số lượng đã xử lý.',
        'Dừng tác vụ hiện tại để yêu cầu hủy tại điểm an toàn. Với batch, dùng Tiếp tục hàng loạt và chọn đúng file hàng đợi. Đầu ra chỉ được bỏ qua nếu dấu nhận dạng file nguồn, phụ đề, cấu hình và đầu ra khớp. Batch RC55 cũ sẽ được kiểm tra lại qua checkpoint; không mặc định công nhận file cũ. Video đang chạy dở được thử lại bằng checkpoint của quy trình. Với engine có checkpoint, dùng lại nguồn và cấu hình tương ứng.',
        'Dùng Chi tiết batch để mở file JSON hàng đợi và xem trạng thái, lỗi, đường dẫn từng video mà không chạy lại. Batch dùng phụ đề đã dịch; dịch Gemini thực hiện riêng. Mở Dự án & lịch sử để xem các công việc đã lưu. Kiểm tra file đầu ra sau khi hoàn tất. Nếu bị gián đoạn, đọc lỗi chi tiết trước khi chạy lại.')),
)


def searchable(value):
    normalized = unicodedata.normalize('NFD', value.casefold().replace('đ', 'd'))
    return ''.join(char for char in normalized if not unicodedata.combining(char))


class UserGuide(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Tìm chức năng, ví dụ: timecode, phân vai, xuất video…')
        self.search.setAccessibleName('Tìm trong hướng dẫn')
        self.topics = QComboBox()
        self.topics.setAccessibleName('Chủ đề hướng dẫn')
        self.article = QTextBrowser()
        for widget in (self.search, self.topics, self.article):
            layout.addWidget(widget)
        self.search.textChanged.connect(self.filter_topics)
        self.topics.currentIndexChanged.connect(self.show_topic)
        self.filter_topics('')

    def filter_topics(self, query):
        previous = self.topics.currentData()
        terms = searchable(query).split()
        self.topics.blockSignals(True)
        self.topics.clear()
        for index, (title, steps) in enumerate(TOPICS):
            content = searchable(' '.join((title, *steps)))
            if all(term in content for term in terms):
                self.topics.addItem(title, index)
        self.topics.setCurrentIndex(max(0, self.topics.findData(previous)))
        self.topics.blockSignals(False)
        self.show_topic()

    def show_topic(self, *_):
        index = self.topics.currentData()
        if index is None:
            self.article.setPlainText('Không tìm thấy chủ đề. Hãy thử từ khóa ngắn hơn.')
            return
        title, steps = TOPICS[index]
        items = ''.join(f'<li><p>{escape(step)}</p></li>' for step in steps)
        self.article.setHtml(f'<h2>{escape(title)}</h2><ol>{items}</ol>')
