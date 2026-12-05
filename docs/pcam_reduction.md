# Thiết kế song song theo quy trình PCAM: Histogram Local + Reduction

**Nhóm 17 — Chủ đề 4: Histogram song song cho dữ liệu lớn**  
**Phương án 2:** Local Histogram + Reduction

Tài liệu này phân tích thiết kế thuật toán tính histogram song song sử dụng **mảng đếm cục bộ theo luồng (Local Histogram)** kết hợp **pha thu gom (Reduction)** theo mô hình PCAM.

---

## 1. Mô tả bài toán & Động lực thiết kế

* **Đầu vào:** Mảng `data[0..N-1]` gồm $N$ số nguyên không âm, với giá trị thuộc $[0, K-1]$ ($K = \text{num\_bins}$).
* **Đầu ra:** Mảng `bins[0..K-1]` kiểu `long long`, trong đó `bins[b]` là số phần tử có giá trị bằng `b`.
* **Ràng buộc kiểm chứng:** $\sum_{b=0}^{K-1} \text{bins}[b] = N$ (khi mọi phần tử hợp lệ) và khớp từng bin với bản tuần tự `histogram_seq`.

Ở phương án dùng chung mảng toàn cục bảo vệ bằng `#pragma omp atomic`, mọi luồng đều ghi vào cùng một mảng `bins`. Khi $K$ nhỏ (nhiều bin nằm chung cache line 64 byte gây *false sharing*) hoặc khi dữ liệu lệch (ví dụ 90% phần tử rơi vào bin 0), các lõi CPU phải tranh chấp quyền sở hữu độc quyền cache line (*cache line ping-pong*), khiến hiệu năng suy giảm mạnh.

Phương án **Local Histogram + Reduction** khắc phục tận gốc nút cổ chai này bằng cách **nhân bản mảng đếm cho từng luồng** để triệt tiêu hoàn toàn xung đột ghi trong suốt pha duyệt $N$ phần tử.

---

## 2. Bước 1: Partitioning (Phân rã)

Bài toán được phân rã theo dữ liệu (**Domain Decomposition**):
* Chia mảng đầu vào `data[0..N-1]` thành $N$ tác vụ nguyên thủy $T_0, T_1, \dots, T_{N-1}$.
* Tác vụ $T_i$ thực hiện: đọc `bin_idx = data[i]`, kiểm tra biên hợp lệ `0 <= bin_idx < num_bins` và tăng bộ đếm tại vị trí `bin_idx` thêm 1.
* **Tính độc lập:**
  * Mảng `data` chỉ được đọc (*read-only*), không có phụ thuộc dữ liệu giữa $T_i$ và $T_j$.
  * Ở phương án này, thao tác ghi không còn nhắm vào `bins` chung mà nhắm vào bản sao cục bộ `local_bins` của luồng đang giữ tác vụ $\rightarrow$ loại bỏ phụ thuộc ghi giữa các luồng trong pha đếm.

---

## 3. Bước 2: Communication (Giao tiếp)

Thay vì giao tiếp/đồng bộ trên từng phần tử như `atomic` ($N$ lần đồng bộ), mô hình giao tiếp được tách làm 2 pha rõ rệt:

1. **Pha đếm cục bộ — $O(N)$ công việc, $0$ giao tiếp:**
   * Mỗi luồng `tid` chỉ đọc `data[i]` và ghi vào mảng `local_bins` riêng của mình.
   * Không cần `#pragma omp atomic`, không cần `#pragma omp critical` bên trong vòng lặp $N$ phần tử.
2. **Pha thu gom (Reduction) — $O(T \cdot K)$ công việc, thực hiện 1 lần duy nhất:**
   * Sau khi toàn bộ $T$ luồng hoàn tất pha đếm (qua rào chắn ngầm của `#pragma omp parallel`), kết quả của $T$ mảng cục bộ được cộng gộp vào mảng đích `bins[0..K-1]`:
     $$\text{bins}[b] = \sum_{t=0}^{T-1} \text{local\_bins}_t[b], \quad \forall b \in [0, K-1]$$
   * Trong `src/histogram/hist_reduction.c`, pha gộp này được thực hiện tuần tự ngay sau vùng `#pragma omp parallel`, do đó không phát sinh chi phí khóa `#pragma omp critical` hay rào chắn phụ cho các kích thước $K$ khảo sát ($K \in \{64, 256, 4096\}$).

**Đánh đổi bộ nhớ:** Để đổi lấy $0$ xung đột ghi, thuật toán sử dụng thêm không gian bộ nhớ phụ tỉ lệ với $O(T \cdot K)$ phần tử `long long`. Với $T = 4$ và $K = 4096$, bộ nhớ phụ chỉ khoảng $4 \times 4096 \times 8\text{ B} \approx 128\text{ KB}$ (rất nhỏ so với RAM hệ thống).

---

## 4. Bước 3: Agglomeration (Gom nhóm)

Nếu để $N$ tác vụ nguyên thủy tách rời, chi phí tạo và điều phối luồng sẽ lớn hơn nhiều lần chi phí đếm. Ta gom $N$ phần tử thành $T$ khối liên tiếp:
* Mỗi luồng nhận một dải chỉ số liên tục kích thước xấp xỉ $\lceil N / T \rceil$ thông qua `schedule(static)`.
* **Lợi thế của `schedule(static)`:**
  * Chi phí lập lịch gần bằng 0 (mỗi luồng tự tính đoạn lặp, không tranh hàng đợi như `dynamic`).
  * Luồng đọc tuần tự trên một vùng nhớ liên tiếp của `data`, tận dụng tối đa bộ nạp trước phần cứng (*hardware prefetcher*) và cache line.
  * Vì không còn tranh chấp khóa ở bin nóng `bins[0]`, thời gian xử lý mỗi phần tử gần như đồng đều ngay cả trên dữ liệu lệch (`skewed`), nên chia đều số phần tử đã bảo đảm cân bằng tải.
* **Tỷ lệ tính toán / giao tiếp & Ảnh hưởng của số bin $K$:**
  * Mỗi luồng thực hiện $N/T$ phép cập nhật cục bộ nhưng chỉ mất $K$ phép cộng khi thu gom. Vì $N \gg T \cdot K$ (ví dụ $N = 10^7 \dots 2.5 \times 10^8$ so với $K \le 4096$), chi phí pha thu gom chiếm tỷ lệ rất nhỏ.
  * **Ảnh hưởng cache theo $K$:** Mỗi bin `long long` chiếm 8 byte.
    * Với $K = 64$ ($512\text{ B}$) hoặc $K = 256$ ($2\text{ KB}$), `local_bins` của mỗi luồng nằm gọn trong **L1 data cache** (thường 32 KB/lõi) $\rightarrow$ tốc độ cập nhật rất cao.
    * Khi $K = 4096$ ($32\text{ KB}$/luồng), mảng cục bộ chạm ngưỡng hoặc tràn sang **L2/L3 cache** (nhất là khi nhiều luồng chạy Hyper-Threading chia sẻ cùng cache L1/L2 của một lõi vật lý), đồng thời chi phí `calloc` và vòng lặp cộng gộp $T \cdot K$ tăng lên theo $K$.

---

## 5. Bước 4: Mapping (Ánh xạ)

* **Ánh xạ lên luồng OpenMP:** `num_threads` khối dữ liệu và `num_threads` vùng mảng `local_bins` tương ứng được ánh xạ 1-1 lên các luồng thông qua `#pragma omp parallel num_threads(threads)` và `omp_get_thread_num()`.
* **Xử lý False Sharing bằng đệm Cache Line trong `src/histogram/hist_reduction.c`:**
  * Một cache line chuẩn trên x86-64 có kích thước 64 byte ($8$ phần tử `long long`). Nếu cấp phát các mảng cục bộ sát nhau trong một buffer liên tiếp mà $K$ không chia hết cho 8 (hoặc phần cuối mảng luồng $t$ nằm chung cache line với phần đầu mảng luồng $t+1$), hai luồng cạnh nhau vẫn có thể gây *false sharing* ở ranh giới.
  * Trong code đã tính bước nhảy `stride` làm tròn lên bội số của `CACHE_LINE_LL = 8`:
    ```c
    size_t stride = (((size_t)num_bins + CACHE_LINE_LL - 1) / CACHE_LINE_LL) * CACHE_LINE_LL;
    long long *local_all = (long long *)calloc((size_t)threads * stride, sizeof(long long));
    ```
  * Nhờ vậy, mỗi luồng ghi hoàn toàn độc lập trên vùng nhớ `local_all + tid * stride` và vẫn tận dụng chỉ 1 lần cấp phát `calloc` gọn gàng.
* **Ảnh hưởng của số lõi vật lý & Hyper-Threading (SMT):**
  * Khi $T \le$ số lõi vật lý, các luồng chạy song song thực sự trên các lõi riêng và cache L1 riêng, tốc độ tăng gần tuyến tính (bị chặn bởi băng thông đọc mảng `data` từ RAM).
  * Khi $T$ vượt quá số lõi vật lý (ví dụ từ 2 lên 4 luồng trên CPU 2 cores / 4 logical processors trong `README.md`), các cặp luồng chia sẻ chung đơn vị thực thi, cache L1/L2 và bus bộ nhớ $\rightarrow$ Speedup có xu hướng bão hòa (giảm Efficiency $E(p) = S(p)/p$).





