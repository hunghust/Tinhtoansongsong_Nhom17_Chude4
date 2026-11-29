# Thiết kế PCAM: Histogram song song với OpenMP atomic

Nhóm 17, Chủ đề 4. Branch: `feature/hist-atomic`.

Tài liệu này phân tích phương án song song hóa histogram bằng `#pragma omp atomic` theo phương pháp PCAM của Foster (Partitioning, Communication, Agglomeration, Mapping). Các nhận định về hiệu năng ở mục 2–6 là **giả thuyết** được đặt ra trước khi đo. Thực nghiệm đã chạy với N = 10M, 50M, 100M; K = 16, 64, 256, 1024, 10000; T = 1, 2, 4, 8, 16, trên cả dữ liệu đều và dữ liệu lệch. Kết quả kiểm chứng từng giả thuyết nằm ở mục 7.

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

**Các tham số thực nghiệm đã chạy**

| Tham số | Giá trị |
|---|---|
| `N` (số phần tử) | 10.000.000; 50.000.000; 100.000.000 |
| `K` (số bin) | 16, 64, 256, 1024, 10000 |
| Phân bố dữ liệu | đều (uniform); lệch (skewed): khoảng 90% phần tử rơi vào bin 0, phần còn lại rải đều trên các bin khác |
| `T` (số thread) | 1, 2, 4, 8, 16 (máy đo có 8 lõi vật lý / 16 luồng logic, xem mục 7.6) |
| Số lần đo mỗi cấu hình | 1 lần khởi động + 5 lần đo, báo trung vị |

Mỗi tổ hợp (phân bố, `N`, `K`, `T`) là một lần chạy chương trình, tổng cộng 150 cấu hình. Dữ liệu sinh với seed cố định, nên mọi lần chạy cùng (phân bố, `N`, `K`) dùng cùng mảng đầu vào.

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
4. **Tỷ lệ tính toán / đồng bộ**: gom nhóm giảm chi phí *quản lý* tác vụ. Nhưng với phương án atomic, **chi phí đồng bộ vẫn tính theo từng phần tử** (mỗi phần tử một lệnh atomic). Gom nhóm không giảm được số thao tác atomic. Đây là giới hạn cố hữu của phương án này so với histogram cục bộ theo luồng, sẽ được so sánh ở branch khác.

---

## 5. Mapping (Ánh xạ)

Ánh xạ **một khối lên một thread**. Với `T ≤ 8`, mỗi thread có thể chạy trên một lõi vật lý riêng. Máy đo có **8 lõi vật lý / 16 luồng logic** (mục 7.6), nên **`T = 16` vượt số lõi vật lý**: các thread phải chạy chung lõi theo cặp, nhờ SMT (tương đương Hyper-Threading của Intel). Hai luồng cùng lõi dùng chung đơn vị thực thi và cache L1/L2. Chương trình không ghim thread vào lõi, nên việc xếp thread lên lõi do hệ điều hành quyết định.

```c
#pragma omp parallel for schedule(static) num_threads(T)
for (long i = 0; i < N; i++) {
    int v = a[i];
    #pragma omp atomic
    hist[v]++;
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

Code (`src/hist_atomic.cpp`) lưu bin bằng `std::vector<long long>`, tức mỗi bin **8 byte**. Với cache line 64 byte (phổ biến trên x86-64, đúng với máy đo), **8 bin liên tiếp nằm chung một cache line**:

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
- Chi phí còn lại chủ yếu là: (a) bản thân lệnh `lock` vẫn đắt hơn phép tăng thường kể cả khi không có tranh chấp; (b) truy cập ngẫu nhiên vào `hist` gây cache miss. Trên máy đo, 80 KB **lớn hơn L1 data cache** (32 KB mỗi lõi) nhưng **vừa L2** (512 KB mỗi lõi), xem mục 7.6.
- Vì vậy kỳ vọng tăng tốc tốt nhất của phương án atomic rơi vào trường hợp này. Tuy nhiên, do chi phí của bản thân lệnh atomic, tăng tốc có thể vẫn thấp hơn tuyến tính.

### 6.4. Tóm tắt định tính

| Trường hợp | Số cache line "nóng" | Mức contention dự kiến |
|---|---|---|
| Lệch, mọi `K` | 1 (line chứa `hist[0]`) | Rất cao |
| Đều, `K = 16` | khoảng 2 (false sharing toàn bộ) | Rất cao |
| Đều, `K = 64` | khoảng 8 | Cao |
| Đều, `K = 10000` | khoảng 1250, trải đều | Thấp |

Bảng trên là **dự đoán định tính** từ lập luận, chưa phải kết quả đo.

---

## 7. Kết quả kiểm chứng giả thuyết

> Số liệu trích từ `results/atomic_results.csv`, lấy các dòng **N = 100.000.000**. Mỗi cấu hình chạy 1 lần khởi động rồi đo 5 lần, báo **trung vị** (median). Tăng tốc `S(T) = t_tuần_tự / t_atomic(T)`, với `t_tuần_tự` là cột `seq_median_ms` của **cùng dòng** (bản tuần tự được đo ngay trong lần chạy đó, trên cùng mảng đầu vào). `S < 1` nghĩa là bản atomic **chậm hơn** bản tuần tự.
>
> Các dòng N = 10M và 50M được dùng để kiểm tra kết luận có phụ thuộc kích thước dữ liệu hay không, xem mục 7.7. Riêng H0' được kiểm chứng ở N = 10M.

### 7.1. Tóm tắt

| Giả thuyết | Nội dung ngắn | Kết luận |
|---|---|---|
| H0 | Bản atomic khớp bản tuần tự | **Xác nhận** (150/150 cấu hình) |
| H0' | Bỏ `atomic` thì kết quả sai | **Xác nhận** (`K = 16`, `T = 8`: mất 30,22% lượt cập nhật với dữ liệu đều, 73,79% với dữ liệu lệch) |
| H1 | Dữ liệu đều: tăng tốc tăng theo `K` | **Xác nhận** với mọi `T ≥ 2` |
| H2 | Đều, `K = 10000`: thời gian giảm khi tăng `T` | **Xác nhận** (T = 1 → 16), nhưng vẫn chậm hơn bản tuần tự |
| H3 | Đều, `K = 16`: tăng `T` không giúp, có thể chậm hơn tuần tự | **Xác nhận** (chậm hơn tuần tự 18–22 lần) |
| H4 | Dữ liệu lệch: tăng tốc thấp ở mọi `K`, tăng `K` không giúp | **Xác nhận** |
| H5 | Atomic `T = 1` chậm hơn tuần tự | **Xác nhận** (chậm 1,3–4,8 lần) |
| H6 | Histogram cục bộ / `reduction` nhanh hơn atomic khi contention cao | **Chưa kiểm chứng** (chờ số liệu từ branch khác) |

**Kết luận chung:** ở N = 100 triệu, **không có cấu hình nào mà bản atomic nhanh hơn bản tuần tự**. Tăng tốc cao nhất là `S = 0,65` (dữ liệu đều, `K = 10000`, `T = 16`).

### 7.2. Chi tiết từng giả thuyết

**H0 (đúng đắn): xác nhận.** Cột `correct` bằng `YES` ở cả 150 dòng của CSV (mọi `N`, `K`, `T`, phân bố). Chương trình so sánh **từng bin** của bản atomic với bản tuần tự (`hist_seq == hist_par`). Lưu ý: code không kiểm tra riêng `sum(hist) == N`; điều kiện này được suy ra từ việc khớp với bản tuần tự.

**H0' (đối chứng race condition): xác nhận.** Biên dịch cùng file nguồn với cờ `-DNO_ATOMIC` (bỏ `#pragma omp atomic`): `g++ -O2 -fopenmp -std=c++17 -DNO_ATOMIC -o build/hist_noatomic src/hist_atomic.cpp`. Chạy hai cấu hình `N = 10.000.000`, `K = 16`, `T = 8`, một với dữ liệu đều và một với dữ liệu lệch.

| Đại lượng | Đều | Lệch |
|---|---|---|
| `sum(hist)` | 6.977.813 | 2.621.469 |
| `N` | 10.000.000 | 10.000.000 |
| Số lượt cập nhật bị mất (`N - sum(hist)`) | 3.022.187 | 7.378.531 |
| Tỷ lệ bị mất | 30,22% | 73,79% |
| Khớp bản tuần tự | `NO` | `NO` |

Ở cả hai trường hợp tổng đều nhỏ hơn `N`, đúng với kịch bản lost update ở mục 3.2. Dữ liệu lệch mất nhiều hơn hẳn, phù hợp với việc khoảng 90% lượt tăng dồn vào cùng ô `hist[0]` (mục 6.1). Sau khi build lại bản mặc định (có atomic), chạy cùng cấu hình dữ liệu đều vẫn cho `correct=YES`.

Lưu ý: mỗi trường hợp chỉ là **một cấu hình, một lần chạy**. Số lượt mất được tính trên lần lặp cuối cùng trong 6 lần (1 khởi động + 5 đo). Kết quả chứng minh race condition có xảy ra, nhưng các tỷ lệ trên không đại diện cho cấu hình khác, vì tỷ lệ mất phụ thuộc vào `K`, `T`, phân bố dữ liệu và cách các thread xen kẽ nhau.

Quan sát phụ, dữ liệu đều: bản không atomic mất 69,171 ms (trung vị) và bản tuần tự đo cùng lần chạy mất 3,922 ms. Bản atomic, đo trong một lần chạy riêng ngay sau đó, mất 79,269 ms. Như vậy dù bỏ hẳn tiền tố `lock`, bản song song vẫn chậm hơn tuần tự khoảng 18 lần. Điều này gợi ý rằng ở `K = 16`, phần lớn chi phí đến từ việc cache line chuyền qua lại giữa các lõi (mục 6.2), chứ không phải từ bản thân lệnh atomic. So sánh trực tiếp: bỏ atomic chỉ nhanh hơn khoảng 13% (69,171 ms so với 79,269 ms), trong khi cả hai đều chậm hơn tuần tự khoảng 18–20 lần. Vì vậy, nguyên nhân chính không phải lệnh atomic mà là việc nhiều thread cùng ghi vào một mảng `hist` dùng chung. Đây cũng là động lực cho phương án histogram cục bộ theo luồng (H6). Đây là quan sát từ một cấu hình, chưa phải kết luận.

**H1: xác nhận với `T ≥ 2`.** Ở mỗi `T` từ 2 đến 16, tăng tốc tăng đơn điệu theo `K`:

| T | K = 16 | K = 64 | K = 256 | K = 1024 | K = 10000 |
|---|---|---|---|---|---|
| 2 | 0,048 | 0,059 | 0,066 | 0,090 | 0,255 |
| 4 | 0,046 | 0,059 | 0,067 | 0,099 | 0,332 |
| 8 | 0,048 | 0,077 | 0,099 | 0,130 | 0,473 |
| 16 | 0,056 | 0,098 | 0,158 | 0,195 | 0,651 |

Ở `T = 1`, tăng tốc gần như không đổi theo `K` (0,19–0,21). Điều này phù hợp với việc khi chỉ có một luồng thì không có contention.

**H2: xác nhận, kèm lưu ý.** Dữ liệu đều, `K = 10000`: thời gian giảm đều khi tăng `T`.

| T | 1 | 2 | 4 | 8 | 16 |
|---|---|---|---|---|---|
| Thời gian atomic (ms) | 254,0 | 206,8 | 158,5 | 114,2 | 81,8 |
| So với atomic `T = 1` | 1,00× | 1,23× | 1,60× | 2,23× | 3,10× |
| `S(T)` so với tuần tự (khoảng 53 ms) | 0,21 | 0,26 | 0,33 | 0,47 | 0,65 |

Bản atomic có mở rộng theo số luồng, nhưng còn xa tuyến tính (3,1× ở 16 luồng). Vì điểm xuất phát đã chậm hơn tuần tự khoảng 4,8 lần (H5), đến `T = 16` vẫn chưa bù được. Mục 6.3 dự đoán đây là trường hợp tốt nhất của atomic. Dự đoán đó đúng **về thứ hạng**, nhưng ngay cả trường hợp tốt nhất cũng không vượt được bản tuần tự.

**H3: xác nhận.** Dữ liệu đều, `K = 16`: tuần tự khoảng 38 ms, atomic `T = 1` mất 184,6 ms, `T = 2` mất 784,7 ms, `T = 4` mất 824,6 ms, `T = 8` mất 790,4 ms, `T = 16` mất 675,6 ms. Chỉ cần thêm luồng thứ hai, thời gian đã tăng 4,3 lần so với `T = 1`. Mọi `T ≥ 2` đều chậm hơn tuần tự 18–22 lần. `T = 16` nhỉnh hơn `T = 2..8` một chút, nhưng vẫn chậm hơn `T = 1` khoảng 3,7 lần.

**H4: xác nhận.** Dữ liệu lệch: tăng tốc ở `T = 16` gần như bằng nhau với mọi `K` (0,126 ở `K = 16`, 0,128 ở `K = 10000`). Ở `T = 4`, thời gian chỉ giảm từ 1340,5 ms (`K = 16`) xuống 1172,6 ms (`K = 10000`), tức khoảng 12%. Để so sánh, với dữ liệu đều ở cùng `T = 4`, thời gian giảm từ 824,6 ms xuống 158,5 ms, tức khoảng 5,2 lần. Điểm nóng do phân bố dữ liệu gây ra, và tăng số bin không khắc phục được, đúng như lập luận ở mục 6.1.

**H5: xác nhận.** So sánh atomic `T = 1` với tuần tự:

| Phân bố | K | Tuần tự (ms) | Atomic `T = 1` (ms) | Chậm hơn |
|---|---|---|---|---|
| Đều | 16 | 38,6 | 184,6 | 4,8× |
| Đều | 10000 | 52,4 | 254,0 | 4,8× |
| Lệch | 16 | 134,5 | 171,4 | 1,27× |
| Lệch | 10000 | 131,5 | 182,8 | 1,39× |

Với dữ liệu lệch, khoảng cách nhỏ hơn hẳn **không phải vì atomic rẻ hơn**: thời gian atomic `T = 1` của hai phân bố gần nhau (171–184 ms). Khoảng cách nhỏ là vì **bản tuần tự trên dữ liệu lệch chậm hơn khoảng 3,5 lần** so với dữ liệu đều (khoảng 131 ms so với khoảng 38 ms). Đây là quan sát phụ, chưa được giải thích bằng đo đạc. Một giả thuyết khả dĩ: khoảng 90% phép tăng nhắm cùng ô `hist[0]`, tạo chuỗi phụ thuộc ghi rồi đọc liên tiếp trên một địa chỉ, nên CPU không chồng lấp được các phép tăng. Hệ quả: `S(T)` của dữ liệu lệch trông "đỡ tệ" hơn dữ liệu đều, một phần vì mẫu số (bản tuần tự) chậm hơn. Khi so sánh hai phân bố, nên nhìn cả thời gian tuyệt đối.

**H6: chưa kiểm chứng.** Cần số liệu của histogram cục bộ theo luồng hoặc `reduction` trên mảng, đo cùng quy trình và cùng dữ liệu đầu vào.

### 7.3. Quan sát chưa kết luận: dữ liệu lệch chậm nhất ở `T = 4`, nhanh lên ở `T = 16`

**Quan sát.** Với dữ liệu lệch, thời gian **không** tăng đơn điệu theo `T`: nó tăng mạnh đến `T = 4`, sau đó giảm dần đến `T = 16`. Hiện tượng lặp lại ở mọi `K`:

| K | T = 1 | T = 2 | T = 4 | T = 8 | T = 16 |
|---|---|---|---|---|---|
| 16 | 171,4 | 885,9 | **1340,5** | 1261,7 | 1048,0 |
| 64 | 172,5 | 929,6 | **1293,6** | 1247,9 | 1040,0 |
| 256 | 172,6 | 934,8 | **1241,1** | 1212,8 | 1037,7 |
| 1024 | 173,2 | 906,1 | **1204,2** | 1171,9 | 1032,5 |
| 10000 | 182,8 | 977,1 | **1172,6** | 1139,3 | 1029,7 |

(thời gian trung vị, ms)

Chênh lệch giữa `T = 4` và `T = 16` (khoảng 140–290 ms) lớn hơn nhiều so với IQR ở `T = 4` và `T = 16` (dưới 20 ms, lớn nhất 18,1 ms), nên khó là nhiễu đo. Dữ liệu đều với `K = 16` cũng có dạng tương tự nhưng yếu hơn: `T = 4` chậm nhất (824,6 ms), `T = 16` mất 675,6 ms.

**Giả thuyết (chưa kiểm chứng): SMT.** Máy đo có 8 lõi vật lý / 16 luồng logic (mục 7.6), nên ở `T = 16` mỗi lõi chạy 2 luồng: các cặp luồng chạy chung một lõi vật lý và dùng chung cache L1/L2. Cache line chứa `hist[0]` chuyển giữa hai luồng cùng lõi mà không phải đi qua giao thức nhất quán cache giữa các lõi. Ngoài ra, hai luồng cùng lõi chia sẻ tài nguyên thực thi, nên số lõi cùng lúc tranh chấp line này không tăng theo số luồng. Cả hai yếu tố đều có thể làm giảm chi phí trung bình của mỗi lệnh atomic khi `T` vượt số lõi vật lý.

Các giải thích khác chưa loại trừ được:

- Cách hệ điều hành xếp luồng lên lõi khi không ghim luồng: ở `T = 4`, các luồng có thể bị rải ra các lõi hoặc cụm cache cách xa nhau. Khả năng này thấp, vì L3 16 MB dùng chung cho cả 8 lõi, nên không có cụm cache nào "xa" hơn cụm khác.
- Xung nhịp (turbo) thay đổi theo số lõi đang chạy. Máy đo là CPU laptop 35 W, nên xung nhịp có thể giảm khi nhiều lõi cùng hoạt động.

**Cách kiểm chứng đề xuất:**

- Chạy lại dữ liệu lệch với `OMP_PLACES=cores` và `OMP_PLACES=threads`, kết hợp `OMP_PROC_BIND=close` và `OMP_PROC_BIND=spread`. Đặc biệt, so sánh `T = 8` rải trên 8 lõi vật lý với `T = 8` dồn vào 4 lõi × 2 luồng logic. Nếu giả thuyết SMT đúng, cách dồn vào 4 lõi sẽ nhanh hơn.
- Nếu có công cụ đếm sự kiện phần cứng, đo số lần chuyển cache line giữa các lõi ở `T = 4` và `T = 16`.

Cho đến khi có các phép đo này, hiện tượng chỉ được ghi nhận là **quan sát**, không dùng làm kết luận.

### 7.4. Quan sát chưa kết luận: `K = 10000` chậm hơn ngay cả khi không có contention

**Quan sát.** Với dữ liệu đều, `K = 10000` chậm hơn các `K` khác ở **cả hai** trường hợp không có tranh chấp giữa các thread:

| Dữ liệu đều | K = 16 | K = 64 | K = 256 | K = 1024 | K = 10000 |
|---|---|---|---|---|---|
| Tuần tự (ms, khoảng qua 5 lần chạy) | 37,5–38,6 | 35,2–39,3 | 35,3–39,6 | 34,3–35,2 | **52,4–54,0** |
| Atomic `T = 1` (ms) | 184,6 | 179,1 | 184,5 | 183,3 | **254,0** |

Từ `K = 16` đến `K = 1024`, thời gian gần như không đổi. Sang `K = 10000`, bản tuần tự chậm hơn khoảng 40% và bản atomic `T = 1` chậm hơn khoảng 38%.

**Giả thuyết (chưa kiểm chứng): `hist` vượt L1 data cache.** Với bin 8 byte, `K = 1024` chiếm 8 KB, vừa L1 data cache 32 KB của mỗi lõi. `K = 10000` chiếm khoảng 80 KB, vượt L1 nhưng vẫn vừa L2 512 KB (mục 7.6). Với dữ liệu đều, các lượt truy cập `hist` rải ngẫu nhiên trên 80 KB, nên một phần đáng kể phải lấy từ L2 thay vì L1, làm mỗi phép tăng tốn thêm vài chu kỳ.

Một điểm ủng hộ giả thuyết: với **dữ liệu lệch**, bản tuần tự **không** chậm hơn ở `K = 10000` (131,3–132,1 ms, so với 130,3–134,7 ms ở các `K` khác). Khi khoảng 90% lượt truy cập rơi vào `hist[0]`, tập dữ liệu thực sự được dùng vẫn nhỏ, dù mảng `hist` lớn. Tuy vậy, atomic `T = 1` trên dữ liệu lệch vẫn chậm hơn nhẹ ở `K = 10000` (182,8 ms, so với 171,4–173,2 ms), nên giả thuyết chưa giải thích được trọn vẹn.

**Cách kiểm chứng đề xuất:** đo thêm các `K` nằm giữa 1024 và 10000 (ví dụ 2048, 4096, 8192), tương ứng 16, 32 và 64 KB. Nếu giả thuyết đúng, thời gian sẽ tăng vọt quanh `K = 4096` (32 KB, bằng kích thước L1d). Nếu có công cụ đếm sự kiện phần cứng, đo trực tiếp tỷ lệ L1 miss.

### 7.5. Bảng kết quả đầy đủ (N = 100.000.000)

Thời gian là trung vị (ms), số trong ngoặc là `S` so với `seq_median_ms` cùng dòng. Mọi dòng đều có `correct = YES`.

| Phân bố | K | Tuần tự (ms) | T = 1 | T = 2 | T = 4 | T = 8 | T = 16 |
|---|---|---|---|---|---|---|---|
| Đều | 16 | 37,5–38,6 | 184,6 (0,21) | 784,7 (0,048) | 824,6 (0,046) | 790,4 (0,048) | 675,6 (0,056) |
| Đều | 64 | 35,2–39,3 | 179,1 (0,20) | 669,1 (0,059) | 612,7 (0,059) | 467,3 (0,077) | 359,5 (0,098) |
| Đều | 256 | 35,3–39,6 | 184,5 (0,21) | 536,1 (0,066) | 526,1 (0,067) | 362,6 (0,099) | 241,6 (0,158) |
| Đều | 1024 | 34,3–35,2 | 183,3 (0,19) | 382,0 (0,090) | 356,8 (0,099) | 262,9 (0,130) | 178,3 (0,195) |
| Đều | 10000 | 52,4–54,0 | 254,0 (0,21) | 206,8 (0,26) | 158,5 (0,33) | 114,2 (0,47) | 81,8 (0,65) |
| Lệch | 16 | 130,4–134,5 | 171,4 (0,79) | 885,9 (0,149) | 1340,5 (0,097) | 1261,7 (0,105) | 1048,0 (0,126) |
| Lệch | 64 | 130,3–131,8 | 172,5 (0,76) | 929,6 (0,142) | 1293,6 (0,101) | 1247,9 (0,104) | 1040,0 (0,126) |
| Lệch | 256 | 130,4–134,7 | 172,6 (0,76) | 934,8 (0,140) | 1241,1 (0,106) | 1212,8 (0,111) | 1037,7 (0,127) |
| Lệch | 1024 | 130,3–131,2 | 173,2 (0,75) | 906,1 (0,145) | 1204,2 (0,108) | 1171,9 (0,112) | 1032,5 (0,127) |
| Lệch | 10000 | 131,3–132,1 | 182,8 (0,72) | 977,1 (0,134) | 1172,6 (0,112) | 1139,3 (0,116) | 1029,7 (0,128) |

Cột "Tuần tự" ghi khoảng giá trị `seq_median_ms` qua 5 lần chạy (mỗi giá trị `T` là một lần chạy riêng). Các giá trị này lệch nhau ít, nên dùng giá trị từng dòng hay một giá trị chung đều cho cùng kết luận.

### 7.6. Quy trình đo đã dùng

- Trong mỗi lần chạy, mảng đầu vào được sinh một lần, và cả bản tuần tự lẫn bản atomic đều đo trên chính mảng đó.
- Đo bằng `std::chrono::steady_clock`, chỉ bao quanh vòng lặp đếm, không tính thời gian sinh dữ liệu.
- Mỗi cấu hình: 1 lần khởi động, 5 lần đo, báo trung vị. CSV kèm min, max, độ lệch chuẩn và IQR.
- Biên dịch: g++ 16.2.0 (MSYS2 UCRT64), `-O2 -fopenmp -std=c++17`.
- **Cấu hình máy đo** (lấy bằng `Get-CimInstance Win32_Processor`, `Win32_CacheMemory` và `Win32_ComputerSystem`):

| Thành phần | Giá trị |
|---|---|
| CPU | AMD Ryzen 7 7735HS with Radeon Graphics (kiến trúc Zen 3+), CPU laptop 35 W |
| Lõi vật lý / luồng logic | 8 / 16 (SMT bật); `omp_max_threads = 16` |
| Xung nhịp | 3,2 GHz (`MaxClockSpeed` do Windows báo, không phải xung boost) |
| Cache L1 | 512 KB tổng, tức 32 KB dữ liệu + 32 KB lệnh mỗi lõi |
| Cache L2 | 4 MB tổng, tức 512 KB mỗi lõi |
| Cache L3 | 16 MB, dùng chung cho 8 lõi |
| RAM | 7,2 GB (dung lượng Windows nhìn thấy) |
| Hệ điều hành | Windows 11 Home |

  Windows chỉ báo tổng dung lượng L1. Phần chia 32 KB dữ liệu / 32 KB lệnh mỗi lõi lấy theo thông số kiến trúc Zen 3, không đo trực tiếp.

- Điều kiện nguồn điện (cắm sạc hay chạy pin, chế độ năng lượng) và nhiệt độ của laptop chưa được kiểm soát khi đo.

### 7.7. Ảnh hưởng của kích thước dữ liệu N

**Thời gian tăng gần tuyến tính theo N.** Với mỗi bộ (phân bố, `K`, `T`), tức 50 cấu hình, tính tỉ lệ `median_ms` của bản atomic giữa các kích thước:

| Tỉ lệ | Kỳ vọng nếu tuyến tính | Thực đo (min–max trên 50 cấu hình) |
|---|---|---|
| `t(50M) / t(10M)` | 5× | 4,24–5,28× |
| `t(100M) / t(10M)` | 10× | 9,15–10,68× |

Giá trị nhỏ nhất của cả hai tỉ lệ cùng rơi vào dữ liệu đều, `K = 10000`, `T = 16` (thời gian ở N = 10M chỉ khoảng 9 ms). Giá trị lớn nhất là dữ liệu đều `K = 64`, `T = 2` (tỉ lệ 50M/10M) và dữ liệu đều `K = 1024`, `T = 16` (tỉ lệ 100M/10M).

**Tăng tốc gần như không đổi theo N.** `S = seq_median_ms / median_ms` của cùng dòng:

| Cấu hình | N | T = 1 | T = 2 | T = 4 | T = 8 | T = 16 |
|---|---|---|---|---|---|---|
| Đều, `K = 16` | 10M | 0,212 | 0,047 | 0,045 | 0,065 | 0,061 |
| | 50M | 0,246 | 0,055 | 0,045 | 0,048 | 0,057 |
| | 100M | 0,209 | 0,048 | 0,046 | 0,048 | 0,056 |
| Đều, `K = 10000` | 10M | 0,222 | 0,262 | 0,347 | **0,684** | 0,683 |
| | 50M | 0,208 | 0,259 | 0,335 | 0,459 | 0,700 |
| | 100M | 0,206 | 0,255 | 0,332 | 0,473 | 0,651 |
| Lệch, `K = 16` | 10M | 0,763 | 0,152 | 0,101 | 0,100 | 0,123 |
| | 50M | 0,751 | 0,151 | 0,098 | 0,102 | 0,124 |
| | 100M | 0,785 | 0,149 | 0,097 | 0,105 | 0,126 |

Ở cả ba cấu hình, `S` theo từng `T` gần như trùng nhau giữa ba kích thước, và hình dạng theo `T` (tăng dần với dữ liệu đều `K = 10000`, sụt mạnh từ `T = 2` với `K = 16` và dữ liệu lệch) giữ nguyên. Không cấu hình nào đạt `S ≥ 1` ở bất kỳ `N` nào. Vì vậy các kết luận ở mục 7.1–7.4 đúng cho cả 3 kích thước, không chỉ cho N = 100M.

**Bất thường: dữ liệu đều, `K = 10000`, `T = 8`, N = 10M có `S = 0,684`**, cao hơn hẳn 0,459 (50M) và 0,473 (100M). Thời gian atomic dòng này (11,947 ms) nằm đúng xu hướng giữa `T = 4` (16,149 ms) và `T = 16` (8,946 ms). Điểm lệch nằm ở mẫu số: `seq_median_ms` dòng này là 8,170 ms, trong khi các dòng dữ liệu đều `K = 10000`, N = 10M khác chỉ 5,3–6,1 ms. Với N nhỏ, thời gian tuần tự chỉ vài ms, nên nhiễu của một lần đo đủ làm lệch `S` rõ rệt. Dòng dữ liệu đều `K = 16`, `T = 8`, N = 10M (`S = 0,065`, `seq_median_ms` = 5,039 ms so với 3,7–4,3 ms ở các dòng cùng nhóm) có cùng hiện tượng nhưng nhẹ hơn. Đây là lý do mục 7 lấy N = 100M làm đại diện: ở kích thước này thời gian tuần tự khoảng 35–135 ms, nên nhiễu đo ảnh hưởng tương đối nhỏ hơn nhiều.
