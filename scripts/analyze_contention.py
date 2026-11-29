"""Phân tích tranh chấp (contention) của histogram song song bằng OpenMP atomic.

Chạy ./build/hist_atomic trên một lưới cấu hình, gom các dòng "CSV," vào file CSV
và vẽ biểu đồ vào results/.

Ví dụ:
    python scripts/analyze_contention.py              # lưới đầy đủ
    python scripts/analyze_contention.py --quick      # lưới nhỏ để test nhanh
    python scripts/analyze_contention.py --plot-only  # chỉ vẽ lại từ CSV có sẵn
"""

import argparse
import csv
import itertools
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

FULL_GRID = {
    "N": [10_000_000, 50_000_000, 100_000_000],
    "K": [16, 64, 256, 1024, 10000],
    "T": [1, 2, 4, 8, 16],
    "dist": ["uniform", "skewed"],
}
QUICK_GRID = {
    "N": [1_000_000],
    "K": [16, 10000],
    "T": [1, 8],
    "dist": ["uniform", "skewed"],
}
REPS = 5

# Thứ tự cột phải khớp với dòng printf "CSV,..." trong src/hist_atomic.cpp
COLUMNS = ["method", "dist", "N", "K", "T", "median_ms", "min_ms", "max_ms",
           "std_ms", "iqr_ms", "seq_median_ms", "correct"]
INT_COLS = {"N", "K", "T"}
FLOAT_COLS = {"median_ms", "min_ms", "max_ms", "std_ms", "iqr_ms", "seq_median_ms"}

# Màu: slot 1-2 của bảng màu phân loại (uniform / skewed), xám cho đường tham chiếu
COLOR = {"uniform": "#257de0", "skewed": "#f47230"}
REF_GRAY = "#8c8c8c"
TEXT = "#191919"
TEXT_2 = "#666666"


def find_binary():
    base = ROOT / "build" / "hist_atomic"
    exe = base.with_suffix(".exe")
    if exe.exists():
        return exe
    if base.exists():
        return base
    sys.exit(f"Không tìm thấy {base}(.exe). Build trước:\n"
             "  g++ -O2 -fopenmp -std=c++17 -o build/hist_atomic src/hist_atomic.cpp")


def run_grid(grid, csv_path):
    binary = find_binary()
    configs = list(itertools.product(grid["dist"], grid["N"], grid["K"], grid["T"]))
    total = len(configs)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Chạy {total} cấu hình, reps={REPS}, ghi vào {csv_path}")

    t_start = time.time()
    n_fail = 0
    # Ghi từng dòng ngay khi có kết quả để không mất dữ liệu nếu bị ngắt giữa chừng
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        for i, (dist, N, K, T) in enumerate(configs, 1):
            cmd = [str(binary), str(N), str(K), str(T), dist, str(REPS)]
            tag = f"[{i:>3}/{total}] dist={dist:<7} N={N:>11,} K={K:>5} T={T:>2}"
            print(tag, end=" ... ", flush=True)
            t0 = time.time()
            proc = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
            dt = time.time() - t0
            lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("CSV,")]
            if not lines:
                n_fail += 1
                print(f"LỖI (exit={proc.returncode})\n{proc.stdout}{proc.stderr}")
                continue
            fields = lines[0].split(",")[1:]
            writer.writerow(fields)
            f.flush()
            row = dict(zip(COLUMNS, fields))
            sp = float(row["seq_median_ms"]) / float(row["median_ms"])
            warn = "" if row["correct"] == "YES" else "  << KẾT QUẢ SAI"
            if row["correct"] != "YES":
                n_fail += 1
            print(f"median={float(row['median_ms']):9.3f} ms  iqr={float(row['iqr_ms']):7.3f}  "
                  f"speedup={sp:6.3f}  ({dt:.1f}s){warn}")

    print(f"Xong sau {time.time() - t_start:.1f}s; {n_fail} cấu hình lỗi/sai.")


def load_csv(csv_path):
    if not csv_path.exists():
        sys.exit(f"Không có file {csv_path}. Chạy không kèm --plot-only trước.")
    rows = []
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            for c in INT_COLS:
                r[c] = int(r[c])
            for c in FLOAT_COLS:
                r[c] = float(r[c])
            r["speedup"] = r["seq_median_ms"] / r["median_ms"] if r["median_ms"] > 0 else 0.0
            rows.append(r)
    bad = [r for r in rows if r["correct"] != "YES"]
    if bad:
        print(f"Cảnh báo: bỏ {len(bad)} dòng có correct!=YES khi vẽ.")
    return [r for r in rows if r["correct"] == "YES"]


def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#c8c8c8")
    ax.tick_params(colors=TEXT_2, labelsize=9)
    ax.grid(True, color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)


def pick(rows, **kw):
    return [r for r in rows if all(r[k] == v for k, v in kw.items())]


def log_axis_plain(ax):
    """Trục y log nhưng nhãn ghi số thường (0.1, 1, 10…) thay vì 10^x."""
    from matplotlib.ticker import FuncFormatter, LogLocator
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    ax.yaxis.set_minor_locator(LogLocator(base=10, subs="auto"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))


def plot_speedup_vs_T(plt, rows, n_max, out_dir, suffix):
    K = 16
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    style_axes(ax)
    all_T = sorted({r["T"] for r in pick(rows, N=n_max, K=K)})
    if not all_T:
        print(f"Bỏ qua biểu đồ (a): không có dữ liệu K={K}, N={n_max}.")
        plt.close(fig)
        return
    # Đường tham chiếu speedup = 1: trên đường là nhanh hơn tuần tự, dưới là chậm hơn
    ax.axhline(1.0, linestyle="--", color=REF_GRAY, linewidth=1.5, zorder=1)
    ax.annotate("bằng tuần tự (speedup = 1)", (all_T[0], 1.0), xytext=(0, 5),
                textcoords="offset points", va="bottom", fontsize=9, color=TEXT_2)
    ends = {}
    all_y = [1.0]
    for dist in ("uniform", "skewed"):
        pts = sorted(pick(rows, N=n_max, K=K, dist=dist), key=lambda r: r["T"])
        if not pts:
            continue
        xs = [r["T"] for r in pts]
        ys = [r["speedup"] for r in pts]
        all_y += ys
        ax.plot(xs, ys, color=COLOR[dist], linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=1.5, label=dist)
        ends[dist] = (xs[-1], ys[-1])
    # Nhãn cuối đường: đường cao hơn đặt nhãn phía trên, thấp hơn phía dưới để không đè nhau
    order = sorted(ends, key=lambda d: ends[d][1])
    for rank, dist in enumerate(order):
        x, y = ends[dist]
        dy = 0 if len(order) == 1 else (-7 if rank == 0 else 7)
        ax.annotate(f"{dist} {y:.2f}×", (x, y), xytext=(6, dy), textcoords="offset points",
                    va="center", fontsize=9, color=TEXT)
    ax.set_xscale("log", base=2)
    ax.set_xticks(all_T)
    ax.set_xticklabels([str(t) for t in all_T])
    ax.set_xlim(all_T[0] / 1.15, all_T[-1] * 1.9)  # chừa chỗ cho nhãn cuối đường
    ax.set_yscale("log")
    ax.set_ylim(min(all_y) / 1.5, max(all_y) * 1.6)
    log_axis_plain(ax)
    ax.set_xlabel("Số luồng T", color=TEXT)
    ax.set_ylabel("Speedup (tuần tự / atomic, thang log)", color=TEXT)
    ax.set_title(f"Speedup của atomic theo số luồng — K={K}, N={n_max:,}",
                 color=TEXT, fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout()
    path = out_dir / f"atomic_speedup_vs_T{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Đã lưu {path}")


def plot_time_vs_K(plt, rows, n_max, out_dir, suffix):
    T = 8
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    style_axes(ax)
    any_data = False
    for dist in ("uniform", "skewed"):
        pts = sorted(pick(rows, N=n_max, T=T, dist=dist), key=lambda r: r["K"])
        if not pts:
            continue
        any_data = True
        xs = [r["K"] for r in pts]
        ys = [r["median_ms"] for r in pts]
        ax.plot(xs, ys, color=COLOR[dist], linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=1.5, label=dist)
        ax.annotate(dist, (xs[-1], ys[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=TEXT)
    if not any_data:
        print(f"Bỏ qua biểu đồ (b): không có dữ liệu T={T}, N={n_max}.")
        plt.close(fig)
        return
    ax.set_xscale("log")
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Số bin K (thang log)", color=TEXT)
    ax.set_ylabel("Thời gian atomic, median (ms)", color=TEXT)
    ax.set_title(f"Thời gian atomic theo số bin — T={T}, N={n_max:,}",
                 color=TEXT, fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    path = out_dir / f"atomic_time_vs_K{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Đã lưu {path}")


def plot_time_vs_T(plt, rows, n_max, out_dir, suffix):
    # Hai cấu hình đối lập: ít tranh chấp (uniform, nhiều bin) và tranh chấp nặng (skewed, ít bin)
    configs = [("uniform", 10000), ("skewed", 16)]
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    style_axes(ax)
    all_T, all_y, labels = set(), [], []
    for dist, K in configs:
        pts = sorted(pick(rows, N=n_max, K=K, dist=dist), key=lambda r: r["T"])
        if not pts:
            continue
        xs = [r["T"] for r in pts]
        ys = [r["median_ms"] for r in pts]
        # Bản tuần tự được đo lại ở mỗi lần chạy; lấy trung vị qua các T làm một mức ngang
        seqs = sorted(r["seq_median_ms"] for r in pts)
        seq = seqs[len(seqs) // 2]
        all_T.update(xs)
        all_y += ys + [seq]
        ax.plot(xs, ys, color=COLOR[dist], linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=1.5, label=f"{dist} K={K}, atomic")
        ax.axhline(seq, color=COLOR[dist], linestyle="--", linewidth=1.5,
                   label=f"{dist} K={K}, tuần tự")
        labels.append((xs[-1], ys[-1], f"{dist} K={K}", 0))
        labels.append((xs[-1], seq, f"tuần tự {seq:.0f} ms", 7))  # đặt trên nét đứt
    if not all_y:
        print(f"Bỏ qua biểu đồ (d): không có dữ liệu cho {configs}, N={n_max}.")
        plt.close(fig)
        return
    all_T = sorted(all_T)
    for x, y, text, dy in labels:
        ax.annotate(text, (x, y), xytext=(6, dy), textcoords="offset points",
                    va="center", fontsize=9, color=TEXT)
    ax.set_xscale("log", base=2)
    ax.set_xticks(all_T)
    ax.set_xticklabels([str(t) for t in all_T])
    ax.set_xlim(all_T[0] / 1.15, all_T[-1] * 3.2)
    ax.set_yscale("log")
    ax.set_ylim(min(all_y) / 1.4, max(all_y) * 2.2)
    log_axis_plain(ax)
    ax.set_xlabel("Số luồng T", color=TEXT)
    ax.set_ylabel("Thời gian, median (ms, thang log)", color=TEXT)
    ax.set_title(f"Thời gian atomic theo số luồng — N={n_max:,}",
                 color=TEXT, fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=2)
    fig.tight_layout()
    path = out_dir / f"atomic_time_vs_T{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Đã lưu {path}")


def heatmap_scale(rows, n_max):
    """Thang màu chung (cmap, norm) cho các heatmap uniform và skewed để so sánh trực tiếp được.

    Thang phân kỳ quanh speedup = 1: đỏ = chậm hơn tuần tự, xám = hòa, xanh = nhanh hơn.
    Nếu không ô nào vượt 1 thì chỉ giữ nửa đỏ→xám, để colorbar không phí nửa trên cho
    vùng xanh không có dữ liệu.
    """
    from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm
    red, gray, blue = "#ec4647", "#efefef", "#257de0"
    vals = [r["speedup"] for r in pick(rows, N=n_max)]
    vmin, vmax = min(vals + [0.99]), max(vals)
    if vmax > 1.0:
        cmap = LinearSegmentedColormap.from_list("div", [red, gray, blue])
        return cmap, TwoSlopeNorm(vmin=vmin, vcenter=1.0, vmax=vmax)
    cmap = LinearSegmentedColormap.from_list("div_low", [red, gray])
    return cmap, Normalize(vmin=vmin, vmax=1.0)


def plot_heatmap(plt, rows, n_max, dist, cmap, norm, out_dir, suffix):
    pts = pick(rows, N=n_max, dist=dist)
    if not pts:
        print(f"Bỏ qua heatmap {dist}: không có dữ liệu, N={n_max}.")
        return
    Ks = sorted({r["K"] for r in pts})
    Ts = sorted({r["T"] for r in pts})
    grid = [[float("nan")] * len(Ts) for _ in Ks]
    for r in pts:
        grid[Ks.index(r["K"])][Ts.index(r["T"])] = r["speedup"]


    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    im = ax.imshow(grid, cmap=cmap, norm=norm, aspect="auto", origin="lower")
    ax.set_xticks(range(len(Ts)))
    ax.set_xticklabels([str(t) for t in Ts])
    ax.set_yticks(range(len(Ks)))
    ax.set_yticklabels([str(k) for k in Ks])
    ax.tick_params(colors=TEXT_2, labelsize=9, length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    # Khoảng hở 2px giữa các ô
    ax.set_xticks([x - 0.5 for x in range(1, len(Ts))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(Ks))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    for i in range(len(Ks)):
        for j in range(len(Ts)):
            v = grid[i][j]
            if v == v:
                ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9, color=TEXT)
    ax.set_xlabel("Số luồng T", color=TEXT)
    ax.set_ylabel("Số bin K", color=TEXT)
    ax.set_title(f"Speedup atomic, dữ liệu {dist} — N={n_max:,}",
                 color=TEXT, fontsize=11, loc="left")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("Speedup (1 = bằng tuần tự)", color=TEXT)
    cb.ax.tick_params(colors=TEXT_2, labelsize=9)
    cb.outline.set_visible(False)
    fig.tight_layout()
    path = out_dir / f"atomic_heatmap_{dist}{suffix}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Đã lưu {path}")


def make_plots(csv_path, out_dir, suffix):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = load_csv(csv_path)
    if not rows:
        sys.exit("CSV không có dòng hợp lệ để vẽ.")
    n_max = max(r["N"] for r in rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    plot_speedup_vs_T(plt, rows, n_max, out_dir, suffix)
    plot_time_vs_K(plt, rows, n_max, out_dir, suffix)
    plot_time_vs_T(plt, rows, n_max, out_dir, suffix)
    # Cùng một thang màu cho cả hai heatmap để màu ở hai hình mang cùng ý nghĩa
    cmap, norm = heatmap_scale(rows, n_max)
    for dist in ("uniform", "skewed"):
        plot_heatmap(plt, rows, n_max, dist, cmap, norm, out_dir, suffix)


def main():
    # Console Windows mặc định cp1252 không in được tiếng Việt
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap =argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true",
                    help="lưới nhỏ: N=1e6, K=16 và 10000, T=1 và 8")
    ap.add_argument("--plot-only", action="store_true",
                    help="không chạy lại, chỉ đọc CSV và vẽ")
    ap.add_argument("--csv", type=Path, default=None,
                    help="đường dẫn CSV (mặc định results/atomic_results.csv; "
                         "với --quick là results/atomic_results_quick.csv)")
    args = ap.parse_args()

    # Bản --quick ghi ra file riêng để không đè kết quả lưới đầy đủ
    suffix = "_quick" if args.quick else ""
    csv_path = args.csv or RESULTS / f"atomic_results{suffix}.csv"

    if not args.plot_only:
        run_grid(QUICK_GRID if args.quick else FULL_GRID, csv_path)
    make_plots(csv_path, RESULTS, suffix)


if __name__ == "__main__":
    main()
