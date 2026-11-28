# ruff: noqa: E501
"""Report v25: apply the advisor's feedback of 25/11/2026 to her annotated copy of v24.

Usage (from the repository root, after unzipping the advisor's docx into <unpacked>):
    python -X utf8 docs/bao-cao/nguon_v25/sua_v25.py <unpacked> [--ngay DD/MM/YYYY]

The advisor's copy GopY_GVHD_25-11-2026_KLTN_TrongNguyen_GiaKhang.docx has no Word comments
or tracked changes: red text is her review (a block before Chapter 1 and one line under the
list of algorithms), blue text is what she rewrote in place. Blue text was checked against
src/musicrec (evaluation/ranking.py, recommenders/m1.py, m2.py, item_cf.py, implicit_als.py)
and turned black; two clauses that named the source code wrongly are reworded. Red text is
removed. The list of algorithms gets PAGEREF fields to bookmarks on the two algorithm
captions, so Word fills the page numbers when fields are updated. --ngay fills the date
under the declaration (Lời cam đoan).
"""

import argparse
import copy
import re
import sys
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nguon_v24"))
from thu_vien_v24 import NS, M, blacken, colours, nor_number, preplace, q, text  # noqa: E402

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

ap = argparse.ArgumentParser()
ap.add_argument("unpacked")
ap.add_argument("--ngay", default="", help="date of the declaration, DD/MM/YYYY")
args = ap.parse_args()

root_dir = Path(args.unpacked)
doc_path = root_dir / "word/document.xml"
tree = etree.parse(str(doc_path))
body = tree.getroot().find("w:body", NS)


def find_child(start):
    hits = [e for e in body if text(e).startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


# ---------------------------------------------------------------- red review text
first = find_child("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN (góp ý bản ngày 25/11/2026")
last = find_child("GVHD: TS. Lê Thị Vĩnh Thanh")
children = list(body)
block = children[children.index(first) : children.index(last) + 1]
for e in block:
    assert colours(e) <= {"FF0000"} or not text(e).strip(), text(e)[:80]
    body.remove(e)
note = find_child("Cô góp ý: Các em điền số trang của hai thuật toán")
assert colours(note) == {"FF0000"}
body.remove(note)
print("red elements removed:", len(block) + 1)

# ---------------------------------------------------------------- wording
# The code names the ALS parameters confidence_scale and regularization (run names con1, reg0.1);
# a_conf and reg are only the labels used in Chapter 4.
FIXES = [
    (
        "Trong công thức (2.11), a",
        "(Chương 4 giữ tên a_conf như trong mã nguồn)",
        "(Chương 4 ghi tham số này là a_conf)",
    ),
    (
        "Trong công thức (2.12), P và Q",
        "(trong mã nguồn và ở Chương 4 ký hiệu là reg)",
        "(Chương 4 ghi tham số này là reg)",
    ),
    # advisor: "tập lệnh" instead of "script"; she changed Chapters 4 and 5, Appendix C follows
    ("Script export_release.py", "Script export_release.py", "Tập lệnh export_release.py"),
    ("Tập lệnh export_release.py", ": script đọc", ": tập lệnh đọc"),
    ("Tập lệnh export_release.py", "bằng script này", "bằng tập lệnh này"),
]
for start, old, new in FIXES:
    p = find_child(start)
    assert preplace(p, old, new) == 1, old
print("wording fixes:", len(FIXES))

# ---------------------------------------------------------------- list of algorithms
ids = [int(b.get(q("id"))) for b in tree.getroot().iter(q("bookmarkStart"))]
next_id = max(ids, default=0) + 1


def run(child):
    r = etree.Element(q("r"))
    r.append(child)
    return r


def fld(kind):
    e = etree.Element(q("fldChar"))
    e.set(q("fldCharType"), kind)
    return e


for number, caption_start in (
    ("3.1", "Thuật toán 3.1 Tái xếp hạng"),
    ("3.2", "Thuật toán 3.2 Cơ chế dự phòng"),
):
    name = "_Alg" + number.replace(".", "")
    cap = find_child(caption_start)
    runs = cap.findall("w:r", NS)
    bs = etree.Element(q("bookmarkStart"))
    bs.set(q("id"), str(next_id))
    bs.set(q("name"), name)
    be = etree.Element(q("bookmarkEnd"))
    be.set(q("id"), str(next_id))
    next_id += 1
    runs[0].addprevious(bs)
    runs[-1].addnext(be)

    entry = find_child(f"Thuật toán {number}  ")
    assert text(entry).endswith("…"), text(entry)
    ell = [t for t in entry.iter(q("t")) if t.text == "…"]
    assert len(ell) == 1
    ell_run = ell[0].getparent()
    ell_run.remove(ell[0])  # keeps the tab that leads to the right-aligned page number
    instr = etree.Element(q("instrText"))
    instr.set(XML_SPACE, "preserve")
    instr.text = f" PAGEREF {name} \\h "
    shown = etree.Element(q("t"))
    shown.text = "0"
    pos = ell_run
    for new in (run(fld("begin")), run(instr), run(fld("separate")), run(shown), run(fld("end"))):
        pos.addnext(new)
        pos = new
print("algorithm list: PAGEREF fields added")

# ---------------------------------------------------------------- algorithm frames
# Algorithm 3.1 sits in a one-cell table whose row cannot split and whose paragraphs use
# automatic spacing, so the whole block jumped to the next page and left its caption alone;
# Algorithm 3.2 is loose paragraphs with no frame. Both become one-cell tables with a rule
# above and below, rows allowed to split, and the compact spacing of Algorithm 3.2.
cap31 = find_child("Thuật toán 3.1 Tái xếp hạng")
tbl31 = cap31.getnext()
assert tbl31.tag == q("tbl") and text(tbl31).startswith("Đầu vào:")
tbl_pr = tbl31.find("w:tblPr", NS)
borders = tbl_pr.find("w:tblBorders", NS)
for side in ("top", "bottom"):
    b = borders.find(f"w:{side}", NS)
    b.set(q("val"), "single")
    b.set(q("sz"), "8")
    b.set(q("space"), "0")
    b.set(q("color"), "000000")
# 9071 twips was wider than the text block (A4, margins 3.5 cm and 2 cm: 8788 twips)
for w in tbl31.findall("w:tblGrid/w:gridCol", NS) + tbl31.findall(".//w:tcPr/w:tcW", NS):
    assert w.get(q("w")) == "9071"
    w.set(q("w"), "8788")
for ex in tbl31.findall(".//w:tblPrEx", NS):
    ex.getparent().remove(ex)
for cs in tbl31.findall(".//w:trPr/w:cantSplit", NS):
    cs.getparent().remove(cs)
for sp in tbl31.findall(".//w:p/w:pPr/w:spacing", NS):
    for k in ("beforeAutospacing", "afterAutospacing"):
        sp.attrib.pop(q(k), None)

cap32 = find_child("Thuật toán 3.2 Cơ chế dự phòng")
steps = []
e = cap32.getnext()
while True:
    assert e.tag == q("p"), text(e)[:40]
    steps.append(e)
    if text(e).startswith("11.") and "return" in text(e):
        break
    e = e.getnext()
assert text(steps[0]) == "Đầu vào:" and len(steps) == 22, len(steps)
# the last step carried the caption-like spacing; give it the layout of step 1
last_ppr = steps[-1].find("w:pPr", NS)
last_ppr.getparent().replace(last_ppr, copy.deepcopy(steps[11].find("w:pPr", NS)))
assert text(steps[11]).startswith("1.")
tbl32 = copy.deepcopy(tbl31)
tc = tbl32.find("w:tr/w:tc", NS)
for p in tc.findall("w:p", NS):
    tc.remove(p)
cap32.addnext(tbl32)
for p in steps:
    tc.append(p)
spacer = copy.deepcopy(tbl31.getnext())
assert spacer.tag == q("p") and not text(spacer).strip()
tbl32.addnext(spacer)
print("algorithm frames: rules above and below, rows may split")

# ---------------------------------------------------------------- declaration date
if args.ngay:
    d, m, y = args.ngay.split("/")
    decl = find_child("LỜI CAM ĐOAN")
    p = decl.getnext()
    while "ngày … tháng … năm" not in text(p):
        p = p.getnext()
    assert preplace(p, "ngày … tháng … năm 2026", f"ngày {int(d)} tháng {int(m)} năm {y}") == 1
    print("declaration date:", args.ngay)

# ---------------------------------------------------------------- blue -> black, checks
for e in body:
    blacken(e)
    for mr in e.iter(q("r", M)):
        if re.search(r"\d,\d", "".join(t.text or "" for t in mr.iter(q("t", M)))):
            nor_number(mr)
for e in body:
    t = text(e)
    assert "Cô góp ý" not in t and "NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN (góp ý" not in t, t[:80]
    assert not ({"FF0000", "0000FF"} & colours(e)), t[:80]
    assert "như trong mã nguồn" not in t, t[:80]
tree.write(str(doc_path), xml_declaration=True, encoding="UTF-8", standalone=True)
print("ok")
