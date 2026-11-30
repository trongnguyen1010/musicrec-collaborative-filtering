# ruff: noqa: E501
"""Paper v4 (30/11/2026): v3 revised for reviewer B of SSRC (review received 30/11/2026).

Usage (from the repository root):
    python -X utf8 docs/bai-bao-ssrc/dung_bai_bao_v4.py

Every new number comes from outputs/phan_bien_ssrc/ (see docs/results/phan_bien_ssrc.md):
- M1 on implicit ALS: m1_als_20261130/{selection,confirmation,test_statistics}.json,
  test_metrics.csv; Table III rows with CIs: tong_hop/bang_iii_bo_sung.csv.
- EASE: ease_20261130/{selection.json,test_metrics.csv}; pairs from splits_20261130 (split 42).
- Five independent splits: splits_20261130, summarised in tong_hop/nhieu_lan_chia*.csv.
- TOST margins: tost_20261130/tost_sensitivity.csv, tong_hop/tost_tom_tat.csv.
New references are written as [N1]..[N4]; all citations are renumbered by first appearance
(IEEE) and the reference list is reordered to match.
"""

import re
import zipfile
from pathlib import Path

SRC = Path(
    "docs/bai-bao-ssrc/CaoTrongNguyen_LeKhacGiaKhang_KhuyenNghiNgheSi_BaiBao_SSRC_v3_19-11-2026.docx"
)
DST = Path(
    "docs/bai-bao-ssrc/CaoTrongNguyen_LeKhacGiaKhang_KhuyenNghiNgheSi_BaiBao_SSRC_v4_30-11-2026.docx"
)
RPR = '<w:rPr><w:sz w:val="14"/><w:szCs w:val="14"/></w:rPr>'


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def runs(text: str, base: str = "") -> str:
    """Inline markup: *italic*, _{sub}, ^{sup}. base is extra run properties (e.g. size)."""
    out = []
    for part in re.split(r"(\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})", text):
        if not part:
            continue
        props = base
        if part.startswith("*"):
            props, part = "<w:i/><w:iCs/>" + base, part[1:-1]
        elif part.startswith("_{"):
            props, part = base + '<w:vertAlign w:val="subscript"/>', part[2:-1]
        elif part.startswith("^{"):
            props, part = base + '<w:vertAlign w:val="superscript"/>', part[2:-1]
        rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{esc(part)}</w:t></w:r>')
    return "".join(out)


def para(text: str, style: str = "40") -> str:
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>{runs(text)}</w:p>'


def paragraph_of(xml: str, key: str) -> tuple[int, int]:
    """Start and end offsets of the unique paragraph containing key."""
    assert xml.count(key) == 1, (key, xml.count(key))
    i = xml.find(key)
    start = xml.rfind("<w:p ", 0, i)
    return start, xml.find("</w:p>", i) + len("</w:p>")


def insert_after(xml: str, key: str, new: str) -> str:
    _, end = paragraph_of(xml, key)
    return xml[:end] + new + xml[end:]


def insert_before(xml: str, key: str, new: str) -> str:
    start, _ = paragraph_of(xml, key)
    return xml[:start] + new + xml[start:]


def replace(xml: str, old: str, new: str, count: int = 1) -> str:
    assert xml.count(old) == count, (old, xml.count(old))
    return xml.replace(old, new)


def cell(width: int, text: str, align: str, bold: bool = False, header: bool = False) -> str:
    border = (
        '<w:tcBorders><w:bottom w:val="single" w:color="auto" w:sz="4" w:space="0"/></w:tcBorders>'
        if header
        else ""
    )
    base = ("<w:b/><w:bCs/>" if bold else "") + '<w:sz w:val="14"/><w:szCs w:val="14"/>'
    lines = text.split("\n")
    body = '<w:r><w:br w:type="textWrapping"/></w:r>'.join(runs(line, base) for line in lines)
    return (
        f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{border}<w:vAlign w:val="center"/></w:tcPr>'
        '<w:p><w:pPr><w:keepNext/><w:spacing w:before="10" w:after="10" w:line="200" w:lineRule="auto"/>'
        f'<w:ind w:firstLine="0"/><w:jc w:val="{align}"/></w:pPr>{body}</w:p></w:tc>'
    )


def row(widths: list[int], texts: list[str], header: bool = False) -> str:
    tr = (
        '<w:trPr><w:tblHeader/><w:jc w:val="center"/></w:trPr>'
        if header
        else ('<w:trPr><w:cantSplit/><w:jc w:val="center"/></w:trPr>')
    )
    cells = "".join(
        cell(w, t, "left" if i == 0 else "center", bold=header, header=header)
        for i, (w, t) in enumerate(zip(widths, texts, strict=True))
    )
    return f"<w:tr>{tr}{cells}</w:tr>"


def table(tbl_pr: str, widths: list[int], header: list[str], body: list[list[str]]) -> str:
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    rows = row(widths, header, header=True) + "".join(row(widths, r) for r in body)
    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{rows}</w:tbl>"


# ---------------------------------------------------------------- text edits
EDITS = [
    # Abstract (English)
    (
        "implicit ALS reaches 0.2175.",
        "implicit ALS reaches 0.2175 and EASE, added after the lock, 0.2167.",
    ),
    (
        "is equivalent to PureSVD in NDCG@10 within a pre-set 5% margin.",
        "is equivalent to PureSVD in NDCG@10 within a pre-set 5% margin, also with a margin taken from validation and, within 2%, on five further independent splits; on implicit ALS (post-lock) it lowers popularity by 24.92% but loses 4.35% of NDCG@10. On those splits ALS, EASE and M1 on ALS remain the three best models, while the lead of top-N neighbourhood scoring over PureSVD is not stable.",
    ),
    # Abstract (Vietnamese)
    (
        "implicit ALS đạt 0,2175. Phân tích",
        "implicit ALS đạt 0,2175, EASE (thêm sau khi khóa cấu hình) đạt 0,2167. Phân tích",
    ),
    (
        "và tương đương PureSVD về NDCG@10 trong biên 5% đặt trước.",
        "và tương đương PureSVD về NDCG@10 trong biên 5% đặt trước, kể cả với biên lấy từ tập xác thực và, trong biên 2%, trên năm phép chia độc lập khác; trên implicit ALS (sau khi khóa cấu hình), M1 giảm độ phổ biến 24,92% nhưng mất 4,35% NDCG@10. Trên năm phép chia đó, ALS, EASE và M1 trên ALS luôn là ba mô hình tốt nhất, còn lợi thế của mô hình láng giềng top-N so với PureSVD chưa ổn định.",
    ),
    # Contributions
    (
        "kèm phân tích cho thấy thứ hạng của mô hình láng giềng phụ thuộc cách tổng hợp điểm.",
        "kèm phân tích cho thấy thứ hạng của mô hình láng giềng phụ thuộc cách tổng hợp điểm, và kiểm tra lại thứ hạng trên năm phép chia dữ liệu độc lập.",
    ),
    (
        "được đánh giá bằng kiểm định tương đương và bằng một thước đo đa dạng độc lập với hàm lựa chọn.",
        "được đánh giá bằng kiểm định tương đương (kèm phân tích độ nhạy theo biên) và bằng một thước đo đa dạng độc lập với hàm lựa chọn, trên hai mô hình nền PureSVD và ALS.",
    ),
    # Related work: EASE
    (
        "Hu và cộng sự [6] đề xuất implicit ALS, tách mỗi quan sát thành sở thích và độ tin cậy.",
        "Hu và cộng sự [6] đề xuất implicit ALS, tách mỗi quan sát thành sở thích và độ tin cậy. EASE [32] học ma trận trọng số đối tượng–đối tượng có lời giải dạng đóng trên dữ liệu nhị phân.",
    ),
    # Related work: recent popularity-bias literature
    (
        "tái xếp hạng để tăng cơ hội cho đối tượng ít phổ biến. Trên Last.fm",
        "tái xếp hạng để tăng cơ hội cho đối tượng ít phổ biến. Tổng quan [N1] phân loại các cách giảm thiên lệch độ phổ biến theo giai đoạn can thiệp; các cách can thiệp khi huấn luyện gần đây gồm suy luận phản thực MACR [N2] và điều chỉnh nhân quả PDA [N3], còn [N4] đề xuất đánh giá theo mức chấp nhận độ phổ biến của từng người dùng. M1 thuộc nhóm hậu xử lý, không huấn luyện lại mô hình nền. Trên Last.fm",
    ),
    # Models: EASE
    (
        "Mọi mô hình chấm điểm toàn bộ danh mục huấn luyện sau khi loại lịch sử, không lấy mẫu âm.",
        "EASE [32] trên ma trận nhị phân được thêm sau khi tập kiểm thử đã mở; λ được chọn theo NDCG@10 xác thực trong {10; 50; 100; 200; 500; 1000; 2000} (λ = 50, NDCG@10 xác thực 0,1960). Mọi mô hình chấm điểm toàn bộ danh mục huấn luyện sau khi loại lịch sử, không lấy mẫu âm.",
    ),
    # TOST margin
    (
        "với δ bằng 5% NDCG@10 của mô hình nền theo quy tắc đã đặt ở Mục III-C.",
        "với δ bằng 5% NDCG@10 của mô hình nền, cũng là mức giảm tối đa của quy tắc chọn ở Mục III-C; δ ≈ 0,009 nhỏ hơn nửa độ rộng KTC 95% của NDCG@10 trung bình của chính PureSVD (0,0096). Vì δ này tính từ tập kiểm thử, chúng tôi báo cáo thêm biên tuyệt đối từ tập xác thực, δ_{val} = 5% NDCG@10 xác thực của mô hình nền, các mức 1–10% và biên nhỏ nhất còn cho tương đương.",
    ),
    # Machine paragraph
    (
        "khi chấm lại tập kiểm thử trên máy khác bằng các mô hình đã khóa, 24 chỉ số của tám mô hình khớp bảng chính thức với sai lệch dưới 10",
        "các thực nghiệm bổ sung chạy trên máy Intel Core i5-11300H, 16 GB RAM, Windows 11, cùng phiên bản thư viện, một luồng (sáu phép chia mất khoảng 35 phút). Khi chấm lại tập kiểm thử trên máy khác bằng các mô hình đã khóa, 24 chỉ số của tám mô hình khớp bảng chính thức với sai lệch dưới 10",
    ),
    # Test comparison: EASE
    (
        "PureSVD và M1 cho kết quả giống hệt ở ba hạt giống vì ARPACK hội tụ về cùng không gian con, nên việc chạy lại không phải là kiểm chứng độc lập.",
        "PureSVD và M1 cho kết quả giống hệt ở ba hạt giống vì ARPACK hội tụ về cùng không gian con, nên việc chạy lại không phải là kiểm chứng độc lập; Mục IV-F trình bày kiểm chứng trên các phép chia độc lập. EASE (sau khi khóa cấu hình) đạt 0,2167, cao hơn PureSVD 0,0340 (p Holm &lt; 10^{−10}) và không khác ALS có ý nghĩa (−0,0007, p Holm = 1,00; họ chín cặp của Mục IV-F).",
    ),
    # M1 TOST sensitivity
    (
        "nên M1 tương đương mô hình nền ở biên đã chọn.",
        "nên M1 tương đương mô hình nền ở biên đã chọn. Kết luận không đổi với biên tuyệt đối từ tập xác thực, δ_{val} = 0,05 × 0,1666 ≈ 0,0083; biên nhỏ nhất còn cho tương đương là 0,0036, khoảng 2,2% NDCG@10 xác thực của PureSVD. Trên năm phép chia mới, KTC 90% của chênh lệch nằm trong biên 2% ở cả năm phép chia, theo cả hai cách tính biên.",
    ),
    # Table III: post-lock group
    ("Phân tích sau khi khóa cấu hình (E7)", "Phân tích sau khi khóa cấu hình"),
    # Discussion
    (
        "phạt phổ biến khi tái xếp hạng giảm được ARP mà vẫn tương đương mô hình nền về NDCG@10, nhưng",
        "phạt phổ biến khi tái xếp hạng giảm được ARP mà vẫn tương đương PureSVD về NDCG@10 ở cả sáu phép chia (trên ALS, ARP giảm nhiều hơn nhưng NDCG@10 giảm khoảng 4%), nhưng",
    ),
    (
        "(i) Kết quả dựa trên một lần chia ngẫu nhiên với hạt giống 42; chênh lệch giữa mô hình láng giềng top-N và PureSVD nhỏ (khoảng 0,011) nên cần thêm lần chia để khẳng định thứ hạng.",
        "(i) Kết quả chính dựa trên phép chia với hạt giống 42; năm phép chia bổ sung dùng lại cấu hình đã khóa, không tinh chỉnh lại, và vẫn là phép chia ngẫu nhiên trên cùng bộ dữ liệu.",
    ),
    (
        "(v) M1 được tinh chỉnh trên PureSVD trong khi ALS là mô hình chính xác nhất đã đo.",
        "(v) M1 được thiết kế và đánh giá chính trên PureSVD; trên ALS, M1 chỉ được đánh giá sau khi khóa cấu hình và không giữ được NDCG@10 trong biên 5%.",
    ),
    # Conclusion
    (
        "implicit ALS đạt 0,2175, và mô hình láng giềng",
        "implicit ALS đạt 0,2175, EASE đạt 0,2167, và mô hình láng giềng",
    ),
    (
        "Mô-đun M1 giảm độ phổ biến trung bình 15,69% với NDCG@10 tương đương mô hình nền,",
        "Mô-đun M1 giảm độ phổ biến trung bình 15,69% với NDCG@10 tương đương mô hình nền, kết quả lặp lại trên năm phép chia độc lập, còn trên ALS M1 giảm ARP 24,92% nhưng mất 4,35% NDCG@10;",
    ),
    (
        "Hướng tiếp theo gồm lặp lại thực nghiệm trên nhiều lần chia, đánh giá M2 bằng kiểm định chéo theo người dùng, áp dụng M1 trên ALS, thay thành phần ItemCF của M2 bằng biến thể top-N, và dùng dữ liệu có dấu thời gian như LFM-2b [30] cùng các mô hình tối ưu trực tiếp cho xếp hạng như BPR [31] hoặc EASE [32].",
        "Hướng tiếp theo gồm tinh chỉnh lại cấu hình trên từng phép chia, đánh giá M2 bằng kiểm định chéo theo người dùng, điều chỉnh thành phần phạt phổ biến của M1 cho mô hình nền ALS, thay thành phần ItemCF của M2 bằng biến thể top-N, và dùng dữ liệu có dấu thời gian như LFM-2b [30] cùng mô hình tối ưu trực tiếp cho xếp hạng như BPR [31].",
    ),
]

DEMO_KEY = "Các mô hình đã khóa được đóng gói thành một gói"
DEMO_PARAGRAPH = (
    "Các mô hình đã khóa được đóng gói (mã băm SHA-256 cho từng tệp) và phục vụ qua FastAPI [29] với ba nhánh: "
    "người dùng có sẵn (PureSVD, M1 hoặc ALS), người dùng mới cung cấp 1–5 nghệ sĩ (M2) và hồ sơ rỗng (Popularity); "
    "giao diện viết bằng Next.js. Danh sách top-10 do API trả về trùng hoàn toàn cả thứ tự và điểm với đánh giá "
    "ngoại tuyến (1.877 người dùng với PureSVD, M1, ALS; 189 người với M2), thời gian phản hồi trung vị 3,78–11,46 ms "
    "trên Intel Core i5-11300H. Mã nguồn: https://github.com/trongnguyen1010/musicrec-collaborative-filtering."
)

REPEAT_PARAGRAPH = (
    "*Lặp lại trên nhiều phép chia.* Để kiểm tra độ ổn định của thứ hạng (phân tích sau khi khóa cấu hình), "
    "toàn bộ quy trình được chạy lại trên năm phép chia độc lập với hạt giống chia 1–5: mỗi phép chia học lại "
    "biểu diễn chỉ từ tập huấn luyện của nó và huấn luyện lại mọi mô hình với cấu hình đã khóa ở phép chia 42, "
    "không tinh chỉnh lại (SVD có độ lệch và ALS vẫn chọn vòng theo tập xác thực của phép chia đó), hạt giống "
    "mô hình là 42. Mỗi phép chia dùng một họ Holm gồm chín cặp. Chạy lại phép chia 42 bằng cùng mã cho đúng các giá trị NDCG@10 trong Bảng III."
)

M1_ALS_PARAGRAPH = (
    "*M1 trên ALS (sau khi khóa cấu hình).* Giữ nguyên lưới, quy tắc chọn và cách xác nhận trên hạt giống 43, 44, "
    "chỉ thay mô hình nền bằng ALS đã khóa, cấu hình được chọn vẫn là λ = 0,75, β = 0,5 (3 trên 6 cấu hình có cả hai "
    "thành phần thỏa ngưỡng giảm 5%). Trên tập kiểm thử, M1 giảm ARP của ALS từ 131,97 xuống 99,08 (24,92%) và tăng "
    "độ bao phủ từ 5,14% lên 6,65%, nhưng NDCG@10 giảm từ 0,2175 xuống 0,2080 (chênh lệch −0,0095, KTC 95% "
    "[−0,0131; −0,0060], p Holm &lt; 10^{−5}); KTC 90% [−0,0125; −0,0064] vượt biên 5% (±0,0109), nên không tương đương "
    "mô hình nền (chỉ tương đương ở biên 10%), dù vẫn cao hơn PureSVD 0,0252 (p Holm &lt; 10^{−9}). Biến thể chỉ phạt phổ "
    "biến (λ = 1, β = 0,5) giữ NDCG@10 0,2157 với ARP 110,94 nhưng nằm ngoài tập mà quy tắc chọn xét. Trên nền mạnh hơn, "
    "M1 giảm mạnh thiên lệch độ phổ biến với chi phí khoảng 4% NDCG@10."
)

SPLITS_PARAGRAPH = (
    "Bảng VII tóm tắt kết quả trên năm phép chia độc lập (Mục III-E). Thứ tự các mô hình gần như không đổi: ở cả "
    "sáu phép chia (tính cả phép chia 42), ALS và EASE luôn ở hai vị trí đầu, M1 trên ALS ở vị trí thứ ba, PureSVD "
    "luôn cao hơn Popularity có ý nghĩa (chênh lệch 0,1071–0,1188, r_{rb} ≥ 0,82) và ALS luôn cao hơn PureSVD "
    "(0,0290–0,0377); EASE không khác ALS có ý nghĩa ở phép chia nào. Lợi thế của mô hình láng giềng top-N so với "
    "PureSVD chưa ổn định: UserCF top-N và ItemCF top-N cao hơn PureSVD có ý nghĩa sau hiệu chỉnh Holm ở bốn và ba "
    "trên sáu phép chia. M1 trên PureSVD không khác PureSVD có ý nghĩa ở phép chia nào và giảm ARP 15,04–15,69%; "
    "M1 trên ALS thấp hơn ALS có ý nghĩa ở cả sáu phép chia và giảm ARP 24,92–25,64%."
)

NEW_REFERENCES = {
    "N1": "A. Klimashevskaia, D. Jannach, M. Elahi, and C. Trattner, “A survey on popularity bias in recommender systems,” *User Model. User-Adapt. Interact.*, 2024, doi: 10.1007/s11257-024-09406-0.",
    "N2": "T. Wei, F. Feng, J. Chen, Z. Wu, J. Yi, and X. He, “Model-agnostic counterfactual reasoning for eliminating popularity bias in recommender system,” in *Proc. 27th ACM SIGKDD Conf. Knowl. Discov. Data Min. (KDD)*, 2021, pp. 1791–1800, doi: 10.1145/3447548.3467289.",
    "N3": "Y. Zhang, F. Feng, X. He, T. Wei, C. Song, G. Ling, and Y. Zhang, “Causal intervention for leveraging popularity bias in recommendation,” in *Proc. 44th Int. ACM SIGIR Conf.*, 2021, pp. 11–20, doi: 10.1145/3404835.3462875.",
    "N4": "H. Abdollahpouri, M. Mansoury, R. Burke, B. Mobasher, and E. Malthouse, “User-centered evaluation of popularity bias in recommender systems,” in *Proc. 29th ACM Conf. User Modeling, Adaptation and Personalization (UMAP)*, 2021, pp. 119–129, doi: 10.1145/3450613.3456821.",
}

# Table III additions (tong_hop/bang_iii_bo_sung.csv); widths as Table III.
T3_WIDTHS = [1180, 560, 1300, 640, 680, 680]
T3_ROWS = [
    ["M1 trên ALS", "0,2270", "0,2080\n[0,1982; 0,2185]", "6,65", "99,08", "0,8500"],
    ["EASE", "0,2304", "0,2167\n[0,2068; 0,2265]", "7,06", "155,57", "0,8188"],
]

# Table VII (tong_hop/nhieu_lan_chia.csv): NDCG@10 split 42, mean ± sample SD over splits 1-5,
# mean coverage and ARP over splits 1-5, NDCG@10 rank range over the six splits.
T7_WIDTHS = [1120, 640, 1080, 640, 640, 920]
T7_HEADER = [
    "Mô hình",
    "Phép chia 42",
    "TB ± ĐLC\n(5 phép chia)",
    "Bao phủ\nTB (%)",
    "ARP TB",
    "Thứ hạng\n(6 phép chia)",
]
T7_ROWS = [
    ["Implicit ALS", "0,2175", "0,2158 ± 0,0040", "5,06", "131,81", "1–2"],
    ["EASE", "0,2167", "0,2153 ± 0,0025", "7,29", "156,64", "1–2"],
    ["M1 trên ALS", "0,2080", "0,2067 ± 0,0030", "6,67", "98,61", "3"],
    ["ItemCF top-N", "0,1940", "0,1918 ± 0,0031", "6,64", "184,64", "4–5"],
    ["UserCF top-N", "0,1937", "0,1915 ± 0,0030", "6,82", "170,59", "4–5"],
    ["PureSVD", "0,1828", "0,1819 ± 0,0047", "1,85", "173,59", "6–7"],
    ["M1 (PureSVD)", "0,1814", "0,1819 ± 0,0044", "3,01", "146,88", "6–7"],
    ["Popularity", "0,0688", "0,0671 ± 0,0018", "0,19", "350,22", "8"],
    ["SVD có độ lệch", "0,0626", "0,0616 ± 0,0035", "1,06", "319,78", "9"],
    ["UserCF", "0,0189", "0,0216 ± 0,0012", "12,01", "49,17", "10"],
    ["ItemCF", "0,0175", "0,0157 ± 0,0011", "24,15", "50,13", "11"],
    ["Random", "0,0006", "0,0005 ± 0,0003", "70,23", "4,54", "12"],
]
T7_NOTE = (
    "NDCG@10 trên tập kiểm thử. Cấu hình khóa ở phép chia 42, không tinh chỉnh lại; hạt giống chia 1–5, hạt giống mô hình 42; "
    "TB ± ĐLC mẫu trên năm phép chia mới; thứ hạng theo NDCG@10 trong sáu phép chia. EASE, M1 trên ALS và hai mô hình top-N là phân tích sau khi khóa cấu hình."
)


def renumber(xml: str) -> str:
    """Renumber citations by first appearance and reorder the reference list."""
    heading = xml.find(">Tài liệu tham khảo<")
    assert heading > 0
    body, tail = xml[:heading], xml[heading:]
    order: list[str] = []
    for key in re.findall(r"\[(\d+|N\d)\]", body):
        if key not in order:
            order.append(key)
    refs = re.findall(
        r'<w:p [^>]*><w:pPr><w:pStyle w:val="38"/><w:numPr>.*?</w:p>', tail, flags=re.S
    )
    assert len(refs) == 32, len(refs)
    template = refs[0][: refs[0].find("</w:pPr>") + len("</w:pPr>")]
    by_key = {str(i): ref for i, ref in enumerate(refs, 1)}
    for key, text in NEW_REFERENCES.items():
        by_key[key] = re.sub(r" w14:paraId=\"[^\"]+\"", "", template) + runs(text) + "</w:p>"
    assert set(order) == set(by_key), set(by_key) ^ set(order)
    mapping = {key: str(i) for i, key in enumerate(order, 1)}
    body = re.sub(r"\[(\d+|N\d)\]", lambda m: f"[{mapping[m.group(1)]}]", body)
    start = tail.find(refs[0])
    end = tail.find(refs[-1]) + len(refs[-1])
    assert tail[start:end].count('<w:pStyle w:val="38"/>') == 32
    tail = tail[:start] + "".join(by_key[k] for k in order) + tail[end:]
    print("citation order (old -> new):", mapping)
    return body + tail


def build(xml: str) -> str:
    for old, new in EDITS:
        xml = replace(xml, old, new)
    start, end = paragraph_of(xml, DEMO_KEY)
    xml = xml[:start] + para(DEMO_PARAGRAPH) + xml[end:]
    xml = insert_after(xml, "Để kết luận M1 giữ được độ chính xác", para(REPEAT_PARAGRAPH))
    xml = insert_after(xml, "Bảng V cho thấy mức tăng ILD theo người nghe", para(M1_ALS_PARAGRAPH))

    # Table III: two rows at the end of the post-lock group.
    t3 = xml.find(">Bảng III<")
    t3_end = xml.find("</w:tbl>", t3)
    xml = xml[:t3_end] + "".join(row(T3_WIDTHS, r) for r in T3_ROWS) + xml[t3_end:]

    # New subsection IV-F with Table VII, before "Hệ thống minh họa".
    tbl_pr = re.search(r"<w:tblPr>.*?</w:tblPr>", xml[t3:], flags=re.S)
    assert tbl_pr is not None
    caption = (
        '<w:p><w:pPr><w:pStyle w:val="42"/><w:keepNext/></w:pPr>' + runs("Bảng VII") + "</w:p>"
        '<w:p><w:pPr><w:pStyle w:val="42"/><w:keepNext/><w:spacing w:after="60"/></w:pPr>'
        + runs("NDCG@10 qua năm phép chia độc lập (K = 10)")
        + "</w:p>"
    )
    note = (
        '<w:p><w:pPr><w:pStyle w:val="41"/><w:spacing w:before="40" w:after="120"/></w:pPr>'
        + runs(T7_NOTE)
        + "</w:p>"
    )
    section = (
        para("Độ ổn định qua nhiều phép chia", style="3")
        + para(SPLITS_PARAGRAPH)
        + caption
        + table(
            tbl_pr.group(0).replace('w:w="5040"', f'w:w="{sum(T7_WIDTHS)}"'),
            T7_WIDTHS,
            T7_HEADER,
            T7_ROWS,
        )
        + note
    )
    xml = insert_before(xml, ">Hệ thống minh họa<", section)
    return renumber(xml)


def main() -> None:
    with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                data = build(data.decode("utf-8")).encode("utf-8")
            zout.writestr(item, data)
    print("written", DST)


if __name__ == "__main__":
    main()
