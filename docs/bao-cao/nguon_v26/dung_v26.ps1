# Build report v26 (sync with SSRC paper v4 after reviewer B, 30/11/2026) from report v25:
# nguon_v26/sua_v26.py edits an unpacked copy, nguon_v17/dong_goi.py packs it, then
# nguon_v24/post_v24.ps1 refreshes Word fields, the table of contents and the lists of
# figures/tables, and exports a check PDF. Run from the repository root:
#   powershell -ExecutionPolicy Bypass -File docs/bao-cao/nguon_v26/dung_v26.ps1 -Pdf <check.pdf>
# Needs system Python with lxml, and Microsoft Word.
param(
    [string]$Src = "docs\bao-cao\33_BaoCaoKhoaLuan_CaoTrongNguyen_LeKhacGiaKhang_v25_28-11-2026.docx",
    [string]$Pdf = "$env:TEMP\v26_check.pdf",
    [string]$Out = ""
)
$ErrorActionPreference = "Stop"
$out = if ($Out) { $Out } else { (Resolve-Path ".").Path + "\docs\bao-cao\33_BaoCaoKhoaLuan_CaoTrongNguyen_LeKhacGiaKhang_v26_30-11-2026.docx" }
$work = Join-Path $env:TEMP "musicrec_v26_build"
if (Test-Path $work) { Remove-Item -Recurse -Force $work }
python -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" $Src $work
$env:PYTHONIOENCODING = "utf-8"
python -X utf8 docs/bao-cao/nguon_v26/sua_v26.py $work
if ($LASTEXITCODE -ne 0) { throw "edit failed" }
python -X utf8 docs/bao-cao/nguon_v17/dong_goi.py $work $Src $out
if ($LASTEXITCODE -ne 0) { throw "packing failed" }
powershell -ExecutionPolicy Bypass -File "docs/bao-cao/nguon_v24/post_v24.ps1" -Docx $out -Pdf $Pdf
