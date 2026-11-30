# Phản biện bài báo SSRC (nhận ngày 30/11/2026)

Bài: “Khuyến nghị nghệ sĩ âm nhạc bằng lọc cộng tác trên Last.fm HetRec 2011: so sánh mô hình bằng kiểm định thống kê và tái xếp hạng giảm thiên lệch độ phổ biến”, Hội nghị khoa học cấp Khoa FIT.IUH. Hạn nộp bản chỉnh sửa: 02/12/2026.

Nội dung dưới đây chép lại từ thư nhóm nhận được. Cách xử lý từng ý nằm trong [DOI_CHIEU_PHAN_BIEN_B_30-11-2026.md](DOI_CHIEU_PHAN_BIEN_B_30-11-2026.md).

## Người đánh giá A

Bài làm rõ ràng và chặt chẽ. Khuyến nghị: Chấp nhận bài gửi.

## Người đánh giá B

1. **Tóm tắt.** Bài báo đánh giá các mô hình lọc cộng tác trên Last.fm HetRec 2011 theo giao thức thống nhất, kết hợp kiểm định thống kê. Tác giả đề xuất M1 giảm thiên lệch độ phổ biến và M2 hỗ trợ người dùng mới. M1 giảm ARP 15,69% và tương đương PureSVD về NDCG@10 trong biên 5%, hiệu quả M2 phụ thuộc giao thức đánh giá.
2. **Tính mới.** Có một số yếu tố mới. Đóng góp chủ yếu nằm ở quy trình đánh giá có kiểm soát, kết hợp kiểm định thống kê và khảo sát sự đánh đổi giữa độ chính xác, độ đa dạng và mức độ phổ biến. M1 và M2 có giá trị thực nghiệm nhưng tính mới về thuật toán chưa cao do chủ yếu kết hợp các kỹ thuật đã có.
3. **Phương pháp.** Có một số thiếu sót nhỏ. Phương pháp tương đối chặt chẽ, có khóa cấu hình, kiểm định Wilcoxon, hiệu chỉnh Holm, bootstrap và TOST. Tuy nhiên, kết quả chủ yếu dựa trên một lần chia dữ liệu và M1 chưa được đánh giá trên implicit ALS.
4. **Trình bày.** Rất rõ ràng, mạch lạc.
5. **Tài liệu tham khảo.** Tương đối đầy đủ. Nên bổ sung các nghiên cứu hiện đại về giảm thiên lệch độ phổ biến, đồng thời xem xét đối sánh với BPR hoặc EASE.
6. **Đề xuất chung.** Accept.
7. **Góp ý chi tiết.**
   - Điểm mạnh: quy trình bài bản, tái lập; kiểm định thống kê phù hợp; có ablation, phân tích độ nhạy và thước đo đa dạng độc lập; trình bày minh bạch kết quả chưa đạt và hạn chế, có mã nguồn.
   - (B1) Độ tin cậy: nên lặp lại trên nhiều lần chia dữ liệu độc lập để kiểm chứng tính ổn định của thứ hạng, thay vì chỉ đổi seed huấn luyện trên cùng một tập.
   - (B2) Mô hình đối sánh: implicit ALS đạt NDCG@10 0,2175, cao hơn PureSVD (0,1828), độ bao phủ và ILD cao hơn, ARP thấp hơn M1. Nên thử M1 trên ALS để xác định giá trị bổ sung của tái xếp hạng.
   - (B3) Kiểm định tương đương: nên giải thích ý nghĩa thực tiễn của biên 5% và kiểm tra độ nhạy với biên tuyệt đối xác định từ validation, vì biên TOST hiện tính từ NDCG@10 của PureSVD trên test.

Khuyến nghị: Chấp nhận bài gửi.
