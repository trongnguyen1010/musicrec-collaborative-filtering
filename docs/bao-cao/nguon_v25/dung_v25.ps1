# Build report v25 (advisor feedback of 25/11/2026) from the advisor's annotated copy of v24:
# nguon_v25/sua_v25.py edits the copy in place, then nguon_v24/post_v24.ps1 refreshes Word fields,
# the table of contents, the lists of figures/tables and the page numbers of the list of
# algorithms, and exports a check PDF. Run from the repository root:
#   powershell -ExecutionPolicy Bypass -File docs/bao-cao/nguon_v25/dung_v25.ps1 -Pdf <check.pdf> [-Ngay 30/11/2026]
# Needs system Python with lxml, and Microsoft Word.
param(
    [string]$Src = "docs\bao-cao\GopY_GVHD_25-11-2026_KLTN_TrongNguyen_GiaKhang.docx",
    [string]$Pdf = "$env:TEMP\v25_check.pdf",
    [string]$Out = "",
    [string]$Ngay = ""
)
$ErrorActionPreference = "Stop"
$out = if ($Out) { $Out } else { (Resolve-Path ".").Path + "\docs\bao-cao\33_BaoCaoKhoaLuan_CaoTrongNguyen_LeKhacGiaKhang_v25_28-11-2026.docx" }
$work = Join-Path $env:TEMP "musicrec_v25_build"
if (Test-Path $work) { Remove-Item -Recurse -Force $work }
python -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" $Src $work
$env:PYTHONIOENCODING = "utf-8"
$extra = @()
if ($Ngay) { $extra = @("--ngay", $Ngay) }
python -X utf8 docs/bao-cao/nguon_v25/sua_v25.py $work @extra
if ($LASTEXITCODE -ne 0) { throw "edit failed" }
python -X utf8 docs/bao-cao/nguon_v17/dong_goi.py $work $Src $out
if ($LASTEXITCODE -ne 0) { throw "packing failed" }
powershell -ExecutionPolicy Bypass -File "docs/bao-cao/nguon_v24/post_v24.ps1" -Docx $out -Pdf $Pdf
