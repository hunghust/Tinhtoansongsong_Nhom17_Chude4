import argparse
import os
import sys
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DEFAULT_INPUT_CSV = os.path.join("results", "benchmark_results.csv")
DEFAULT_OUTPUT_DIR = "results"


def format_n_label(n_val: int) -> str:
    """Chuyen gia tri N thanh nhan gon (vi du: 5000000 -> '5M')."""
    if n_val >= 1_000_000 and n_val % 1_000_000 == 0:
        return f"{n_val // 1_000_000}M"
    if n_val >= 1_000 and n_val % 1_000 == 0:
        return f"{n_val // 1_000}K"
    return str(n_val)


def load_and_clean(csv_path: str) -> pd.DataFrame:
    """Doc benchmark_results.csv, ep kieu so va chi giu cac dong verified == 1."""
    if not os.path.exists(csv_path):
        print(f"[LOI] Khong tim thay file du lieu: {csv_path}")
        print("      Hay chay script benchmark cua nhom de tao results/benchmark_results.csv truoc.")
        sys.exit(1)

    df = pd.read_csv(csv_path)
    required_cols = {
        "task", "method", "n", "bins", "dist", "threads",
        "init_s", "io_s", "compute_s", "total_s", "verified",
    }
    missing = required_cols - set(df.columns)
    if missing:
        print(f"[LOI] File CSV thieu cac cot bat buoc: {sorted(missing)}")
        sys.exit(1)

    numeric_cols = ["n", "bins", "threads", "init_s", "io_s", "compute_s", "total_s", "verified"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["task", "method", "n", "bins", "dist", "threads", "compute_s", "verified"])

    total_rows = len(df)
    df = df[df["verified"] == 1].copy()
    dropped = total_rows - len(df)
    if dropped > 0:
        print(f"[CANH BAO] Da loai bo {dropped} dong co verified != 1.")

    if df.empty:
        print("[LOI] Khong con dong du lieu hop le nao sau khi loc verified == 1.")
        sys.exit(1)

    for int_col in ["n", "bins", "threads", "verified"]:
        df[int_col] = df[int_col].astype(int)

    df["task"] = df["task"].astype(str).str.strip()
    df["method"] = df["method"].astype(str).str.strip()
    df["dist"] = df["dist"].astype(str).str.strip()
    return df


def compute_summary_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Tinh thong ke (Median, Min, Max, Std, IQR) va Speedup/Efficiency so voi seq."""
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

    # Moc chuan tuan tu (method == 'seq', threads == 1) theo tung (task, n, bins, dist)
    seq_base = grouped[(grouped["method"] == "seq") & (grouped["threads"] == 1)][
        ["task", "n", "bins", "dist", "median_s"]
    ].rename(columns={"median_s": "t_seq_s"})

    if seq_base.empty:
        print("[CANH BAO] Khong tim thay dong baseline method='seq' (threads=1). Speedup/Efficiency se la NaN.")
        grouped["t_seq_s"] = float("nan")
        grouped["speedup"] = float("nan")
        grouped["efficiency"] = float("nan")
        return grouped

    summary = grouped.merge(seq_base, on=["task", "n", "bins", "dist"], how="left")
    summary["speedup"] = summary["t_seq_s"] / summary["median_s"]
    summary["efficiency"] = summary["speedup"] / summary["threads"]
    return summary.sort_values(["task", "n", "bins", "dist", "method", "threads"]).reset_index(drop=True)


def pick_representative_nk(df_hist: pd.DataFrame) -> tuple[int, int]:
    """Chon (N, K) dai dien cho bieu do so sanh theo so luong (uu tien N=50M, K=256)."""
    available_n = sorted(df_hist["n"].unique())
    target_n = 50_000_000 if 50_000_000 in available_n else available_n[len(available_n) // 2]

    sub_n = df_hist[df_hist["n"] == target_n]
    available_k = sorted(sub_n["bins"].unique())
    target_k = 256 if 256 in available_k else available_k[len(available_k) // 2]
    return int(target_n), int(target_k)


def plot_a1_speedup(summary: pd.DataFrame, plots_dir: str) -> None:
    """Bieu do 1: Gia toc Speedup theo so luong cho Bai A1 (Tich vo huong)."""
    df_a1 = summary[(summary["task"] == "a1_dot") & (summary["method"] == "omp")].copy()
    if df_a1.empty or df_a1["speedup"].isna().all():
        print("[BO QUA] Bieu do 1 (Bai A1): Khong co du lieu omp/seq cho task='a1_dot'.")
        return

    df_a1["N_label"] = df_a1["n"].apply(lambda x: f"N = {format_n_label(x)}")
    thread_vals = sorted(df_a1["threads"].unique())

    plt.figure(figsize=(8.5, 5.5))
    sns.lineplot(
        data=df_a1, x="threads", y="speedup",
        hue="N_label", style="N_label", markers=True, dashes=False, linewidth=2.2,
    )
    plt.plot(thread_vals, thread_vals, "k--", linewidth=1.4, label="Linear Speedup (S = p)")

    plt.title("Bai A1 (Dot Product): Speedup theo so luong OpenMP", fontsize=13, fontweight="bold")
    plt.xlabel("So luong (Threads)")
    plt.ylabel("Speedup S(p) = T_seq / T_omp(p)")
    plt.xticks(thread_vals)
    plt.ylim(bottom=0)
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend(title="Kich thuoc du lieu")
    plt.tight_layout()

    out_path = os.path.join(plots_dir, "a1_speedup_vs_threads.png")
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Da luu: {out_path}")


def plot_hist_uniform_speedup(summary: pd.DataFrame, plots_dir: str) -> None:
    """Bieu do 2: So sanh Speedup Atomic vs Reduction tren phan phoi deu (uniform)."""
    df_u = summary[
        (summary["task"] == "histogram")
        & (summary["dist"] == "uniform")
        & (summary["method"].isin(["atomic", "reduction"]))
    ].copy()
    if df_u.empty or df_u["speedup"].isna().all():
        print("[BO QUA] Bieu do 2 (Histogram uniform): Chua du du lieu seq/atomic/reduction.")
        return

    target_n, target_k = pick_representative_nk(df_u)
    df_plot = df_u[(df_u["n"] == target_n) & (df_u["bins"] == target_k)].copy()
    if df_plot.empty:
        print("[BO QUA] Bieu do 2: Khong co du lieu phu hop.")
        return

    thread_vals = sorted(df_plot["threads"].unique())

    plt.figure(figsize=(8.5, 5.5))
    sns.lineplot(
        data=df_plot, x="threads", y="speedup",
        hue="method", style="method", markers=True, dashes=False, linewidth=2.2,
    )
    plt.axhline(1.0, color="gray", linestyle=":", linewidth=1.4, label="Sequential Baseline (S = 1.0)")
    plt.plot(thread_vals, thread_vals, "k--", linewidth=1.2, alpha=0.6, label="Linear Speedup (S = p)")

    plt.title(
        f"Histogram (Uniform, N={format_n_label(target_n)}, K={target_k}): Speedup Atomic vs Reduction",
        fontsize=12.5, fontweight="bold",
    )
    plt.xlabel("So luong (Threads)")
    plt.ylabel("Speedup S(p) = T_seq / T_parallel(p)")
    plt.xticks(thread_vals)
    plt.ylim(bottom=0)
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.legend(title="Phuong phap")
    plt.tight_layout()

    out_path = os.path.join(plots_dir, "hist_speedup_uniform.png")
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Da luu: {out_path}")


def plot_hist_skewed_comparison(summary: pd.DataFrame, plots_dir: str) -> None:
    """Bieu do 3: So sanh hieu nang Atomic vs Reduction tren phan phoi lech (skewed)."""
    df_s = summary[
        (summary["task"] == "histogram")
        & (summary["dist"] == "skewed")
        & (summary["method"].isin(["atomic", "reduction"]))
    ].copy()
    if df_s.empty:
        print("[BO QUA] Bieu do 3 (Histogram skewed): Chua co du lieu.")
        return

    target_n, target_k = pick_representative_nk(df_s)
    df_plot = df_s[(df_s["n"] == target_n) & (df_s["bins"] == target_k)].copy()
    if df_plot.empty:
        print("[BO QUA] Bieu do 3: Khong co du lieu phu hop.")
        return

    thread_vals = sorted(df_plot["threads"].unique())
    t_seq_vals = df_plot["t_seq_s"].dropna()
    t_seq_ref = float(t_seq_vals.iloc[0]) if not t_seq_vals.empty else None

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))

    # Subplot 1: Thoi gian tinh toan thuan (compute_s)
    sns.lineplot(
        data=df_plot, x="threads", y="median_s",
        hue="method", style="method", markers=True, dashes=False, linewidth=2.2, ax=axes[0],
    )
    if t_seq_ref is not None:
        axes[0].axhline(t_seq_ref, color="gray", linestyle="--", linewidth=1.4, label=f"Sequential ({t_seq_ref:.4f}s)")
    axes[0].set_title("Thoi gian tinh toan Median (giay)")
    axes[0].set_xlabel("So luong (Threads)")
    axes[0].set_ylabel("Median compute_s (s)")
    axes[0].set_xticks(thread_vals)
    axes[0].set_ylim(bottom=0)
    axes[0].grid(True, linestyle="--", alpha=0.6)
    axes[0].legend(title="Phuong phap")

    # Subplot 2: Speedup so voi tuan tu
    if not df_plot["speedup"].isna().all():
        sns.lineplot(
            data=df_plot, x="threads", y="speedup",
            hue="method", style="method", markers=True, dashes=False, linewidth=2.2, ax=axes[1],
        )
        axes[1].axhline(1.0, color="gray", linestyle=":", linewidth=1.4, label="Sequential Baseline (S = 1.0)")
        axes[1].set_ylabel("Speedup S(p) = T_seq / T_parallel(p)")
        axes[1].legend(title="Phuong phap")
    else:
        axes[1].text(0.5, 0.5, "Thieu baseline seq", ha="center", va="center", transform=axes[1].transAxes)
    axes[1].set_title("Gia toc Speedup so voi ban tuan tu")
    axes[1].set_xlabel("So luong (Threads)")
    axes[1].set_xticks(thread_vals)
    axes[1].set_ylim(bottom=0)
    axes[1].grid(True, linestyle="--", alpha=0.6)

    fig.suptitle(
        f"Histogram Phan phoi lech (Skewed 90% bin 0, N={format_n_label(target_n)}, K={target_k})",
        fontsize=13, fontweight="bold",
    )
    fig.tight_layout()

    out_path = os.path.join(plots_dir, "hist_skewed_comparison.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Da luu: {out_path}")


def plot_hist_bins_impact(summary: pd.DataFrame, plots_dir: str) -> None:
    """Bieu do 4: Anh huong cua so luong bins (K) den thoi gian thuc thi cua Histogram."""
    df_k = summary[
        (summary["task"] == "histogram")
        & (summary["method"].isin(["atomic", "reduction"]))
    ].copy()
    if df_k.empty:
        print("[BO QUA] Bieu do 4 (Anh huong cua K): Chua co du lieu.")
        return

    max_n = int(df_k["n"].max())
    sub_n = df_k[df_k["n"] == max_n]
    max_t = int(sub_n["threads"].max())
    df_plot = sub_n[sub_n["threads"] == max_t].copy()
    if df_plot.empty:
        print("[BO QUA] Bieu do 4: Khong co du lieu phu hop.")
        return

    df_plot["K_str"] = df_plot["bins"].astype(str)
    k_order = [str(k) for k in sorted(df_plot["bins"].unique())]
    dists = [d for d in ["uniform", "skewed"] if d in df_plot["dist"].unique()]
    if not dists:
        dists = sorted(df_plot["dist"].unique())

    fig, axes = plt.subplots(1, len(dists), figsize=(6.5 * len(dists), 5.2), squeeze=False)
    for idx, dist_name in enumerate(dists):
        ax = axes[0, idx]
        sub_d = df_plot[df_plot["dist"] == dist_name]
        sns.barplot(data=sub_d, x="K_str", y="median_s", hue="method", order=k_order, ax=ax)
        ax.set_title(f"Phan phoi: {dist_name.capitalize()}")
        ax.set_xlabel("So luong Bins (K)")
        ax.set_ylabel("Median compute_s (s)")
        ax.grid(axis="y", linestyle="--", alpha=0.6)
        ax.legend(title="Phuong phap")

    fig.suptitle(
        f"Anh huong cua so luong Bins (K) den thoi gian tinh (N={format_n_label(max_n)}, T={max_t} threads)",
        fontsize=13, fontweight="bold",
    )
    fig.tight_layout()

    out_path = os.path.join(plots_dir, "hist_bins_impact.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Da luu: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Thong ke va ve bieu do thuc nghiem Nhom 17.")
    parser.add_argument("--input", default=DEFAULT_INPUT_CSV, help="Duong dan file benchmark_results.csv")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Thu muc luu summary_metrics.csv va plots/")
    args = parser.parse_args()

    sns.set_theme(style="whitegrid")
    df_raw = load_and_clean(args.input)
    summary = compute_summary_metrics(df_raw)

    os.makedirs(args.output_dir, exist_ok=True)
    plots_dir = os.path.join(args.output_dir, "plots")
    os.makedirs(plots_dir, exist_ok=True)

    summary_csv = os.path.join(args.output_dir, "summary_metrics.csv")
    summary.to_csv(summary_csv, index=False, float_format="%.6f")
    print(f"Da xuat bang thong ke: {summary_csv}")

    plot_a1_speedup(summary, plots_dir)
    plot_hist_uniform_speedup(summary, plots_dir)
    plot_hist_skewed_comparison(summary, plots_dir)
    plot_hist_bins_impact(summary, plots_dir)


if __name__ == "__main__":
    main()
