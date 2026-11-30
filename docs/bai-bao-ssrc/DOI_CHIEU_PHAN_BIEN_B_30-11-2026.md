# Đối chiếu góp ý phản biện B với bài báo SSRC v4 (30/11/2026)

- **Bài báo trước khi sửa:** [v3 (19/11/2026)](CaoTrongNguyen_LeKhacGiaKhang_KhuyenNghiNgheSi_BaiBao_SSRC_v3_19-11-2026.docx). Trong repo không có bản nào mới hơn.
- **Bài báo sau khi sửa:** [v4 (30/11/2026)](CaoTrongNguyen_LeKhacGiaKhang_KhuyenNghiNgheSi_BaiBao_SSRC_v4_30-11-2026.docx) và [bản PDF](CaoTrongNguyen_LeKhacGiaKhang_KhuyenNghiNgheSi_BaiBao_SSRC_v4_30-11-2026.pdf), dựng bằng [dung_bai_bao_v4.py](dung_bai_bao_v4.py).
- **Nội dung phản biện:** [PHAN_BIEN_SSRC_30-11-2026.md](PHAN_BIEN_SSRC_30-11-2026.md).
- **Số liệu và cách chạy:** [docs/results/phan_bien_ssrc.md](../results/phan_bien_ssrc.md). Mọi con số mới lấy từ `outputs/phan_bien_ssrc/`.

## Tóm tắt

| Ý góp ý | Trạng thái | Kết quả chính |
| --- | --- | --- |
| B1. Lặp lại trên nhiều lần chia độc lập | **Đã làm** | 5 phép chia mới (hạt giống chia 1–5) cộng phép chia 42 chạy lại. Thứ hạng ổn định, trừ lợi thế của top-N so với PureSVD |
| B2. Thử M1 trên implicit ALS | **Đã làm** | ARP giảm 24,92%, nhưng NDCG@10 giảm 4,35% và không tương đương ở biên 5% |
| B3. Ý nghĩa của biên 5% và độ nhạy với biên từ validation | **Đã làm** | Kết luận của M1 trên PureSVD không đổi với biên từ validation, và đúng cả ở biên 2% trên 5 phép chia mới |
| Mục 5. Tài liệu hiện đại về giảm thiên lệch độ phổ biến | **Đã làm** | Thêm 4 tài liệu 2021–2024 vào Mục II |
| Mục 5. Đối sánh với BPR hoặc EASE | **Làm một phần** | EASE đã chạy: NDCG@10 0,2167, ngang ALS. BPR chưa chạy, giữ ở hướng phát triển |
| Mục 2. Tính mới thuật toán của M1, M2 chưa cao | **Ghi nhận, không sửa** | Bài đã trình bày đóng góp chính là quy trình đánh giá, nên không thay đổi khẳng định |
| Mục 3. “Kết quả dựa trên một lần chia, M1 chưa đánh giá trên ALS” | **Đã làm** | Trùng với B1 và B2 |

## Chi tiết từng ý

### B1. Lặp lại trên nhiều lần chia dữ liệu độc lập

**Đã làm gì.** Dữ liệu đã làm sạch được chia lại 80/10/10 theo từng người dùng với 5 hạt giống chia mới (1–5). Trên mỗi phép chia, biểu diễn được học lại và 12 mô hình được huấn luyện lại với cấu hình đã khóa ở phép chia 42, không tinh chỉnh lại. 12 mô hình gồm 6 mô hình đối sánh, ALS, EASE, M1 trên PureSVD, M1 trên ALS và hai mô hình top-N. Phép chia 42 được chạy lại bằng cùng mã để kiểm tra: cả 8 mô hình đã khóa cho đúng chỉ số chính thức, sai lệch bằng 0.

**Sửa ở đâu trong bài v4.**
- Tóm tắt tiếng Anh và tiếng Việt: thêm một câu về năm phép chia.
- Đóng góp 1): thêm “kiểm tra lại thứ hạng trên năm phép chia dữ liệu độc lập”.
- Mục III-E: thêm đoạn *Lặp lại trên nhiều phép chia* mô tả giao thức. Đoạn mô tả máy chạy được thêm thông tin máy dùng cho các thực nghiệm bổ sung.
- Mục IV-B: thêm câu dẫn sang kiểm chứng trên các phép chia độc lập.
- **Mục IV-F mới** “Độ ổn định qua nhiều phép chia”, kèm **Bảng VII**.
- Mục V: điều kết quả ủng hộ thứ hai và hạn chế (i) được viết lại.
- Mục VI: kết luận và hướng phát triển được cập nhật.

**Số liệu chính** (nguồn: `outputs/phan_bien_ssrc/splits_20261130/`, `tong_hop/nhieu_lan_chia*.csv`):
- NDCG@10 trung bình ± độ lệch chuẩn trên 5 phép chia mới: ALS 0,2158 ± 0,0040; EASE 0,2153 ± 0,0025; M1 trên ALS 0,2067 ± 0,0030; PureSVD 0,1819 ± 0,0047; M1 (PureSVD) 0,1819 ± 0,0044; Popularity 0,0671 ± 0,0018.
- PureSVD cao hơn Popularity có ý nghĩa ở 6/6 phép chia (chênh lệch 0,1071–0,1188). ALS cao hơn PureSVD ở 6/6 (0,0290–0,0377). EASE không khác ALS ở phép chia nào.
- UserCF top-N và ItemCF top-N cao hơn PureSVD có ý nghĩa chỉ ở 4/6 và 3/6 phép chia. Đây là điểm bài v3 chưa thể biết, nay đã ghi rõ là chưa ổn định.

**Chưa làm.** Chưa tinh chỉnh lại cấu hình trên từng phép chia. Nhóm chủ động giữ cấu hình đã khóa để không phải mở lại quy trình tinh chỉnh. Giới hạn này đã ghi ở hạn chế (i), và việc tinh chỉnh lại được đưa vào hướng phát triển.

### B2. Thử M1 trên implicit ALS

**Đã làm gì.** Giữ nguyên M1, lưới tham số, quy tắc chọn đặt trước và cách xác nhận trên hạt giống 43, 44. Chỉ thay mô hình nền bằng ba checkpoint ALS đã khóa, có kiểm mã băm theo `lock.json`.

**Sửa ở đâu trong bài v4.**
- Tóm tắt.
- Đóng góp 2): ghi rõ M1 được đánh giá trên hai mô hình nền.
- **Bảng III:** thêm dòng “M1 trên ALS” trong nhóm *Phân tích sau khi khóa cấu hình*.
- **Mục IV-D:** thêm đoạn *M1 trên ALS (sau khi khóa cấu hình)*.
- Mục IV-F và Bảng VII.
- Mục V: hạn chế (v) được viết lại.
- Mục VI.

**Số liệu chính** (nguồn: `outputs/phan_bien_ssrc/m1_als_20261130/`):
- Cấu hình chọn trên validation vẫn là λ = 0,75, β = 0,5 (3/6 cấu hình đủ hai thành phần thỏa ngưỡng 5%).
- Trên tập kiểm thử, ARP giảm từ 131,97 xuống 99,08 (−24,92%) và độ bao phủ tăng từ 5,14% lên 6,65%.
- NDCG@10 giảm từ 0,2175 xuống 0,2080: chênh lệch −0,0095, KTC 95% [−0,0131; −0,0060], p Holm = 4,7·10⁻⁶.
- TOST: KTC 90% [−0,0125; −0,0064] vượt biên 5% (±0,0109), nên **không tương đương**. Chỉ ở biên 10% mới tương đương.
- M1 trên ALS vẫn cao hơn PureSVD 0,0252 (p Holm = 6,3·10⁻¹⁰).

**Lưu ý trung thực.** Kết quả này **khác** với M1 trên PureSVD, và bài v4 báo đúng như vậy. Biến thể chỉ phạt phổ biến (λ = 1, β = 0,5) cho đánh đổi tốt hơn (NDCG@10 0,2157, ARP 110,94), nhưng nằm ngoài tập cấu hình mà quy tắc chọn xét. Vì đã xem tập kiểm thử, mình không đổi quy tắc chọn để lấy biến thể này.

### B3. Ý nghĩa của biên 5% và độ nhạy của TOST

**Đã làm gì.**
- Tính lại TOST với nhiều cách đặt biên: 1%, 2%, 3%, 5%, 10% của NDCG@10 mô hình nền, lấy theo test và theo validation.
- Tính biên nhỏ nhất còn cho tương đương.
- Lặp lại trên cả 6 phép chia, cho M1 trên PureSVD và M1 trên ALS.
- KTC 90% tính lại cho phép chia 42 là [−0,0036; 0,0009], đúng con số trong bài v3.

**Sửa ở đâu trong bài v4.**
- **Mục III-E:** giải thích biên 5%. Đây là cùng mức giảm tối đa của quy tắc chọn cấu hình; δ ≈ 0,009 nhỏ hơn nửa độ rộng KTC 95% của NDCG@10 trung bình của chính PureSVD (0,0096). Mục này cũng nói rõ sẽ báo cáo thêm biên tuyệt đối δ_val từ validation.
- **Mục IV-D:** δ_val = 0,05 × 0,1666 ≈ 0,0083 vẫn cho tương đương. Biên nhỏ nhất là 0,0036, khoảng 2,2% NDCG@10 xác thực. Trên 5 phép chia mới, kết quả tương đương ở biên 2% theo cả hai cách tính.
- Tóm tắt.

**Số liệu chính** (nguồn: `outputs/phan_bien_ssrc/tost_20261130/tost_sensitivity.csv`, `tong_hop/tost_tom_tat.csv`):
- M1 (PureSVD): tương đương ở biên 2% trong 6/6 phép chia khi biên tính theo test, và 5/6 khi tính theo validation (trừ phép chia 42). Từ biên 3% trở lên, tương đương ở 6/6. Biên nhỏ nhất qua 6 phép chia là 0,0022–0,0036.
- M1 (ALS): ở biên 5% chỉ tương đương 1/6 (theo test) và 0/6 (theo validation); ở biên 10% tương đương 6/6.

**Chưa làm.** Bài vẫn giữ δ theo NDCG@10 test làm phép kiểm chính như bản v3, còn δ_val là phân tích độ nhạy. Nếu nhóm muốn đổi phép kiểm chính sang δ_val thì chỉ cần sửa một câu, kết luận không đổi. Mình chưa đổi vì đây là thay đổi phương pháp, cần nhóm quyết.

### Tài liệu hiện đại về giảm thiên lệch độ phổ biến

**Đã làm gì.** Thêm 4 tài liệu vào đoạn *Thiên lệch độ phổ biến trong khuyến nghị âm nhạc* (Mục II), kèm một câu xếp M1 vào nhóm hậu xử lý. Tên bài, tác giả, nơi đăng, trang và DOI đã được kiểm qua trang arXiv, DBLP hoặc nhà xuất bản (danh mục đã kiểm ngày 26/10 trong `docs/tai-lieu-tham-khao/khao-sat-huong-moi/KHAO_SAT_HUONG_MOI_2021_2025.md`, mục 9, và kiểm lại ngày 30/11):
- [19] Klimashevskaia, Jannach, Elahi, Trattner, “A survey on popularity bias in recommender systems”, UMUAI 2024, doi 10.1007/s11257-024-09406-0. **Chưa xác nhận được số tập và trang**, nên tạm ghi năm và DOI. Nhóm nên điền tập/trang từ trang Springer trước khi nộp.
- [20] Wei và cs., MACR, KDD 2021, tr. 1791–1800, doi 10.1145/3447548.3467289.
- [21] Zhang và cs., PDA, SIGIR 2021, tr. 11–20, doi 10.1145/3404835.3462875.
- [22] Abdollahpouri và cs., UMAP 2021, tr. 119–129, doi 10.1145/3450613.3456821.

Danh mục được đánh số lại theo thứ tự xuất hiện (IEEE). EASE từ [32] lên [18] vì nay được trích ở Mục II. Các tài liệu cũ [18]–[31] chuyển thành [23]–[36].

### Đối sánh với BPR hoặc EASE

**EASE: đã làm.** Mô hình được cài trong `src/musicrec/recommenders/ease.py`, có unit test. λ được chọn trên validation trong {10, 50, 100, 200, 500, 1000, 2000}; λ = 50 cho NDCG@10 xác thực 0,1960. Trên tập kiểm thử, EASE đạt NDCG@10 0,2167 [0,2068; 0,2265], độ bao phủ 7,06%, ARP 155,57. EASE cao hơn PureSVD 0,0340 (p Holm < 10⁻¹⁰) và không khác ALS (−0,0007, p Holm = 1,00). Kết quả ổn định trên 6 phép chia. Bài v4 thêm EASE vào Mục II, Mục III-B, Bảng III, Mục IV-B, Bảng VII và kết luận.

**BPR: chưa làm.** Lý do là hạn 02/12 và thứ tự ưu tiên đã thống nhất. BPR cần thêm lưới tinh chỉnh và chọn vòng theo validation, trong khi EASE có lời giải đóng, không ngẫu nhiên và trả lời đủ ý “mô hình đối sánh mạnh”. BPR vẫn ở hướng phát triển (Mục VI, [36]).

### Tính mới thuật toán (Mục 2 của phản biện)

Phản biện nhận xét M1, M2 có giá trị thực nghiệm nhưng tính mới về thuật toán chưa cao. Bài v3 đã định vị đóng góp chính là quy trình đánh giá, nên bài v4 không tăng khẳng định về thuật toán. Câu mới ở Mục II nói rõ M1 thuộc nhóm hậu xử lý, đặt nó đúng vị trí so với các phương pháp can thiệp khi huấn luyện.

## Một vấn đề cần nhóm quyết: độ dài bài

Bài v3 dài 7 trang. Sau khi thêm Bảng VII, đoạn M1 trên ALS, giải thích TOST và 4 tài liệu, **bài v4 dài 8 trang** khi Word xuất PDF; trang 8 chủ yếu là tài liệu tham khảo. Hướng dẫn của cô ghi bài 6–7 trang. Mình đã rút gọn mục *Hệ thống minh họa*: bỏ câu “Cả 12 ca kiểm thử chức năng đều đạt”, gộp các ý còn lại, không đổi số liệu. Muốn về 7 trang thì cần bỏ thêm khoảng một cột nội dung. Có ba cách:
1. Bỏ khối “Bổ sung: PureSVD với các mô hình còn lại (5 cặp)” trong Bảng IV, và rút Bảng VII còn 8 dòng (bỏ Random, UserCF, ItemCF, SVD có độ lệch).
2. Bỏ Hình 3 (đường đánh đổi M1 trên validation), giữ một câu mô tả.
3. Giữ 8 trang nếu hội nghị cho phép vượt.

## Ghi chú đồng bộ báo cáo khóa luận (v25)

**Đã đồng bộ ở khóa luận v26 (30/11/2026)** theo bảng dưới, dựng bằng `docs/bao-cao/nguon_v26/dung_v26.ps1`. Phân tích mới nằm ở mục 4.11.4–4.11.6 (Bảng 4.20–4.22). Vị trí lấy theo `33_BaoCaoKhoaLuan_..._v25_28-11-2026.docx`.

| Vị trí trong khóa luận v25 | Nội dung hiện tại | Đề xuất đồng bộ |
| --- | --- | --- |
| Tóm tắt (tiếng Việt và tiếng Anh) | M1 tương đương trong biên 5%; ALS 0,2175 | Có thể thêm một câu về 5 phép chia và M1 trên ALS (không bắt buộc) |
| 1.7 Đóng góp, ý thứ nhất và thứ hai | Một lần chia; M1 trên PureSVD | Thêm kiểm chứng trên 5 phép chia; M1 trên ALS giảm ARP 24,92%, mất 4,35% NDCG@10 |
| 2.7 Các nghiên cứu liên quan | Chưa có MACR, PDA, tổng quan 2024, UMAP 2021, EASE | Thêm 4 tài liệu mới và EASE (danh mục APA của khóa luận) |
| 3.7.3 Kiểm chứng bằng loại bỏ thành phần | Lý do chọn biên 5% | Thêm giải thích ý nghĩa biên (cùng ngưỡng quy tắc chọn; nhỏ hơn nửa KTC 95% của PureSVD) |
| 4.1.1 Môi trường thực nghiệm | Chỉ máy ảo cloud | Thêm máy cá nhân dùng cho thực nghiệm bổ sung ngày 30/11 |
| 4.1.2 Quy ước kiểm định | TOST với δ từ test | Thêm δ_val và phân tích độ nhạy |
| 4.5 So sánh trên tập kiểm thử (đoạn ba hạt giống) | “không phải kiểm chứng độc lập” | Dẫn sang mục mới về nhiều phép chia; thêm EASE |
| 4.7 Đánh giá M1 (đoạn TOST, trả lời RQ3) | Chỉ trên PureSVD, biên 5% | Thêm độ nhạy biên và mục con “M1 trên ALS” |
| 4.11.1 Top-N (E7) | Top-N cao hơn PureSVD 0,0109 và 0,0112 | Thêm: chỉ có ý nghĩa ở 4/6 và 3/6 phép chia |
| 4.11 (mục mới) | Không có | Thêm mục “Độ ổn định qua nhiều phép chia” (bảng như Bảng VII) và mục “EASE” |
| 4.12 Thảo luận, đoạn mối đe dọa tính hợp lệ | “kết quả dựa trên một lần chia ngẫu nhiên” | Sửa thành 5 phép chia bổ sung với cấu hình đã khóa |
| 4.13 Kết luận chương | Như v3 | Thêm kết quả nhiều phép chia, M1 trên ALS, EASE |
| 6.1 Mức độ đạt mục tiêu | M1 tương đương ở biên 5% | Thêm “ổn định trên 5 phép chia, cả ở biên 2%” |
| 6.2 Kết luận | Như v3 | Như trên, kèm M1 trên ALS |
| 6.3 Hạn chế | Một lần chia | Sửa như hạn chế (i), (v) của bài v4 |
| 6.4 Hướng phát triển | “áp dụng M1 trên mô hình nền ALS và chấm trên một lần chia mới”; EASE, BPR | Bỏ hai việc đã làm; thay bằng: tinh chỉnh lại trên từng phép chia, điều chỉnh phạt phổ biến cho nền ALS, BPR |
| Danh mục tài liệu tham khảo | Thiếu 4 tài liệu mới | Thêm theo APA |

Số trang khóa luận: phần chính hiện là 120 trang. Nếu thêm hai mục con ở Chương 4 thì vẫn dưới mức 150 trang.
