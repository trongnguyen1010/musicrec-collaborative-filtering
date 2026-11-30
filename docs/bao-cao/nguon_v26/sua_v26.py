# ruff: noqa: E501
"""Report v26: bring report v25 in line with SSRC paper v4 (reviewer B, 30/11/2026).

Usage (from the repository root, after unzipping v25 into <unpacked>):
    python -X utf8 docs/bao-cao/nguon_v26/sua_v26.py <unpacked>

Adds three post-lock analyses to section 4.11 (E11 five independent splits, E12 M1 on
implicit ALS, E13 EASE) with Tables 4.20-4.22, the TOST margin discussion in 4.7, four
recent references on popularity bias and EASE in 2.7, and updates the abstract, 1.7, 4.1,
4.3, 4.9, 4.12, 4.13 and Chapter 6. Citations are renumbered by first appearance (IEEE) and
the reference list is reordered. Every new number is read from
docs/results/phan_bien_ssrc/ (see docs/results/phan_bien_ssrc.md) or copied from it.
"""

import copy
import csv
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nguon_v24"))
from thu_vien_v24 import NS, new_para, preplace, q, set_text, strip_ids, text  # noqa: E402

RESULTS = ROOT / "docs/results/phan_bien_ssrc"

doc_path = Path(sys.argv[1]) / "word/document.xml"
tree = etree.parse(str(doc_path))
body = tree.getroot().find("w:body", NS)


def is_list_entry(e):
    """Entries of the table of contents and lists of figures/tables (HYPERLINK to _Toc)."""
    return any("HYPERLINK" in (t.text or "") for t in e.iter(q("instrText")))


def find_child(start):
    hits = [e for e in body if text(e).startswith(start) and not is_list_entry(e)]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


def rep(start, old, new, count=1):
    p = find_child(start)
    n = preplace(p, old, new)
    assert n == count, (start[:40], old[:60], n)


def rep_in(element, old, new):
    hits = sum(preplace(p, old, new) for p in element.iter(q("p")))
    assert hits == 1, (old[:60], hits)


def f4(value):
    v = Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return f"{v:.4f}".replace(".", ",").replace("-", "−")


def f2(value):
    v = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{v:.2f}".replace(".", ",").replace("-", "−")


def f3(value):
    v = Decimal(str(value)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return f"{v:.3f}".replace(".", ",").replace("-", "−")


def read(name):
    with (RESULTS / name).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


# ---------------------------------------------------------------- templates
PARA = find_child("Cả hai mô hình top-N cao hơn Popularity với cỡ hiệu ứng lớn")
NOTE = find_child("Họ E7 gồm bốn cặp")
HEAD4 = find_child("4.11.3 Given-N với tập đích (3.14) (E10)")
CAP = find_child("Bảng 4.17 Kiểm định NDCG@10 của mô hình láng giềng top-N")
TBL = CAP.getnext()
assert TBL.tag == q("tbl")


def para(s, tpl=PARA):
    return new_para(tpl, s)


def caption(title):
    c = strip_ids(copy.deepcopy(CAP))
    assert (
        preplace(
            c, " Kiểm định NDCG@10 của mô hình láng giềng top-N trên tập kiểm thử", " " + title
        )
        == 1
    )
    return c


def heading(s):
    return set_text(strip_ids(copy.deepcopy(HEAD4)), s)


def table(widths, header, rows):
    t = strip_ids(copy.deepcopy(TBL))
    grid = t.find("w:tblGrid", NS)
    for g in list(grid):
        grid.remove(g)
    for w in widths:
        etree.SubElement(grid, q("gridCol")).set(q("w"), str(w))
    trs = t.findall("w:tr", NS)
    head_tpl, row_tpl = trs[0], trs[1]
    for tr in trs:
        t.remove(tr)

    def build(tpl, cells):
        tr = copy.deepcopy(tpl)
        tcs = tr.findall("w:tc", NS)
        first, other = tcs[0], tcs[1]
        for tc in tcs:
            tr.remove(tc)
        for i, (w, value) in enumerate(zip(widths, cells, strict=True)):
            tc = copy.deepcopy(first if i == 0 else other)
            tc.find("w:tcPr/w:tcW", NS).set(q("w"), str(w))
            ps = tc.findall("w:p", NS)
            for extra in ps[1:]:
                tc.remove(extra)
            set_text(ps[0], value)
            tr.append(tc)
        return tr

    t.append(build(head_tpl, header))
    for r in rows:
        t.append(build(row_tpl, r))
    return t


def insert_after(anchor, elements):
    for e in elements:
        anchor.addnext(e)
        anchor = e
    return anchor


# ---------------------------------------------------------------- data
LABEL = {
    "implicit_als": "Implicit ALS",
    "ease": "EASE",
    "m1_als": "M1 trên ALS",
    "item_cf_topn": "ItemCF top-N",
    "user_cf_topn": "UserCF top-N",
    "pure_svd": "PureSVD",
    "m1_pure_svd": "M1 (PureSVD)",
    "popularity": "Popularity",
    "svd": "SVD có độ lệch",
    "user_cf": "UserCF (trung bình)",
    "item_cf": "ItemCF (trung bình)",
    "random": "Random",
}
splits = {(r["metric"], r["model"]): r for r in read("tong_hop/nhieu_lan_chia.csv")}


def rank_range(model):
    ranks = [int(x) for x in splits[("ndcg", model)]["ranks_42_1_2_3_4_5"].split()]
    return str(min(ranks)) if min(ranks) == max(ranks) else f"{min(ranks)}–{max(ranks)}"


T20 = []
for model in LABEL:
    n = splits[("ndcg", model)]
    T20.append(
        [
            LABEL[model],
            f4(n["split42"]),
            f"{f4(n['mean_5'])} ± {f4(n['sd_5'])}",
            f"{f4(n['min_5'])}–{f4(n['max_5'])}",
            f2(splits[("arp", model)]["mean_5"]),
            rank_range(model),
        ]
    )
assert T20[0][1] == "0,2175" and T20[5][1] == "0,1828" and T20[6][1] == "0,1814"

PAIR_LABEL = {
    ("pure_svd", "popularity"): "PureSVD − Popularity",
    ("svd", "pure_svd"): "SVD có độ lệch − PureSVD",
    ("m1_pure_svd", "pure_svd"): "M1 (PureSVD) − PureSVD",
    ("implicit_als", "pure_svd"): "Implicit ALS − PureSVD",
    ("m1_als", "implicit_als"): "M1 trên ALS − Implicit ALS",
    ("user_cf_topn", "pure_svd"): "UserCF top-N − PureSVD",
    ("item_cf_topn", "pure_svd"): "ItemCF top-N − PureSVD",
    ("ease", "pure_svd"): "EASE − PureSVD",
    ("ease", "implicit_als"): "EASE − Implicit ALS",
}
T21 = []
for r in read("tong_hop/nhieu_lan_chia_kiem_dinh.csv"):
    T21.append(
        [
            PAIR_LABEL[(r["a"], r["b"])],
            r["a_higher_holm_lt_0_05"],
            r["b_higher_holm_lt_0_05"],
            f"{f4(r['mean_difference_min'])} đến {f4(r['mean_difference_max'])}",
            f"{f3(r['rank_biserial_min'])} đến {f3(r['rank_biserial_max'])}",
        ]
    )
assert T21[0][1] == "6" and T21[5][1] == "4" and T21[6][1] == "3"

m1 = {r["model"]: r for r in read("m1_als/test_metrics.csv") if r["seed"] == "42"}
base = float(m1["implicit_als"]["ndcg"])
T22 = []
for key, name in [
    ("implicit_als", "Mô hình nền (λ = 1; β = 0)"),
    ("m1_als_diversity_only", "Chỉ đa dạng (λ = 0,75; β = 0)"),
    ("m1_als_popularity_only", "Chỉ phạt phổ biến (λ = 1; β = 0,5)"),
    ("m1_als_full", "M1 đầy đủ (λ = 0,75; β = 0,5)"),
]:
    r = m1[key]
    delta = (float(r["ndcg"]) / base - 1) * 100
    T22.append(
        [
            name,
            f4(r["ndcg"]),
            "0" if key == "implicit_als" else f"{f2(delta)}%",
            f2(r["arp"]),
            f"{f2(float(r['catalog_coverage']) * 100)}%",
            f4(r["ild"]),
        ]
    )
assert T22[3][1] == "0,2080" and T22[3][2] == "−4,35%" and T22[3][3] == "99,08"

# ---------------------------------------------------------------- abstract
rep(
    "Trên tập kiểm thử, PureSVD đạt NDCG@10 cao nhất trong sáu mô hình đối sánh",
    "Kết quả của M2 phụ thuộc",
    "Khi lặp lại trên năm phép chia dữ liệu độc lập, thứ tự các mô hình gần như không đổi và kết luận về M1 vẫn giữ ở biên 2%; trên implicit ALS, M1 giảm độ phổ biến trung bình 24,92% nhưng mất 4,35% NDCG@10, còn EASE đạt 0,2167, ngang ALS. Kết quả của M2 phụ thuộc",
)
rep(
    "On the test set, PureSVD achieved the highest NDCG@10",
    "The evaluation of M2 depends",
    "Over five further independent data splits the order of the models barely changed and the M1 conclusion held within a 2% margin; on implicit ALS, M1 cut average popularity by 24.92% but lost 4.35% of NDCG@10, and EASE reached 0.2167, on par with ALS. The evaluation of M2 depends",
)

# ---------------------------------------------------------------- 1.7
rep(
    "Thứ nhất, về đánh giá mô hình lọc cộng tác trên phản hồi ngầm.",
    "cao hơn PureSVD với cỡ hiệu ứng nhỏ trên một lần chia dữ liệu.",
    "cao hơn PureSVD với cỡ hiệu ứng nhỏ trên phép chia 42 nhưng chưa ổn định khi lặp lại trên năm phép chia độc lập. Các kết luận chính về PureSVD, ALS và M1 được giữ nguyên trên năm phép chia này.",
)
rep(
    "Thứ hai, mô-đun tái xếp hạng M1 (Thuật toán 3.1).",
    "theo kiểm định TOST ở biên 5%.",
    "theo kiểm định TOST ở biên 5%, và vẫn tương đương ở biên 2% trên năm phép chia độc lập. Trên nền implicit ALS, M1 giảm ARP 24,92% nhưng NDCG@10 giảm 4,35%, nên giá trị của M1 phụ thuộc mô hình nền.",
)

# ---------------------------------------------------------------- 2.7
rep(
    "Hướng thứ hai là mô hình cho phản hồi ngầm và giao thức đánh giá.",
    "trên dữ liệu xem truyền hình.",
    "trên dữ liệu xem truyền hình. Steck [42] đề xuất EASE, mô hình tuyến tính giữa các đối tượng có lời giải dạng đóng, cho phản hồi ngầm nhị phân.",
)
rep(
    "Hướng thứ ba là thiên lệch độ phổ biến",
    "nhận gợi ý kém hơn. Bộ Last.fm",
    "nhận gợi ý kém hơn. Gần đây, Klimashevskaia và cộng sự [N1] tổng hợp các định nghĩa, cách đo và cách giảm thiên lệch độ phổ biến, chia các cách giảm theo giai đoạn can thiệp: trước, trong và sau khi huấn luyện. Ở nhóm can thiệp khi huấn luyện, MACR [N2] dùng suy luận phản thực để loại ảnh hưởng trực tiếp của độ phổ biến lên điểm, còn PDA [N3] loại thiên lệch khi huấn luyện rồi điều chỉnh lại mức phổ biến mong muốn khi suy luận. Abdollahpouri và cộng sự [N4] đề xuất đánh giá thiên lệch theo mức chấp nhận độ phổ biến của từng người dùng. M1 của khóa luận thuộc nhóm hậu xử lý, không cần huấn luyện lại mô hình nền. Bộ Last.fm",
)

# ---------------------------------------------------------------- 4.1.1, 4.3
rep(
    "Mỗi lần chạy được lưu thành một bộ tệp theo quy ước ở Phụ lục A",
    "Vì vậy mọi kết quả trên tập kiểm thử trong chương này dựa trên một lần chia dữ liệu duy nhất (hạt giống 42)",
    "Vì vậy các kết quả trên tập kiểm thử trong chương này, trừ mục 4.11.4, dựa trên một lần chia dữ liệu duy nhất (hạt giống 42)",
)
rep(
    "Mỗi lần chạy được lưu thành một bộ tệp theo quy ước ở Phụ lục A",
    "không phản ánh biến thiên giữa các lần chia.",
    "không phản ánh biến thiên giữa các lần chia. Các thực nghiệm E11 đến E13 ở mục 4.11 chạy trên máy cá nhân nói trên với cùng phiên bản thư viện và một luồng tính toán.",
)
rep(
    "Bảng 4.2 liệt kê các thực nghiệm",
    "Các thực nghiệm E7 đến E10",
    "Các thực nghiệm E7 đến E13",
)
t42 = find_child("Bảng 4.2 Các thực nghiệm và câu hỏi nghiên cứu").getnext()
assert t42.tag == q("tbl")
last = t42.findall("w:tr", NS)[-1]
for row in [
    [
        "E11",
        "Lặp lại so sánh trên năm phép chia độc lập với cấu hình đã khóa; độ nhạy của TOST theo biên",
        "RQ1, RQ3 (bổ sung)",
        "4.11.4",
    ],
    [
        "E12",
        "M1 trên implicit ALS, chọn trên tập xác thực, chấm trên tập kiểm thử",
        "RQ3 (bổ sung)",
        "4.11.5",
    ],
    ["E13", "EASE, chọn λ trên tập xác thực, chấm trên tập kiểm thử", "RQ1 (bổ sung)", "4.11.6"],
]:
    tr = strip_ids(copy.deepcopy(last))
    for tc, value in zip(tr.findall("w:tc", NS), row, strict=True):
        set_text(tc.find("w:p", NS), value)
    last.addnext(tr)
    last = tr

# ---------------------------------------------------------------- 4.7
rep(
    "Khoảng tin cậy 90% của chênh lệch M1 − PureSVD là [−0,0036; 0,0009]",
    "nên kết luận không đổi.",
    "nên kết luận không đổi. Biên nhỏ nhất còn cho kết luận tương đương là 0,0036, khoảng 2,2% NDCG@10 xác thực của mô hình nền. Về ý nghĩa thực tiễn, biên 5% trùng với mức giảm tối đa mà quy tắc chọn cấu hình ở mục 3.7.3 chấp nhận, và δ ≈ 0,0091 nhỏ hơn nửa độ rộng khoảng tin cậy 95% của chính NDCG@10 trung bình của PureSVD (0,0096). Mục 4.11.4 kiểm tra kết luận này trên năm phép chia độc lập.",
)

# ---------------------------------------------------------------- 4.9
rep(
    "Lưới của ALS chỉ có 8 cấu hình",
    "sẽ là một lần chọn hậu kiểm.",
    "sẽ là một lần chọn hậu kiểm. M1 trên ALS được đánh giá như một phân tích bổ sung ở mục 4.11.5.",
)

# ---------------------------------------------------------------- 4.11 intro
rep(
    "Các phân tích trong mục này, gọi chung là phân tích bổ sung",
    "nhằm kiểm tra ba điểm: cách tổng hợp điểm của mô hình láng giềng (E7), giới hạn của lưới tìm kiếm (E8) và tập đích của giao thức Given-N (E10).",
    "nhằm kiểm tra cách tổng hợp điểm của mô hình láng giềng (E7), giới hạn của lưới tìm kiếm (E8), tập đích của giao thức Given-N (E10), độ ổn định của kết quả qua nhiều phép chia (E11), M1 trên implicit ALS (E12) và mô hình đối sánh EASE (E13).",
)

# ---------------------------------------------------------------- 4.11.4-4.11.6
anchor = find_child("Kết quả mở rộng β của M1 (E9) đã được trình bày")
new = [
    heading("4.11.4 Lặp lại trên năm phép chia độc lập (E11)"),
    para(
        "E11 kiểm tra xem các kết luận ở mục 4.5, 4.7, 4.9 và 4.11.1 có phụ thuộc vào phép chia với hạt giống 42 hay không. Dữ liệu sau làm sạch (92.801 cặp) được chia lại theo công thức (3.2) với năm hạt giống chia 1, 2, 3, 4 và 5. Trên mỗi phép chia, các bước biến đổi ở mục 3.5.3 được học lại chỉ từ tập huấn luyện của phép chia đó, rồi mọi mô hình được huấn luyện lại với cấu hình đã khóa, không tinh chỉnh lại; SVD có độ lệch và ALS vẫn chọn vòng theo NDCG@10 trên tập xác thực của phép chia đó như quy trình đã khóa, và hạt giống mô hình là 42. M1 dùng λ = 0,75, β = 0,5 trên cả hai mô hình nền (mục 4.11.5), EASE dùng λ = 50 (mục 4.11.6). Để kiểm tra mã, phép chia 42 được chạy lại bằng cùng tập lệnh: ba tập dữ liệu trùng với bản chính thức và tám mô hình đã khóa cho đúng các chỉ số tại K = 10 của bản chính thức, sai lệch bằng 0. Sáu phép chia chạy trong khoảng 35 phút. Bảng 4.20 trình bày NDCG@10 trên tập kiểm thử."
    ),
    caption("NDCG@10 trên tập kiểm thử qua sáu phép chia dữ liệu (K = 10)"),
    table(
        [2188, 1150, 1700, 1550, 1100, 1100],
        [
            "Mô hình",
            "Phép chia 42",
            "TB ± ĐLC (5 phép chia mới)",
            "Nhỏ nhất – lớn nhất",
            "ARP TB",
            "Thứ hạng (6 phép chia)",
        ],
        T20,
    ),
    para(
        "TB ± ĐLC: trung bình và độ lệch chuẩn mẫu trên năm phép chia mới (hạt giống chia 1–5); ARP TB là trung bình trên năm phép chia đó; thứ hạng theo NDCG@10 trong sáu phép chia, kể cả phép chia 42. EASE, M1 trên ALS và hai mô hình top-N là phân tích bổ sung.",
        NOTE,
    ),
    para(
        "Thứ tự các mô hình gần như không đổi qua sáu phép chia. ALS và EASE luôn ở hai vị trí đầu, M1 trên ALS luôn đứng thứ ba, còn Popularity, SVD có độ lệch, UserCF, ItemCF (trung bình có trọng số) và Random giữ nguyên các vị trí từ 8 đến 12; chỉ các mô hình có NDCG@10 gần nhau đổi chỗ cho nhau (ALS và EASE, hai mô hình top-N, PureSVD và M1). Độ lệch chuẩn NDCG@10 giữa năm phép chia mới là 0,0025–0,0047 với các mô hình có NDCG@10 trên 0,18. Bảng 4.21 tóm tắt kết quả kiểm định theo cặp trên từng phép chia."
    ),
    caption("Số phép chia có khác biệt NDCG@10 có ý nghĩa trên tập kiểm thử (6 phép chia)"),
    table(
        [2788, 1300, 1300, 1900, 1500],
        [
            "Cặp (A − B)",
            "A cao hơn có ý nghĩa",
            "B cao hơn có ý nghĩa",
            "Khoảng chênh lệch",
            "Khoảng ⟦r_rb⟧",
        ],
        T21,
    ),
    para(
        "Mỗi phép chia là một họ Holm gồm chín cặp; có ý nghĩa nghĩa là p sau Holm nhỏ hơn 0,05. Bootstrap 1.000 lần, hạt giống 42.",
        NOTE,
    ),
    para(
        "Ba kết luận chính giữ nguyên ở cả sáu phép chia: PureSVD cao hơn Popularity (chênh lệch 0,1071–0,1188), ALS cao hơn PureSVD (0,0290–0,0377), và M1 không khác PureSVD có ý nghĩa trong khi ARP giảm 15,04–15,69%. Với M1 trên PureSVD, khoảng tin cậy 90% của chênh lệch nằm trong biên ±2% NDCG@10 của mô hình nền ở cả năm phép chia mới, dù biên lấy từ tập kiểm thử hay tập xác thực; biên nhỏ nhất còn cho tương đương qua sáu phép chia là 0,0022–0,0036. Ngược lại, lợi thế của mô hình láng giềng top-N so với PureSVD ở mục 4.11.1 chỉ có ý nghĩa sau hiệu chỉnh Holm ở bốn (UserCF top-N) và ba (ItemCF top-N) trên sáu phép chia, nên chưa đủ để kết luận hai mô hình này tốt hơn PureSVD."
    ),
    heading("4.11.5 Tái xếp hạng M1 trên implicit ALS (E12)"),
    para(
        "E12 giữ nguyên M1 ở mục 3.7 (100 ứng viên, lưới λ và β, quy tắc chọn đặt trước và cách xác nhận trên hạt giống 43, 44), chỉ thay mô hình nền bằng ba mô hình ALS đã khóa ở mục 4.9; mã băm của các tệp mô hình được kiểm tra với tệp khóa. NDCG@10 xác thực của ALS là 0,1974, nên ngưỡng giảm 5% là 0,1876. Ba trong sáu biến thể đầy đủ thỏa ngưỡng, đều có λ = 0,75; biến thể được chọn là λ = 0,75, β = 0,5 (NDCG@10 xác thực 0,1896, ARP 103,91), trùng với cấu hình của M1 trên PureSVD và cũng nằm ở biên lưới của β. Cấu hình này vẫn thỏa ngưỡng ở hạt giống 43, 44 và trên trung bình ba hạt giống. Bảng 4.22 trình bày bốn biến thể trên tập kiểm thử."
    ),
    caption("Kết quả loại bỏ thành phần của M1 trên implicit ALS, tập kiểm thử (K = 10)"),
    table(
        [2788, 1250, 1100, 1200, 1250, 1200],
        ["Biến thể", "NDCG@10", "Δ NDCG", "ARP ↓", "Bao phủ ↑", "ILD ↑"],
        T22,
    ),
    para(
        "Hạt giống 42; mô hình nền là ALS đã khóa (mục 4.9). Ba biến thể ngoài M1 đầy đủ là đối chứng loại bỏ thành phần.",
        NOTE,
    ),
    para(
        "Trên tập kiểm thử, M1 giảm ARP của ALS 24,92% (từ 131,97 xuống 99,08) và tăng độ bao phủ từ 5,14% lên 6,65%, nhưng NDCG@10 giảm 0,0095 (khoảng tin cậy 95% [−0,0131; −0,0060], ⟦r_rb⟧ = −0,169, p sau Holm < 0,001 trong họ ba cặp). Khoảng tin cậy 90% của chênh lệch là [−0,0125; −0,0064], vượt cả biên ±0,0109 (5% NDCG@10 kiểm thử của ALS) và biên ±0,0099 tính từ tập xác thực, nên M1 trên ALS không tương đương mô hình nền ở biên 5%; chỉ ở biên 10% mới đạt tương đương. M1 trên ALS vẫn cao hơn PureSVD 0,0252 (p sau Holm < 0,001) và cao hơn M1 trên PureSVD 0,0266 (p sau Holm < 10⁻¹⁰). Qua ba hạt giống, NDCG@10 của M1 trên ALS là 0,2078 ± 0,0008 và ARP là 98,78 ± 0,84. Trên năm phép chia mới, M1 trên ALS luôn thấp hơn ALS có ý nghĩa và giảm ARP 24,92–25,64% (Bảng 4.20, 4.21)."
    ),
    para(
        "Biến thể chỉ phạt phổ biến (λ = 1, β = 0,5) giữ NDCG@10 ở 0,2157 (−0,82%) với ARP 110,94. Tuy vậy, quy tắc chọn đặt trước chỉ xét các biến thể đầy đủ, và vì tập kiểm thử đã mở, nhóm không đổi quy tắc để chọn biến thể này. Như vậy, trên mô hình nền chính xác hơn, M1 giảm thiên lệch độ phổ biến mạnh hơn nhưng phải đánh đổi khoảng 4% NDCG@10; điều này khác với trên PureSVD, nơi M1 tương đương mô hình nền."
    ),
    heading("4.11.6 Mô hình đối sánh EASE (E13)"),
    para(
        "EASE [42] học một ma trận trọng số giữa các nghệ sĩ có đường chéo bằng 0, có lời giải dạng đóng từ nghịch đảo của ma trận đồng xuất hiện trên tập huấn luyện cộng hệ số điều chuẩn λ trên đường chéo; điểm của một người dùng là tổng các trọng số từ những nghệ sĩ người đó đã nghe. Nhóm cài đặt EASE trên ma trận nhị phân, nghịch đảo bằng phân tích Cholesky, và chọn λ theo NDCG@10 xác thực trong {10; 50; 100; 200; 500; 1000; 2000}. λ = 50 cho NDCG@10 xác thực cao nhất (0,1960) và không nằm ở biên lưới. Trên tập kiểm thử, EASE đạt NDCG@10 0,2167 (khoảng tin cậy 95% [0,2068; 0,2265]), độ bao phủ 7,06%, ARP 155,57 và ILD 0,8188. Trong họ chín cặp của phép chia 42, EASE cao hơn PureSVD 0,0340 (p sau Holm < 10⁻¹⁰) và không khác ALS có ý nghĩa (−0,0007, p sau Holm 1,000); ở cả sáu phép chia, EASE và ALS không khác nhau có ý nghĩa (Bảng 4.21). Vì EASE được thêm sau khi tập kiểm thử đã mở, kết quả này là phân tích bổ sung. BPR [41] chưa được chạy và được nêu ở mục 6.4."
    ),
]
insert_after(anchor, new)

# ---------------------------------------------------------------- 4.12
rep(
    "Về RQ1, với cấu hình đã khóa, PureSVD nhị phân",
    "trên một lần chia. Về RQ2",
    "trên phép chia 42, nhưng lợi thế này chỉ lặp lại ở bốn và ba trên sáu phép chia (mục 4.11.4). Về RQ2",
)
rep(
    "Về RQ1, với cấu hình đã khóa, PureSVD nhị phân",
    "Về RQ3, M1 giảm ARP@10 15,69% và tương đương mô hình nền về NDCG@10 ở biên 5%;",
    "Về RQ3, M1 giảm ARP@10 15,69% và tương đương mô hình nền về NDCG@10 ở biên 5%, kết luận lặp lại ở biên 2% trên năm phép chia độc lập; trên ALS, M1 giảm ARP 24,92% nhưng mất 4,35% NDCG@10;",
)
summary_cap = find_child("Bảng 4.20 Tổng hợp NDCG@10 trên tập kiểm thử của mọi mô hình đã đo")
summary = summary_cap.getnext()
rows = summary.findall("w:tr", NS)
assert text(rows[1]).startswith("Implicit ALS")
pos = rows[1]
for row in [
    ["EASE", "0,2167", "Bổ sung (sau khi mở tập kiểm thử)", "Chưa đưa vào; hướng phát triển"],
    [
        "M1 trên ALS",
        "0,2080",
        "Bổ sung (sau khi mở tập kiểm thử)",
        "Chưa đưa vào; cần điều chỉnh mức phạt",
    ],
]:
    tr = strip_ids(copy.deepcopy(rows[2]))
    for tc, value in zip(tr.findall("w:tc", NS), row, strict=True):
        set_text(tc.find("w:p", NS), value)
    pos.addnext(tr)
    pos = tr
rep(
    "Số liệu lấy từ Bảng 4.5 và Bảng 4.16",
    "Số liệu lấy từ Bảng 4.5 và Bảng 4.16,",
    "Số liệu lấy từ Bảng 4.5, Bảng 4.16, Bảng 4.22 và mục 4.11.6,",
)
rep("Bảng 4.20 cho thấy câu trả lời cho RQ1", "Bảng 4.20 cho thấy", "Bảng 4.23 cho thấy")
rep(
    "Bảng 4.23 cho thấy câu trả lời cho RQ1",
    "Xét mọi mô hình đã đo, implicit ALS có NDCG@10 cao nhất, tiếp theo là hai mô hình láng giềng với cách tổng hợp top-N; tuy nhiên chênh lệch giữa ba mô hình này và PureSVD chỉ dựa trên một lần chia, và hai mô hình top-N là kết quả của phân tích bổ sung.",
    "Xét mọi mô hình đã đo, implicit ALS và EASE có NDCG@10 cao nhất, tiếp theo là M1 trên ALS và hai mô hình láng giềng với cách tổng hợp top-N. Trên năm phép chia độc lập (mục 4.11.4), ALS luôn cao hơn PureSVD có ý nghĩa và EASE không khác ALS, còn lợi thế của hai mô hình top-N so với PureSVD chưa ổn định; EASE, M1 trên ALS và hai mô hình top-N đều là kết quả của phân tích bổ sung.",
)
rep(
    "Các giới hạn của thực nghiệm được nhóm lại theo ba loại",
    "kết quả dựa trên một lần chia ngẫu nhiên với hạt giống 42, nên các chênh lệch nhỏ như giữa mô hình láng giềng top-N và PureSVD (0,0109 và 0,0112 NDCG@10) chưa được kiểm chứng trên lần chia khác;",
    "kết quả chính dựa trên phép chia với hạt giống 42; năm phép chia bổ sung ở mục 4.11.4 dùng lại cấu hình đã khóa, không tinh chỉnh lại, và cho thấy chênh lệch nhỏ giữa mô hình láng giềng top-N và PureSVD chưa ổn định;",
)
rep(
    "Từ các kết quả trên, ứng dụng ở Chương 5 giữ PureSVD",
    "các mô hình láng giềng top-N chưa được đưa vào vì là kết quả của phân tích bổ sung trên một lần chia.",
    "các mô hình láng giềng top-N và EASE chưa được đưa vào vì là kết quả của phân tích bổ sung.",
)
rep(
    "Từ các kết quả trên, ứng dụng ở Chương 5 giữ PureSVD",
    "Việc chuyển mô hình mặc định sang ALS hoặc áp dụng M1 trên ALS cần một lần chia mới để chọn lại tham số mà không dùng tập kiểm thử hiện tại, và được nêu ở mục 6.4.",
    "Việc chuyển mô hình mặc định sang ALS cần chọn lại tham số trên dữ liệu mới, không dùng tập kiểm thử hiện tại; mục 4.11.5 cho thấy M1 trên ALS giảm ARP mạnh hơn nhưng không giữ được NDCG@10 trong biên 5%, nên cần điều chỉnh mức phạt trước khi đưa vào ứng dụng (mục 6.4).",
)

# ---------------------------------------------------------------- 4.13
rep(
    "Chương 4 đã trình bày kết quả tinh chỉnh",
    "trên một lần chia. Mô-đun M1",
    "trên phép chia 42, nhưng lợi thế này chưa ổn định qua năm phép chia độc lập. Mô-đun M1",
)
rep(
    "Chương 4 đã trình bày kết quả tinh chỉnh",
    "làm ARP giảm 15,69% và tương đương mô hình nền về NDCG@10 ở biên 5%.",
    "làm ARP giảm 15,69% và tương đương mô hình nền về NDCG@10 ở biên 5%, cả ở biên 2% trên năm phép chia mới; trên ALS, M1 giảm ARP 24,92% nhưng mất 4,35% NDCG@10.",
)
rep(
    "Chương 4 đã trình bày kết quả tinh chỉnh",
    "Thực nghiệm mở rộng cho thấy implicit ALS vượt PureSVD có ý nghĩa thống kê.",
    "Thực nghiệm mở rộng cho thấy implicit ALS vượt PureSVD có ý nghĩa thống kê ở cả sáu phép chia, và EASE đạt NDCG@10 ngang ALS.",
)

# ---------------------------------------------------------------- Chapter 6
t61 = find_child("Bảng 6.1 Đối chiếu mục tiêu và kết quả").getnext()
rep_in(
    t61,
    "tương đương mô hình nền về NDCG@10 theo TOST ở biên 5%.",
    "tương đương mô hình nền về NDCG@10 theo TOST ở biên 5%; lặp lại ở biên 2% trên năm phép chia độc lập (Bảng 4.20, 4.21).",
)
rep_in(
    t61,
    "kiểm định Wilcoxon, hiệu chỉnh Holm, khoảng tin cậy bootstrap, cỡ hiệu ứng.",
    "kiểm định Wilcoxon, hiệu chỉnh Holm, khoảng tin cậy bootstrap, cỡ hiệu ứng; kiểm tra lại trên năm phép chia độc lập.",
)
rep(
    "Trong các mô hình đã khóa, PureSVD nhị phân tốt nhất và là mô hình cá nhân hóa duy nhất vượt Popularity; với cách",
    "mô hình láng giềng cao hơn PureSVD với cỡ hiệu ứng nhỏ trên một lần chia;",
    "mô hình láng giềng cao hơn PureSVD với cỡ hiệu ứng nhỏ trên phép chia 42 nhưng lợi thế này chưa ổn định qua các phép chia khác;",
)
rep(
    "Trong các mô hình đã khóa, PureSVD nhị phân tốt nhất và là mô hình cá nhân hóa duy nhất vượt Popularity; với cách",
    "M1 giảm độ phổ biến trung bình của danh sách mà vẫn tương đương mô hình nền về NDCG@10.",
    "M1 giảm độ phổ biến trung bình của danh sách mà vẫn tương đương mô hình nền về NDCG@10, kết quả lặp lại trên năm phép chia độc lập; trên ALS, M1 giảm ARP nhiều hơn nhưng mất khoảng 4% NDCG@10.",
)
rep(
    "Trong các mô hình đã khóa, PureSVD nhị phân tốt nhất và là mô hình cá nhân hóa duy nhất vượt Popularity; với cách",
    "implicit ALS đạt NDCG@10 cao nhất (0,2175);",
    "implicit ALS đạt NDCG@10 cao nhất (0,2175), ngang EASE (0,2167);",
)
t62 = find_child("Bảng 6.2 Tóm tắt câu trả lời các câu hỏi nghiên cứu").getnext()
rep_in(
    t62,
    "implicit ALS (mở rộng) cao nhất trong mọi mô hình đã đo, 0,2175.",
    "implicit ALS (mở rộng) cao nhất trong mọi mô hình đã đo, 0,2175, ngang EASE (0,2167). Trên năm phép chia độc lập, thứ tự các mô hình ổn định, trừ lợi thế của top-N so với PureSVD (có ý nghĩa ở 4/6 và 3/6 phép chia).",
)
rep_in(t62, "Bảng 4.5–4.8, 4.16–4.17", "Bảng 4.5–4.8, 4.16–4.17, 4.20–4.21")
rep_in(
    t62,
    "M1 cao hơn PureSVD ở nhóm ít ưa chuộng nghệ sĩ phổ biến.",
    "M1 cao hơn PureSVD ở nhóm ít ưa chuộng nghệ sĩ phổ biến. Tương đương lặp lại ở biên 2% trên năm phép chia độc lập. Trên ALS, M1 giảm ARP 24,92% nhưng NDCG@10 giảm 4,35%, không tương đương ở biên 5%.",
)
rep_in(t62, "Bảng 4.9, 4.10; công thức (4.1)", "Bảng 4.9, 4.10, 4.20–4.22; công thức (4.1)")
rep(
    "Thứ nhất, dữ liệu Last.fm HetRec 2011 không có thời điểm",
    "Thứ năm, mọi kết quả dựa trên một lần chia dữ liệu với hạt giống 42; PureSVD là tất định nên chạy lại với hạt giống khác không tạo ra kiểm chứng độc lập, và các chênh lệch nhỏ như giữa mô hình láng giềng top-N và PureSVD (0,0109 và 0,0112 NDCG@10, cỡ hiệu ứng nhỏ) cần được kiểm lại trên nhiều lần chia.",
    "Thứ năm, các kết quả chính dựa trên phép chia với hạt giống 42; năm phép chia bổ sung ở mục 4.11.4 dùng lại cấu hình đã khóa mà không tinh chỉnh lại, và vẫn là phép chia ngẫu nhiên trên cùng bộ dữ liệu.",
)
rep(
    "Thứ sáu, một số cấu hình được chọn nằm ở biên lưới",
    "(biến thể top-N, độ nhạy ngoài biên, tập đích (3.14), mở rộng β)",
    "(biến thể top-N, độ nhạy ngoài biên, tập đích (3.14), mở rộng β, nhiều phép chia, M1 trên ALS, EASE)",
)
rep(
    "Thứ sáu, một số cấu hình được chọn nằm ở biên lưới",
    "Thứ chín, M1 được tinh chỉnh trên PureSVD trong khi ALS là mô hình chính xác nhất đã đo.",
    "Thứ chín, M1 được thiết kế và tinh chỉnh trên PureSVD; trên ALS, M1 chỉ được đánh giá trong phân tích bổ sung và không giữ được NDCG@10 trong biên 5%.",
)
rep(
    "Ngắn hạn, các hướng sau có thể làm ngay",
    "Về mô hình, áp dụng M1 trên mô hình nền ALS và chấm trên một lần chia mới;",
    "Về mô hình, điều chỉnh thành phần phạt phổ biến của M1 cho mô hình nền ALS, vì M1 trên ALS hiện mất khoảng 4% NDCG@10 (mục 4.11.5);",
)
rep(
    "Ngắn hạn, các hướng sau có thể làm ngay",
    "Về đánh giá, lặp lại thực nghiệm trên nhiều lần chia để ước lượng bất định và đánh giá M2",
    "Về đánh giá, tinh chỉnh lại cấu hình trên từng phép chia thay vì dùng cấu hình đã khóa ở phép chia 42, và đánh giá M2",
)
rep(
    "Trên tập xác thực, nhóm đã thử giảm thiên lệch độ phổ biến của ALS",
    "nên hướng tiếp theo là phạt phổ biến hoặc áp dụng M1 trên ALS. Sau khi kiểm chứng trên một lần chia mới, ứng dụng có thể chuyển mô hình mặc định sang ALS hoặc mô hình láng giềng top-N.",
    "nên hướng tiếp theo là phạt phổ biến trực tiếp trên ALS, chẳng hạn biến thể chỉ phạt phổ biến ở Bảng 4.22, vốn giữ NDCG@10 tốt hơn M1 đầy đủ. Vì ALS và EASE dẫn đầu ổn định trên sáu phép chia, ứng dụng có thể chuyển mô hình mặc định sang một trong hai mô hình này sau khi chọn lại tham số trên dữ liệu mới.",
)
rep(
    "Dài hạn, có thể dùng bộ dữ liệu nghe nhạc có dấu thời gian",
    "bổ sung các mô hình tối ưu trực tiếp cho xếp hạng như BPR [41] hoặc EASE [42] và",
    "bổ sung mô hình tối ưu trực tiếp cho xếp hạng như BPR [41] và",
)

# ---------------------------------------------------------------- references
NEW_REFS = {
    "N1": "A. Klimashevskaia, D. Jannach, M. Elahi, and C. Trattner, “A survey on popularity bias in recommender systems,” §User Model. User-Adapt. Interact.§, 2024, doi: 10.1007/s11257-024-09406-0.",
    "N2": "T. Wei, F. Feng, J. Chen, Z. Wu, J. Yi, and X. He, “Model-agnostic counterfactual reasoning for eliminating popularity bias in recommender system,” in §Proc. 27th ACM SIGKDD Conf. Knowl. Discov. Data Min. (KDD)§, 2021, pp. 1791–1800, doi: 10.1145/3447548.3467289.",
    "N3": "Y. Zhang, F. Feng, X. He, T. Wei, C. Song, G. Ling, and Y. Zhang, “Causal intervention for leveraging popularity bias in recommendation,” in §Proc. 44th Int. ACM SIGIR Conf.§, 2021, pp. 11–20, doi: 10.1145/3404835.3462875.",
    "N4": "H. Abdollahpouri, M. Mansoury, R. Burke, B. Mobasher, and E. Malthouse, “User-centered evaluation of popularity bias in recommender systems,” in §Proc. 29th ACM Conf. User Modeling, Adaptation and Personalization (UMAP)§, 2021, pp. 119–129, doi: 10.1145/3450613.3456821.",
}
children = list(body)
refs_head = find_child("TÀI LIỆU THAM KHẢO")
start = children.index(refs_head) + 1
ref_paras = []
for e in children[start:]:
    m = re.match(r"\[(\d+)\] ", text(e))
    if not m:
        break
    ref_paras.append((m.group(1), e))
assert [k for k, _ in ref_paras] == [str(i) for i in range(1, 44)], len(ref_paras)
CITE = re.compile(r"\[(\d+|N\d)\]")
before = children[: children.index(refs_head)]
after = children[start + len(ref_paras) :]
order = []
for e in before:
    for p in e.iter(q("p")):
        for key in CITE.findall("".join(t.text or "" for t in p.iter(q("t")))):
            if key not in order:
                order.append(key)
for e in after:
    for p in e.iter(q("p")):
        for key in CITE.findall("".join(t.text or "" for t in p.iter(q("t")))):
            assert key in order, f"[{key}] appears only after the reference list"
assert set(order) == {str(i) for i in range(1, 44)} | set(NEW_REFS), set(order) ^ (
    {str(i) for i in range(1, 44)} | set(NEW_REFS)
)
mapping = {key: str(i) for i, key in enumerate(order, 1)}


def renumber(p):
    full = "".join(t.text or "" for t in p.iter(q("t")))
    for m in reversed(list(CITE.finditer(full))):
        from thu_vien_v24 import replace_span

        replace_span(p, m.start(), m.end(), f"[{mapping[m.group(1)]}]")


for e in before + after:
    for p in e.iter(q("p")):
        if CITE.search("".join(t.text or "" for t in p.iter(q("t")))):
            renumber(p)
by_key = dict(ref_paras)
for key, value in NEW_REFS.items():
    by_key[key] = new_para(ref_paras[0][1], "[0] " + value)
for _, e in ref_paras:
    body.remove(e)
pos = refs_head
for key in order:
    e = by_key[key]
    assert preplace(e, re.match(r"\[\d+\] ", text(e)).group(0), f"[{mapping[key]}] ", count=1) == 1
    pos.addnext(e)
    pos = e
print("citations renumbered:", {k: v for k, v in mapping.items() if k != v})

# ---------------------------------------------------------------- checks
full = "\n".join(text(e) for e in body)
for needle in ["[N1]", "[N2]", "[N3]", "[N4]", "trên một lần chia."]:
    assert needle not in full, needle
tree.write(str(doc_path), xml_declaration=True, encoding="UTF-8", standalone=True)
print("ok")
