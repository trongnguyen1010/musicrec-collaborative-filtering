# MusicRec: khuyến nghị nghệ sĩ âm nhạc dựa trên lọc cộng tác

Mã nguồn khóa luận tốt nghiệp (đề tài 33) của Cao Trọng Nguyễn và Lê Khắc Gia Khang. Bài toán: từ lịch sử nghe nhạc ngầm của một người, gợi ý K nghệ sĩ họ chưa nghe nhưng có khả năng thích, trên bộ dữ liệu Last.fm HetRec 2011 (1.877 người dùng, 17.617 nghệ sĩ, 92.801 cặp người dùng – nghệ sĩ kèm lượt nghe).

- **Demo trực tuyến:** https://musicrec-collaborative-filtering.vercel.app
- **API:** https://musicrec-collaborative-filtering.onrender.com (tài liệu tương tác ở `/docs`)

## Nội dung

- **Sáu mô hình đối sánh:** Random, Popularity, UserCF, ItemCF, SVD có độ lệch và PureSVD; Implicit ALS là thực nghiệm mở rộng.
- **M1:** tái xếp hạng danh sách của PureSVD để giảm thiên lệch phổ biến (tham số λ, β).
- **M2:** gợi ý cho người dùng mới chỉ chọn 1–5 nghệ sĩ, kết hợp người nghe tương tự và thẻ nội dung.
- **Quy trình đánh giá khóa trước:** chia train/validation/test theo từng người dùng (seed 42), chọn cấu hình chỉ trên validation, khóa cấu hình rồi mới chạy tập test một lần; kiểm định Wilcoxon, Holm, bootstrap, TOST.
- **Ứng dụng:** gói mô hình có mã băm SHA-256, API FastAPI và giao diện Next.js trình bày kết quả theo bốn bước.

## Kết quả chính (tập test, top-10, 1.855 người dùng)

| Mô hình | NDCG@10 | Precision@10 | Recall@10 | Coverage | ARP |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random | 0,0006 | 0,0004 | 0,0010 | 70,32% | 4,5 |
| Popularity | 0,0688 | 0,0359 | 0,0784 | 0,19% | 348,3 |
| UserCF | 0,0189 | 0,0127 | 0,0287 | 12,20% | 47,9 |
| ItemCF | 0,0175 | 0,0096 | 0,0221 | 24,57% | 50,8 |
| SVD có độ lệch | 0,0626 | 0,0311 | 0,0680 | 0,38% | 319,8 |
| PureSVD | 0,1828 | 0,0884 | 0,1942 | 1,86% | 174,2 |
| M1 trên PureSVD | 0,1814 | 0,0882 | 0,1939 | 2,94% | 146,9 |
| Implicit ALS (mở rộng) | 0,2175 | 0,1071 | 0,2375 | 5,14% | 132,0 |

Nguồn: `docs/results/chinh_thuc_cloud_20261026/test/metrics.csv`, tổng hợp trong `frontend/src/data/results.json`. ARP là số người nghe trung bình của nghệ sĩ được gợi ý (thấp là ít thiên về nghệ sĩ nổi tiếng). M1 giữ NDCG@10 tương đương PureSVD (TOST, biên 5%) và giảm ARP@10 15,69%. Danh sách gợi ý trên API trùng 100% với đánh giá ngoại tuyến (`docs/results/chuong_5/check_release.json`).

## Cấu trúc thư mục

```text
src/musicrec/      thư viện: dữ liệu, mô hình, đánh giá, phục vụ (serving) và API FastAPI
scripts/           các bước tiền xử lý, huấn luyện, tinh chỉnh, đánh giá và xuất số liệu
configs/           cấu hình dữ liệu, mô hình và đánh giá
tests/             kiểm thử đơn vị và hợp đồng API (pytest)
frontend/          giao diện Next.js (xem frontend/README.md)
artifacts/         gói mô hình demo-chinh-thuc-20261026 và đáp án tập test dùng cho demo
docs/results/      kết quả thực nghiệm đã lưu (md, csv, json) theo từng chương
docs/              ghi chú thiết kế, API, data card
```

Dữ liệu gốc (`data/raw/`) và thư mục chạy thực nghiệm (`outputs/`) không đưa lên Git. Dữ liệu tải tại trang HetRec 2011 của GroupLens rồi đặt vào `data/raw/hetrec2011/`.

## Cài đặt và chạy

Cần Python 3.11 và Node.js 20 trở lên.

```powershell
pip install -e ".[dev]"
```

Chạy API với gói mô hình có sẵn trong kho:

```powershell
uvicorn musicrec.api.main:app --port 8000
```

Chạy giao diện (thư mục `frontend/`; mặc định gọi API ở http://127.0.0.1:8000, đổi bằng biến `NEXT_PUBLIC_API_URL`):

```powershell
cd frontend
npm install
npm run dev
```

Các biến môi trường của API: `MUSICREC_RELEASE_DIR` (thư mục gói mô hình), `MUSICREC_TEST_TARGETS` (tệp đáp án tập test cho bước 1 của demo), `MUSICREC_CORS_ORIGINS` (tên miền giao diện được phép gọi).

## API

| Phương thức | Đường dẫn | Chức năng |
| --- | --- | --- |
| GET | `/health` | Trạng thái và phiên bản gói mô hình |
| GET | `/users` | Danh sách người dùng có sẵn |
| GET | `/users/{user_id}/history` | Lịch sử nghe đã biết |
| GET | `/users/{user_id}/test-targets` | Nghệ sĩ trong tập test, chỉ để giao diện đối chiếu |
| GET | `/artists?q=` | Tìm nghệ sĩ cho người dùng mới |
| POST | `/recommend` | `user_id` → PureSVD, M1 hoặc ALS; 1–5 nghệ sĩ → M2; hồ sơ rỗng → Popularity |

Chi tiết yêu cầu và phản hồi ở [docs/api.md](docs/api.md).

## Chạy lại thực nghiệm

Các bước theo đúng thứ tự trong báo cáo, mỗi lệnh ghi kết quả vào một thư mục mới trong `outputs/` (không ghi đè):

```powershell
python -B scripts/preprocess.py --raw-dir data/raw/hetrec2011 --output-dir outputs/runs/cleaning
python -B scripts/split_data.py --clean-run outputs/runs/cleaning --output-dir outputs/runs/split
python -B scripts/prepare_inputs.py --split-run outputs/runs/split --output-dir outputs/runs/representations
```

Huấn luyện và tinh chỉnh từng mô hình dùng các tập lệnh `scripts/run_*.py` và `scripts/tune_validation.py`; đánh giá tập test dùng `scripts/evaluate_test.py` và `scripts/evaluate_m2_test.py`. `scripts/run_chuong_3.py` chạy lại hai lần toàn bộ các bước tiền xử lý và chia tập từ dữ liệu gốc và ghi lại môi trường máy; hai lần chạy cho tệp trùng từng byte.

## Kiểm tra mã

```powershell
ruff check .
mypy src/musicrec
pytest
```

Lần chạy ngày 05/12/2026: ruff và mypy đạt, pytest 170 ca đạt.

## Tác giả

Cao Trọng Nguyễn, Lê Khắc Gia Khang. Giấy phép MIT.
