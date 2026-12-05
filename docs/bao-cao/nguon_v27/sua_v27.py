# ruff: noqa: E501
"""Report v27: apply the review of report v26 (04/12/2026) approved by the group.

Usage (from the repository root, after unzipping v26 into <unpacked>):
    python -X utf8 docs/bao-cao/nguon_v27/sua_v27.py <unpacked>

Changes (review file docs/bao-cao/ra_soat_v26_2026-12-04.md):
- scope of the PureSVD conclusion (six main comparison models), EASE "close to ALS, no
  significant difference" instead of "on par", aggregation effect worded as the joint effect
  of top-N aggregation and the reselected configuration (E7 also changed representation, L, γ);
- API description (user_id has priority, history is not merged), score returned by M1,
  type coercion of K in Table 5.3, Wilcoxon assumption, TOST name;
- numbers: CI upper bound of M1(ALS) − ALS is −0,0059 (raw −0.0059479), "sáu" → "bốn"
  in 3.5.3, four decimals for novelty (Table 4.6) and for 1.7, 3,78–11,46 ms in the abstract;
- EASE formula (4.2), (4.3) in 4.11.6 with λ_EASE, new symbol and abbreviation rows;
- wording: "train" → "tập huấn luyện", "script" → "tập lệnh", "kiểm chứng chéo";
- references to Figure 4.5, Code listing 5.1, Tables D.2–D.4; Random row in Table D.6;
  note on the tied ALS values in Table D.2; Table A.1 file names; Appendix C (uv run,
  E11–E13 commands).
Every number is read from the result files named in the review file.
"""

import copy
import sys
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nguon_v24"))
from thu_vien_v24 import (  # noqa: E402
    NS,
    XML_SPACE,
    fill,
    first_rpr,
    math_inline,
    new_para,
    preplace,
    q,
    set_text,
    strip_ids,
    text,
    visible,
)

M = NS["m"]
doc_path = Path(sys.argv[1]) / "word/document.xml"
tree = etree.parse(str(doc_path))
body = tree.getroot().find("w:body", NS)


def is_list_entry(e):
    return any("HYPERLINK" in (t.text or "") for t in e.iter(q("instrText")))


def all_paras():
    return [p for p in body.iter(q("p")) if not is_list_entry(p)]


def find_child(start):
    hits = [e for e in body if text(e).startswith(start) and not is_list_entry(e)]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


def para_with(sub):
    hits = [p for p in all_paras() if sub in visible(p)]
    assert len(hits) == 1, (sub[:60], len(hits))
    return hits[0]


def rep(old, new, count=1):
    """Replace old by new wherever it occurs (body text and tables); assert the total count."""
    hits = sum(preplace(p, old, new) for p in all_paras())
    assert hits == count, (old[:70], hits)


def has_math(p):
    return p.find(".//m:oMath", NS) is not None


def append(p, markup):
    """Append runs built from markup (** bold, ⟦⟧ maths, _{} subscript) to p."""
    tmp = fill(etree.Element(q("p")), markup, first_rpr(p))
    for c in list(tmp):
        p.append(c)


def table_after(caption_start):
    cap = find_child(caption_start)
    nxt = cap.getnext()
    while nxt is not None and nxt.tag != q("tbl"):
        nxt = nxt.getnext()
    assert nxt is not None, caption_start
    return nxt


def row_with(tbl, start):
    hits = [r for r in tbl.findall("w:tr", NS) if text(r).startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


def set_cells(row, values):
    cells = row.findall("w:tc", NS)
    assert len(cells) == len(values), (len(cells), values)
    for tc, v in zip(cells, values, strict=True):
        ps = tc.findall("w:p", NS)
        for extra in ps[1:]:
            tc.remove(extra)
        set_text(ps[0], v)


def subscript_token(base, sub):
    """Turn literal 'base_sub' in plain text runs into base + subscript run (outside maths)."""
    token = f"{base}_{sub}"
    n = 0
    for t in list(body.iter(q("t"))):
        if any(a.tag == q("oMath", M) for a in t.iterancestors()):
            continue
        while t.text and token in t.text:
            r = t.getparent()
            before, after = t.text.split(token, 1)
            t.text = before + base
            t.set(XML_SPACE, "preserve")
            sub_r = copy.deepcopy(r)
            for x in sub_r.findall("w:t", NS)[1:]:
                sub_r.remove(x)
            rpr = sub_r.find("w:rPr", NS)
            if rpr is None:
                rpr = etree.SubElement(sub_r, q("rPr"))
                sub_r.insert(0, rpr)
            va = rpr.find("w:vertAlign", NS)
            if va is None:
                va = etree.SubElement(rpr, q("vertAlign"))
            va.set(q("val"), "subscript")
            sub_r.find("w:t", NS).text = sub
            after_r = copy.deepcopy(r)
            for x in after_r.findall("w:t", NS)[1:]:
                after_r.remove(x)
            at = after_r.find("w:t", NS)
            at.text = after
            at.set(XML_SPACE, "preserve")
            r.addnext(sub_r)
            sub_r.addnext(after_r)
            n += 1
            t = at
    return n


# ============================================================ 1. scope of PureSVD and EASE
# Abstract (vi, en)
rep(
    "Phân tích bổ sung cho thấy chất lượng mô hình láng giềng phụ thuộc chủ yếu vào cách tổng hợp điểm: với cách tổng hợp top-N, UserCF và ItemCF đạt",
    "Phân tích bổ sung cho thấy chất lượng mô hình láng giềng phụ thuộc mạnh vào cách tổng hợp điểm và cấu hình đi kèm: với cách tổng hợp top-N cùng biểu diễn và cấu hình được chọn lại, UserCF và ItemCF đạt",
)
rep(
    "còn EASE đạt 0,2167, ngang ALS.",
    "còn EASE đạt 0,2167, gần ALS và chưa khác ALS có ý nghĩa thống kê.",
)
rep("thời gian phản hồi trung vị 3,8–11,5 ms", "thời gian phản hồi trung vị 3,78–11,46 ms")
rep(
    "neighbourhood models depended mainly on score aggregation: with top-N aggregation, user-based",
    "neighbourhood models depended strongly on score aggregation and the accompanying configuration: with top-N aggregation and a reselected representation and configuration, user-based",
)
rep(
    "and EASE reached 0.2167, on par with ALS.",
    "and EASE reached 0.2167, close to ALS with no statistically significant difference.",
)
rep("median response times of 3.8–11.5 ms", "median response times of 3.78–11.46 ms")

# 1.7 (P399): aggregation wording and four decimals (test/metrics.csv: 0.018850, 0.017502;
# bo_sung_2/e7/metrics.csv: 0.193668, 0.193973)
rep(
    "cách tổng hợp điểm quyết định chất lượng của mô hình láng giềng nhiều hơn bản thân họ mô hình: cùng UserCF và ItemCF, NDCG@10 tăng từ khoảng 0,018 (trung bình có trọng số) lên khoảng 0,194 (tổng độ tương đồng kiểu top-N)",
    "cách tổng hợp top-N, cùng biểu diễn và cấu hình được chọn lại, cải thiện rõ rệt chất lượng của mô hình láng giềng: NDCG@10 của UserCF và ItemCF tăng từ 0,0189 và 0,0175 (trung bình có trọng số) lên 0,1937 và 0,1940 (tổng độ tương đồng kiểu top-N)",
)

# 4.5 (P783): E7 changed more than the aggregation
rep(
    "Cách tổng hợp điểm là nguyên nhân chính: công thức",
    "Cách tổng hợp điểm là một nguyên nhân quan trọng: công thức",
)
rep(
    "trên một lần chia, phù hợp với giả thuyết này.",
    "trên một lần chia, phù hợp với giả thuyết này. Tuy vậy, E7 đồng thời chọn lại biểu diễn đầu vào (log-count), số láng giềng và hệ số co rút, nên mức tăng này là tác động chung của cách tổng hợp top-N cùng cấu hình được chọn; muốn tách riêng tác động của cách tổng hợp cần một đối chứng giữ nguyên các yếu tố còn lại.",
)

# 4.12 (P894, P897)
rep(
    "Trong các mô hình đã khóa trước khi mở tập kiểm thử, PureSVD nhị phân tốt nhất",
    "Trong sáu mô hình đối sánh chính, PureSVD nhị phân tốt nhất",
)
rep(
    "ALS luôn cao hơn PureSVD có ý nghĩa và EASE không khác ALS,",
    "ALS luôn cao hơn PureSVD có ý nghĩa và EASE chưa khác ALS có ý nghĩa thống kê,",
)
rep(
    "Điểm rút ra chung là với phản hồi ngầm, cách biểu diễn đầu vào và cách tổng hợp điểm ảnh hưởng tới chất lượng xếp hạng nhiều hơn việc chọn họ mô hình.",
    "Điểm rút ra chung là với phản hồi ngầm, cách biểu diễn đầu vào và cách tổng hợp điểm có ảnh hưởng lớn tới chất lượng xếp hạng, nên cần được chọn cẩn thận như việc chọn họ mô hình.",
)
rep(
    "Thứ nhất, đây là mô hình tốt nhất trong các mô hình đã khóa trước khi mở tập kiểm thử.",
    "Thứ nhất, đây là mô hình tốt nhất trong sáu mô hình đối sánh chính.",
)
# 4.13 (P899)
rep(
    "và EASE đạt NDCG@10 ngang ALS.",
    "và EASE đạt NDCG@10 gần ALS, chưa khác ALS có ý nghĩa thống kê.",
)
# 6.2 (P1012) and Table 6.2
rep(
    "Trong các mô hình đã khóa, PureSVD nhị phân tốt nhất và là mô hình cá nhân hóa duy nhất vượt Popularity; với",
    "Trong sáu mô hình đối sánh chính, PureSVD nhị phân tốt nhất và là mô hình cá nhân hóa duy nhất vượt Popularity; với",
)
rep(
    "implicit ALS đạt NDCG@10 cao nhất (0,2175), ngang EASE (0,2167);",
    "implicit ALS đạt NDCG@10 cao nhất (0,2175), gần EASE (0,2167) và chưa khác EASE có ý nghĩa thống kê;",
)
rep(
    "Trong các mô hình đã khóa, PureSVD nhị phân (k = 16) tốt nhất",
    "Trong sáu mô hình đối sánh chính, PureSVD nhị phân (k = 16) tốt nhất",
)
rep("0,2175, ngang EASE (0,2167).", "0,2175, gần EASE (0,2167), chưa khác có ý nghĩa thống kê.")

# ============================================================ 2-3. system description (3.2)
p = para_with("Nếu có cả hai, hệ thống hợp nhất theo quy tắc đã xác định")
assert not has_math(p)
set_text(
    p,
    "Khi nhận yêu cầu, hệ thống tra lịch sử từ mã người dùng nếu yêu cầu có mã người dùng, hoặc dùng lịch sử được cung cấp trực tiếp nếu không có mã. Khi yêu cầu có cả hai, mã người dùng được ưu tiên và lịch sử gửi kèm không được dùng; hai nguồn lịch sử không được hợp nhất. Nghệ sĩ ngoài danh mục được ghi nhận và xử lý theo cùng một chính sách.",
)
p = para_with("nhóm lưu riêng điểm nền và điểm sau tái xếp hạng")
assert not has_math(p)
set_text(
    p,
    "M1 phân biệt ba đại lượng: điểm của mô hình nền, giá trị hàm lựa chọn ⟦ψ_i⟧ tại từng bước (Thuật toán 3.1) và thứ hạng cuối. Giá trị hàm lựa chọn chỉ dùng bên trong để chọn nghệ sĩ ở từng bước; điểm mà M1 trả về cho mỗi nghệ sĩ là điểm của mô hình nền, nên điểm trả về có thể không giảm dần theo thứ hạng. Giao diện chủ yếu hiển thị thứ tự và lý do gợi ý.",
)

# ============================================================ numbers
# 3.5.3 thresholds (transform.json: 6.392317…, 7.562242…, 8.491853…, 9.579316…)
rep("và 9,5793 khi làm tròn sáu chữ số thập phân.", "và 9,5793 khi làm tròn bốn chữ số thập phân.")
rep("Số cặp train ở mức 1 đến 5", "Số cặp của tập huấn luyện ở mức 1 đến 5")
# M1 on ALS, CI95 upper bound (phan_bien_ssrc/m1_als/test_statistics.json: -0.0059478646)
rep("[−0,0131; −0,0060]", "[−0,0131; −0,0059]")

# Table 4.6, novelty to four decimals (test/metrics.csv, seed 42, K = 10)
t46 = table_after("Bảng 4.6 Các chỉ số bổ sung")
for old, new in [
    ("14,823", "14,8226"),
    ("8,023", "8,0231"),
    ("12,212", "12,2121"),
    ("12,545", "12,5448"),
    ("8,193", "8,1925"),
    ("9,230", "9,2299"),
    ("9,527", "9,5273"),
    ("9,846", "9,8457"),
]:
    hits = sum(preplace(c, old, new) for c in t46.iter(q("p")))
    assert hits == 1, (old, hits)

# Rounding convention for ARP, r_rb and correlation coefficients (4.1.2)
p = para_with("Tham số mô hình như η và λreg được ghi đúng giá trị đã cấu hình.")
append(
    p,
    " ARP, có đơn vị là số người nghe, được ghi hai chữ số thập phân; cỡ hiệu ứng ⟦r_rb⟧ và hệ số tương quan được ghi ba chữ số thập phân. Giá trị trung bình kèm dấu ± là trung bình và độ lệch chuẩn mẫu.",
)

# ============================================================ 4.11.6 EASE formula
p888 = para_with("EASE [30] học một ma trận trọng số giữa các nghệ sĩ có đường chéo bằng 0")
assert not has_math(p888)
rest = visible(p888).split("λ = 50 cho NDCG@10 xác thực cao nhất", 1)[1]
eq_tpl = [
    e
    for e in body
    if e.tag == q("p") and "(4.1)" in visible(e) and has_math(e) and len(visible(e)) < 20
]
assert len(eq_tpl) == 1
eq_tpl = eq_tpl[0]


def equation(expr, number):
    e = strip_ids(copy.deepcopy(eq_tpl))
    old = e.find("m:oMath", NS)
    old.addprevious(math_inline(expr))
    e.remove(old)
    assert preplace(e, "(4.1)", number) == 1
    return e


intro = set_text(
    p888,
    "EASE [30] là mô hình tuyến tính giữa các nghệ sĩ. Gọi X là ma trận người dùng × nghệ sĩ của tập huấn luyện theo biểu diễn nhị phân, với ⟦x_ui⟧ = 1 khi người dùng u đã nghe nghệ sĩ i và bằng 0 trong trường hợp còn lại. EASE tìm ma trận trọng số B giữa các nghệ sĩ theo bài toán (4.2) và có lời giải dạng đóng (4.3):",
)
eq2 = equation("B̂=argmin_(B)‖X−XB‖_F^2+λ_EASE‖B‖_F^2, diag(B)=0", "(4.2)")
eq3 = equation("G=(X^(T)X+λ_EASE I)^(−1), B̂_ij=−G_ij/G_jj (i≠j), B̂_jj=0", "(4.3)")
after = new_para(
    p888,
    "Trong công thức (4.2), ‖·‖_{F} là chuẩn Frobenius và ⟦λ_EASE⟧ là hệ số điều chuẩn của EASE; ràng buộc đường chéo bằng 0 ngăn mô hình dùng chính nghệ sĩ i để dự đoán i. Trong công thức (4.3), G là nghịch đảo của ma trận đồng xuất hiện ⟦X^(T)X⟧ sau khi cộng ⟦λ_EASE⟧ vào đường chéo. Điểm xếp hạng của người dùng u cho nghệ sĩ i là ⟦s_ui=∑_(j∈H_u)B̂_ji⟧, tức tổng trọng số từ các nghệ sĩ người dùng đã nghe. Nhóm cài đặt EASE trên ma trận nhị phân, nghịch đảo bằng phân tích Cholesky, và chọn ⟦λ_EASE⟧ theo NDCG@10 xác thực trong {10; 50; 100; 200; 500; 1000; 2000}. ⟦λ_EASE⟧ = 50 cho NDCG@10 xác thực cao nhất"
    + rest,
)
p888.addnext(eq2)
eq2.addnext(eq3)
eq3.addnext(after)
rep("EASE dùng λ = 50 (mục 4.11.6)", "EASE dùng λ_EASE = 50 (mục 4.11.6)")

# symbol table: new row for EASE (after the x_ui row)
sym = table_after("DANH MỤC KÝ HIỆU")
xrow = row_with(sym, "xui")
new_row = strip_ids(copy.deepcopy(xrow))
xrow.addnext(new_row)
set_cells(
    new_row,
    [
        "⟦X, B, G, λ_EASE⟧",
        "Ma trận nhị phân người dùng × nghệ sĩ, ma trận trọng số giữa các nghệ sĩ, nghịch đảo ma trận đồng xuất hiện có điều chuẩn và hệ số điều chuẩn của EASE, theo (4.2), (4.3).",
    ],
)

# abbreviations: TOST name and four new rows
abbr = table_after("DANH MỤC TỪ VIẾT TẮT")
assert (
    sum(
        preplace(
            c, "Kiểm định tương đương hai phía", "Hai kiểm định một phía (kiểm định tương đương)"
        )
        for c in abbr.iter(q("p"))
    )
    == 1
)
for after_start, row in [
    ("ARP", ["BPR", "Bayesian Personalized Ranking", "Xếp hạng cá nhân hóa theo Bayes"]),
    (
        "EDA",
        [
            "EASE",
            "Embarrassingly Shallow Autoencoder",
            "Mô hình tuyến tính giữa các đối tượng, có lời giải dạng đóng",
        ],
    ),
    (
        "ILD",
        [
            "MACR",
            "Model-Agnostic Counterfactual Reasoning",
            "Suy luận phản thực không phụ thuộc mô hình",
        ],
    ),
    (
        "NDCG",
        [
            "PDA",
            "Popularity-bias Deconfounding and Adjusting",
            "Khử nhiễu và điều chỉnh thiên lệch độ phổ biến",
        ],
    ),
]:
    ref = row_with(abbr, after_start)
    r = strip_ids(copy.deepcopy(ref))
    ref.addnext(r)
    set_cells(r, row)
# CF and MF rows: Vietnamese cell was centred, unlike every other row
for start in ("CF", "MF"):
    cell = row_with(abbr, start).findall("w:tc", NS)[2]
    for jc in cell.iter(q("jc")):
        jc.set(q("val"), "left")
rep(
    "cần kiểm định tương đương hai phía (two one-sided tests, TOST)",
    "cần kiểm định tương đương bằng hai kiểm định một phía (two one-sided tests, TOST)",
)

# ============================================================ wording
rep(
    "Các ứng viên bằng điểm giữ thứ tự ánh xạ nghệ sĩ từ train,",
    "Các ứng viên bằng điểm giữ thứ tự ánh xạ nghệ sĩ từ tập huấn luyện,",
)
rep(
    "Độ mới dùng đúng phân bố số người nghe train đã cộng một",
    "Độ mới dùng đúng phân bố số người nghe trên tập huấn luyện đã cộng một",
)
rep(
    "véc-tơ tương tác nhị phân của nghệ sĩ trên train cho mọi mô hình.",
    "véc-tơ tương tác nhị phân của nghệ sĩ trên tập huấn luyện cho mọi mô hình.",
)
rep(
    "Số người nghe và véc-tơ dùng đo chỉ lấy từ train;",
    "Số người nghe và véc-tơ dùng đo chỉ lấy từ tập huấn luyện;",
)
rep(
    "bốn người dùng với lịch sử train lần lượt là",
    "bốn người dùng với lịch sử huấn luyện lần lượt là",
)
rep("Tổng số đếm người nghe train là 8;", "Tổng số đếm người nghe trên tập huấn luyện là 8;")
rep("dùng các script report_ch4_extras.py", "dùng các tập lệnh report_ch4_extras.py")
rep("dùng script run_h1.py", "dùng tập lệnh run_h1.py")
rep("Kiểm định chéo 5 phần", "Kiểm chứng chéo 5 phần")
rep("cần kiểm định chéo theo người dùng", "cần kiểm chứng chéo theo người dùng")
rep("bằng kiểm định chéo theo người dùng", "bằng kiểm chứng chéo theo người dùng")
rep("k = 16, ARPACK, tolerance 1e-10.", "k = 16, ARPACK, dung sai 10⁻¹⁰.")

# P420: proxy score is the input of three models only (Table 3.5)
rep(
    "Khóa luận sử dụng điểm đại diện trên thang 1–5 được quy đổi từ lượt nghe. Điểm này không phải",
    "Điểm đại diện trên thang 1–5, quy đổi từ lượt nghe, là đầu vào của UserCF, ItemCF và SVD có độ lệch; PureSVD dùng ma trận nhị phân và implicit ALS dùng độ tin cậy tính từ lượt nghe (Bảng 3.5). Điểm đại diện không phải",
)

# P520: ℐeval (the inline maths had a Latin I)
p520 = para_with("là danh mục nghệ sĩ đủ điều kiện, dùng chung làm mẫu số cho mọi mô hình")
hits = [t for t in p520.iter(q("t", M)) if t.text == "I"]
assert len(hits) == 1
hits[0].text = "ℐ"

# P534: Wilcoxon assumption
rep(
    "Khóa luận dùng kiểm định hạng có dấu Wilcoxon [11], một kiểm định phi tham số cho dữ liệu cặp.",
    "Khóa luận dùng kiểm định hạng có dấu Wilcoxon [11], một kiểm định phi tham số cho dữ liệu cặp. Kiểm định này không cần giả định phân phối chuẩn nhưng vẫn có giả định: các cặp độc lập giữa người dùng, và dưới H0 phân phối của chênh lệch đối xứng quanh 0. Khi phân phối chênh lệch lệch mạnh, bác bỏ H0 không đồng nghĩa với kết luận về chênh lệch trung bình, nên khóa luận đọc giá trị p cùng khoảng tin cậy bootstrap của chênh lệch trung bình và cỡ hiệu ứng.",
)

# P739: extra metrics are computed at three K, reported at K = 10
rep(
    "Các chỉ số bổ sung gồm độ bao phủ, hệ số Gini, độ phổ biến trung bình (ARP), độ mới và độ đa dạng trong danh sách (ILD) được tính tại K = 10.",
    "Các chỉ số bổ sung gồm độ bao phủ, hệ số Gini, độ phổ biến trung bình (ARP), độ mới và độ đa dạng trong danh sách (ILD) được tính tại cả ba giá trị K nhưng chỉ báo cáo tại K = 10.",
)

# P834: claim matched to the evidence
rep(
    "Trong các thành phần, nội dung thẻ đóng góp nhiều nhất khi hồ sơ dài hơn: M2 hơn phương án chỉ dùng nội dung ở N = 1 có ý nghĩa (p sau Holm < 0,001), còn thành phần ItemCF yếu dần khi N tăng.",
    "Trong các thành phần, phương án chỉ dùng nội dung thẻ tăng đều theo N còn phương án chỉ dùng ItemCF yếu dần khi N tăng; ở N = 1, M2 cao hơn phương án chỉ dùng nội dung có ý nghĩa (p sau Holm < 0,001), tức khi hồ sơ chỉ có một nghệ sĩ thì nội dung thẻ một mình chưa đủ.",
)

# P785: meaning of ± (first use in Chapter 4)
rep(
    "NDCG@10 trên tập kiểm thử của SVD có độ lệch là 0,0635 ± 0,0008.",
    "NDCG@10 trên tập kiểm thử của SVD có độ lệch là 0,0635 ± 0,0008 (trung bình ± độ lệch chuẩn mẫu qua ba hạt giống; các giá trị ± khác trong chương theo cùng quy ước).",
)

# λ_ALS and n_min as subscripts (symbol table: λALS, nmin)
assert subscript_token("λ", "ALS") == 1
assert subscript_token("λ", "EASE") >= 1
n_nmin = subscript_token("n", "min")
assert n_nmin >= 5, n_nmin

# P879: split 42 with the validation margin
rep(
    "biên nhỏ nhất còn cho tương đương qua sáu phép chia là 0,0022–0,0036.",
    "biên nhỏ nhất còn cho tương đương qua sáu phép chia là 0,0022–0,0036. Riêng phép chia 42, biên 2% lấy từ tập xác thực (±0,0033) không cho tương đương vì khoảng tin cậy 90% là [−0,0036; 0,0009]; biên 2% lấy từ tập kiểm thử (±0,0037) thì cho tương đương.",
)

# P1001: measurement dates belong to the technical record (docs/results/chuong_5)
rep("sau 20 lượt khởi động, đo ngày 07/11/2026; Bảng 5.7", "sau 20 lượt khởi động; Bảng 5.7")
rep(
    "mã người dùng xoay vòng trong 200 người, đo ngày 10–11/11/2026.",
    "mã người dùng xoay vòng trong 200 người.",
)
rep(
    "bằng cùng tập lệnh với Bảng 5.6 (27/10/2026, 50 lần lặp)",
    "bằng cùng tập lệnh với Bảng 5.6 (50 lần lặp)",
)

# ============================================================ API, Table 5.3 / 5.4
rep(
    "K không phải số nguyên, nhỏ hơn 1 hoặc lớn hơn 100",
    "K không chuyển được thành số nguyên (ví dụ “abc” hoặc 10,5), nhỏ hơn 1 hoặc lớn hơn 100",
)
append(
    para_with("Bảng 5.3 liệt kê các trường hợp đầu vào không hợp lệ hoặc đặc biệt"),
    " Lược đồ dùng chế độ chuyển kiểu mặc định của Pydantic, nên giá trị chuyển được thành số nguyên như chuỗi “10”, số 10,0 hoặc giá trị logic true (thành 1) vẫn được nhận cho K.",
)
rep("K = 0, K = −1, K không phải số, K = 101", "K = 0, K = −1, K là chuỗi “abc”, K = 101")

# ============================================================ references to tables/figures
rep(
    "Bảng 4.3 tóm tắt không gian tìm kiếm, số cấu hình đã chạy và cấu hình được chọn.",
    "Bảng 4.3 tóm tắt không gian tìm kiếm, số cấu hình đã chạy và cấu hình được chọn; kết quả của từng cấu hình ở Bảng D.2.",
)
rep(
    "cấu hình được chọn là λ = 0,75 và β = 0,5. 10 trên 12 điểm của lưới nằm trong ngưỡng giảm 5%.",
    "cấu hình được chọn là λ = 0,75 và β = 0,5. 10 trên 12 điểm của lưới nằm trong ngưỡng giảm 5% (toàn bộ lưới ở Bảng D.3).",
)
rep(
    "phần dự phòng chủ yếu dựa vào nội dung thẻ (Bảng 3.6).",
    "phần dự phòng chủ yếu dựa vào nội dung thẻ (Bảng 3.6; toàn bộ lưới ở Bảng D.4).",
)
append(
    para_with("Ở Bảng 4.12, Popularity có cùng NDCG@10 0,0565 ở N = 0 và N = 1."),
    " Hình 4.5 trình bày NDCG@10 theo N của M2 và các phương án thành phần.",
)
append(
    para_with("Ví dụ sau là một lần gọi thật: người dùng mới chọn ba nghệ sĩ"),
    " Đoạn mã 5.1 trình bày yêu cầu và phản hồi.",
)

# Table D.2: tied ALS values (docs/results/chuong_4/tuning_implicit_als.csv)
d2 = table_after("Bảng D.2 NDCG@10 và Recall@10")
note_tpl = find_child("N@K là NDCG@K; giá trị làm tròn bốn chữ số")
d2.addnext(
    new_para(
        note_tpl,
        "Thứ tự dòng theo thứ tự chạy trong lưới. Hai cấu hình ALS 32 nhân tố, a_conf 1 với reg 0,1 và reg 0,01 cùng ghi 0,1974 do làm tròn; giá trị gốc là 0,197433 và 0,197368, nên cấu hình reg 0,1 được chọn.",
    )
)

# Table D.6: Random row (bo_sung_2/e_c/nhom_lich_su_ci.csv)
d6 = table_after("Bảng D.6 NDCG@10 trên tập kiểm thử theo độ dài lịch sử")
pop = row_with(d6, "Popularity")
rnd = strip_ids(copy.deepcopy(pop))
pop.addprevious(rnd)
set_cells(rnd, ["Random", "0,0000", "[0,0000; 0,0000]", "0,0006", "[0,0002; 0,0011]"])

# Table A.1: actual file names of a run directory
a1 = table_after("Bảng A.1 Bộ tệp của một lần thực nghiệm")
for start, values in [
    (
        "config.json",
        [
            "metrics.json",
            "Cấu hình, hạt giống, lệnh chạy, commit, trạng thái Git, phiên bản thư viện và mã băm đầu vào, đầu ra.",
        ],
    ),
    (
        "data_manifest.json",
        [
            "experiment.json",
            "Thiết kế thực nghiệm: lưới tham số, quy tắc chọn và hạt giống xác nhận.",
        ],
    ),
    (
        "split_manifest.json",
        ["user_split_counts.csv", "Số tương tác của từng người dùng ở mỗi tập."],
    ),
    ("id_maps.json", ["id_mappings.json", "Ánh xạ mã gốc sang chỉ số nội bộ."]),
    (
        "run_log.json",
        ["lock.json", "Cấu hình đã khóa và mã băm mô hình, ghi trước khi mở tập kiểm thử."],
    ),
]:
    set_cells(row_with(a1, start), values)

# ============================================================ Appendix C
code_tpl = find_child("python -B scripts/run_chuong_3.py")
text_tpl = find_child("Các bước được chạy lần lượt; mỗi lệnh ghi một thư mục kết quả mới")
last_install = find_child("# Giải nén vào data/raw/hetrec2011/")
last_install.addnext(
    new_para(
        text_tpl,
        "Sau khi cài bằng uv, các lệnh python và uvicorn ở mục C.3, C.4 được chạy qua uv run (ví dụ uv run python -B scripts/run_chuong_3.py …) hoặc sau khi kích hoạt môi trường bằng .venv\\Scripts\\activate trên Windows, source .venv/bin/activate trên Linux và macOS, để không gọi nhầm Python ngoài môi trường dự án.",
    )
)
p1119 = find_child("Trên máy đám mây ở mục 4.1.1, bốn bước làm sạch")
cmds = [
    "python -X utf8 scripts/run_phan_bien_ssrc.py m1-als --name m1_als_20261130",
    "python -X utf8 scripts/run_phan_bien_ssrc.py ease-validation --name ease_20261130",
    "python -X utf8 scripts/run_phan_bien_ssrc.py splits --name splits_20261130 --split-seeds 42 1 2 3 4 5 \\",
    "    --m1-run outputs/phan_bien_ssrc/m1_als_20261130 --ease-run outputs/phan_bien_ssrc/ease_20261130",
    "python -X utf8 scripts/run_phan_bien_ssrc.py tost --name tost_20261130 \\",
    "    --m1-run outputs/phan_bien_ssrc/m1_als_20261130 --splits-run outputs/phan_bien_ssrc/splits_20261130",
    "python -X utf8 scripts/tong_hop_phan_bien_ssrc.py",
]
lead = new_para(
    text_tpl,
    "E12 (M1 trên implicit ALS), E13 (EASE), E11 (sáu phép chia) và phân tích độ nhạy biên tương đương ở mục 4.7 được chạy lại bằng các lệnh dưới đây, theo thứ tự; kết quả nằm trong outputs/phan_bien_ssrc/ và bảng tổng hợp trong outputs/phan_bien_ssrc/tong_hop/. Trên máy cá nhân, E12 mất khoảng 135 giây, sáu phép chia khoảng 35 phút. Lệnh và thời gian từng bước được ghi trong docs/results/phan_bien_ssrc.md.",
)
p1119.addnext(lead)
prev = lead
for c in cmds:
    e = new_para(code_tpl, c)
    prev.addnext(e)
    prev = e

tree.write(str(doc_path), xml_declaration=True, encoding="UTF-8", standalone=True)
print("v27 edits applied")
