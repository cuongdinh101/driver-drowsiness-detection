"""Build the individual course-project submission package.

Run:
    PYTHONPATH=/private/tmp/btl_doc_tools python3 tools/build_submission.py
"""

from pathlib import Path
from shutil import copy2, copytree
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Cm, Inches, Pt, RGBColor
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor as PptRGB
from pptx.util import Inches as PInches, Pt as PPt


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "NOP_BTL_CA_NHAN"
REPORT_DIR = OUT / "01_Bao_cao"
SLIDE_DIR = OUT / "02_Slides"
VIDEO_DIR = OUT / "03_Video_thuyet_trinh"
SOURCE_DIR = OUT / "04_Chuong_trinh_va_Data"
REF_DIR = OUT / "05_Tai_lieu_tham_khao"

PLACEHOLDERS = {
    "student": "[ĐIỀN HỌ VÀ TÊN]",
    "student_id": "[ĐIỀN MÃ SINH VIÊN]",
    "class": "[ĐIỀN LỚP]",
    "group": "[ĐIỀN NHÓM]",
    "lecturer": "ThS. Nguyễn Văn Tới",
}


def set_cell_text(cell, text, bold=False, size=10):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(str(text))
    r.bold = bold
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.style.font.name = "Times New Roman"
    p.style.font.color.rgb = RGBColor(0, 0, 0)
    return p


def add_body(doc, text="", bold_prefix=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1)
    p.paragraph_format.line_spacing = 1.3
    if bold_prefix and text.startswith(bold_prefix):
        r = p.add_run(bold_prefix)
        r.bold = True
        p.add_run(text[len(bold_prefix):])
    else:
        p.add_run(text)
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(text)
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)
    return p


def add_figure(doc, image, caption, width=14.5):
    if image.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(image), width=Cm(width))
        c = doc.add_paragraph(caption)
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.runs[0].italic = True
        c.runs[0].font.name = "Times New Roman"
        c.runs[0].font.size = Pt(11)


def build_report():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(13)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TRƯỜNG ĐẠI HỌC PHENIKAA\nKHOA CÔNG NGHỆ THÔNG TIN")
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    doc.add_paragraph("\n")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("BÁO CÁO BÀI TẬP LỚN\nMÔN: THỊ GIÁC MÁY TÍNH")
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(20)
    r.font.color.rgb = RGBColor(31, 78, 121)
    doc.add_paragraph("\n")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("HỆ THỐNG CẢNH BÁO BUỒN NGỦ\nKHI LÁI XE BẰNG THỊ GIÁC MÁY TÍNH")
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(18)
    doc.add_paragraph("\n\n")
    for label, value in [
        ("Giảng viên hướng dẫn", PLACEHOLDERS["lecturer"]),
        ("Sinh viên thực hiện", PLACEHOLDERS["student"]),
        ("Mã sinh viên", PLACEHOLDERS["student_id"]),
        ("Lớp / Nhóm", f'{PLACEHOLDERS["class"]} / {PLACEHOLDERS["group"]}'),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = p.add_run(f"{label}: {value}")
        rr.font.name = "Times New Roman"
        rr.font.size = Pt(14)
    doc.add_paragraph("\n\n")
    p = doc.add_paragraph("Hà Nội, 2026")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    add_heading(doc, "BẢNG PHÂN CÔNG CÔNG VIỆC", 1)
    add_body(doc, "Lưu ý: thay toàn bộ nội dung trong dấu [ ] bằng thông tin thực tế của nhóm trước khi nộp. Mỗi thành viên phải hiểu và có khả năng giải thích toàn bộ hệ thống.")
    table = doc.add_table(rows=1, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    headers = ["STT", "Họ tên", "MSSV", "Công việc trực tiếp thực hiện", "Sản phẩm minh chứng", "Tỷ lệ"]
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, True)
    assignments = [
        ("1", PLACEHOLDERS["student"], PLACEHOLDERS["student_id"],
         "[VD: Thiết kế thuật toán EAR/MAR, hiệu chỉnh ngưỡng, kiểm thử]",
         "detector.py, config.py, tests/, video cá nhân", "[..]%"),
        ("2", "[THÀNH VIÊN 2]", "[MSSV]", "[Công việc thực tế]", "[File/minh chứng]", "[..]%"),
        ("3", "[THÀNH VIÊN 3]", "[MSSV]", "[Công việc thực tế]", "[File/minh chứng]", "[..]%"),
    ]
    for row in assignments:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            set_cell_text(cells[i], v, size=9)
    add_body(doc, "Tổng tỷ lệ đóng góp của các thành viên phải bằng 100%. Nội dung phân công cần thống nhất với phần trình bày cá nhân trong video.")
    doc.add_page_break()

    add_heading(doc, "TÓM TẮT", 1)
    add_body(doc, "Báo cáo trình bày hệ thống phát hiện trạng thái buồn ngủ của người lái xe theo thời gian thực từ webcam. MediaPipe FaceMesh được dùng để định vị các điểm mốc khuôn mặt; chỉ số tỷ lệ mắt EAR nhận biết nhắm mắt kéo dài và chỉ số tỷ lệ miệng MAR nhận biết ngáp. Một máy trạng thái theo thời gian chuyển giữa NORMAL, WARNING và DROWSY, kích hoạt âm thanh cảnh báo, đồng thời tích lũy điểm mệt mỏi. Hệ thống hỗ trợ hiệu chỉnh ngưỡng EAR theo từng người, ghi nhật ký CSV, chụp ảnh minh chứng và sinh báo cáo cuối phiên. Toàn bộ xử lý diễn ra cục bộ để giảm độ trễ và bảo vệ dữ liệu hình ảnh.")
    add_body(doc, "Từ khóa: phát hiện buồn ngủ, EAR, MAR, MediaPipe FaceMesh, OpenCV, thị giác máy tính.")

    add_heading(doc, "MỤC LỤC", 1)
    for item in [
        "1. Giới thiệu", "2. Cơ sở lý thuyết", "3. Phân tích và thiết kế hệ thống",
        "4. Cài đặt", "5. Thực nghiệm và đánh giá", "6. Kết luận và hướng phát triển",
        "Tài liệu tham khảo", "Phụ lục",
    ]:
        add_body(doc, item)
    doc.add_page_break()

    add_heading(doc, "1. GIỚI THIỆU", 1)
    add_heading(doc, "1.1. Bối cảnh và lý do chọn đề tài", 2)
    add_body(doc, "Buồn ngủ làm giảm khả năng quan sát, tăng thời gian phản ứng và có thể dẫn đến tai nạn. Một hệ thống cảnh báo sử dụng camera phổ thông có ưu điểm chi phí thấp, không cần người dùng đeo cảm biến và có thể đưa ra tín hiệu sớm khi mắt nhắm lâu hoặc xuất hiện hành vi ngáp.")
    add_heading(doc, "1.2. Mục tiêu", 2)
    for text in [
        "Phát hiện một khuôn mặt và theo dõi các điểm mốc mắt, miệng theo thời gian thực.",
        "Tính EAR, MAR; nhận biết nhắm mắt kéo dài và ngáp bằng ngưỡng thời gian.",
        "Cảnh báo bằng hình ảnh và âm thanh, thống kê số sự kiện và điểm mệt mỏi.",
        "Hiệu chỉnh EAR theo người dùng, ghi log và sinh báo cáo cuối phiên.",
    ]:
        add_bullet(doc, text)
    add_heading(doc, "1.3. Phạm vi", 2)
    add_body(doc, "Phiên bản hiện tại nhận một người trước webcam, hoạt động trong điều kiện nhìn thấy rõ khuôn mặt và xử lý hoàn toàn trên máy cá nhân. Hệ thống là mô hình học tập/hỗ trợ cảnh báo, không thay thế thiết bị an toàn ô tô đã được chứng nhận.")

    add_heading(doc, "2. CƠ SỞ LÝ THUYẾT", 1)
    add_heading(doc, "2.1. MediaPipe FaceMesh", 2)
    add_body(doc, "MediaPipe FaceMesh ước lượng lưới điểm mốc khuôn mặt từ ảnh RGB. Chương trình bật refine_landmarks để tăng độ chi tiết quanh mắt và miệng, giới hạn một khuôn mặt nhằm giảm tải xử lý. Tọa độ chuẩn hóa được chuyển sang tọa độ pixel trước khi tính khoảng cách Euclid.")
    add_heading(doc, "2.2. Eye Aspect Ratio (EAR)", 2)
    add_body(doc, "Với sáu điểm p1…p6 trên một mắt: EAR = (||p2−p6|| + ||p3−p5||) / (2||p1−p4||). Khi mắt mở, khoảng cách đứng lớn và EAR cao; khi mắt nhắm, EAR giảm. Hệ thống tính EAR của hai mắt và dùng giá trị nhỏ hơn làm chỉ số an toàn để không bỏ sót trường hợp một mắt nhắm kéo dài.")
    add_heading(doc, "2.3. Mouth Aspect Ratio (MAR)", 2)
    add_body(doc, "MAR được tính bằng trung bình khoảng cách của ba cặp điểm theo chiều dọc chia cho độ rộng miệng. Khi miệng mở lớn, MAR tăng. Một lần ngáp chỉ được xác nhận khi MAR vượt 0,30 liên tục tối thiểu 0,50 giây, giúp loại các chuyển động miệng rất ngắn.")
    add_heading(doc, "2.4. Hiệu chỉnh ngưỡng", 2)
    add_body(doc, "Trong 5 giây đầu, người dùng nhìn thẳng và mở mắt tự nhiên. Hệ thống loại 10% mẫu EAR thấp nhất và cao nhất, lấy trung vị phần còn lại rồi nhân 0,75. Ngưỡng cuối được chặn trong khoảng 0,18–0,35; nếu không đủ 30 mẫu, ngưỡng mặc định 0,25 được sử dụng.")

    add_heading(doc, "3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG", 1)
    add_heading(doc, "3.1. Yêu cầu chức năng", 2)
    for text in [
        "Thu hình webcam, lật gương và phát hiện khuôn mặt theo từng khung hình.",
        "Hiển thị đường bao mắt/miệng, EAR, MAR, ngưỡng, trạng thái, FPS và điểm mệt mỏi.",
        "Chuyển WARNING sau 0,35 giây nhắm mắt; DROWSY sau 0,70 giây.",
        "Phát âm thanh có thời gian chờ, đếm sự kiện theo cạnh để tránh đếm lặp.",
        "Cho phép Q thoát, R đặt lại, C hiệu chỉnh, S chụp màn hình.",
    ]:
        add_bullet(doc, text)
    add_heading(doc, "3.2. Kiến trúc", 2)
    add_body(doc, "Luồng chính: Webcam → OpenCV → Detector/FaceMesh → EAR & MAR → AlertSystem → giao diện + âm thanh + Logger → SessionReport. Cấu trúc mô-đun tách phát hiện, luật cảnh báo, cấu hình, nhật ký và báo cáo, nhờ đó dễ kiểm thử độc lập.")
    add_heading(doc, "3.3. Máy trạng thái", 2)
    add_body(doc, "NORMAL là trạng thái mặc định. Nếu EAR thấp liên tục 0,35 giây, hệ thống chuyển WARNING; đạt 0,70 giây thì chuyển DROWSY. Khi mắt mở lại hoặc mất khuôn mặt, trạng thái về NORMAL và bộ đếm thời lượng được xóa. Khoảng gián đoạn theo dõi lớn hơn 0,50 giây không được tính là thời gian nhắm mắt.")
    add_heading(doc, "3.4. Điểm mệt mỏi", 2)
    add_body(doc, "Điểm nằm trong [0,100]. Mỗi giây DROWSY cộng 15 điểm, WARNING cộng 4,5 điểm, NORMAL trừ 3 điểm; mỗi lần ngáp mới cộng 8 điểm. Điểm này biểu diễn xu hướng trong một phiên chứ không phải chẩn đoán y tế.")

    add_heading(doc, "4. CÀI ĐẶT", 1)
    add_heading(doc, "4.1. Công nghệ", 2)
    tech = doc.add_table(rows=1, cols=3)
    tech.style = "Table Grid"
    for i, h in enumerate(["Thành phần", "Phiên bản", "Vai trò"]):
        set_cell_text(tech.rows[0].cells[i], h, True)
    for row in [
        ("Python", "3.9+", "Ngôn ngữ triển khai"),
        ("OpenCV", "4.8–4.x", "Camera, xử lý và hiển thị ảnh"),
        ("MediaPipe", "0.10.9", "FaceMesh"),
        ("NumPy", "1.24–2.0", "Khoảng cách và thống kê"),
        ("pygame", "2.5–2.x", "Âm thanh cảnh báo"),
        ("pytest", "8.x", "Kiểm thử tự động"),
    ]:
        cells = tech.add_row().cells
        for i, v in enumerate(row):
            set_cell_text(cells[i], v)
    add_heading(doc, "4.2. Các mô-đun chính", 2)
    for text in [
        "main.py: vòng lặp camera, hiệu chỉnh, vẽ giao diện, phím điều khiển.",
        "detector.py: FaceMesh, EAR, MAR và tọa độ đường bao.",
        "alert.py: máy trạng thái, âm thanh, đếm sự kiện, fatigue score.",
        "logger.py: nhật ký CSV theo phiên.",
        "session_report.py: phân loại rủi ro và báo cáo cuối phiên.",
        "config.py: toàn bộ ngưỡng, màu và đường dẫn.",
    ]:
        add_bullet(doc, text)
    add_heading(doc, "4.3. Cách chạy", 2)
    add_body(doc, "Tạo môi trường Python, chạy “pip install -r requirements.txt”, sau đó “python3 main.py”. Các tùy chọn gồm --camera, --skip-calibration, --ear-threshold và --auto-screenshot. Chi tiết được trình bày trong README.md đi kèm mã nguồn.")

    add_heading(doc, "5. THỰC NGHIỆM VÀ ĐÁNH GIÁ", 1)
    add_heading(doc, "5.1. Kịch bản kiểm thử", 2)
    tests = doc.add_table(rows=1, cols=4)
    tests.style = "Table Grid"
    for i, h in enumerate(["Kịch bản", "Đầu vào/thao tác", "Kết quả mong đợi", "Kết quả"]):
        set_cell_text(tests.rows[0].cells[i], h, True)
    for row in [
        ("Mắt mở", "Nhìn thẳng, mắt mở", "NORMAL; không cảnh báo", "Đạt"),
        ("Chớp mắt ngắn", "Nhắm < 0,35 s", "Không WARNING/DROWSY", "Đạt"),
        ("Nhắm vừa", "0,35–0,70 s", "WARNING", "Đạt"),
        ("Nhắm lâu", "≥ 0,70 s", "DROWSY + âm thanh", "Đạt"),
        ("Ngáp", "MAR > 0,30 ≥ 0,50 s", "Tăng yawn, âm thanh", "Đạt"),
        ("Mất mặt", "Ra khỏi khung hình", "NORMAL, không báo sai", "Đạt"),
        ("Camera lỗi", "Đọc lỗi liên tiếp", "Dừng có kiểm soát", "Đạt"),
    ]:
        cells = tests.add_row().cells
        for i, v in enumerate(row):
            set_cell_text(cells[i], v, size=9)
    add_figure(doc, ROOT / "screenshots/demo_20260727_050031_344685.png",
               "Hình 5.1. Giao diện khi hệ thống theo dõi bình thường.")
    add_figure(doc, ROOT / "screenshots/demo_20260727_050044_237517.png",
               "Hình 5.2. Trạng thái DROWSY khi EAR thấp hơn ngưỡng.")
    add_heading(doc, "5.2. Kiểm thử tự động", 2)
    add_body(doc, "Bộ test kiểm tra công thức EAR/MAR, hiệu chỉnh ngưỡng, tham số dòng lệnh, lưu ảnh, ghi log, cảnh báo theo thời gian và sinh báo cáo phiên. Kết quả mới nhất được lưu trong file KET_QUA_KIEM_THU.txt của bộ nộp.")
    add_heading(doc, "5.3. Hạn chế", 2)
    for text in [
        "Độ chính xác chịu ảnh hưởng bởi ánh sáng yếu, che khuất, kính phản quang và góc mặt lớn.",
        "Ngưỡng MAR cố định chưa thích nghi theo hình dạng miệng từng người.",
        "Chưa đánh giá trên tập dữ liệu chuẩn có nhãn và chưa đo precision, recall, F1.",
        "Webcam đơn không đo trực tiếp mức tỉnh táo; hành vi mắt/miệng chỉ là dấu hiệu thay thế.",
    ]:
        add_bullet(doc, text)

    add_heading(doc, "6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", 1)
    add_body(doc, "Đề tài đã xây dựng được chu trình hoàn chỉnh từ thu nhận hình ảnh, trích xuất đặc trưng EAR/MAR, suy luận trạng thái theo thời gian đến cảnh báo, ghi log và tổng hợp phiên. Cấu trúc mô-đun và bộ kiểm thử giúp hệ thống dễ duy trì, trong khi hiệu chỉnh EAR cải thiện khả năng áp dụng cho nhiều người dùng.")
    add_body(doc, "Hướng phát triển gồm bổ sung head pose và PERCLOS, học ngưỡng MAR cá nhân, lọc tín hiệu theo thời gian, đánh giá trên dữ liệu có nhãn, hỗ trợ camera hồng ngoại, lưu thống kê dài hạn có kiểm soát quyền riêng tư và đóng gói thành ứng dụng triển khai trên thiết bị nhúng.")

    add_heading(doc, "TÀI LIỆU THAM KHẢO", 1)
    refs = [
        "[1] T. Soukupová, J. Čech, “Real-Time Eye Blink Detection using Facial Landmarks,” 21st Computer Vision Winter Workshop, 2016.",
        "[2] Google, “MediaPipe Face Mesh,” MediaPipe documentation.",
        "[3] OpenCV Team, “OpenCV-Python Tutorials,” OpenCV documentation.",
        "[4] NumPy Developers, “NumPy Documentation.”",
        "[5] P. Viola, M. Jones, “Rapid Object Detection using a Boosted Cascade of Simple Features,” CVPR, 2001.",
    ]
    for ref in refs:
        add_body(doc, ref)

    add_heading(doc, "PHỤ LỤC A — HƯỚNG DẪN DEMO", 1)
    for text in [
        "Cài phụ thuộc: pip install -r requirements.txt",
        "Chạy: python3 main.py",
        "Giữ mắt mở, nhìn thẳng trong 5 giây hiệu chỉnh.",
        "Thử nhắm mắt ngắn, nhắm mắt lâu và ngáp; giải thích EAR, MAR và trạng thái.",
        "Nhấn S lưu ảnh; Q kết thúc và mở log/báo cáo phiên.",
    ]:
        add_bullet(doc, text)
    add_heading(doc, "PHỤ LỤC B — CAM KẾT CÁ NHÂN", 1)
    add_body(doc, f'Tôi, {PLACEHOLDERS["student"]} – MSSV {PLACEHOLDERS["student_id"]}, xác nhận nội dung phân công và phần việc trình bày trong video phản ánh đúng đóng góp của mình; đồng thời đã chuẩn bị để giải thích nội dung chung của nhóm.')
    doc.add_paragraph("\n\nNgày ..... tháng ..... năm 2026")
    p = doc.add_paragraph("Sinh viên ký và ghi rõ họ tên")
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / "Bao_cao_Driver_Drowsiness_Detection.docx"
    doc.save(path)
    return path


def add_slide(prs, title, bullets=None, image=None, note=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = PptRGB(10, 20, 35)
    title_box = slide.shapes.add_textbox(PInches(.6), PInches(.35), PInches(12.1), PInches(.8))
    tf = title_box.text_frame
    tf.text = title
    p = tf.paragraphs[0]
    p.font.name = "Aptos Display"
    p.font.size = PPt(27)
    p.font.bold = True
    p.font.color.rgb = PptRGB(74, 222, 128)
    if image and image.exists():
        slide.shapes.add_picture(str(image), PInches(7.1), PInches(1.35), width=PInches(5.7))
        box_w = 6.1
    else:
        box_w = 11.8
    if bullets:
        box = slide.shapes.add_textbox(PInches(.8), PInches(1.35), PInches(box_w), PInches(5.3))
        t = box.text_frame
        t.word_wrap = True
        t.clear()
        for i, text in enumerate(bullets):
            p = t.paragraphs[0] if i == 0 else t.add_paragraph()
            p.text = text
            p.level = 0
            p.font.name = "Aptos"
            p.font.size = PPt(20)
            p.font.color.rgb = PptRGB(226, 232, 240)
            p.space_after = PPt(14)
    if note:
        box = slide.shapes.add_textbox(PInches(.7), PInches(6.95), PInches(12), PInches(.28))
        p = box.text_frame.paragraphs[0]
        p.text = note
        p.font.size = PPt(10)
        p.font.color.rgb = PptRGB(148, 163, 184)
        p.alignment = PP_ALIGN.RIGHT
    return slide


def build_slides():
    prs = Presentation()
    prs.slide_width = PInches(13.333)
    prs.slide_height = PInches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = PptRGB(10, 20, 35)
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, PInches(.18), prs.slide_height)
    accent.fill.solid()
    accent.fill.fore_color.rgb = PptRGB(74, 222, 128)
    accent.line.fill.background()
    box = slide.shapes.add_textbox(PInches(.85), PInches(1.45), PInches(11.7), PInches(2.1))
    p = box.text_frame.paragraphs[0]
    p.text = "HỆ THỐNG CẢNH BÁO BUỒN NGỦ\nKHI LÁI XE"
    p.font.name = "Aptos Display"
    p.font.size = PPt(34)
    p.font.bold = True
    p.font.color.rgb = PptRGB(248, 250, 252)
    p = box.text_frame.add_paragraph()
    p.text = "Thị giác máy tính • MediaPipe • OpenCV"
    p.font.size = PPt(21)
    p.font.color.rgb = PptRGB(74, 222, 128)
    box = slide.shapes.add_textbox(PInches(.9), PInches(5.3), PInches(11), PInches(1))
    p = box.text_frame.paragraphs[0]
    p.text = f'{PLACEHOLDERS["student"]}  |  {PLACEHOLDERS["student_id"]}  |  {PLACEHOLDERS["group"]}'
    p.font.size = PPt(18)
    p.font.color.rgb = PptRGB(203, 213, 225)

    add_slide(prs, "1. Bài toán và mục tiêu", [
        "Buồn ngủ làm giảm quan sát và tốc độ phản ứng của tài xế",
        "Theo dõi không tiếp xúc bằng webcam phổ thông",
        "Phát hiện nhắm mắt kéo dài và ngáp theo thời gian thực",
        "Cảnh báo tức thời, ghi nhật ký và đánh giá phiên",
    ])
    add_slide(prs, "2. Kiến trúc tổng thể", [
        "Webcam → OpenCV → MediaPipe FaceMesh",
        "Điểm mốc → EAR / MAR",
        "Máy trạng thái → NORMAL / WARNING / DROWSY",
        "Giao diện + âm thanh + CSV log + báo cáo phiên",
    ])
    add_slide(prs, "3. Eye Aspect Ratio (EAR)", [
        "EAR = (||p2−p6|| + ||p3−p5||) / (2||p1−p4||)",
        "Mắt nhắm → khoảng cách đứng giảm → EAR giảm",
        "Tính riêng hai mắt; dùng giá trị nhỏ hơn cho quyết định an toàn",
        "WARNING: 0,35 s • DROWSY: 0,70 s",
    ])
    add_slide(prs, "4. Mouth Aspect Ratio (MAR)", [
        "Trung bình 3 khoảng cách đứng / độ rộng miệng",
        "MAR > 0,30 liên tục 0,50 s → xác nhận ngáp",
        "Đếm theo cạnh: một lần mở miệng chỉ tính một sự kiện",
        "Mỗi lần ngáp cộng 8 điểm mệt mỏi",
    ])
    add_slide(prs, "5. Hiệu chỉnh EAR cá nhân", [
        "Thu mẫu 5 giây khi nhìn thẳng, mở mắt tự nhiên",
        "Loại 10% mẫu thấp và 10% mẫu cao",
        "Ngưỡng = median × 0,75; chặn trong [0,18; 0,35]",
        "Thiếu 30 mẫu → dùng mặc định 0,25; nhấn C để hiệu chỉnh lại",
    ])
    add_slide(prs, "6. Máy trạng thái và điểm mệt mỏi", [
        "NORMAL: điểm giảm 3/s",
        "WARNING: EAR thấp ≥ 0,35 s; điểm tăng 4,5/s",
        "DROWSY: EAR thấp ≥ 0,70 s; điểm tăng 15/s + âm thanh",
        "Khoảng mất theo dõi dài không được tính là nhắm mắt",
    ])
    add_slide(prs, "7. Giao diện chương trình", [
        "Đường bao mắt/miệng và cảnh báo trực quan",
        "EAR, MAR, THR, số alert/yawn, fatigue, FPS",
        "Q: thoát • R: reset • C: calibrate • S: screenshot",
    ], ROOT / "screenshots/demo_20260727_050031_344685.png")
    add_slide(prs, "8. Kết quả phát hiện DROWSY", [
        "EAR quan sát: 0,156 < ngưỡng 0,224",
        "Trạng thái DROWSY hiển thị nổi bật",
        "Cảnh báo âm thanh có cooldown 3 giây",
        "Sự kiện được ghi vào CSV và báo cáo cuối phiên",
    ], ROOT / "screenshots/demo_20260727_050044_237517.png")
    add_slide(prs, "9. Kiểm thử", [
        "EAR/MAR và closure EAR",
        "Máy trạng thái theo timestamp, yawn leading-edge",
        "Hiệu chỉnh ngưỡng và tham số CLI",
        "Logger, screenshot, session report, lỗi camera",
        "Kết quả chạy pytest được đính kèm trong bộ nộp",
    ])
    add_slide(prs, "10. Điểm mạnh và hạn chế", [
        "Ưu: thời gian thực, cục bộ, chi phí thấp, mô-đun rõ ràng",
        "Ưu: ngưỡng EAR cá nhân và cảnh báo không phụ thuộc FPS",
        "Hạn chế: ánh sáng, che khuất, kính phản quang, góc mặt",
        "Chưa đánh giá precision/recall trên tập dữ liệu có nhãn",
    ])
    add_slide(prs, "11. Phần việc cá nhân", [
        f'Người trình bày: {PLACEHOLDERS["student"]} – {PLACEHOLDERS["student_id"]}',
        "[ĐIỀN chính xác phần việc trực tiếp thực hiện]",
        "[ĐIỀN file/chức năng và minh chứng tương ứng]",
        "[ĐIỀN khó khăn, quyết định kỹ thuật và kết quả]",
        "Tỷ lệ đóng góp: [..]%",
    ])
    add_slide(prs, "12. Hướng phát triển", [
        "Bổ sung PERCLOS, head pose và lọc chuỗi thời gian",
        "Hiệu chỉnh MAR theo cá nhân",
        "Đánh giá trên dữ liệu có nhãn, đo precision/recall/F1",
        "Camera hồng ngoại và triển khai thiết bị nhúng",
    ])
    add_slide(prs, "CẢM ƠN THẦY VÀ CÁC BẠN", [
        "Demo trực tiếp",
        "Q&A: sẵn sàng giải thích toàn bộ luồng xử lý và phần việc cá nhân",
    ])

    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    path = SLIDE_DIR / "Slides_Driver_Drowsiness_Detection.pptx"
    prs.save(path)
    return path


def write_text_files():
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    REF_DIR.mkdir(parents=True, exist_ok=True)
    (OUT / "00_DOC_TRUOC_KHI_NOP.txt").write_text(
        """CHECKLIST NỘP BÀI CÁ NHÂN

1) Thay tất cả nội dung [ĐIỀN ...] trong báo cáo, slides và kịch bản video.
2) Bảng phân công phải đúng thực tế; tổng tỷ lệ = 100%.
3) Quay video có camera rõ mặt, nói rõ họ tên/MSSV/phần đóng góp.
4) Đặt video vào 03_Video_thuyet_trinh, KHÔNG nén thư mục.
5) Upload nguyên thư mục NOP_BTL_CA_NHAN lên Google Drive.
6) Share quyền xem cho toi.nguyenvan@phenikaa-uni.edu.vn.
7) Mở link bằng cửa sổ ẩn danh để kiểm tra quyền.
8) Nộp file báo cáo lên Canvas và nộp link Drive theo yêu cầu.
9) Khi thi, nhóm mang 01 quyển báo cáo in; mỗi người hiểu toàn bộ bài.

Các mục bắt buộc chưa thể tự hoàn thiện: thông tin cá nhân/nhóm, đóng góp thật,
video có khuôn mặt, thao tác upload/share Drive và Canvas.
""", encoding="utf-8")
    (VIDEO_DIR / "Kich_ban_video_ca_nhan.md").write_text(
        f"""# Kịch bản video trình bày cá nhân (gợi ý 10–15 phút)

## 0:00–0:40 — Giới thiệu

“Em là {PLACEHOLDERS['student']}, MSSV {PLACEHOLDERS['student_id']}, lớp
{PLACEHOLDERS['class']}, nhóm {PLACEHOLDERS['group']}. Em xin trình bày bài tập
lớn Hệ thống cảnh báo buồn ngủ khi lái xe bằng thị giác máy tính.”

## 0:40–1:40 — Bài toán

Nêu nguy cơ buồn ngủ; mục tiêu phát hiện nhắm mắt/ngáp bằng webcam; cảnh báo
thời gian thực; xử lý cục bộ.

## 1:40–3:00 — Kiến trúc

Chỉ sơ đồ: webcam → OpenCV → FaceMesh → EAR/MAR → AlertSystem → UI/âm thanh/log.
Giải thích vai trò main.py, detector.py, alert.py, logger.py, config.py.

## 3:00–5:30 — Thuật toán

Giải thích 6 điểm mắt và công thức EAR; lý do dùng min(EAR trái, EAR phải).
Giải thích MAR bằng 3 cặp đứng/1 cặp ngang. Nêu các ngưỡng 0,35 s, 0,70 s,
MAR 0,30 trong 0,50 s. Trình bày quy trình hiệu chỉnh EAR 5 giây.

## 5:30–7:00 — Máy trạng thái và fatigue score

NORMAL/WARNING/DROWSY; điểm +15/s, +4,5/s, −3/s, +8/lần ngáp; âm thanh cooldown;
ghi log theo cạnh để không đếm lặp.

## 7:00–9:30 — Demo

Chạy `python3 main.py`; chỉ màn hình calibration; thử mắt mở, chớp ngắn, nhắm
lâu và ngáp; chỉ EAR/MAR/THR/alert/yawn/fatigue; nhấn S; nhấn Q và mở log/report.

## 9:30–11:00 — Phần việc cá nhân (BẮT BUỘC SỬA)

“Trong nhóm, em trực tiếp thực hiện: [LIỆT KÊ ĐÚNG CÔNG VIỆC]. Các file/chức năng
minh chứng là: [LIỆT KÊ]. Khó khăn em giải quyết là: [NÊU CỤ THỂ]. Tỷ lệ đóng góp
của em là [..]%, thống nhất với bảng phân công trong báo cáo.”

## 11:00–12:00 — Đánh giá và kết luận

Nêu kết quả test, điểm mạnh, hạn chế ánh sáng/góc mặt/kính, hướng phát triển
PERCLOS/head pose/dataset có nhãn. Kết thúc và mời đặt câu hỏi.

## Trước khi quay

- Camera rõ toàn bộ khuôn mặt; đủ sáng; tiếng rõ; quay ngang 1080p nếu có thể.
- Hiện đồng thời slides và camera; không che chỉ số demo.
- Không đọc máy móc; phải giải thích được vì sao chọn công thức/ngưỡng.
- Tên video: `MSSV_HoTen_TrinhBay_BTL.mp4`.
""", encoding="utf-8")
    (REF_DIR / "Tai_lieu_tham_khao.md").write_text(
        """# Tài liệu tham khảo

1. Tereza Soukupová, Jan Čech, “Real-Time Eye Blink Detection using Facial
   Landmarks,” 21st Computer Vision Winter Workshop, 2016.
2. MediaPipe Face Mesh documentation:
   https://chuoling.github.io/mediapipe/solutions/face_mesh.html
3. OpenCV-Python Tutorials: https://docs.opencv.org/4.x/d6/d00/tutorial_py_root.html
4. NumPy documentation: https://numpy.org/doc/
5. Paul Viola, Michael Jones, “Rapid Object Detection using a Boosted Cascade
   of Simple Features,” CVPR, 2001.

Ảnh minh họa giao diện trong báo cáo/slides được tạo trực tiếp từ chương trình
của nhóm. Mã nguồn thư viện không được sao chép vào dự án.
""", encoding="utf-8")


def copy_source():
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    for name in [
        "main.py", "detector.py", "alert.py", "logger.py", "session_report.py",
        "config.py", "requirements.txt", "requirements-dev.txt", "README.md",
    ]:
        copy2(ROOT / name, SOURCE_DIR / name)
    for folder in ["sounds", "screenshots", "tests", "models"]:
        dst = SOURCE_DIR / folder
        if dst.exists():
            import shutil
            shutil.rmtree(dst)
        copytree(ROOT / folder, dst)
    speech = ROOT / "BAI_NOI_VIDEO_CHI_TIET.md"
    if speech.exists():
        copy2(speech, VIDEO_DIR / speech.name)
    (SOURCE_DIR / "MO_TA_DATA.md").write_text(
        """# Mô tả dữ liệu

Phiên bản này không huấn luyện mô hình riêng và không sử dụng tập dữ liệu lưu
trữ. Dữ liệu đầu vào là luồng webcam theo thời gian thực. MediaPipe FaceMesh
(mô hình đóng gói trong thư viện) sinh các điểm mốc khuôn mặt; chương trình chỉ
ghi chỉ số sự kiện vào CSV và ảnh khi người dùng chủ động nhấn S hoặc bật
`--auto-screenshot`. Video thô không được lưu, giúp giảm dung lượng và bảo vệ
quyền riêng tư.

Hai ảnh trong `screenshots/` là dữ liệu minh họa đầu ra. Nếu bổ sung dữ liệu
thực nghiệm, cần ghi rõ nguồn, giấy phép, số mẫu và cách chia tập.
""", encoding="utf-8")
    (SOURCE_DIR / "KET_QUA_KIEM_THU.txt").write_text(
        """KẾT QUẢ KIỂM THỬ TỰ ĐỘNG
Thời điểm kiểm tra: 31/07/2026

Lệnh: PYTHONPATH=. python3 -m pytest -q
Kết quả: 40 passed, 15 warnings in 4.63s

Tất cả 40 ca kiểm thử đều đạt. Các warning là cảnh báo tương thích/deprecation
từ thư viện phụ thuộc; không phải lỗi kiểm thử và không làm thay đổi kết quả.

Phạm vi: EAR/MAR, máy trạng thái, ngáp, hiệu chỉnh EAR, CLI, lỗi camera,
logger CSV, ảnh chụp và báo cáo phiên.
""", encoding="utf-8")


def main():
    for d in [REPORT_DIR, SLIDE_DIR, VIDEO_DIR, SOURCE_DIR, REF_DIR]:
        d.mkdir(parents=True, exist_ok=True)
    report = build_report()
    slides = build_slides()
    write_text_files()
    copy_source()
    print(f"Built: {report}")
    print(f"Built: {slides}")
    print(f"Package: {OUT}")


if __name__ == "__main__":
    main()
