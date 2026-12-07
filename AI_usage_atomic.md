# NHẬT KÝ SỬ DỤNG AI: PHƯƠNG ÁN ATOMIC (THÀNH VIÊN 2)

Người sử dụng: Triệu Tiến Thành. Phạm vi: `src/histogram/hist_atomic.c`, `scripts/run_benchmarks_atomic.py`, `docs/pcam_atomic.md`.

## Lịch sử

### 1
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

### 2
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

### 3
- Thời gian: 2026-12-07
- Người sử dụng: Triệu Tiến Thành
- Công cụ/mô hình: Claude Code (Claude Opus 5.5)
- Mục đích: Viết script đo đạc tự động và kiểm định tính đúng đắn của bản Atomic.
- Prompt hoặc tóm tắt prompt: Viết script Python chạy đúng 5 bước trong `guideline.txt` mục 1.2: build một lần bằng `cmd /c build.bat`, tạo `results/`, ghi header CSV, quét ma trận A1 và Histogram (lặp 5 lần mỗi cấu hình), ghi stdout của từng lần chạy vào `results/benchmark_results.csv`; đặt tên `run_benchmarks_atomic.py` để tránh trùng với script của thành viên khác.
- Kết quả: `scripts/run_benchmarks_atomic.py` sinh 75 lần chạy A1 và 810 lần chạy Histogram, ghi và flush từng dòng, có tùy chọn `--quick`, `--only`, `--reps`, `--output`, `--skip-build`; báo số lần lỗi và số dòng `verified != 1`.
- Phần đã sử dụng: Toàn bộ mã nguồn `scripts/run_benchmarks_atomic.py`.
- Chỉnh sửa của nhóm: Gọi `build.bat` bằng đường dẫn tuyệt đối vì `cmd` không tìm file trong thư mục hiện hành khi chạy từ Git Bash; ép stdout/stderr sang UTF-8 để in tiếng Việt khi chuyển hướng ra file.
- Kiểm chứng: `python scripts/run_benchmarks_atomic.py --quick` cho 46/46 dòng `verified = 1`. Bản biên dịch với `-DNO_ATOMIC`, cấu hình `N = 10M`, `K = 64`, `skewed`, `T = 4`: bin 0 chỉ đếm được 2.615.198 so với 9.015.648 của bản tuần tự, `verified = 0`, chứng minh atomic là cần thiết.
- Commit/issue liên quan: Commit đưa `scripts/run_benchmarks_atomic.py` lên nhánh `feature/hist-atomic`.

## Tuyên bố
Thành viên 2 chịu trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp trong phạm vi trên.
