# ruff: noqa: E501
"""The two files the advisor asked for on 30/11/2026 (deadline 03/12/2026), written as .docx:
the reviewer comments (GopY_PhanBien_SSRC_30-11-2026.docx) and the response table
(GiaiTrinh_PhanBien_SSRC_30-11-2026.docx) for paper v4.

Usage (from the repository root):
    python -X utf8 docs/bai-bao-ssrc/dung_giai_trinh_phan_bien.py

Page numbers refer to the PDF that Word exports from paper v4 (8 pages); numbers come from
docs/results/phan_bien_ssrc.md and outputs/phan_bien_ssrc/. Inline markup: **bold**,
*italic*, ^{superscript}, _{subscript}.
"""

import re
import zipfile
from html import escape
from pathlib import Path

OUT = Path("docs/bai-bao-ssrc")
TITLE = (
    "Khuyến nghị nghệ sĩ âm nhạc bằng lọc cộng tác trên Last.fm HetRec 2011: so sánh mô hình "
    "bằng kiểm định thống kê và tái xếp hạng giảm thiên lệch độ phổ biến"
)
AUTHORS = "Cao Trọng Nguyễn, Lê Khắc Gia Khang, Lê Thị Vĩnh Thanh"
FONT = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
MARKUP = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})")


def runs(text: str, size: int = 24, bold: bool = False) -> str:
    out = []
    for part in MARKUP.split(text):
        if not part:
            continue
        props = FONT + ("<w:b/>" if bold else "")
        if part.startswith("**"):
            props, part = props + "<w:b/>", part[2:-2]
        elif part.startswith("*"):
            props, part = props + "<w:i/>", part[1:-1]
        elif part.startswith("_{"):
            props, part = props + '<w:vertAlign w:val="subscript"/>', part[2:-1]
        elif part.startswith("^{"):
            props, part = props + '<w:vertAlign w:val="superscript"/>', part[2:-1]
        props += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        text_xml = escape(part, quote=False).replace(
            "\t", '</w:t><w:tab/><w:t xml:space="preserve">'
        )
        out.append(f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">{text_xml}</w:t></w:r>')
    return "".join(out)


def para(
    text: str,
    align: str = "both",
    size: int = 24,
    bold: bool = False,
    after: int = 120,
    indent: int = 0,
) -> str:
    ind = f'<w:ind w:left="{indent}" w:hanging="{indent}"/>' if indent else ""
    return (
        f'<w:p><w:pPr><w:spacing w:after="{after}" w:line="264" w:lineRule="auto"/>{ind}'
        f'<w:jc w:val="{align}"/></w:pPr>{runs(text, size, bold)}</w:p>'
    )


def render(blocks: list[tuple[str, str]]) -> str:
    out = []
    for kind, text in blocks:
        if kind == "h":
            out.append(para(text, align="center", size=28, bold=True, after=240))
        elif kind == "s":
            out.append(para(text, align="left", bold=True, after=80))
        elif kind == "l":
            out.append(para("•\t" + text, indent=360, after=60))
        else:
            out.append(para(text))
    return "".join(out)


def table(widths: list[int], header: list[str], rows: list[list[str]]) -> str:
    border = "".join(
        f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        for side in ["top", "left", "bottom", "right", "insideH", "insideV"]
    )
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)

    def tr(cells: list[str], is_header: bool) -> str:
        shade = '<w:shd w:val="clear" w:color="auto" w:fill="E7E6E6"/>' if is_header else ""
        trpr = "<w:trPr><w:tblHeader/></w:trPr>" if is_header else "<w:trPr><w:cantSplit/></w:trPr>"
        cells_xml = "".join(
            f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shade}</w:tcPr>'
            f"{para(c, align='center' if is_header else 'left', size=22, bold=is_header, after=0)}</w:tc>"
            for w, c in zip(widths, cells, strict=True)
        )
        return f"<w:tr>{trpr}{cells_xml}</w:tr>"

    return (
        f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders>'
        '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="80" w:type="dxa"/>'
        '<w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        f"<w:tblGrid>{grid}</w:tblGrid>{tr(header, True)}{''.join(tr(r, False) for r in rows)}</w:tbl>"
    )


def write_docx(path: Path, body: str) -> None:
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    sect = (
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" '
        'w:bottom="1134" w:left="1418" w:header="709" w:footer="709" w:gutter="0"/></w:sectPr>'
    )
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/document.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>{body}{sect}</w:body></w:document>',
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)


REVIEW_BLOCKS = [
    ("h", "NỘI DUNG GÓP Ý CỦA PHẢN BIỆN"),
    ("p", "**Hội nghị:** Hội nghị khoa học cấp Khoa – FIT.IUH (SSRC)"),
    ("p", f"**Bài báo:** “{TITLE}”"),
    ("p", f"**Tác giả:** {AUTHORS}"),
    ("p", "**Mã bài:** 490. **Hạn nộp bản cập nhật:** 02/12/2026."),
    ("s", "Người đánh giá A"),
    ("p", "Bài làm rõ ràng và chặt chẽ."),
    ("p", "Khuyến nghị: Chấp nhận bài gửi."),
    ("s", "Người đánh giá B"),
    ("s", "1. Summary of the Paper – Tóm tắt bài báo"),
    (
        "p",
        "Bài báo đánh giá các mô hình lọc cộng tác trên Last.fm HetRec 2011 theo giao thức thống nhất, kết hợp kiểm định thống kê. Tác giả đề xuất M1 giảm thiên lệch độ phổ biến và M2 hỗ trợ người dùng mới. M1 giảm ARP 15,69% và tương đương PureSVD về NDCG@10 trong biên 5%, hiệu quả M2 phụ thuộc giao thức đánh giá.",
    ),
    ("s", "2. Originality and Novelty – Tính mới và sáng tạo"),
    (
        "p",
        "Có một số yếu tố mới. Đóng góp chủ yếu nằm ở quy trình đánh giá có kiểm soát, kết hợp kiểm định thống kê và khảo sát sự đánh đổi giữa độ chính xác, độ đa dạng và mức độ phổ biến. Các mô-đun M1 và M2 có giá trị thực nghiệm nhưng tính mới về thuật toán chưa cao do chủ yếu kết hợp các kỹ thuật đã có.",
    ),
    ("s", "3. Technical Soundness / Methodological Rigor – Chất lượng phương pháp nghiên cứu"),
    (
        "p",
        "Có một số thiếu sót nhỏ. Phương pháp tương đối chặt chẽ, có khóa cấu hình, kiểm định Wilcoxon, hiệu chỉnh Holm, bootstrap và TOST. Tuy nhiên, kết quả chủ yếu dựa trên một lần chia dữ liệu và M1 chưa được đánh giá trên implicit ALS.",
    ),
    ("s", "4. Clarity and Organization – Tính rõ ràng và bố cục"),
    (
        "p",
        "Rất rõ ràng, mạch lạc. Bài báo có cấu trúc khoa học, trình bày rõ phương pháp, kết quả và giới hạn nghiên cứu. Các bảng biểu hỗ trợ tốt cho việc so sánh.",
    ),
    ("s", "5. References and Related Work – Tài liệu tham khảo và công trình liên quan"),
    (
        "p",
        "Danh mục tài liệu tham khảo tương đối đầy đủ, bao gồm các công trình nền tảng và một số nghiên cứu gần đây. Tuy nhiên, nên bổ sung các nghiên cứu hiện đại về giảm thiên lệch độ phổ biến trong hệ thống khuyến nghị, đồng thời xem xét đối sánh với các phương pháp như BPR hoặc EASE để tăng sức thuyết phục của kết quả.",
    ),
    ("s", "6. Overall Recommendation – Đề xuất chung"),
    ("p", "Accept."),
    ("s", "7. Detailed Comments to the Authors – Góp ý chi tiết cho tác giả"),
    ("p", "*Điểm mạnh*"),
    (
        "l",
        "Quy trình thực nghiệm được thiết kế tương đối bài bản, chú trọng tính khách quan và khả năng tái lập.",
    ),
    (
        "l",
        "Sử dụng các phương pháp kiểm định thống kê phù hợp, không chỉ dựa vào giá trị trung bình của các chỉ số đánh giá.",
    ),
    (
        "l",
        "Có phân tích loại bỏ thành phần (ablation study), phân tích độ nhạy và sử dụng thước đo đa dạng độc lập với hàm mục tiêu tái xếp hạng.",
    ),
    (
        "l",
        "Trình bày minh bạch các kết quả chưa đạt kỳ vọng, hạn chế của phương pháp và cung cấp đường dẫn mã nguồn.",
    ),
    ("p", "*Điểm yếu và đề xuất cải thiện*"),
    (
        "p",
        "1. Độ tin cậy của kết quả: Nên lặp lại thực nghiệm trên nhiều lần chia dữ liệu độc lập để kiểm chứng tính ổn định của thứ hạng các mô hình, thay vì chỉ thay đổi seed huấn luyện trên cùng một tập dữ liệu.",
    ),
    (
        "p",
        "2. Mô hình đối sánh: Bảng III cho thấy implicit ALS đạt NDCG@10 là 0,2175, cao hơn PureSVD (0,1828), đồng thời có độ bao phủ và ILD cao hơn, ARP thấp hơn M1. Nên thử M1 trên ALS để xác định giá trị bổ sung của tái xếp hạng.",
    ),
    (
        "p",
        "3. Kiểm định tương đương: Nên giải thích ý nghĩa thực tiễn của biên 5% và kiểm tra độ nhạy với biên tuyệt đối xác định từ validation, vì biên TOST hiện được tính từ NDCG@10 của PureSVD trên test.",
    ),
    ("p", "Khuyến nghị: Chấp nhận bài gửi."),
]

ROWS = [
    [
        "A",
        "Bài làm rõ ràng và chặt chẽ. Khuyến nghị: Chấp nhận bài gửi.",
        "Nhóm tác giả xin cảm ơn người đánh giá A. Nhận xét không yêu cầu chỉnh sửa.",
        "–",
    ],
    [
        "B.2",
        "Tính mới: đóng góp chủ yếu ở quy trình đánh giá; M1, M2 có giá trị thực nghiệm nhưng tính mới về thuật toán chưa cao do kết hợp các kỹ thuật đã có.",
        "Nhóm tác giả đồng ý. Bài đã xác định đóng góp chính là quy trình đánh giá có kiểm soát, nên không tăng khẳng định về thuật toán. Nhóm bổ sung câu định vị M1 là phương pháp hậu xử lý (không huấn luyện lại mô hình nền), phân biệt với các phương pháp can thiệp khi huấn luyện như MACR [20] và PDA [21]. Đóng góp 2) được viết lại để nêu rõ M1 được đánh giá trên hai mô hình nền.",
        "Mục II, đoạn “Thiên lệch độ phổ biến trong khuyến nghị âm nhạc” (tr. 2); Mục I, Đóng góp 2) (tr. 2)",
    ],
    [
        "B.3",
        "Phương pháp: kết quả chủ yếu dựa trên một lần chia dữ liệu và M1 chưa được đánh giá trên implicit ALS.",
        "Đã xử lý bằng hai thực nghiệm bổ sung, trình bày ở hai dòng B.7.1 và B.7.2 dưới đây.",
        "Xem B.7.1, B.7.2",
    ],
    [
        "B.5 (a)",
        "Nên bổ sung các nghiên cứu hiện đại về giảm thiên lệch độ phổ biến trong hệ thống khuyến nghị.",
        "Đã bổ sung bốn tài liệu 2021–2024: tổng quan về thiên lệch độ phổ biến [19], suy luận phản thực MACR [20], điều chỉnh nhân quả PDA [21] và đánh giá thiên lệch theo từng người dùng [22]. Bài cũng nêu M1 thuộc nhóm hậu xử lý trong cách phân loại của [19]. Danh mục tài liệu được đánh số lại theo thứ tự xuất hiện.",
        "Mục II (tr. 2); Tài liệu tham khảo [18]–[22] (tr. 8)",
    ],
    [
        "B.5 (b)",
        "Xem xét đối sánh với các phương pháp như BPR hoặc EASE.",
        "Đã thêm EASE [18] làm mô hình đối sánh. λ được chọn trên tập xác thực trong {10; 50; 100; 200; 500; 1000; 2000} (chọn λ = 50). Trên tập kiểm thử, EASE đạt NDCG@10 0,2167 [0,2068; 0,2265], cao hơn PureSVD 0,0340 (p Holm < 10^{−10}) và không khác implicit ALS có ý nghĩa (−0,0007, p Holm = 1,00). Kết quả ổn định trên năm phép chia (Bảng VII). Vì EASE được thêm sau khi tập kiểm thử đã mở, bài ghi rõ đây là phân tích sau khi khóa cấu hình. Nhóm chưa chạy BPR vì thời gian chỉnh sửa có hạn: BPR cần thêm lưới tinh chỉnh và chọn số vòng huấn luyện, còn EASE có lời giải dạng đóng, không phụ thuộc hạt giống. BPR được giữ trong hướng phát triển.",
        "Mục II (tr. 2); Mục III-B (tr. 3); Bảng III, dòng EASE (tr. 5); Mục IV-B (tr. 5); Bảng VII (tr. 6); Mục VI (tr. 7)",
    ],
    [
        "B.7.1",
        "Độ tin cậy: nên lặp lại thực nghiệm trên nhiều lần chia dữ liệu độc lập để kiểm chứng tính ổn định của thứ hạng, thay vì chỉ đổi seed huấn luyện trên cùng một tập.",
        "Đã lặp lại toàn bộ quy trình trên năm phép chia độc lập (hạt giống chia 1–5). Mỗi phép chia học lại biểu diễn chỉ từ tập huấn luyện của nó và huấn luyện lại mọi mô hình với cấu hình đã khóa, không tinh chỉnh lại. Chạy lại phép chia 42 bằng cùng mã cho đúng các chỉ số trong Bảng III. Kết quả: ở cả sáu phép chia, ALS và EASE luôn ở hai vị trí đầu, M1 trên ALS thứ ba, PureSVD luôn cao hơn Popularity có ý nghĩa (chênh lệch 0,1071–0,1188) và ALS luôn cao hơn PureSVD (0,0290–0,0377). Lợi thế của hai mô hình láng giềng chấm điểm kiểu top-N so với PureSVD chỉ có ý nghĩa ở bốn và ba trên sáu phép chia, nên bài ghi rõ lợi thế này chưa ổn định. Hạn chế (i) được viết lại tương ứng.",
        "Tóm tắt (tr. 1); Đóng góp 1) (tr. 2); Mục III-E, đoạn “Lặp lại trên nhiều phép chia” (tr. 4); Mục IV-F mới và Bảng VII (tr. 6); Mục V, hạn chế (i) (tr. 7); Mục VI (tr. 7)",
    ],
    [
        "B.7.2",
        "Mô hình đối sánh: implicit ALS đạt NDCG@10 0,2175, cao hơn PureSVD, có độ bao phủ và ILD cao hơn, ARP thấp hơn M1. Nên thử M1 trên ALS để xác định giá trị bổ sung của tái xếp hạng.",
        "Đã áp dụng M1 trên ALS, giữ nguyên lưới tham số, quy tắc chọn đặt trước và cách xác nhận trên hạt giống 43, 44; cấu hình được chọn vẫn là λ = 0,75, β = 0,5. Trên tập kiểm thử, M1 giảm ARP của ALS từ 131,97 xuống 99,08 (24,92%) và tăng độ bao phủ từ 5,14% lên 6,65%. Đổi lại, NDCG@10 giảm từ 0,2175 xuống 0,2080 (−0,0095, KTC 95% [−0,0131; −0,0060], p Holm < 10^{−5}), không tương đương ở biên 5% và chỉ tương đương ở biên 10%. M1 trên ALS vẫn cao hơn PureSVD 0,0252. Như vậy, trên mô hình nền mạnh hơn, giá trị bổ sung của M1 là giảm mạnh thiên lệch độ phổ biến với chi phí khoảng 4% NDCG@10. Kết quả lặp lại ở cả sáu phép chia (ARP giảm 24,92–25,64%).",
        "Tóm tắt (tr. 1); Đóng góp 2) (tr. 2); Bảng III, dòng “M1 trên ALS” (tr. 5); Mục IV-D, đoạn “M1 trên ALS” (tr. 5); Bảng VII (tr. 6); Mục V, hạn chế (v) (tr. 7); Mục VI (tr. 7)",
    ],
    [
        "B.7.3",
        "Kiểm định tương đương: nên giải thích ý nghĩa thực tiễn của biên 5% và kiểm tra độ nhạy với biên tuyệt đối xác định từ validation, vì biên TOST hiện tính từ NDCG@10 của PureSVD trên test.",
        "Ý nghĩa của biên: 5% là cùng mức giảm NDCG@10 tối đa mà quy tắc chọn cấu hình M1 cho phép trên tập xác thực, nên TOST kiểm tra lại đúng tiêu chí đã đặt. Về độ lớn, δ ≈ 0,009 nhỏ hơn nửa độ rộng KTC 95% của NDCG@10 trung bình của chính PureSVD (0,0096). Độ nhạy: với biên tuyệt đối từ tập xác thực, δ_{val} = 0,05 × 0,1666 ≈ 0,0083, kết luận tương đương không đổi (KTC 90% [−0,0036; 0,0009]). Biên nhỏ nhất còn cho tương đương là 0,0036, khoảng 2,2% NDCG@10 xác thực. Trên năm phép chia mới, M1 trên PureSVD tương đương ở biên 2% trong cả năm phép chia, theo cả biên tính từ test và từ tập xác thực.",
        "Mục III-E, đoạn cuối về TOST (tr. 4); Mục IV-D, đoạn về TOST (tr. 5); Tóm tắt (tr. 1)",
    ],
]

RESPONSE_INTRO = [
    ("h", "BẢNG GIẢI TRÌNH CHỈNH SỬA THEO GÓP Ý PHẢN BIỆN"),
    ("p", f"**Bài báo:** “{TITLE}”"),
    ("p", f"**Tác giả:** {AUTHORS}"),
    ("p", "**Hội nghị:** Hội nghị khoa học cấp Khoa – FIT.IUH (SSRC), mã bài 490."),
    (
        "p",
        "Nhóm tác giả xin cảm ơn hai người đánh giá đã đọc kỹ bài và đưa ra các góp ý. Nhóm đã thực hiện các thực nghiệm bổ sung và chỉnh sửa bài như trình bày trong bảng dưới. Mọi số liệu mới lấy từ lần chạy thật và được lưu kèm mã nguồn để có thể tái lập. Số trang trong bảng tính theo bản PDF của bài đã chỉnh sửa. Ký hiệu B.x chỉ mục x trong nhận xét của người đánh giá B; B.7.1–B.7.3 là ba đề xuất cải thiện ở mục 7.",
    ),
]
RESPONSE_OUTRO = [
    ("s", "Các thay đổi khác"),
    (
        "l",
        "Danh mục tài liệu tham khảo được đánh số lại theo thứ tự xuất hiện (chuẩn IEEE): EASE chuyển từ [32] thành [18]; bốn tài liệu mới là [19]–[22]; các tài liệu cũ [18]–[31] chuyển thành [23]–[36].",
    ),
    (
        "l",
        "Mục IV-G “Hệ thống minh họa” được rút gọn để nhường chỗ cho nội dung mới: bỏ câu về 12 ca kiểm thử chức năng, các số liệu còn lại giữ nguyên.",
    ),
    (
        "l",
        "Các kết quả có được sau khi tập kiểm thử đã mở (M1 trên ALS, EASE, năm phép chia) đều được ghi rõ là phân tích sau khi khóa cấu hình.",
    ),
]


def main() -> None:
    write_docx(OUT / "GopY_PhanBien_SSRC_30-11-2026.docx", render(REVIEW_BLOCKS))
    body = (
        render(RESPONSE_INTRO)
        + table(
            [700, 2300, 4000, 2354],
            [
                "STT",
                "Góp ý của phản biện",
                "Cách nhóm tác giả chỉnh sửa / giải trình",
                "Vị trí trong bài (mục, trang)",
            ],
            ROWS,
        )
        + para("", after=120)
        + render(RESPONSE_OUTRO)
    )
    write_docx(OUT / "GiaiTrinh_PhanBien_SSRC_30-11-2026.docx", body)
    print("written")


if __name__ == "__main__":
    main()
