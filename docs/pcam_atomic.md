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
- Theo lập luận kiểu định luật Amdahl, phần bị tuần tự hóa lại chiếm phần lớn khối lượng việc, nên tăng tốc bị chặn rất thấp. Thậm chí **có thể chậm hơn bản tuần tự**.
- **Tăng `K` không cứu được trường hợp này**: dù `K = 10000`, bin 0 vẫn nhận khoảng 90% lượt cập nhật. Điểm nóng nằm ở *phân bố dữ liệu*, không ở số bin.

### 6.2. K nhỏ (16, 64) và false sharing

Cả bản C chính thức (`long long *bins`) lẫn bản thử nghiệm C++ (`std::vector<long long>`) đều lưu mỗi bin **8 byte**. Với cache line 64 byte (phổ biến trên x86-64, đúng với máy đo), **8 bin liên tiếp nằm chung một cache line**:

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

- **K = 16**: `hist` chiếm 16 × 8 = 128 byte, tức **2 cache line** (nếu mảng được căn lề 64 byte, còn không thì trải trên 3 line). Ngay cả khi dữ liệu phân bố đều và hai thread không bao giờ tăng cùng một bin, chúng vẫn tranh chấp vài cache line ít ỏi đó. Đây là **false sharing**: các thread không chia sẻ dữ liệu về mặt logic, nhưng chia sẻ về mặt phần cứng. Về hành vi, trường hợp này gần giống việc mọi thread cùng tăng một hoặc hai biến đếm.
- **K = 64**: `hist` chiếm 512 byte, tức khoảng **8 cache line**. Contention giảm so với `K = 16`, nhưng với 4 thread trở lên, khả năng nhiều thread cùng nhắm vào một line ở cùng thời điểm vẫn cao.
- Với `K` nhỏ, `hist` còn quá nhỏ để chia đều theo lõi. Không có "vùng riêng" nào cho từng thread trong `hist`.

### 6.3. K lớn (10000) với dữ liệu đều

- `hist` chiếm 10000 × 8 = 80000 byte (khoảng **80 KB**), tức khoảng **1250 cache line**.
- Với dữ liệu đều, mỗi lượt cập nhật rơi ngẫu nhiên vào một trong khoảng 1250 line. Xác suất hai thread cùng nhắm vào một line *ở cùng thời điểm* thấp, nên phần lớn lệnh atomic không phải chờ thread khác.
- Chi phí còn lại chủ yếu là: (a) bản thân lệnh `lock` vẫn đắt hơn phép tăng thường kể cả khi không có tranh chấp; (b) truy cập ngẫu nhiên vào `hist` gây cache miss. 80 KB **lớn hơn L1 data cache** (thường 32 KB mỗi lõi) nhưng vừa L2 (256–512 KB mỗi lõi trên các CPU phổ biến).
- Vì vậy kỳ vọng tăng tốc tốt nhất của phương án atomic rơi vào trường hợp này. Tuy nhiên, do chi phí của bản thân lệnh atomic, tăng tốc có thể vẫn thấp hơn tuyến tính.

### 6.4. Tóm tắt định tính

| Trường hợp | Số cache line "nóng" | Mức contention dự kiến |
|---|---|---|
| Lệch, mọi `K` | 1 (line chứa `hist[0]`) | Rất cao |
| Đều, `K = 16` | khoảng 2 (false sharing toàn bộ) | Rất cao |
| Đều, `K = 64` | khoảng 8 | Cao |
| Đều, `K = 10000` | khoảng 1250, trải đều | Thấp |

Bảng trên là **dự đoán định tính** từ lập luận.

### 6.5. Đối chiếu với số liệu đo

Thời gian trung vị 5 lần đo, `N = 100.000.000`, `T = 4`, đo bằng bản thử nghiệm trước đây (máy 8 lõi / 16 luồng):

| Trường hợp | Tuần tự (ms) | Atomic `T = 4` (ms) | `S = t_seq / t_atomic` |
|---|---|---|---|
| Đều, `K = 16` | khoảng 38 | 824,6 | 0,046 |
| Đều, `K = 10000` | khoảng 53 | 158,5 | 0,33 |
| Lệch, `K = 16` | khoảng 132 | 1340,5 | 0,097 |
| Lệch, `K = 10000` | khoảng 132 | 1172,6 | 0,112 |

Thứ hạng khớp bảng 6.4: dữ liệu đều với `K` lớn ít contention nhất; `K = 16` và dữ liệu lệch tệ nhất, và tăng `K` gần như không giúp dữ liệu lệch. Không cấu hình nào có `S ≥ 1`: mỗi phần tử một lệnh atomic là quá đắt so với một phép tăng thường.

Bản C chính thức (`hist_atomic.c`), một lần chạy `N = 50.000.000`, `K = 256`, `T = 4` (giây): đều 0,446 so với tuần tự 0,039; lệch 1,070 so với tuần tự 0,137. Cùng cấu hình, Local Reduction chỉ mất 0,027 (đều) và 0,036 (lệch), xác nhận rằng nguyên nhân chậm là việc nhiều thread ghi chung mảng `hist`.

Tính đúng đắn: `--verify` cho `verified = 1` ở mọi cấu hình đã chạy. Biên dịch với `-DNO_ATOMIC` (bỏ `#pragma omp atomic update`) thì `N = 10M`, `K = 64`, lệch, `T = 4` chỉ đếm được 2.615.198 / 9.015.648 phần tử ở bin 0 (`verified = 0`), chứng minh lost update ở mục 3.2 có xảy ra thực tế.
