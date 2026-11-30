# Thực nghiệm bổ sung theo phản biện B của bài báo SSRC (30/11/2026)

Tài liệu này ghi lại các thực nghiệm chạy ngày 30/11/2026 để trả lời phản biện B ([nội dung phản biện](../bai-bao-ssrc/PHAN_BIEN_SSRC_30-11-2026.md)). Cách đưa các kết quả vào bài báo và đối chiếu từng ý góp ý nằm trong [DOI_CHIEU_PHAN_BIEN_B_30-11-2026.md](../bai-bao-ssrc/DOI_CHIEU_PHAN_BIEN_B_30-11-2026.md).

Mọi con số dưới đây lấy từ các tệp trong `outputs/phan_bien_ssrc/`, được ghi rõ ở từng bảng. Tập kiểm thử của phép chia 42 đã được mở từ ngày 26/10/2026, nên **mọi kết quả kiểm thử trong tài liệu này là phân tích sau khi khóa cấu hình**.

## 1. Cách chạy và môi trường

| Bước | Lệnh (từ thư mục gốc repo) | Thư mục kết quả | Thời gian |
| --- | --- | --- | --- |
| M1 trên ALS | `python -X utf8 scripts/run_phan_bien_ssrc.py m1-als --name m1_als_20261130` | `outputs/phan_bien_ssrc/m1_als_20261130/` | 135 giây |
| EASE | `python -X utf8 scripts/run_phan_bien_ssrc.py ease-validation --name ease_20261130` | `outputs/phan_bien_ssrc/ease_20261130/` | khoảng 80 giây mỗi λ, 8 lần fit |
| Chạy thử phép chia 42 | `... splits --name pilot_split42_20261130 --split-seeds 42 --m1-run outputs/phan_bien_ssrc/m1_als_20261130` | `outputs/phan_bien_ssrc/pilot_split42_20261130/` | 245 giây |
| Sáu phép chia | `... splits --name splits_20261130 --split-seeds 42 1 2 3 4 5 --m1-run ... --ease-run outputs/phan_bien_ssrc/ease_20261130` | `outputs/phan_bien_ssrc/splits_20261130/` | 2.083 giây (khoảng 35 phút) |
| TOST | `... tost --name tost_20261130 --m1-run ... --splits-run outputs/phan_bien_ssrc/splits_20261130` | `outputs/phan_bien_ssrc/tost_20261130/` | vài giây |
| Bảng tổng hợp | `python -X utf8 scripts/tong_hop_phan_bien_ssrc.py` | `outputs/phan_bien_ssrc/tong_hop/` | vài giây |

Máy chạy: Intel Core i5-11300H (4 nhân, 8 luồng), 16 GB RAM, Windows 11 Home 10.0.26200, Python 3.11.9, NumPy 2.4.6, SciPy 1.17.1, pandas 2.3.3, implicit 0.7.3, một luồng đại số tuyến tính. Mỗi thư mục kết quả có `metrics.json` ghi lại phiên bản thư viện, mã commit, `git status` và lệnh chạy.

Thư mục `outputs/` không đưa lên Git. Các tệp kết quả nhỏ (lựa chọn cấu hình, chỉ số, kiểm định, bảng tổng hợp, `metrics.json`) được chép vào [docs/results/phan_bien_ssrc/](phan_bien_ssrc/) với cùng tên tệp. Danh sách gợi ý và NDCG@10 từng người dùng chỉ có trong `outputs/`, và có thể tạo lại bằng các lệnh ở bảng trên.

Mã mới: [scripts/run_phan_bien_ssrc.py](../../scripts/run_phan_bien_ssrc.py), [scripts/tong_hop_phan_bien_ssrc.py](../../scripts/tong_hop_phan_bien_ssrc.py), [src/musicrec/recommenders/ease.py](../../src/musicrec/recommenders/ease.py) kèm [tests/unit/test_ease.py](../../tests/unit/test_ease.py).

### Kiểm tra tái lập

- M1 trên ALS nạp đúng ba checkpoint ALS trong `lock.json` (kiểm mã băm từng tệp). Biến thể đồng nhất (λ = 1, β = 0) tái tạo đánh giá xác thực của ALS, sai lệch lớn nhất là 1,8·10⁻¹⁵ (ở Novelty, do `log2` lệch một ulp giữa Linux và Windows). Chỉ số kiểm thử chấm lại của ALS (3 hạt giống), PureSVD và M1 (hạt giống 42) khớp `docs/results/chinh_thuc_cloud_20261026/test/metrics.csv` với sai lệch tối đa 1,4·10⁻¹⁴ (`m1_als_20261130/metrics.json`, mục `checks`).
- Chạy lại phép chia 42 từ dữ liệu đã làm sạch: ba bảng train/validation/test trùng bảng chính thức (riêng cột `log_count` lệch tối đa 1,8·10⁻¹⁵). Sau khi **huấn luyện lại** cả tám mô hình đã khóa trên máy này, các chỉ số K = 10 (precision, recall, NDCG, bao phủ, ARP, ILD) trùng **chính xác** bảng chính thức, sai lệch bằng 0, kể cả SVD có độ lệch và ALS.

## 2. M1 trên implicit ALS (ý B2)

**Giao thức:** giữ nguyên M1 (C = 100 ứng viên, lưới λ ∈ {0,5; 0,75; 1}, β ∈ {0; 0,1; 0,25; 0,5}). Quy tắc chọn đặt trước cũng giữ nguyên: chỉ xét cấu hình có cả hai thành phần, NDCG@10 xác thực giảm không quá 5%, chọn ARP thấp nhất. Cấu hình được chọn trên hạt giống 42 rồi xác nhận trên 43 và 44 mà không chọn lại. Mô hình nền là ba checkpoint ALS đã khóa.

**Chọn cấu hình** (`m1_als_20261130/selection.json`, `validation_grid.csv`): NDCG@10 xác thực của ALS là 0,1974, ngưỡng 95% là 0,1876. Có 3 trên 6 cấu hình đủ hai thành phần thỏa ngưỡng, đều có λ = 0,75. Cấu hình được chọn là **λ = 0,75, β = 0,5**, với NDCG@10 xác thực 0,1896 và ARP 103,91. β = 0,5 nằm ở biên lưới, giống như M1 trên PureSVD. Xác nhận trên hạt giống 43, 44 và trên trung bình đều đạt (`confirmation.json`).

**Kiểm thử, hạt giống 42** (`test_metrics.csv`, `tong_hop/bang_iii_bo_sung.csv`):

| Biến thể (λ; β) | NDCG@10 [KTC 95%] | Δ so với ALS | R@10 | Bao phủ (%) | ARP | ILD |
| --- | --- | --- | --- | --- | --- | --- |
| ALS nền (1; 0) | 0,2175 [0,2075; 0,2273] | 0 | 0,2375 | 5,14 | 131,97 | 0,8234 |
| Chỉ đa dạng (0,75; 0) | 0,2141 | −1,56% | 0,2339 | 5,18 | 126,94 | 0,8357 |
| Chỉ phạt phổ biến (1; 0,5) | 0,2157 | −0,82% | 0,2355 | 6,16 | 110,94 | 0,8338 |
| M1 đầy đủ (0,75; 0,5) | 0,2080 [0,1982; 0,2185] | −4,35% | 0,2270 | 6,65 | 99,08 | 0,8500 |

Qua ba hạt giống, NDCG@10 của M1 đầy đủ là 0,2078 ± 0,0008 và ARP là 98,78 ± 0,84; của ALS nền là 0,2172 ± 0,0012 và 131,26 ± 0,70 (`test_seed_summary.json`).

**Kiểm định** (`test_statistics.json`, họ Holm gồm 3 cặp sau khi khóa):

| Cặp | Chênh lệch | KTC 95% | KTC 90% | r_rb | p Holm |
| --- | --- | --- | --- | --- | --- |
| M1(ALS) − ALS | −0,0095 | [−0,0131; −0,0060] | [−0,0125; −0,0064] | −0,169 | 4,7·10⁻⁶ |
| M1(ALS) − PureSVD | +0,0252 | [0,0170; 0,0330] | [0,0183; 0,0317] | 0,206 | 6,3·10⁻¹⁰ |
| M1(ALS) − M1(PureSVD) | +0,0266 | [0,0189; 0,0341] | [0,0202; 0,0327] | 0,234 | 5,1·10⁻¹² |

**Kết luận:** trên ALS, M1 giảm ARP 24,92% và tăng độ bao phủ từ 5,14% lên 6,65%. Đổi lại, NDCG@10 giảm 4,35%, chênh lệch có ý nghĩa thống kê. TOST **không** cho tương đương ở biên 5% (δ = 0,0109 theo test, 0,0099 theo validation); chỉ ở biên 10% mới tương đương. Đây là kết quả khác với trên PureSVD, và đã được báo cáo đúng như vậy. M1 trên ALS vẫn chính xác hơn PureSVD và M1 trên PureSVD. Biến thể chỉ phạt phổ biến cho đánh đổi nhẹ hơn (−0,82% NDCG@10, −15,94% ARP) nhưng không thuộc tập mà quy tắc chọn xét. Vì vậy mình không chọn nó, để tránh chọn sau khi đã xem tập kiểm thử.

## 3. EASE (ý “đối sánh với BPR hoặc EASE”)

EASE (Steck, 2019) được cài đặt tại `src/musicrec/recommenders/ease.py`: lời giải dạng đóng trên ma trận nhị phân, nghịch đảo ma trận Gram bằng Cholesky của LAPACK, không giữ ma trận B sau khi tính điểm. Có 3 unit test, trong đó có test so với nghịch đảo trực tiếp của NumPy.

λ được chọn theo NDCG@10 xác thực (`ease_20261130/validation_grid.csv`):

| λ | 10 | 50 | 100 | 200 | 500 | 1000 | 2000 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NDCG@10 xác thực | 0,1804 | **0,1960** | 0,1953 | 0,1902 | 0,1763 | 0,1663 | 0,1561 |

λ = 50 không nằm ở biên lưới. Trên tập kiểm thử (`ease_20261130/test_metrics.csv`): NDCG@10 0,2167 [0,2068; 0,2265], R@10 0,2304, bao phủ 7,06%, ARP 155,57, ILD 0,8188. Trong họ 9 cặp của phép chia 42 (`splits_20261130/paired_tests.csv`), EASE − PureSVD = +0,0340 (p Holm < 10⁻¹⁰) và EASE − ALS = −0,0007 (p Holm = 1,00).

BPR chưa chạy (xem mục 7).

## 4. Lặp lại trên năm phép chia độc lập (ý B1)

**Giao thức:** dữ liệu đã làm sạch (92.801 cặp) được chia lại 80/10/10 theo từng người dùng với hạt giống chia 1, 2, 3, 4, 5. Mỗi phép chia học lại biểu diễn chỉ từ tập huấn luyện của nó và huấn luyện lại mọi mô hình với **cấu hình đã khóa ở phép chia 42, không tinh chỉnh lại**. SVD có độ lệch và ALS vẫn chọn vòng theo NDCG@10 xác thực của phép chia đó, đúng như quy trình đã khóa. Hạt giống mô hình là 42. Mỗi phép chia có một họ Holm gồm 9 cặp.

**NDCG@10 trên tập kiểm thử** (`tong_hop/nhieu_lan_chia.csv`, ĐLC là độ lệch chuẩn mẫu trên 5 phép chia mới):

| Mô hình | Chia 42 | Chia 1 | Chia 2 | Chia 3 | Chia 4 | Chia 5 | TB ± ĐLC (1–5) | Bao phủ TB (%) | ARP TB | Thứ hạng (42,1,…,5) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Implicit ALS | 0,2175 | 0,2131 | 0,2148 | 0,2119 | 0,2221 | 0,2171 | 0,2158 ± 0,0040 | 5,06 | 131,81 | 1 2 1 2 1 1 |
| EASE | 0,2167 | 0,2136 | 0,2141 | 0,2134 | 0,2193 | 0,2163 | 0,2153 ± 0,0025 | 7,29 | 156,64 | 2 1 2 1 2 2 |
| M1 trên ALS | 0,2080 | 0,2049 | 0,2072 | 0,2025 | 0,2101 | 0,2087 | 0,2067 ± 0,0030 | 6,67 | 98,61 | 3 3 3 3 3 3 |
| ItemCF top-N | 0,1940 | 0,1942 | 0,1865 | 0,1925 | 0,1941 | 0,1916 | 0,1918 ± 0,0031 | 6,64 | 184,64 | 4 4 5 4 5 5 |
| UserCF top-N | 0,1937 | 0,1926 | 0,1913 | 0,1866 | 0,1941 | 0,1930 | 0,1915 ± 0,0030 | 6,82 | 170,59 | 5 5 4 5 4 4 |
| PureSVD | 0,1828 | 0,1842 | 0,1811 | 0,1742 | 0,1866 | 0,1835 | 0,1819 ± 0,0047 | 1,85 | 173,59 | 6 6 7 7 6 7 |
| M1 (PureSVD) | 0,1814 | 0,1834 | 0,1813 | 0,1747 | 0,1864 | 0,1836 | 0,1819 ± 0,0044 | 3,01 | 146,88 | 7 7 6 6 7 6 |
| Popularity | 0,0688 | 0,0676 | 0,0668 | 0,0671 | 0,0696 | 0,0647 | 0,0671 ± 0,0018 | 0,19 | 350,22 | 8 (cả 6) |
| SVD có độ lệch | 0,0626 | 0,0656 | 0,0579 | 0,0601 | 0,0652 | 0,0594 | 0,0616 ± 0,0035 | 1,06 | 319,78 | 9 (cả 6) |
| UserCF | 0,0189 | 0,0226 | 0,0228 | 0,0219 | 0,0206 | 0,0202 | 0,0216 ± 0,0012 | 12,01 | 49,17 | 10 (cả 6) |
| ItemCF | 0,0175 | 0,0143 | 0,0161 | 0,0149 | 0,0157 | 0,0172 | 0,0157 ± 0,0011 | 24,15 | 50,13 | 11 (cả 6) |
| Random | 0,0006 | 0,0008 | 0,0003 | 0,0002 | 0,0007 | 0,0003 | 0,0005 ± 0,0003 | 70,23 | 4,54 | 12 (cả 6) |

**Kiểm định theo cặp qua 6 phép chia** (`tong_hop/nhieu_lan_chia_kiem_dinh.csv`; “A cao hơn” nghĩa là chênh lệch dương và p Holm < 0,05):

| Cặp (A − B) | Số phép chia A cao hơn | Số phép chia B cao hơn | Khoảng chênh lệch | Khoảng r_rb |
| --- | --- | --- | --- | --- |
| PureSVD − Popularity | 6 | 0 | 0,1071 … 0,1188 | 0,828 … 0,845 |
| SVD có độ lệch − PureSVD | 0 | 6 | −0,1241 … −0,1141 | −0,886 … −0,844 |
| M1(PureSVD) − PureSVD | 0 | 0 | −0,0014 … 0,0006 | −0,022 … 0,050 |
| ALS − PureSVD | 6 | 0 | 0,0290 … 0,0377 | 0,292 … 0,360 |
| M1(ALS) − ALS | 0 | 6 | −0,0120 … −0,0076 | −0,238 … −0,130 |
| UserCF top-N − PureSVD | 4 | 0 | 0,0075 … 0,0124 | 0,061 … 0,103 |
| ItemCF top-N − PureSVD | 3 | 0 | 0,0054 … 0,0183 | 0,032 … 0,178 |
| EASE − PureSVD | 6 | 0 | 0,0294 … 0,0392 | 0,301 … 0,379 |
| EASE − ALS | 0 | 0 | −0,0028 … 0,0015 | −0,056 … 0,005 |

Mức giảm ARP so với mô hình nền (`splits_20261130/test_metrics.csv`): M1 trên PureSVD giảm 15,04–15,69%, M1 trên ALS giảm 24,92–25,64% ở cả sáu phép chia.

**Kết luận:** các kết luận chính ổn định:
- PureSVD luôn hơn Popularity.
- ALS và EASE luôn dẫn đầu và không khác nhau có ý nghĩa.
- M1 trên PureSVD giữ NDCG@10 và giảm ARP khoảng 15%.
- M1 trên ALS giảm ARP khoảng 25% nhưng luôn mất NDCG@10.

Điểm **không ổn định** là lợi thế của mô hình láng giềng top-N so với PureSVD. Ở phép chia 42, lợi thế này có ý nghĩa, nhưng chỉ lặp lại ở 4 trên 6 phép chia (UserCF top-N) và 3 trên 6 (ItemCF top-N). Bài báo và khóa luận nên viết thận trọng hơn ở điểm này.

## 5. Độ nhạy của TOST theo biên (ý B3)

Quy tắc: tương đương khi KTC 90% bootstrap theo cặp (1.000 lần, hạt giống 42) nằm trọn trong (−δ; δ). Nguồn: `tost_20261130/tost_sensitivity.csv`, `tong_hop/tost_tom_tat.csv`.

**Phép chia 42, M1 − PureSVD:** KTC 90% = [−0,0036; 0,0009]. Kết quả này tái tạo đúng con số trong bài báo v3.

| Cách đặt biên | 1% | 2% | 3% | 5% | 10% |
| --- | --- | --- | --- | --- | --- |
| Theo NDCG@10 test của PureSVD (0,1828) | không (δ 0,0018) | **có** (0,0037) | có (0,0055) | có (0,0091) | có (0,0183) |
| Theo NDCG@10 xác thực của PureSVD (0,1666) | không (0,0017) | không (0,0033) | có (0,0050) | **có (0,0083)** | có (0,0167) |

Biên nhỏ nhất còn cho tương đương là δ = 0,0036, tức 1,99% NDCG@10 test hay 2,18% NDCG@10 xác thực của PureSVD.

**Trên sáu phép chia:**

| Cặp | Biên (theo test) có tương đương ở x/6 phép chia | Biên (theo xác thực) có tương đương ở x/6 phép chia | δ nhỏ nhất (6 phép chia) |
| --- | --- | --- | --- |
| M1(PureSVD) − PureSVD | 1%: 0/6; 2%: 6/6; 3%, 5%, 10%: 6/6 | 1%: 0/6; 2%: 5/6 (trừ phép chia 42); 3%, 5%, 10%: 6/6 | 0,0022–0,0036 (1,36–2,19% NDCG@10 xác thực) |
| M1(ALS) − ALS | 1–3%: 0/6; 5%: 1/6; 10%: 6/6 | 1–5%: 0/6; 10%: 6/6 | 0,0106–0,0146 (5,40–7,55%) |

**Ý nghĩa thực tiễn của biên 5%** (để viết trong bài):
- 5% là cùng mức giảm NDCG@10 tối đa mà quy tắc chọn cấu hình M1 cho phép trên tập xác thực, nên TOST kiểm tra lại đúng tiêu chí đã đặt.
- δ ≈ 0,009 nhỏ hơn nửa độ rộng KTC 95% của NDCG@10 trung bình của chính PureSVD trên tập kiểm thử (0,0096, từ KTC [0,1734; 0,1926]).
- δ cũng xấp xỉ hai lần độ lệch chuẩn NDCG@10 của PureSVD giữa các phép chia độc lập (0,0047), tức là chênh lệch trong biên này có độ lớn ngang mức dao động do chọn phép chia.

Kết luận tương đương của M1 trên PureSVD không phụ thuộc vào việc lấy biên từ test hay từ validation, và vẫn đúng ở biên chặt hơn nhiều (2%).

## 6. So sánh với bản viết trước và chỗ cần sửa

| Nội dung trong bài v3 | Kết quả mới | Cần sửa |
| --- | --- | --- |
| “Kết quả dựa trên một lần chia” (hạn chế i) | Đã có 5 phép chia độc lập | Sửa hạn chế (i), thêm Mục IV-F và Bảng VII |
| “M1 được tinh chỉnh trên PureSVD trong khi ALS là mô hình chính xác nhất” (hạn chế v), hướng phát triển “áp dụng M1 trên ALS” | M1 trên ALS giảm ARP 24,92% nhưng mất 4,35% NDCG@10 | Thêm đoạn M1 trên ALS, sửa hạn chế (v) và hướng phát triển |
| UserCF/ItemCF top-N cao hơn PureSVD (0,0109 và 0,0112) | Chỉ có ý nghĩa ở 4/6 và 3/6 phép chia | Ghi rõ lợi thế chưa ổn định |
| TOST với δ = 5% NDCG@10 test | Không đổi với δ từ validation; tương đương cả ở 2% trên 5 phép chia mới | Thêm giải thích biên và phân tích độ nhạy |
| EASE chỉ ở hướng phát triển | EASE 0,2167, ngang ALS | Thêm EASE vào Bảng III, Mục II, III-B |

## 7. Việc chưa làm

- **BPR:** chưa chạy. Thư viện `implicit` có sẵn BPR, nhưng cần thêm lưới tinh chỉnh và chọn vòng theo validation. Hạn nộp lại là 02/12, nên mình ưu tiên EASE, vì EASE có lời giải đóng và không có yếu tố ngẫu nhiên. BPR được giữ ở hướng phát triển.
- **Tinh chỉnh lại trên từng phép chia:** không làm, để mọi phép chia dùng chung cấu hình đã khóa. Đây là lựa chọn có chủ ý và được ghi trong bài như một giới hạn.
- **ILD theo thẻ cho M1 trên ALS:** chưa tính.
