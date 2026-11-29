# Bài Tâp Lớn Tính Toán Song Song (2026-1)

## 1. Thông tin nhóm
- **Nhóm:** 17
- **Đề tài riêng:** Chủ đề 4 - Histogram song song cho dữ liệu lớn
- **Bài chung:** A1 - Tính tích vô hướng của 2 vector
- **Thành viên:**
  1. Nguyễn Trí Hùng
  2. Triệu Tiến Thành
  3. Kim Duy Vương

## 2. Môi trường thực nghiệm
- **Hệ điều hành:** Windows 10 Pro 64-bit
- **CPU:** Intel(R) Core(TM) i5-3337U CPU @ 1.80GHz (2 Cores / 4 Logical Processors)
- **Bộ nhớ đệm:** L1 128 KB, L2 512 KB, L3 3.0 MB
- **RAM:** 4.0 GB DDR3 (1600 MHz)
- **Trình biên dịch:** GCC (MinGW-w64) bản 32-bit
- **Cờ tối ưu biên dịch:** `-O3 -fopenmp -Wall`

## 3. Quy chuẩn thực nghiệm
- **Thiết lập dữ liệu:**
  - Bài A1: Khảo sát 03 kích thước $N \in \{5 \times 10^6, 25 \times 10^6, 60 \times 10^6\}$ phần tử `double`.
  - Bài Histogram: Khảo sát 03 kích thước $N \in \{10 \times 10^6, 50 \times 10^6, 250 \times 10^6\}$ phần tử `int`.
  - Khảo sát số bin thay đổi: $K \in \{64, 256, 4096\}$.
  - Khảo sát 02 dạng phân phối: Đều (Uniform) và Lệch (Skewed 90% tập trung vào bin 0).
- **Cấu hình & Số lần chạy:**
  - Kiểm thử bản tuần tự và các bản song song qua các mức luồng: 1, 2, 3, 4 threads.
  - Mỗi cấu hình chạy lặp lại ít nhất 05 lần.
  - Đo tách bạch 4 mốc: Thời gian khởi tạo (`init`), I/O (`io`), tính toán (`compute`) và tổng (`total`).
- **Xử lý thống kê:**
  - Tính Median và độ phân tán (Min-Max, IQR, Độ lệch chuẩn) cho thời gian tính toán.
  - Tính Speedup và Efficiency dựa trên Median thời gian tính toán tuần tự và song song.