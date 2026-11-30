import os
import subprocess

N_values = [10_000_000, 50_000_000, 100_000_000]
K = 256
threads_list = [1, 2, 4, 8, 16]
distributions = ["uniform", "skewed"]

BIN_PATH = "./hist_reduction"
OUT_CSV = "results/reduction_results.csv"

def compile_code():
    print("Compiling src/hist_reduction.cpp ...")

    cmd = ["g++", "-O3", "-fopenmp", "-std=c++17", "src/hist_reduction.cpp", "src/common/data_gen.c", "-o", BIN_PATH]
    subprocess.run(cmd, check=True)

def main():
    compile_code()
    os.makedirs("results", exist_ok=True)
    
    with open(OUT_CSV, "w", newline='') as f:
        # Ghi header chuẩn theo hàm print_csv_header
        f.write("task,method,n,bins,dist,threads,init_s,io_s,compute_s,total_s,verified\n")
        
        for dist in distributions:
            for N in N_values:
                print(f"Running {dist.upper()} | N={N} ...")
                for T in threads_list:
                    result = subprocess.run([BIN_PATH, str(N), str(K), str(T), dist], capture_output=True, text=True)
                    
                    for line in result.stdout.splitlines():
                        # Lọc đúng dòng kết quả CSV để ghi vào file
                        if line.startswith("histogram,"):
                            f.write(line + "\n")
                            compute_s = float(line.split(",")[8])
                            print(f"  T={T:2d} -> Compute Time: {compute_s:.6f} s")

if __name__ == "__main__":
    main()