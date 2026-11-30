# NHẬT KÝ SỬ DỤNG AI

## Lịch sử

### 1
- Thời gian: 2026-11-29
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Gemini
- Mục đích: Phân tích đề cương, lựa chọn chủ đề, xác lập quy chuẩn thực nghiệm và lập kế hoạch phân công công việc chi tiết cho nhóm 3 người.
- Prompt hoặc tóm tắt prompt: Dựa vào danh sách chủ đề và file hướng dẫn đồ án, tư vấn chủ đề dễ triển khai nhất, dễ chia việc trên Git và lập kế hoạch triển khai từng bước cho phần việc của Thành viên 1.
- Kết quả: Đề xuất chọn Chủ đề 4 (Histogram song song), xác định quy chuẩn đo đạc thực nghiệm (đo tách thời gian, chạy lặp 5 lần, tính Median/IQR/Speedup/Efficiency cho thời gian tính toán), cân chỉnh quy mô dữ liệu phù hợp RAM 4GB (A1 đến 60 triệu, Histogram đến 250 triệu phần tử) và phân chia module độc lập cho 3 thành viên.
- Phần đã sử dụng: Tiếp nhận bảng phân chia công việc đưa vào file CONTRIBUTIONS.md và quy chuẩn thực nghiệm đưa vào README.md.
- Chỉnh sửa của nhóm: Tinh chỉnh lại danh mục file cho môi trường C/OpenMP trên Windows, điều chỉnh mức dữ liệu phù hợp với phần cứng Intel i5-3337U.
- Kiểm chứng: Đối chiếu toàn bộ các đầu mục với file Huong_dan_TTSS.docx để đảm bảo thỏa mãn 100% tiêu chí chấm điểm.
- Commit/issue liên quan: Commit khởi tạo dự án.

### 2
- Thời gian: 2026-11-30
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Gemini
- Mục đích: Thiết kế và sinh mã nguồn C cho các module tiện ích dùng chung: bộ sinh dữ liệu ngẫu nhiên xác định (data_gen.h, data_gen.c) và bộ kiểm thử tính đúng đắn (verify.h).
- Prompt hoặc tóm tắt prompt: Viết code C cho data_gen.h, data_gen.c (sinh dữ liệu phân phối đều và phân phối lệch bằng thuật toán xorshift32 không phụ thuộc RAND_MAX của Windows, kèm hàm đọc file text) và verify.h (hàm kiểm chứng sai số tương đối cho tích vô hướng và kiểm chứng khớp từng bin, tổng phần tử cho histogram).
- Kết quả: Nhận được mã nguồn hoàn chỉnh của data_gen.h, data_gen.c sử dụng xorshift32 với seed xác định để đồng bộ kết quả trên mọi máy, cùng verify.h hỗ trợ kiểm chứng độc lập trước và sau khi đo hiệu năng.
- Phần đã sử dụng: Toàn bộ code cho src/common/data_gen.h, src/common/data_gen.c và src/common/verify.h.
- Chỉnh sửa của nhóm: Kiểm tra kiểu dữ liệu long long cho mảng bin tránh tràn số khi kích thước dữ liệu lớn, cố định ngưỡng xác suất 90% cho phân phối lệch và thêm kiểm tra mã lỗi cấp phát bộ nhớ.
- Kiểm chứng: Biên dịch thử nghiệm với gcc trên Windows, đối chiếu kết quả hàm đọc file với dữ liệu mẫu nhỏ sample_small.txt và sample_small_expected.txt.
- Commit/issue liên quan: Commit 2 (feat(common): implement timer, verifier, xorshift data generator, and small test sample).

## Tuyên bố
Nhóm chịu trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp.