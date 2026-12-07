"""Chạy toàn bộ ma trận thực nghiệm của Nhóm 17 và ghi kết quả ra CSV.

Quy trình (theo guideline.txt, mục 1.2):
  1. Gọi 'cmd /c build.bat' một lần để biên dịch bin/a1.exe và bin/hist.exe; lỗi thì dừng.
  2. Tạo thư mục results/ nếu chưa có.
  3. Ghi header CSV vào results/benchmark_results.csv.
  4. Quét ma trận [A] Bài A1 và [B] Histogram, mỗi cấu hình lặp REPS lần.
  5. Bắt stdout của từng lần chạy .exe và ghi nối vào file CSV.

Chạy từ bất kỳ thư mục nào:
    python scripts/run_benchmarks_atomic.py              # ma trận đầy đủ, 5 lần lặp
    python scripts/run_benchmarks_atomic.py --quick      # ma trận nhỏ để thử nhanh
    python scripts/run_benchmarks_atomic.py --only hist  # chỉ chạy Histogram
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN_DIR = ROOT / "bin"
A1_EXE = BIN_DIR / "a1.exe"
HIST_EXE = BIN_DIR / "hist.exe"
DEFAULT_OUTPUT = ROOT / "results" / "benchmark_results.csv"

CSV_HEADER = "task,method,n,bins,dist,threads,init_s,io_s,compute_s,total_s,verified"
CSV_FIELDS = len(CSV_HEADER.split(","))

# Ma trận thực nghiệm đầy đủ (guideline.txt, mục 1.2, bước 4)
FULL_MATRIX = {
    "reps": 5,
    "a1_sizes": [5_000_000, 25_000_000, 60_000_000],
    "hist_sizes": [10_000_000, 50_000_000, 250_000_000],
    "hist_bins": [64, 256, 4096],
    "dists": ["uniform", "skewed"],
    "threads": [1, 2, 3, 4],
}

# Ma trận rút gọn để kiểm tra script chạy đúng trước khi đo thật
QUICK_MATRIX = {
    "reps": 2,
    "a1_sizes": [1_000_000],
    "hist_sizes": [1_000_000],
    "hist_bins": [64, 4096],
    "dists": ["uniform", "skewed"],
    "threads": [1, 4],
}


def build_project() -> None:
    """Bước 1 (pre-flight): biên dịch một lần duy nhất, dừng ngay nếu lỗi."""
    print("[BUILD] cmd /c build.bat", flush=True)
    # Đường dẫn tuyệt đối: cmd có thể không tìm file .bat trong thư mục hiện hành
    # (khi biến NoDefaultCurrentDirectoryInExePath được đặt)
    result = subprocess.run(["cmd", "/c", str(ROOT / "build.bat")], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"[ERROR] build.bat thất bại (mã {result.returncode}); dừng benchmark.")
    for exe in (A1_EXE, HIST_EXE):
        if not exe.is_file():
            sys.exit(f"[ERROR] Không tìm thấy {exe.relative_to(ROOT)} sau khi build.")


def build_jobs(matrix: dict, only: str) -> list:
    """Sinh danh sách lệnh theo đúng thứ tự trong guideline."""
    reps = matrix["reps"]
    jobs = []

    if only in ("all", "a1"):
        for n in matrix["a1_sizes"]:
            for _ in range(reps):
                jobs.append([str(A1_EXE), "seq", str(n), "1", "--verify"])
            for t in matrix["threads"]:
                for _ in range(reps):
                    jobs.append([str(A1_EXE), "omp", str(n), str(t), "--verify"])

    if only in ("all", "hist"):
        for n in matrix["hist_sizes"]:
            for k in matrix["hist_bins"]:
                for dist in matrix["dists"]:
                    for _ in range(reps):
                        jobs.append([str(HIST_EXE), "seq", str(n), str(k), dist, "1", "--verify"])
                    for method in ("atomic", "reduction"):
                        for t in matrix["threads"]:
                            for _ in range(reps):
                                jobs.append([str(HIST_EXE), method, str(n), str(k), dist,
                                             str(t), "--verify"])
    return jobs


def run_job(cmd: list):
    """Chạy một lệnh .exe, trả về dòng CSV hợp lệ hoặc None nếu lỗi."""
    try:
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    except OSError as exc:
        print(f"  [ERROR] Không chạy được lệnh: {exc}", file=sys.stderr)
        return None

    if result.stderr.strip():
        print("  [STDERR] " + result.stderr.strip().replace("\n", "\n  [STDERR] "),
              file=sys.stderr)
    if result.returncode != 0:
        print(f"  [ERROR] Mã thoát {result.returncode}", file=sys.stderr)
        return None

    # Lấy dòng CSV cuối cùng có đúng số cột (bỏ qua mọi dòng log khác nếu có)
    rows = [ln.strip() for ln in result.stdout.splitlines()
            if ln.count(",") == CSV_FIELDS - 1]
    if not rows:
        print(f"  [ERROR] Không có dòng CSV hợp lệ trong stdout: {result.stdout!r}",
              file=sys.stderr)
        return None
    return rows[-1]


def main() -> None:
    # In tiếng Việt đúng cả khi stdout/stderr bị chuyển hướng sang file hoặc pipe
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Chạy benchmark A1 và Histogram (Nhóm 17).")
    parser.add_argument("--quick", action="store_true", help="dùng ma trận rút gọn để thử nhanh")
    parser.add_argument("--only", choices=["all", "a1", "hist"], default="all",
                        help="chỉ chạy một bài (mặc định: all)")
    parser.add_argument("--reps", type=int, help="ghi đè số lần lặp mỗi cấu hình")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="file CSV kết quả (mặc định: results/benchmark_results.csv)")
    parser.add_argument("--skip-build", action="store_true", help="bỏ qua bước build.bat")
    args = parser.parse_args()

    matrix = dict(QUICK_MATRIX if args.quick else FULL_MATRIX)
    if args.reps is not None:
        if args.reps < 1:
            sys.exit("[ERROR] --reps phải >= 1")
        matrix["reps"] = args.reps

    # Bước 1
    if not args.skip_build:
        build_project()

    # Bước 2 và 3
    output = args.output if args.output.is_absolute() else Path.cwd() / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    jobs = build_jobs(matrix, args.only)

    print(f"[INFO] {len(jobs)} lần chạy, ghi vào {output}", flush=True)
    failures = 0
    unverified = 0
    t0 = time.perf_counter()

    with open(output, "w", encoding="utf-8", newline="") as f:
        f.write(CSV_HEADER + "\n")
        f.flush()

        # Bước 4 và 5
        for idx, cmd in enumerate(jobs, start=1):
            label = " ".join([Path(cmd[0]).name] + cmd[1:])
            print(f"[{idx}/{len(jobs)}] {label}", flush=True)
            row = run_job(cmd)
            if row is None:
                failures += 1
                continue
            if not row.endswith(",1"):
                unverified += 1
                print(f"  [WARN] verified != 1: {row}", file=sys.stderr)
            f.write(row + "\n")
            f.flush()
            os.fsync(f.fileno())

    elapsed = time.perf_counter() - t0
    print(f"[DONE] {len(jobs) - failures}/{len(jobs)} dòng ghi vào {output} "
          f"trong {elapsed:.1f} s; lỗi: {failures}; verified != 1: {unverified}")
    if failures or unverified:
        sys.exit(1)


if __name__ == "__main__":
    main()
