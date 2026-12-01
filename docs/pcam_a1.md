# THIẾT KẾ SONG SONG THEO QUY TRÌNH PCAM CHO BÀI CHUNG A1 (TÍCH VÔ HƯỚNG)

Bài toán: Tính tích vô hướng $S = \sum_{i=0}^{N-1} u_i \cdot v_i$ của 2 vector $u, v \in \mathbb{R}^N$.

## 1. Partitioning (Phân rã)
- **Domain Decomposition (Phân rã miền dữ liệu):**
  - Mảng dữ liệu đầu vào kích thước $N$ được chia nhỏ thành $N$ tác vụ nguyên tử (primitive tasks).
  - Tác vụ thứ $i$ ($T_i$) thực hiện phép tính nhân cục bộ: $w_i = u_i \cdot v_i$.
  - Mức độ đồng thời tối đa ở pha nhân là $N$.

## 2. Communication (Giao tiếp)
- Kết quả trung gian $w_i$ cần được cộng dồn lại để tạo ra giá trị vô hướng cuối cùng $S$.
- **Mô hình giao tiếp:** Cấu trúc cây nhị phân (Reduction Tree).
  - Các giá trị nhân cục bộ được thu gom theo từng cặp và cộng dồn dần.
  - Độ phức tạp giao tiếp: $O(\log_2 p)$ với $p$ là số luồng thực thi.
  - Trong OpenMP, quá trình giao tiếp và thu gom này được quản lý tự động, an toàn và tối ưu phần cứng qua mệnh đề `reduction(+:sum)`.

## 3. Agglomeration (Gom cụm)
- Nếu để từng tác vụ $T_i$ độc lập, chi phí tạo luồng và đồng bộ sẽ vượt xa chi phí tính một phép nhân dấu phẩy động.
- **Chiến lược gom:**
  - Chia $N$ phần tử thành $p$ khối liên tiếp (chunks).
  - Mỗi khối có kích thước xấp xỉ $chunk\_size = \lceil N / p \rceil$.
  - Mỗi luồng $k$ phụ trách duyệt một khối từ chỉ số $start = k \cdot chunk\_size$ đến $end = \min((k+1) \cdot chunk\_size, N) - 1$, tính tổng cục bộ `local_sum` trên thanh ghi.
  - Giảm chi phí giao tiếp xuống chỉ còn 1 lần trao đổi cho mỗi luồng ở cuối pha tính.

## 4. Mapping (Ánh xạ)
- **Ánh xạ luồng vào phần cứng:**
  - Ánh xạ tĩnh $p$ khối công việc cố định lên $p$ luồng OpenMP thông qua `#pragma omp parallel for schedule(static)`.
  - Trên hệ thống CPU đa lõi (ví dụ 2 Cores / 4 Threads), các luồng được hệ điều hành lập lịch trực tiếp vào các logical processors để đạt hiệu suất sử dụng bộ nhớ đệm (L1/L2 data cache) tuần tự liên tục theo khối, giảm thiểu cache miss.