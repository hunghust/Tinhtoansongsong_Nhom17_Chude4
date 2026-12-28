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

### 6
- Thời gian: 2026-12-06
- Người sử dụng: Kim Duy Vương
- Công cụ/mô hình: Gemini
- Mục đích: Rà soát cấu trúc dự án của Thành viên 1 và hoàn thiện cài đặt thuật toán Local Histogram + Reduction bằng ngôn ngữ C (`src/histogram/hist_reduction.c`) để tích hợp vào `build.bat`.
- Prompt hoặc tóm tắt prompt: Đối chiếu với bộ khung của Thành viên 1 (`guideline.txt`, `build.bat`, `src/histogram/histogram.h`, `src/histogram/hist_seq.c`), nhờ hỗ trợ chuyển logic đếm mảng cục bộ từ bản thử nghiệm `src/hist_reduction.cpp` sang C thuần trong `src/histogram/hist_reduction.c` dùng đệm cache line tránh false sharing.
- Kết quả: Hoàn thiện `src/histogram/hist_reduction.c` khớp đúng chữ ký hàm `histogram_reduction(...)` trong `histogram.h`, dùng `calloc` kèm bước nhảy `stride` bội số `CACHE_LINE_LL = 8` (64 byte), đếm độc lập trên `local_bins` và cộng gộp sau rào chắn.
- Phần đã sử dụng: Tham khảo cấu trúc kiểm tra biên và xóa mảng của `hist_seq.c` (Thành viên 1) kết hợp mã nguồn C được AI gợi ý hỗ trợ cho `src/histogram/hist_reduction.c`.
- Chỉnh sửa của nhóm: Rà soát lại điều kiện biên, dọn bỏ file thực thi dư `hist_reduction.exe` và đối chiếu quy chuẩn đặt tên file theo `build.bat`.
- Kiểm chứng: Biên dịch sạch bằng `gcc -O3 -fopenmp -Wall -Wextra`; chạy thử tích hợp với `main_hist.c`, `hist_seq.c`, `data_gen.c` cho `verified = 1` trên dữ liệu mẫu `data/sample_small.txt` và các cấu hình sinh RAM (`N = 10M`, `K = 256, 4096`, `uniform`/`skewed`, `threads = 1, 4`).
- Commit/issue liên quan: Commit `de66301` (`feat(hist): implement local histogram reduction in C for build.bat`).

### 7
- Thời gian: 2026-12-06
- Người sử dụng: Kim Duy Vương
- Công cụ/mô hình: Gemini
- Mục đích: Xây dựng tài liệu thiết kế song song PCAM cho phương pháp Local Histogram + Reduction (`docs/pcam_reduction.md`) và xử lý lỗi hiển thị công thức trên GitHub.
- Prompt hoặc tóm tắt prompt: Tham khảo tài liệu `docs/pcam_a1.md` và hướng dẫn `guideline.txt` của Thành viên 1, nhờ hỗ trợ soạn thảo phân tích 4 bước PCAM cho `src/histogram/hist_reduction.c`, sau đó nhờ kiểm tra và sửa lỗi render ký tự `_` trong MathJax trên GitHub.
- Kết quả: Hoàn thành `docs/pcam_reduction.md` trình bày rõ Partitioning, Communication (0 xung đột ở pha đếm, O(T * K) ở pha gộp), Agglomeration (đánh đổi cache L1/L2 theo K), Mapping (đệm cache line chống false sharing) và khắc phục lỗi `'_' allowed only in math mode`.
- Phần đã sử dụng: Dàn ý tham khảo từ `docs/pcam_a1.md` và `guideline.txt` (Thành viên 1) cùng nội dung nháp do AI hỗ trợ soạn thảo và chỉnh lỗi cú pháp Markdown/MathJax.
- Chỉnh sửa của nhóm: Rút gọn phần mở đầu, lược bỏ các mục chưa có số liệu thực nghiệm chung của cả nhóm trước khi duyệt trên GitHub, rồi kiểm tra lại hiển thị thực tế trên nhánh `main`.
- Kiểm chứng: Đối chiếu nội dung với cài đặt thực tế trong `src/histogram/hist_reduction.c` và kiểm tra trực tiếp trang hiển thị Markdown trên GitHub sau khi sửa lỗi MathJax.
- Commit/issue liên quan: Commit `6acad5d` (`docs(hist): add PCAM design document for local reduction`) và `ada439e` (`docs(hist): fix GitHub MathJax underscore rendering in pcam_reduction.md`).

### 8
- Thời gian: 2026-12-06
- Người sử dụng: Kim Duy Vương
- Công cụ/mô hình: Gemini
- Mục đích: Nâng cấp script xử lý thống kê và vẽ biểu đồ (`scripts/plot_results.py`) theo đúng chuẩn CSV và tiêu chí tính Speedup của Thành viên 1.
- Prompt hoặc tóm tắt prompt: Dựa trên định dạng 11 cột CSV trong `src/common/timer.h` và hướng dẫn xử lý số liệu trong `guideline.txt` của Thành viên 1, nhờ hỗ trợ sửa `scripts/plot_results.py` để tính Speedup đúng so với mốc tuần tự `seq` thay vì `threads = 1` của từng phương pháp, tính đầy đủ Median/IQR/Std/Efficiency và vẽ 4 biểu đồ chuẩn.
- Kết quả: Script `scripts/plot_results.py` lọc `verified == 1`, tính `runs`, `median_s`, `mean_s`, `min_s`, `max_s`, `std_s`, `iqr_s`, `speedup` (chia cho `T_seq` của `method == 'seq'`), `efficiency`, xuất `results/summary_metrics.csv` và vẽ 4 biểu đồ vào `results/plots/`.
- Phần đã sử dụng: Quy chuẩn cột CSV từ `timer.h` và đặc tả 4 biểu đồ trong `guideline.txt` (Thành viên 1) kết hợp phần mã Python được AI hỗ trợ viết lại trong `scripts/plot_results.py`.
- Chỉnh sửa của nhóm: Kiểm tra lại cách chọn (N, K) đại diện và bổ sung hỗ trợ tham số dòng lệnh `--input`, `--output-dir` để dễ chạy kiểm thử.
- Kiểm chứng: Kiểm tra tĩnh bằng `pyrefly` (`0 errors`) và chạy thử end-to-end với file CSV giả lập (bao gồm dòng `verified = 0`), xác nhận xuất đúng `summary_metrics.csv` và 4 file ảnh PNG.
- Commit/issue liên quan: Commit `520e477` (`feat(scripts): compute median/IQR/speedup vs seq and generate 4 plots`).

### 9
- Thời gian: 2026-12-07
- Người sử dụng: Triệu Tiến Thành
- Công cụ/mô hình: Claude Code (Claude Opus 5.5)
- Mục đích: Kiểm định lại quy trình thiết kế PCAM cho phương án Atomic.
- Prompt hoặc tóm tắt prompt: Rà soát tài liệu PCAM cũ (`docs/PCAM_design.md`), viết lại theo đúng 4 bước chuẩn Partitioning, Communication, Agglomeration, Mapping, loại bỏ phần dư, giữ lại phần phân tích contention.
- Kết quả: Tài liệu `docs/pcam_atomic.md` gồm: mô tả bài toán; 4 bước PCAM (phân rã theo dữ liệu, race condition và lời giải atomic, gom khối liên tiếp `schedule(static)`, ánh xạ khối lên thread kèm sơ đồ); mục 6 phân tích contention theo phân bố dữ liệu và số bin (bin nóng, false sharing khi K nhỏ, K lớn), có bảng đối chiếu số liệu đo.
- Phần đã sử dụng: Cấu trúc 4 bước và phần đối chiếu số liệu (mục 6.5). Nội dung phân tích mục 2–6 giữ từ bản trước của Thành viên 2.
- Chỉnh sửa của nhóm: Bỏ mục kết quả thực nghiệm chi tiết của bản thử nghiệm C++ (bảng đầy đủ, quan sát chưa kết luận, cấu hình máy) để tài liệu tập trung vào thiết kế; cập nhật đoạn code Mapping theo bản C chính thức và số luồng theo ma trận chung (T = 1–4).
- Kiểm chứng: Đối chiếu từng bước PCAM với mã nguồn thực tế trong `src/histogram/hist_atomic.c`; đối chiếu bảng dự đoán contention (mục 6.4) với số liệu đo (mục 6.5).
- Commit/issue liên quan: Commit đưa `docs/pcam_atomic.md` lên nhánh `feature/hist-atomic`.

### 10
- Thời gian: 2026-12-07
- Người sử dụng: Triệu Tiến Thành
- Công cụ/mô hình: Claude Code (Claude Opus 5.5)
- Mục đích: Hỗ trợ sửa lại mã nguồn phương án Atomic cho khớp khung chung của nhóm.
- Prompt hoặc tóm tắt prompt: Đọc mục "Nhiệm vụ của Thành viên 2" trong `guideline.txt`, chuyển bản thử nghiệm C++ (`src/hist_atomic.cpp`) sang C, khớp interface `histogram_atomic(...)` trong `src/histogram/histogram.h` để `build.bat` liên kết thay cho `hist_stubs.c`.
- Kết quả: `src/histogram/hist_atomic.c` dùng `#pragma omp parallel for schedule(static)` và `#pragma omp atomic update`, xóa `bins` trước khi đếm, bỏ qua chỉ số ngoài `[0, num_bins)` giống `hist_seq.c`, giữ cờ `-DNO_ATOMIC` làm bản đối chứng race condition. Xóa file thử nghiệm `src/hist_atomic.cpp` không còn dùng.
- Phần đã sử dụng: Toàn bộ mã nguồn `src/histogram/hist_atomic.c`.
- Chỉnh sửa của nhóm: Thống nhất dùng bộ sinh dữ liệu, đo thời gian và kiểm chứng chung trong `main_hist.c` thay cho phần sinh dữ liệu và thống kê riêng của bản C++.
- Kiểm chứng: `gcc -O3 -fopenmp -Wall -Wextra` không cảnh báo; `.\bin\hist.exe atomic --file data/sample_small.txt data/sample_small_expected.txt 4` cho `verified = 1`.
- Commit/issue liên quan: Commit đưa `src/histogram/hist_atomic.c` lên và xóa `src/hist_atomic.cpp` trên nhánh `feature/hist-atomic`.

### 11
- Thời gian: 2026-12-07
- Người sử dụng: Triệu Tiến Thành
- Công cụ/mô hình: Claude Code (Claude Opus 5.5)
- Mục đích: Viết script đo đạc tự động và kiểm định tính đúng đắn của bản Atomic.
- Prompt hoặc tóm tắt prompt: Viết script Python chạy đúng 5 bước trong `guideline.txt` mục 1.2: build một lần bằng `cmd /c build.bat`, tạo `results/`, ghi header CSV, quét ma trận A1 và Histogram (lặp 5 lần mỗi cấu hình), ghi stdout của từng lần chạy vào `results/benchmark_results.csv`; đặt tên `run_benchmarks_atomic.py` để tránh trùng với script của thành viên khác.
- Kết quả: `scripts/run_benchmarks_atomic.py` sinh 75 lần chạy A1 và 810 lần chạy Histogram, ghi và flush từng dòng, có tùy chọn `--quick`, `--only`, `--reps`, `--output`, `--skip-build`; báo số lần lỗi và số dòng `verified != 1`.
- Phần đã sử dụng: Toàn bộ mã nguồn `scripts/run_benchmarks_atomic.py`.
- Chỉnh sửa của nhóm: Gọi `build.bat` bằng đường dẫn tuyệt đối vì `cmd` không tìm file trong thư mục hiện hành khi chạy từ Git Bash; ép stdout/stderr sang UTF-8 để in tiếng Việt khi chuyển hướng ra file.
- Kiểm chứng: `python scripts/run_benchmarks.py --quick` cho 46/46 dòng `verified = 1`. Bản biên dịch với `-DNO_ATOMIC`, cấu hình `N = 10M`, `K = 64`, `skewed`, `T = 4`: bin 0 chỉ đếm được 2.615.198 so với 9.015.648 của bản tuần tự, `verified = 0`, chứng minh atomic là cần thiết.
- Commit/issue liên quan: Commit đưa `scripts/run_benchmarks_atomic.py` lên nhánh `feature/hist-atomic` (đã đổi tên thành `scripts/run_benchmarks.py` sau khi gộp nhánh).

### 12
- Thời gian: 2026-12-12
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Antigravity (Gemini)
- Mục đích: Rà soát toàn diện mã nguồn, dữ liệu thực nghiệm, tài liệu và nâng cấp chất lượng 4 biểu đồ phục vụ báo cáo và thuyết trình.
- Prompt hoặc tóm tắt prompt: Rà soát toàn bộ mã nguồn C, script benchmark/plot, tài liệu PCAM, số liệu CSV và cấu trúc slide; dọn các file kết quả thử nghiệm cũ, đồng bộ tài liệu với số liệu thực nghiệm chính thức (885 lần đo) và chuẩn hóa tiếng Việt có dấu + nhãn số liệu cho 4 biểu đồ.
- Kết quả: Loại bỏ các file kết quả thử nghiệm cũ và `scripts/analyze_contention.py`; cập nhật `.gitignore` để theo dõi bộ kết quả chính thức (`benchmark_results.csv`, `summary_metrics.csv`, `results/plots/*.png`) và loại trừ thư mục `Slide/`; nâng cấp `scripts/plot_results.py` vẽ lại 4 biểu đồ có dấu tiếng Việt kèm nhãn giá trị rõ ràng; bổ sung MSSV vào `CONTRIBUTIONS.md`, `README.md` và cập nhật mục 6 của `docs/pcam_atomic.md` theo số liệu chính thức.
- Phần đã sử dụng: Toàn bộ các bản chỉnh sửa tài liệu, `.gitignore` và nâng cấp hiển thị trong `scripts/plot_results.py`.
- Chỉnh sửa của nhóm: Kiểm tra lại toàn bộ 4 biểu đồ PNG sau khi xuất, xác nhận khớp số liệu `summary_metrics.csv` và kiểm duyệt nội dung trước khi đẩy lên nhánh `main`.
- Kiểm chứng: Chạy lại `python scripts/plot_results.py` từ `results/benchmark_results.csv` (885/885 `verified = 1`), kiểm tra trực quan 4 ảnh PNG mới và rà soát `git status`/`git diff`.
- Commit/issue liên quan: Commit `bb63514` chuẩn hóa kết quả chính thức, biểu đồ và tài liệu trước khi nộp.

### 13
- Thời gian: 2026-12-12 – 2026-12-13
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Antigravity (Gemini)
- Mục đích: Hỗ trợ cấu trúc, định dạng LaTeX Beamer (Prism) và biên tập thống nhất bộ slide thuyết trình của nhóm dựa trên mã nguồn, tài liệu PCAM và số liệu thực nghiệm đã hoàn thiện.
- Prompt hoặc tóm tắt prompt: Từ mã nguồn, tài liệu `docs/pcam_*.md`, bảng `results/summary_metrics.csv` và 4 biểu đồ đã chạy sẵn của nhóm, hỗ trợ đề xuất bố cục từng phần slide (Bài chung A1, Histogram tuần tự/Atomic/Local Histogram + Reduction, Thực nghiệm & Đánh giá), chuẩn hóa mã LaTeX Beamer, gộp phần nội dung của các thành viên và xử lý các lỗi tràn khung/cắt chữ khi biên dịch trên Prism.
- Kết quả: Đề xuất bố cục slide gọn rõ theo quy tắc do nhóm đặt ra (cô đọng, đúng thời lượng thuyết trình ~20 phút, tách bạch rõ phần lý thuyết tổng quát và phần số liệu thực nghiệm) và hỗ trợ tinh chỉnh mã Beamer/TikZ để hiển thị cân đối.
- Phần đã sử dụng: Tham khảo cấu trúc trình bày, mã định dạng khung Beamer/TikZ và các bản rà soát bố cục hiển thị cho thư mục `Slide/` (xuất bản PDF `TTSS_slide-4.pdf`).
- Chỉnh sửa của nhóm: Nhóm chủ động quyết định cấu trúc 3 phần và quy ước tiêu đề từng slide; tự kiểm duyệt từng trang sau khi biên dịch trên Prism, yêu cầu tách/giữ nguyên vẹn hàm mã nguồn, phân biệt rõ bộ mẫu `sample_small.txt` (chỉ test nhanh) với dữ liệu đo trên RAM, gộp và tinh chỉnh phần trình bày của cả 3 thành viên.
- Kiểm chứng: Biên dịch trực tiếp toàn bộ bộ slide trên Prism, rà soát từng trang PDF về bố cục, công thức, tên hàm và đối chiếu 100% số liệu trên slide với `results/summary_metrics.csv`.
- Commit/issue liên quan: Không đẩy lên Git (thư mục `Slide/` được loại trừ qua `.gitignore` theo quy ước của nhóm, nộp kèm bản PDF).

### 14
- Thời gian: 2026-12-26 – 2026-12-28
- Người sử dụng: Nguyễn Trí Hùng
- Công cụ/mô hình: Antigravity (Gemini)
- Mục đích: Hỗ trợ khởi tạo khung LaTeX trên Overleaf, rà soát văn phong học thuật, vẽ sơ đồ TikZ và kiểm tra tính nhất quán kỹ thuật cho báo cáo cuối kỳ của nhóm.
- Prompt hoặc tóm tắt prompt: Dựa trên toàn bộ mã nguồn `src/`, tài liệu thiết kế `docs/pcam_*.md`, dữ liệu đo chính thức `results/*.csv`, 4 biểu đồ và quy chuẩn soạn thảo do nhóm quy định, hỗ trợ dựng khung LaTeX (bìa, mục lục, gói lệnh, bảng biểu), đề xuất dàn ý từng mục trước khi viết và rà soát lỗi cú pháp/tham chiếu/tràn lề trong quá trình hoàn thiện 5 chương báo cáo.
- Kết quả: Hỗ trợ hoàn thiện khung LaTeX biên dịch sạch bằng `pdfLaTeX` trên Overleaf, các sơ đồ TikZ minh họa PCAM/bộ nhớ đệm, các bảng trích xuất số liệu từ `benchmark_results.csv` và `summary_metrics.csv`, cùng các lượt kiểm tra tĩnh cú pháp/tham chiếu.
- Phần đã sử dụng: Sử dụng khung cấu hình LaTeX, bản nháp đã qua duyệt dàn ý của từng mục, các sơ đồ TikZ và công cụ kiểm tra tĩnh cú pháp trong thư mục `Report/` (xuất bản PDF cuối `Bao_cao_ttss_nhom17.pdf`).
- Chỉnh sửa của nhóm: Nhóm trực tiếp đặt tiêu chuẩn trình bày và duyệt dàn ý trước từng mục; chủ động biên tập lại văn phong, thuật ngữ (phân biệt *hiệu năng* với *hiệu suất* $E(p)$, dùng thống nhất *race condition*, *false sharing*, `phương án Atomic`, `phương án Local Histogram + Reduction`), chỉnh lại cấu trúc Chương 5 theo đúng 1-1 yêu cầu đề cương, tự biên tập phần Lời cảm ơn/Tóm tắt/Đóng góp và cập nhật đồng bộ `CONTRIBUTIONS.md`.
- Kiểm chứng: Biên dịch nhiều vòng trên Overleaf bằng `pdfLaTeX`, đọc duyệt từng trang trên toàn bộ 61 trang bản PDF cuối (`Bao_cao_ttss_nhom17.pdf`), kiểm tra hiển thị từng hình vẽ/bảng biểu/tài liệu tham khảo và đối chiếu lại toàn bộ số liệu với `results/benchmark_results.csv` và `results/summary_metrics.csv`.
- Commit/issue liên quan: Commit `f689f7c` (đồng bộ `CONTRIBUTIONS.md`); thư mục mã nguồn `Report/` giữ cục bộ để biên dịch Overleaf và nộp bản PDF chính thức.

## Tuyên bố
Nhóm chịu trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp.