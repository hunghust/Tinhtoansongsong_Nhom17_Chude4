# Thiết kế PCAM: Histogram song song với OpenMP atomic

Nhóm 17, Chủ đề 4. Thành viên 2 (Triệu Tiến Thành). Phương án 1: Atomic.

Tài liệu thiết kế phương án song song hóa histogram bằng `#pragma omp atomic` theo 4 bước PCAM của Foster: **Partitioning → Communication → Agglomeration → Mapping** (mục 2–5). Mục 6 phân tích mức độ tranh chấp bộ nhớ (contention) của thiết kế này theo số bin và phân bố dữ liệu.

Cài đặt: `src/histogram/hist_atomic.c`, hàm `histogram_atomic(data, n, bins, num_bins, num_threads)` khớp interface trong `src/histogram/histogram.h`.

---

## 1. Mô tả bài toán

**Đầu vào**

- Mảng `a[0..N-1]` gồm `N` số nguyên.
- Mỗi phần tử thỏa `0 ≤ a[i] ≤ K-1`, với `K` là số bin.

**Đầu ra**

- Mảng `hist[0..K-1]`, trong đó `hist[v]` là số phần tử `i` có `a[i] == v`.
- Ràng buộc kiểm tra: `hist[0] + hist[1] + ... + hist[K-1] == N`.

**Bản tuần tự (dùng làm chuẩn để đối chiếu)**

```c
for (int v = 0; v < K; v++) hist[v] = 0;
for (long i = 0; i < N; i++)
    hist[a[i]]++;
```

Độ phức tạp là O(N + K). Mỗi phần tử chỉ cần một phép đọc `a[i]` và một phép tăng `hist[a[i]]`. Vì vậy bài toán bị giới hạn bởi băng thông bộ nhớ và độ trễ truy cập `hist`, chứ không bởi khối lượng tính toán.

**Dữ liệu đầu vào** (sinh bởi `src/common/data_gen.c`, seed cố định nên mọi phương án dùng cùng một mảng):

- `uniform`: `a[i]` phân bố đều trên `[0, K-1]`.
- `skewed`: khoảng 90% phần tử bằng 0 (bin "nóng"), phần còn lại phân bố đều trên `[0, K-1]`.

---

## 2. Partitioning (Phân rã)

Bài toán được **phân rã theo dữ liệu** (domain decomposition):

- Mỗi phần tử `a[i]` là **một tác vụ nguyên thủy**: đọc `v = a[i]`, rồi tăng `hist[v]` thêm 1.
- Có tất cả `N` tác vụ. Đây là mức hạt mịn nhất có thể, và số tác vụ lớn hơn rất nhiều so với số thread.
- Các tác vụ **độc lập về phía đọc**: không tác vụ nào cần kết quả của tác vụ khác, và mảng `a` chỉ được đọc.
- Các tác vụ **phụ thuộc nhau về phía ghi**: hai tác vụ có `a[i] == a[j]` cùng ghi vào một ô `hist[v]`. Phụ thuộc này được xử lý ở bước Communication.

Phân rã theo hàm (functional decomposition) không phù hợp, vì bài toán chỉ có một loại công việc lặp lại trên từng phần tử.

---

## 3. Communication (Giao tiếp)

Trong mô hình bộ nhớ chia sẻ (OpenMP), các thread không gửi thông điệp cho nhau. "Giao tiếp" ở đây là việc **nhiều thread cùng truy cập ô nhớ chung `hist[v]`**.

### 3.1. Vì sao `hist[v]++` không an toàn

Câu lệnh `hist[v]++` trông như một thao tác, nhưng CPU thực hiện nó qua ba bước riêng biệt:

1. **Đọc**: nạp `hist[v]` từ bộ nhớ (cache) vào thanh ghi.
2. **Sửa**: cộng 1 trong thanh ghi.
3. **Ghi**: lưu giá trị mới trở lại `hist[v]`.

Nếu hai thread xen kẽ ba bước này trên **cùng một bin**, sẽ xảy ra **race condition**: một lần cập nhật bị mất (lost update).

### 3.2. Ví dụ minh họa

Giả sử `hist[3] = 5`. Thread A xử lý phần tử `a[i] = 3`, thread B xử lý phần tử `a[j] = 3`. Kết quả đúng sau hai lần tăng phải là **7**.

```
Thời điểm   Thread A                 Thread B                 hist[3] trong bộ nhớ
---------   ----------------------   ----------------------   --------------------
   t1       đọc hist[3] -> rA = 5                                       5
   t2                                đọc hist[3] -> rB = 5              5
   t3       rA = rA + 1  -> 6                                           5
   t4                                rB = rB + 1  -> 6                  5
   t5       ghi rA -> hist[3]                                           6
   t6                                ghi rB -> hist[3]                  6   <-- sai, đúng phải là 7
```

Thread B đọc giá trị cũ trước khi A kịp ghi, nên lần tăng của A bị ghi đè. Lỗi này **không xảy ra ở mọi lần chạy**, vì nó phụ thuộc vào cách hệ điều hành và phần cứng xen kẽ các thread. Vì thế phải đối chiếu kết quả với bản tuần tự, đồng thời kiểm tra `sum(hist) == N` (khi có race thì tổng thường nhỏ hơn `N`).

### 3.3. Cấu trúc giao tiếp

- **Không có giao tiếp cục bộ có cấu trúc**: một phần tử có thể rơi vào bất kỳ bin nào, nên không xác định trước được thread nào sẽ "đụng" thread nào.
- **Tần suất xung đột phụ thuộc vào dữ liệu**: xác suất hai thread cùng cập nhật một bin tăng khi `K` nhỏ hoặc khi dữ liệu dồn vào ít bin (xem mục 6).
- **Giải pháp trong phương án này**: biến mỗi lần tăng thành một thao tác **nguyên tử** (atomic read-modify-write), để ba bước đọc-sửa-ghi không bị thread khác chen vào giữa.

---

## 4. Agglomeration (Gom nhóm)

`N` tác vụ hạt mịn là quá nhiều để quản lý riêng lẻ. Ta **gom `N` phần tử thành `T` khối liên tiếp**, mỗi khối khoảng `N/T` phần tử, tương ứng với `schedule(static)` của OpenMP:

```
a:  [ 0 ......... N/T-1 | N/T ....... 2N/T-1 | ... | (T-1)N/T ....... N-1 ]
      khối 0              khối 1                      khối T-1
```

### Lý do chọn khối liên tiếp và `schedule(static)`

1. **Khối lượng công việc đồng đều**: mọi phần tử tốn chi phí như nhau (một lần đọc, một lần tăng). Chia đều số phần tử là đủ cân bằng tải, nên không cần cơ chế lập lịch động (`dynamic`, `guided`).
   - Lưu ý: khi dữ liệu lệch, chi phí *thực tế* của mỗi phần tử có thể khác nhau, vì phần tử rơi vào bin "nóng" phải chờ lâu hơn. Tuy vậy, sự chênh lệch đó do contention gây ra, và lập lịch động không khắc phục được (xem mục 6).
2. **Chi phí lập lịch gần bằng 0**: với `static`, mỗi thread tính được khoảng chỉ số của mình ngay từ đầu, không cần lấy việc từ hàng đợi chung. Lập lịch động sẽ thêm một điểm đồng bộ, chồng lên contention vốn đã có ở `hist`.
3. **Truy cập `a` tuần tự, thân thiện với cache**: mỗi thread đọc một vùng liên tiếp của `a`, nên tận dụng được prefetch phần cứng. Các thread cũng không chia sẻ cache line nào của `a` (trừ có thể ở ranh giới giữa hai khối, và vì chỉ đọc nên không gây hại).
4. **Tỷ lệ tính toán / đồng bộ**: gom nhóm giảm chi phí *quản lý* tác vụ. Nhưng với phương án atomic, **chi phí đồng bộ vẫn tính theo từng phần tử** (mỗi phần tử một lệnh atomic). Gom nhóm không giảm được số thao tác atomic. Đây là giới hạn cố hữu của phương án này so với Phương án 2 (Local Reduction, xem `docs/pcam_reduction.md`), nơi mỗi thread đếm vào mảng riêng và chỉ đồng bộ một lần ở cuối.

---

## 5. Mapping (Ánh xạ)

Ánh xạ **một khối lên một thread**, mỗi thread lên một lõi logic. Ma trận đo của nhóm dùng `T = 1, 2, 3, 4`. Khi `T` không vượt số lõi vật lý, mỗi thread có một lõi riêng. Khi `T` vượt số lõi vật lý (ví dụ CPU 2 lõi / 4 luồng như Intel i5-3337U với `T = 3, 4`), các thread chạy chung lõi nhờ Hyper-Threading (SMT), dùng chung đơn vị thực thi và cache L1/L2. Chương trình không ghim thread vào lõi, nên việc xếp thread lên lõi do hệ điều hành quyết định.

```c
// src/histogram/hist_atomic.c (rút gọn); bins đã được memset về 0 trước vòng lặp
#pragma omp parallel for schedule(static) num_threads(threads)
for (size_t i = 0; i < n; i++) {
    int bin_idx = data[i];
    if (bin_idx >= 0 && bin_idx < num_bins) {
        #pragma omp atomic update
        bins[bin_idx]++;
    }
}
```

### Sơ đồ

```
                    Mảng a (chỉ đọc, chia khối liên tiếp)
   +----------------+----------------+----------------+----------------+
   |    khối 0      |    khối 1      |    khối 2      |    khối 3      |
   +-------+--------+-------+--------+-------+--------+-------+--------+
           |                |                |                |
           v                v                v                v
      +----------+     +----------+     +----------+     +----------+
      | Thread 0 |     | Thread 1 |     | Thread 2 |     | Thread 3 |
      |  (lõi 0) |     |  (lõi 1) |     |  (lõi 2) |     |  (lõi 3) |
      +----+-----+     +----+-----+     +----+-----+     +----+-----+
           |                |                |                |
           |   #pragma omp atomic: hist[a[i]]++                |
           +--------+-------+-------+--------+-------+--------+
                    |               |                |
                    v               v                v
   +--------+--------+--------+--------+-- ... --+--------+
   |hist[0] |hist[1] |hist[2] |hist[3] |         |hist[K-1]|   Mảng hist (CHIA SẺ)
   +--------+--------+--------+--------+-- ... --+--------+
```

### Vai trò của từng chỉ thị

- **`#pragma omp parallel for`**: tạo nhóm `T` thread, chia vòng lặp `i` thành các khối theo `schedule(static)` (bước Agglomeration) và giao mỗi khối cho một thread (bước Mapping). Cuối vòng lặp có một **barrier ngầm**: mọi thread phải xong việc trước khi chương trình đọc `hist`.
- **`#pragma omp atomic`**: đảm bảo `hist[v]++` được thực hiện **nguyên tử**. Trên x86-64, trình biên dịch thường sinh lệnh có tiền tố `lock` (ví dụ `lock add` hoặc `lock xadd`). Lệnh này giữ quyền sở hữu độc quyền cache line chứa `hist[v]` trong suốt thao tác đọc-sửa-ghi, nên ví dụ ở mục 3.2 không thể xảy ra.
  - `atomic` **chỉ khóa đúng ô nhớ đang cập nhật**, không khóa cả mảng. Hai thread tăng hai bin nằm trên **hai cache line khác nhau** có thể chạy song song thực sự.
  - So với `#pragma omp critical`: `critical` dùng một khóa chung cho cả vùng lệnh, nên mọi lần tăng (dù khác bin) đều phải xếp hàng. `atomic` nhẹ hơn nhiều vì dùng lệnh phần cứng và chỉ tranh chấp khi trùng địa chỉ (hoặc trùng cache line).
- **Biến riêng/chung**: `i` và `v` là biến riêng của từng thread. `i` là biến lặp nên mặc định riêng, `v` riêng vì khai báo trong thân vòng lặp. `a` và `hist` là biến chung.

---

## 6. Phân tích contention

Lệnh atomic chỉ rẻ khi cache line đích đã nằm sẵn trong cache của lõi đang chạy. Khi nhiều lõi cùng ghi vào **một cache line**, giao thức nhất quán cache (MESI hoặc các biến thể) buộc cache line đó **chuyền qua lại giữa các lõi** (cache line ping-pong). Mỗi lần chuyền tốn hàng chục đến hàng trăm chu kỳ, và các thao tác trên line đó bị **tuần tự hóa**. Đó là contention.

Mức độ contention do hai yếu tố quyết định: **có bao nhiêu cache line "nóng"** và **bao nhiêu phần trăm lượt cập nhật dồn vào chúng**.

### 6.1. Dữ liệu lệch (khoảng 90% vào bin 0)

- Khoảng 90% số lệnh atomic, từ **mọi** thread, nhắm vào cùng một địa chỉ `hist[0]`.
- Gần như mọi lượt cập nhật đều phải chờ cache line của `hist[0]` chuyền tới lõi mình. Phần lớn công việc thực chất bị tuần tự hóa, cộng thêm chi phí chuyền cache line mà bản tuần tự không có.
- Theo lập luận kiểu định luật Amdahl, phần bị tuần tự hóa lại chiếm phần lớn khối lượng việc, nên tăng tốc bị chặn rất thấp — thực tế **chậm hơn rất nhiều so với bản tuần tự**.
- **Tăng `K` không cứu được trường hợp này**: dù `K = 64`, `256` hay `4096`, bin 0 vẫn nhận khoảng 90% lượt cập nhật. Điểm nóng nằm ở *phân bố dữ liệu*, không ở số bin.

### 6.2. K nhỏ (64, 256) và false sharing

Trong bản C chính thức (`long long *bins`), mỗi bin chiếm **8 byte**. Với cache line 64 byte (phổ biến trên x86-64, đúng với máy đo Intel i5-3337U), **8 bin liên tiếp nằm chung một cache line**:

```
Cache line (64 byte)
+---------+---------+---------+---------+---------+---------+---------+---------+
|   h0    |   h1    |   h2    |   h3    |   h4    |   h5    |   h6    |   h7    |
+---------+---------+---------+---------+---------+---------+---------+---------+
     ^                   ^                   ^                             ^
  Thread 0            Thread 1            Thread 2                      Thread 3
  tăng h0             tăng h2             tăng h4                       tăng h7
 -> 4 thread ghi 4 bin KHÁC NHAU nhưng vẫn tranh chấp cùng MỘT cache line
```

- **K = 64**: `bins` chiếm 64 × 8 = 512 byte, tức khoảng **8 cache line**. Ngay cả khi dữ liệu phân bố đều và hai thread cập nhật hai bin khác nhau, xác suất chúng chạm cùng một cache line vẫn cao. Đây là **false sharing**: các thread không chia sẻ dữ liệu về mặt logic, nhưng chia sẻ về mặt phần cứng.
- **K = 256**: `bins` chiếm 256 × 8 = 2048 byte (2 KB), tức khoảng **32 cache line**. Contention giảm nhẹ so với `K = 64`, nhưng ở `T = 2..4` luồng, chi phí giằng co cache line cộng với chi phí cố định của lệnh `lock add` vẫn làm thời gian tăng ngược khi thêm luồng.

### 6.3. K lớn (4096) với dữ liệu đều

- `bins` chiếm 4096 × 8 = 32768 byte (**32 KB**), tức **512 cache line**.
- Với dữ liệu đều, mỗi lượt cập nhật rơi ngẫu nhiên vào một trong 512 line. Xác suất hai thread cùng nhắm vào một line *ở cùng thời điểm* giảm mạnh, nên xung đột cache line giảm đáng kể so với `K = 64` và `K = 256`.
- Tuy nhiên, chi phí vẫn còn cao vì **bản thân lệnh `lock add` đắt gấp ~5 lần phép tăng thường ngay cả ở `T = 1` luồng** (không tranh chấp), do lệnh có tiền tố `lock` hoạt động như một memory barrier và tốn ~15–20 chu kỳ CPU mỗi phần tử. Do đó `atomic` vẫn không thể đạt `S ≥ 1` so với bản tuần tự.

### 6.4. Tóm tắt định tính

| Trường hợp | Số cache line "nóng" | Mức contention dự kiến |
|---|---|---|
| Lệch (`skewed`), mọi `K` | 1 (line chứa `bins[0]`) | Rất cao |
| Đều (`uniform`), `K = 64` | khoảng 8 (false sharing cao) | Cao |
| Đều (`uniform`), `K = 256` | khoảng 32 | Trung bình – Cao |
| Đều (`uniform`), `K = 4096` | khoảng 512, trải đều | Thấp (chủ yếu còn overhead lệnh `lock`) |

Bảng trên là **dự đoán định tính** từ lập luận kiến trúc.

### 6.5. Đối chiếu với số liệu thực nghiệm chính thức

Số liệu trung vị (Median) qua 5 lần đo trên máy thực nghiệm chính thức của nhóm (Intel Core i5-3337U, 2 cores / 4 logical processors, nguồn `results/summary_metrics.csv`):

**1) So sánh theo số luồng tại `N = 50.000.000`, `K = 256`:**

| Phân bố | `seq` (s) | `atomic T = 1` (s) | `atomic T = 4` (s) | `S_atomic(4)` | `reduction T = 4` (s) | `S_reduction(4)` |
|---|---:|---:|---:|---:|---:|---:|
| Đều (`uniform`) | 0.088 | 0.438 | 0.619 | 0.14× | 0.045 | 1.96× |
| Lệch (`skewed`) | 0.112 | 0.485 | 1.074 | 0.10× | 0.038 | 2.95× |

**2) Ảnh hưởng của số bin `K` tại `N = 250.000.000`, `T = 4`:**

| Trường hợp | `seq` (s) | `atomic T = 4` (s) | `S_atomic(4)` | `reduction T = 4` (s) | `S_reduction(4)` |
|---|---:|---:|---:|---:|---:|
| Đều, `K = 64` | 0.373 | 3.304 | 0.11× | 0.299 | 1.25× |
| Đều, `K = 256` | 0.352 | 3.115 | 0.11× | 0.231 | 1.52× |
| Đều, `K = 4096` | 0.379 | 2.185 | 0.17× | 0.253 | 1.50× |
| Lệch, `K = 64` | 0.564 | 5.229 | 0.11× | 0.225 | 2.51× |
| Lệch, `K = 256` | 0.563 | 5.086 | 0.11× | 0.224 | 2.51× |
| Lệch, `K = 4096` | 0.569 | 4.946 | 0.12× | 0.234 | 2.43× |

**Nhận xét đối chiếu:**
- Thứ hạng hoàn toàn khớp dự đoán ở mục 6.4: trên dữ liệu đều, tăng `K` từ 64 lên 4096 giúp `atomic` giảm ~34% thời gian (`3.304s` → `2.185s`) nhờ giảm false sharing; ngược lại trên dữ liệu lệch, tăng `K` gần như không cải thiện (`5.229s` → `4.946s`) vì 90% vẫn dồn vào 1 cache line của `bins[0]`.
- Không cấu hình nào của `atomic` đạt `S ≥ 1`: ngay ở `T = 1`, `atomic` đã chậm hơn `seq` khoảng 5× do chi phí nội tại của lệnh `lock add`, và khi tăng lên `T = 4`, tranh chấp cache line kéo hiệu năng xuống còn `0.10×–0.17×` (chậm hơn Local Reduction tới **21×–28×** trên dữ liệu lệch).
- **Tính đúng đắn:** Toàn bộ 885/885 lần đo (trong đó 360 lần của `atomic`) đều cho `verified = 1`. Ngoài ra, khi biên dịch đối chứng với `-DNO_ATOMIC` (bỏ `#pragma omp atomic update`), cấu hình `N = 10M`, `K = 64`, `skewed`, `T = 4` chỉ đếm được `2.615.198 / 9.015.648` phần tử ở bin 0 (`verified = 0`), chứng minh lỗi lost update ở mục 3.2 xảy ra thực tế.
