# ruff: noqa: E501
"""Report v28: the demo is now publicly deployed (04/12/2026); bring the text in line.

Usage (from the repository root, after unzipping v27 into <unpacked>):
    python -X utf8 docs/bao-cao/nguon_v28/sua_v28.py <unpacked>

Changes:
- new section 5.4.5 on the public deployment (Render + Vercel) and the check that the
  deployed API returns the same lists as the local one
  (docs/results/chuong_5/trien_khai_20261204.json, scripts/kiem_tra_trien_khai.py);
- Table 6.1 (objective 5), limitation in 6.3 and system direction in 6.4 no longer say the
  application is not deployed.
"""

import json
import sys
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nguon_v24"))
from thu_vien_v24 import NS, new_para, preplace, q, text, visible  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
check = json.loads(
    (ROOT / "docs/results/chuong_5/trien_khai_20261204.json").read_text(encoding="utf-8")
)
assert check["n_requests"] == 19 and check["n_match"] == 19, check["n_match"]
assert check["max_abs_score_diff"] < 4e-16, check["max_abs_score_diff"]

doc_path = Path(sys.argv[1]) / "word/document.xml"
tree = etree.parse(str(doc_path))
body = tree.getroot().find("w:body", NS)


def is_list_entry(e):
    return any("HYPERLINK" in (t.text or "") for t in e.iter(q("instrText")))


def all_paras():
    return [p for p in body.iter(q("p")) if not is_list_entry(p)]


def para_start(start):
    hits = [p for p in all_paras() if visible(p).startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


def rep(old, new, count=1):
    hits = sum(preplace(p, old, new) for p in all_paras())
    assert hits == count, (old[:70], hits)


# ---- 5.4.5 Triển khai công khai (after the last paragraph of 5.4.4) ----
heading_tpl = para_start("5.4.4 Kiểm thử tải")
last_544 = para_start("Trung vị 4,90 ms ở mức một yêu cầu tại một thời điểm")
heading = new_para(heading_tpl, "5.4.5 Triển khai công khai")
p1 = new_para(
    last_544,
    "Ngày 04/12/2026, bản minh họa được triển khai công khai trên các gói miễn phí: dịch vụ FastAPI "
    "chạy trên Render với đúng gói phát hành ở Bảng 5.1, giao diện Next.js chạy trên Vercel tại địa chỉ "
    "https://musicrec-collaborative-filtering.vercel.app. Để kiểm tra bản triển khai trả cùng kết quả "
    "với dịch vụ chạy trên máy cá nhân, nhóm gửi 19 yêu cầu POST /recommend tới cả hai dịch vụ: năm mã "
    "người dùng với PureSVD, M1 và implicit ALS (một mã không có trong dữ liệu để kiểm tra nhánh lỗi 404), "
    "M2 với hồ sơ 0, 1 và 3 nghệ sĩ, và M1 với λ = 0,5, β = 0,25.",
)
p2 = new_para(
    last_544,
    "Cả 19 cặp phản hồi có cùng mã trạng thái, cùng các trường thông tin và cùng thứ tự danh sách; điểm "
    "chênh nhau tối đa 3,3 × 10⁻¹⁶, tức sai số làm tròn số thực giữa hai môi trường (tập lệnh "
    "scripts/kiem_tra_trien_khai.py, kết quả ở docs/results/chuong_5/trien_khai_20261204.json). Gói miễn "
    "phí của Render tạm dừng dịch vụ sau 15 phút không có truy cập, nên nhóm dùng dịch vụ giám sát "
    "UptimeRobot gửi yêu cầu định kỳ 5 phút một lần để dịch vụ luôn chạy. Máy chủ gói miễn phí có tài "
    "nguyên hạn chế, nên các số đo thời gian ở mục 5.4.3 và 5.4.4 vẫn là số đo trên máy cá nhân.",
)
last_544.addnext(heading)
heading.addnext(p1)
p1.addnext(p2)

# ---- Table 6.1, objective 5 ----
rep(
    "(Streamlit giữ làm dự phòng); chưa triển khai lên máy chủ công khai.",
    "(Streamlit giữ làm dự phòng); đã triển khai bản minh họa công khai (mục 5.4.5), chưa đánh giá với người dùng thật.",
)

# ---- 6.3 last limitation ----
rep(
    "Cuối cùng, ứng dụng ở mức minh họa: chưa triển khai lên máy chủ công khai, giao diện",
    "Cuối cùng, ứng dụng ở mức minh họa: bản triển khai công khai dùng gói miễn phí của Render và Vercel, máy chủ có tài nguyên hạn chế và phải nhờ một dịch vụ giám sát gửi yêu cầu định kỳ để không bị tạm dừng, giao diện",
)

# ---- 6.4 system direction ----
rep(
    "chạy nhiều tiến trình và triển khai lên môi trường đám mây.",
    "chạy nhiều tiến trình và chuyển bản triển khai sang máy chủ có tài nguyên ổn định hơn.",
)

for p in all_paras():
    assert "chưa triển khai lên máy chủ công khai" not in visible(p), text(p)[:80]

tree.write(str(doc_path), xml_declaration=True, encoding="UTF-8", standalone=True)
print("v28 edits applied")
