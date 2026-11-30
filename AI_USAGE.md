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
- Kiểm chứng: Đối chiếu toàn bộ các đầu mục với file Chu de NHOM 2026-1 v1s.docx để đảm bảo thỏa mãn tiêu chí chấm điểm.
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

### 3
- Thời gian: 2026-11-30
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Gemini
- Mục đích: Xây dựng tài liệu thiết kế song song theo mô hình PCAM cho Bài A1 (docs/pcam_a1.md) và cài đặt bộ điều khiển thực nghiệm dòng lệnh CLI (src/a1_dot_product/main_a1.c).
- Prompt hoặc tóm tắt prompt: Soạn thảo tài liệu thiết kế PCAM (Partitioning, Communication, Agglomeration, Mapping) cho bài toán tích vô hướng 2 vector; viết mã nguồn file main_a1.c hỗ trợ tham số CLI nhận phương pháp (seq/omp), kích thước N, số luồng p, đo tách bạch 4 mốc thời gian (init, io, compute, total), kiểm chứng tính đúng đắn với cờ --verify và xuất dữ liệu chuẩn 1 dòng CSV.
- Kết quả: Hoàn thành tài liệu phân tích 4 bước PCAM phân rã miền dữ liệu kết hợp reduction tree, và mã nguồn C hoàn chỉnh cho file điều khiển main_a1.c.
- Chỉnh sửa của nhóm: Tinh chỉnh điều kiện giải phóng bộ nhớ an toàn khi cấp phát thất bại, chuẩn hóa cờ dòng lệnh (--verify, --header) để tích hợp tự động với PowerShell/Bash script, đảm bảo kết quả kiểm chứng không tính vào thời gian đo hiệu năng compute_time.
- Kiểm chứng: Biên dịch thực tế bằng GCC trên Windows, đối chiếu kết quả đo tách thời gian trên các kích thước 5M, 25M, 60M phần tử, kiểm tra định dạng CSV khớp tiêu chuẩn thống kê của nhóm.
- Commit/issue liên quan: Commit 3 (feat(a1): implement sequential dot product and PCAM design document) và Commit 4 (feat(a1): implement OpenMP reduction dot product and benchmark CLI).

### 4
- Thời gian: 2026-11-30
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Gemini
- Mục đích: Thiết kế và cài đặt chương trình điều phối thực nghiệm dòng lệnh CLI cho bài toán Histogram (src/histogram/main_hist.c).
- Prompt hoặc tóm tắt prompt: Viết mã nguồn file main_hist.c bằng ngôn ngữ C đóng vai trò driver điều phối thử nghiệm; hỗ trợ hai chế độ nạp dữ liệu: (1) nạp file mẫu từ đĩa bằng cờ --file kèm kiểm chứng tự động với đáp án mẫu expected, (2) sinh mảng ngẫu nhiên trực tiếp trên RAM bằng xorshift32 theo phân phối đều (uniform) và phân phối lệch (skewed 90% bin 0); đo tách biệt 4 mốc thời gian (init, io, compute, total) và xuất kết quả đúng chuẩn 1 dòng CSV.
- Kết quả: Nhận được toàn bộ mã nguồn file src/histogram/main_hist.c đáp ứng đầy đủ các tham số CLI, quản lý bộ nhớ an toàn và tích hợp các hàm đo thời gian, kiểm thử tính đúng đắn dùng chung.
- Chỉnh sửa của nhóm: Tinh chỉnh logic giải phóng bộ nhớ khi xảy ra lỗi cấp phát RAM, ép kiểu an toàn cho các biến kích thước dữ liệu lớn (size_t và long long), và tách biệt thời gian kiểm chứng (verified) nằm ngoài vùng đo hiệu năng compute_time.
- Kiểm chứng: Biên dịch thực tế bằng MinGW-w64 GCC trên Windows (-O3 -fopenmp -Wall); kiểm thử chạy thành công cả chế độ đọc file mẫu data/sample_small.txt lẫn chế độ sinh RAM 10M, 50M phần tử đều đạt verified=1.
- Commit/issue liên quan: Commit 5 (feat(hist): implement sequential baseline, stubs, and benchmark CLI runner).

### 5
- Thời gian: 2026-11-30
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Gemini
- Mục đích: Xây dựng script biên dịch tự động hóa dự án (build.bat) trên môi trường Windows.
- Prompt hoặc tóm tắt prompt: Viết file script build.bat tự động kiểm tra trình biên dịch GCC, tạo thư mục bin, biên dịch a1.exe với cờ tối ưu (-O3 -fopenmp -Wall) và tự động phát hiện liên kết linh hoạt giữa file stub tạm thời hoặc các file song song chính thức (hist_atomic.c, hist_reduction.c) để xuất ra hist.exe.
- Kết quả: File build.bat hoàn chỉnh hỗ trợ tự động hóa toàn bộ công đoạn build của cả nhóm chỉ bằng một câu lệnh duy nhất.
- Chỉnh sửa của nhóm: Tích hợp cú pháp kiểm tra biến trễ (setlocal enabledelayedexpansion) trong batch script để nhận diện file nguồn song song khi các thành viên khác nộp bài.
- Kiểm chứng: Chạy thử .\build.bat trên terminal VS Code, kiểm tra cả hai file thực thi bin\a1.exe và bin\hist.exe được tạo mới thành công không lỗi.
- Commit/issue liên quan: Commit cập nhật công cụ tiện ích biên dịch.

## Tuyên bố
Nhóm chịu trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp.