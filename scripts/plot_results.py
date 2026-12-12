import argparse
import os
import sys
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DEFAULT_INPUT_CSV = os.path.join("results", "benchmark_results.csv")
DEFAULT_OUTPUT_DIR = "results"

METHOD_LABELS = {
    "atomic": "Atomic",
    "reduction": "Local Reduction",
}
METHOD_ORDER = ["Atomic", "Local Reduction"]
METHOD_PALETTE = {
    "Atomic": "#d9534f",          # Đỏ nổi bật (tranh chấp cao)
    "Local Reduction": "#1f77b4", # Xanh dương (hiệu năng cao)
}


def format_n_label(n_val: int) -> str:
    """Chuyển giá trị N thành nhãn gọn (ví dụ: 5000000 -> '5M')."""
    if n_val >= 1_000_000 and n_val % 1_000_000 == 0:
        return f"{n_val // 1_000_000}M"
    if n_val >= 1_000 and n_val % 1_000 == 0:
        return f"{n_val // 1_000}K"
    return str(n_val)


def load_and_clean(csv_path: str) -> pd.DataFrame:
    """Đọc benchmark_results.csv, ép kiểu số và chỉ giữ các dòng verified == 1."""
    if not os.path.exists(csv_path):
        print(f"[LỖI] Không tìm thấy file dữ liệu: {csv_path}")
        print("      Hãy chạy scripts/run_benchmarks.py để tạo results/benchmark_results.csv trước.")
        sys.exit(1)

    df = pd.read_csv(csv_path)
    required_cols = {
        "task", "method", "n", "bins", "dist", "threads",
        "init_s", "io_s", "compute_s", "total_s", "verified",
    }
    missing = required_cols - set(df.columns)
    if missing:
        print(f"[LỖI] File CSV thiếu các cột bắt buộc: {sorted(missing)}")
        sys.exit(1)

    numeric_cols = ["n", "bins", "threads", "init_s", "io_s", "compute_s", "total_s", "verified"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["task", "method", "n", "bins", "dist", "threads", "compute_s", "verified"])

    total_rows = len(df)
    df = df[df["verified"] == 1].copy()
    dropped = total_rows - len(df)
    if dropped > 0:
        print(f"[CẢNH BÁO] Đã loại bỏ {dropped} dòng có verified != 1.")

    if df.empty:
        print("[LỖI] Không còn dòng dữ liệu hợp lệ nào sau khi lọc verified == 1.")
        sys.exit(1)

    for int_col in ["n", "bins", "threads", "verified"]:
        df[int_col] = df[int_col].astype(int)

    df["task"] = df["task"].astype(str).str.strip()
    df["method"] = df["method"].astype(str).str.strip()
    df["dist"] = df["dist"].astype(str).str.strip()
    return df


def compute_summary_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Tính thống kê (Median, Min, Max, Std, IQR) và Speedup/Efficiency so với seq."""
    group_cols = ["task", "method", "n", "bins", "dist", "threads"]

    grouped = (
        df.groupby(group_cols, as_index=False)["compute_s"]
        .agg(
            runs="count",
            median_s="median",
            mean_s="mean",
            min_s="min",
            max_s="max",
            std_s=lambda s: float(s.std(ddof=1)) if len(s) > 1 else 0.0,
            q25=lambda s: float(s.quantile(0.25)),
            q75=lambda s: float(s.quantile(0.75)),
        )
    )
    grouped["iqr_s"] = grouped["q75"] - grouped["q25"]
    grouped = grouped.drop(columns=["q25", "q75"])

    # Mốc chuẩn tuần tự (method == 'seq', threads == 1) theo từng (task, n, bins, dist)
    seq_base = grouped[(grouped["method"] == "seq") & (grouped["threads"] == 1)][
        ["task", "n", "bins", "dist", "median_s"]
    ].rename(columns={"median_s": "t_seq_s"})

    if seq_base.empty:
        print("[CẢNH BÁO] Không tìm thấy dòng baseline method='seq' (threads=1). Speedup/Efficiency sẽ là NaN.")
        grouped["t_seq_s"] = float("nan")
        grouped["speedup"] = float("nan")
        grouped["efficiency"] = float("nan")
        return grouped

    summary = grouped.merge(seq_base, on=["task", "n", "bins", "dist"], how="left")
    summary["speedup"] = summary["t_seq_s"] / summary["median_s"]
    summary["efficiency"] = summary["speedup"] / summary["threads"]
    return summary.sort_values(["task", "n", "bins", "dist", "method", "threads"]).reset_index(drop=True)


def pick_representative_nk(df_hist: pd.DataFrame) -> tuple[int, int]:
    """Chọn (N, K) đại diện cho biểu đồ so sánh theo số luồng (ưu tiên N=50M, K=256)."""
    available_n = sorted(df_hist["n"].unique())
    target_n = 50_000_000 if 50_000_000 in available_n else available_n[len(available_n) // 2]

    sub_n = df_hist[df_hist["n"] == target_n]
    available_k = sorted(sub_n["bins"].unique())
    target_k = 256 if 256 in available_k else available_k[len(available_k) // 2]
    return int(target_n), int(target_k)


def plot_a1_speedup(summary: pd.DataFrame, plots_dir: str) -> None:
    """Biểu đồ 1: Gia tốc Speedup theo số luồng cho Bài A1 (Tích vô hướng)."""
    df_a1 = summary[(summary["task"] == "a1_dot") & (summary["method"] == "omp")].copy()
    if df_a1.empty or df_a1["speedup"].isna().all():
        print("[BỎ QUA] Biểu đồ 1 (Bài A1): Không có dữ liệu omp/seq cho task='a1_dot'.")
        return

    df_a1["N_label"] = df_a1["n"].apply(lambda x: f"N = {format_n_label(x)}")
    n_order = [f"N = {format_n_label(n)}" for n in sorted(df_a1["n"].unique())]
    thread_vals = sorted(df_a1["threads"].unique())

    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    sns.lineplot(
        data=df_a1, x="threads", y="speedup",
        hue="N_label", style="N_label", hue_order=n_order, style_order=n_order,
        markers=True, dashes=False, linewidth=2.4, markersize=8, ax=ax,
    )
    ax.axhline(1.0, color="gray", linestyle=":", linewidth=1.4, label="Tuần tự (S = 1.0)")
    ax.plot(thread_vals, thread_vals, "k--", linewidth=1.4, alpha=0.75, label="Lý tưởng tuyến tính (S = p)")

    # Ghi nhãn giá trị tại T lớn nhất (tránh chồng chữ)
    max_t = thread_vals[-1]
    end_pts = df_a1[df_a1["threads"] == max_t].sort_values("speedup")
    offsets = [-16, 0, 16] if len(end_pts) == 3 else [0] * len(end_pts)
    for (_, row), dy in zip(end_pts.iterrows(), offsets):
        ax.annotate(
            f"{row['N_label']}: {row['speedup']:.2f}×",
            xy=(row["threads"], row["speedup"]),
            xytext=(8, dy),
            textcoords="offset points",
            va="center", fontsize=9.5, fontweight="bold", color="#222222",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.85),
        )

    ax.set_title("Bài A1 (Tích vô hướng): Gia tốc Speedup theo số luồng OpenMP", fontsize=13, fontweight="bold", pad=10)
    ax.set_xlabel("Số luồng (Threads)", fontsize=11)
    ax.set_ylabel("Speedup S(p) = T_seq / T_omp(p)", fontsize=11)
    ax.set_xticks(thread_vals)
    ax.set_xlim(thread_vals[0] - 0.15, max_t + 0.72)
    ax.set_ylim(0, max(thread_vals) + 0.25)
    ax.grid(True, linestyle="--", alpha=0.55)
    ax.legend(title="Kích thước dữ liệu", loc="upper left", frameon=True)
    fig.tight_layout()

    out_path = os.path.join(plots_dir, "a1_speedup_vs_threads.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Đã lưu: {out_path}")


def plot_hist_uniform_speedup(summary: pd.DataFrame, plots_dir: str) -> None:
    """Biểu đồ 2: So sánh Speedup Atomic vs Local Reduction trên phân phối đều (uniform)."""
    df_u = summary[
        (summary["task"] == "histogram")
        & (summary["dist"] == "uniform")
        & (summary["method"].isin(["atomic", "reduction"]))
    ].copy()
    if df_u.empty or df_u["speedup"].isna().all():
        print("[BỎ QUA] Biểu đồ 2 (Histogram uniform): Chưa đủ dữ liệu seq/atomic/reduction.")
        return

    target_n, target_k = pick_representative_nk(df_u)
    df_plot = df_u[(df_u["n"] == target_n) & (df_u["bins"] == target_k)].copy()
    if df_plot.empty:
        print("[BỎ QUA] Biểu đồ 2: Không có dữ liệu phù hợp.")
        return

    df_plot["Phương pháp"] = df_plot["method"].map(METHOD_LABELS)
    thread_vals = sorted(df_plot["threads"].unique())

    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    sns.lineplot(
        data=df_plot, x="threads", y="speedup",
        hue="Phương pháp", style="Phương pháp",
        hue_order=METHOD_ORDER, style_order=METHOD_ORDER, palette=METHOD_PALETTE,
        markers=True, dashes=False, linewidth=2.5, markersize=8, ax=ax,
    )
    ax.axhline(1.0, color="gray", linestyle=":", linewidth=1.5, label="Tuần tự (S = 1.0)")
    ax.plot(thread_vals, thread_vals, "k--", linewidth=1.3, alpha=0.65, label="Lý tưởng tuyến tính (S = p)")

    for _, row in df_plot.iterrows():
        dy = 10 if row["method"] == "reduction" else 9
        ax.annotate(
            f"{row['speedup']:.2f}×",
            xy=(row["threads"], row["speedup"]),
            xytext=(0, dy),
            textcoords="offset points",
            ha="center", fontsize=9.5, fontweight="bold",
            color=METHOD_PALETTE[row["Phương pháp"]],
        )

    ax.set_title(
        f"Histogram — Phân phối đều (N = {format_n_label(target_n)}, K = {target_k}): Atomic vs Local Reduction",
        fontsize=12, fontweight="bold", pad=10,
    )
    ax.set_xlabel("Số luồng (Threads)", fontsize=11)
    ax.set_ylabel("Speedup S(p) = T_seq / T_parallel(p)", fontsize=11)
    ax.set_xticks(thread_vals)
    ax.set_ylim(0, max(thread_vals) + 0.25)
    ax.grid(True, linestyle="--", alpha=0.55)
    ax.legend(title="Phương pháp", loc="upper left", frameon=True)
    fig.tight_layout()

    out_path = os.path.join(plots_dir, "hist_speedup_uniform.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Đã lưu: {out_path}")


def plot_hist_skewed_comparison(summary: pd.DataFrame, plots_dir: str) -> None:
    """Biểu đồ 3: So sánh hiệu năng Atomic vs Local Reduction trên phân phối lệch (skewed)."""
    df_s = summary[
        (summary["task"] == "histogram")
        & (summary["dist"] == "skewed")
        & (summary["method"].isin(["atomic", "reduction"]))
    ].copy()
    if df_s.empty:
        print("[BỎ QUA] Biểu đồ 3 (Histogram skewed): Chưa có dữ liệu.")
        return

    target_n, target_k = pick_representative_nk(df_s)
    df_plot = df_s[(df_s["n"] == target_n) & (df_s["bins"] == target_k)].copy()
    if df_plot.empty:
        print("[BỎ QUA] Biểu đồ 3: Không có dữ liệu phù hợp.")
        return

    df_plot["Phương pháp"] = df_plot["method"].map(METHOD_LABELS)
    thread_vals = sorted(df_plot["threads"].unique())
    t_seq_vals = df_plot["t_seq_s"].dropna()
    t_seq_ref = float(t_seq_vals.iloc[0]) if not t_seq_vals.empty else None

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.4))

    # Subplot 1: Thời gian tính toán thuần (compute_s)
    sns.lineplot(
        data=df_plot, x="threads", y="median_s",
        hue="Phương pháp", style="Phương pháp",
        hue_order=METHOD_ORDER, style_order=METHOD_ORDER, palette=METHOD_PALETTE,
        markers=True, dashes=False, linewidth=2.5, markersize=8, ax=axes[0],
    )
    if t_seq_ref is not None:
        axes[0].axhline(t_seq_ref, color="gray", linestyle="--", linewidth=1.5,
                        label=f"Tuần tự ({t_seq_ref:.3f}s)")
    for _, row in df_plot.iterrows():
        dy = 9 if row["method"] == "atomic" else -15
        axes[0].annotate(
            f"{row['median_s']:.3f}s",
            xy=(row["threads"], row["median_s"]),
            xytext=(0, dy),
            textcoords="offset points",
            ha="center", fontsize=9, fontweight="bold",
            color=METHOD_PALETTE[row["Phương pháp"]],
        )
    axes[0].set_title("Thời gian tính toán trung vị (giây)", fontsize=11.5, fontweight="bold")
    axes[0].set_xlabel("Số luồng (Threads)", fontsize=10.5)
    axes[0].set_ylabel("Median compute_s (s)", fontsize=10.5)
    axes[0].set_xticks(thread_vals)
    axes[0].set_ylim(-0.04, df_plot["median_s"].max() * 1.15)
    axes[0].grid(True, linestyle="--", alpha=0.55)
    axes[0].legend(title="Phương pháp", loc="upper left", frameon=True)

    # Subplot 2: Gia tốc Speedup so với tuần tự
    if not df_plot["speedup"].isna().all():
        sns.lineplot(
            data=df_plot, x="threads", y="speedup",
            hue="Phương pháp", style="Phương pháp",
            hue_order=METHOD_ORDER, style_order=METHOD_ORDER, palette=METHOD_PALETTE,
            markers=True, dashes=False, linewidth=2.5, markersize=8, ax=axes[1],
        )
        axes[1].axhline(1.0, color="gray", linestyle=":", linewidth=1.5, label="Tuần tự (S = 1.0)")
        for _, row in df_plot.iterrows():
            dy = 9 if row["method"] == "reduction" else 8
            axes[1].annotate(
                f"{row['speedup']:.2f}×",
                xy=(row["threads"], row["speedup"]),
                xytext=(0, dy),
                textcoords="offset points",
                ha="center", fontsize=9, fontweight="bold",
                color=METHOD_PALETTE[row["Phương pháp"]],
            )
        axes[1].set_ylabel("Speedup S(p) = T_seq / T_parallel(p)", fontsize=10.5)
        axes[1].set_ylim(0, df_plot["speedup"].max() * 1.16)
        axes[1].legend(title="Phương pháp", loc="upper left", frameon=True)
    else:
        axes[1].text(0.5, 0.5, "Thiếu baseline seq", ha="center", va="center", transform=axes[1].transAxes)
    axes[1].set_title("Gia tốc Speedup so với bản tuần tự", fontsize=11.5, fontweight="bold")
    axes[1].set_xlabel("Số luồng (Threads)", fontsize=10.5)
    axes[1].set_xticks(thread_vals)
    axes[1].grid(True, linestyle="--", alpha=0.55)

    fig.suptitle(
        f"Histogram — Phân phối lệch (Skewed 90% bin 0, N = {format_n_label(target_n)}, K = {target_k})",
        fontsize=13, fontweight="bold", y=0.99,
    )
    fig.tight_layout()

    out_path = os.path.join(plots_dir, "hist_skewed_comparison.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Đã lưu: {out_path}")


def plot_hist_bins_impact(summary: pd.DataFrame, plots_dir: str) -> None:
    """Biểu đồ 4: Ảnh hưởng của số lượng bins (K) đến thời gian thực thi của Histogram."""
    df_k = summary[
        (summary["task"] == "histogram")
        & (summary["method"].isin(["atomic", "reduction"]))
    ].copy()
    if df_k.empty:
        print("[BỎ QUA] Biểu đồ 4 (Ảnh hưởng của K): Chưa có dữ liệu.")
        return

    max_n = int(df_k["n"].max())
    sub_n = df_k[df_k["n"] == max_n]
    max_t = int(sub_n["threads"].max())
    df_plot = sub_n[sub_n["threads"] == max_t].copy()
    if df_plot.empty:
        print("[BỎ QUA] Biểu đồ 4: Không có dữ liệu phù hợp.")
        return

    df_plot["K_str"] = df_plot["bins"].astype(str)
    df_plot["Phương pháp"] = df_plot["method"].map(METHOD_LABELS)
    k_order = [str(k) for k in sorted(df_plot["bins"].unique())]
    dists = [d for d in ["uniform", "skewed"] if d in df_plot["dist"].unique()]
    if not dists:
        dists = sorted(df_plot["dist"].unique())

    dist_titles = {
        "uniform": "Phân phối đều (Uniform)",
        "skewed": "Phân phối lệch (Skewed 90% bin 0)",
    }

    y_max = df_plot["median_s"].max() * 1.18
    fig, axes = plt.subplots(1, len(dists), figsize=(6.6 * len(dists), 5.6), squeeze=False)
    for idx, dist_name in enumerate(dists):
        ax = axes[0, idx]
        sub_d = df_plot[df_plot["dist"] == dist_name]
        sns.barplot(
            data=sub_d, x="K_str", y="median_s",
            hue="Phương pháp", hue_order=METHOD_ORDER, palette=METHOD_PALETTE,
            order=k_order, ax=ax,
        )
        # Ghi nhãn số liệu chính xác trên đỉnh từng cột
        for container in ax.containers:
            ax.bar_label(container, fmt="%.3fs", padding=3, fontsize=9, fontweight="bold")

        ax.set_title(dist_titles.get(dist_name, dist_name.capitalize()), fontsize=11.5, fontweight="bold")
        ax.set_xlabel("Số lượng Bins (K)", fontsize=10.5)
        ax.set_ylabel("Median compute_s (s)", fontsize=10.5)
        ax.set_ylim(0, y_max)
        ax.grid(axis="y", linestyle="--", alpha=0.55)
        if ax.get_legend() is not None:
            ax.get_legend().remove()

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(
        handles, labels, title="Phương pháp",
        loc="upper center", bbox_to_anchor=(0.5, 0.93),
        ncol=2, frameon=True, fontsize=10, title_fontsize=10,
    )
    fig.suptitle(
        f"Ảnh hưởng của số lượng Bins (K) đến thời gian tính (N = {format_n_label(max_n)}, T = {max_t} luồng)",
        fontsize=13, fontweight="bold", y=0.985,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.85))

    out_path = os.path.join(plots_dir, "hist_bins_impact.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Đã lưu: {out_path}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Thống kê và vẽ biểu đồ thực nghiệm Nhóm 17.")
    parser.add_argument("--input", default=DEFAULT_INPUT_CSV, help="Đường dẫn file benchmark_results.csv")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Thư mục lưu summary_metrics.csv và plots/")
    args = parser.parse_args()

    sns.set_theme(style="whitegrid", font="DejaVu Sans")
    df_raw = load_and_clean(args.input)
    summary = compute_summary_metrics(df_raw)

    os.makedirs(args.output_dir, exist_ok=True)
    plots_dir = os.path.join(args.output_dir, "plots")
    os.makedirs(plots_dir, exist_ok=True)

    summary_csv = os.path.join(args.output_dir, "summary_metrics.csv")
    summary.to_csv(summary_csv, index=False, float_format="%.6f")
    print(f"Đã xuất bảng thống kê: {summary_csv}")

    plot_a1_speedup(summary, plots_dir)
    plot_hist_uniform_speedup(summary, plots_dir)
    plot_hist_skewed_comparison(summary, plots_dir)
    plot_hist_bins_impact(summary, plots_dir)


if __name__ == "__main__":
    main()
