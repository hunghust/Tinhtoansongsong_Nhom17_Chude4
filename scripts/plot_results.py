import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

ATOMIC_CSV = "results/atomic_results.csv"
REDUCTION_CSV = "results/reduction_results.csv"
OUTPUT_DIR = "results"

def load_data():
    dfs = []
    
    # 1. Đọc dữ liệu Local Reduction
    if os.path.exists(REDUCTION_CSV):
        df_red = pd.read_csv(REDUCTION_CSV)
        # Đảm bảo ép kiểu sang numeric đề phòng lỗi dữ liệu
        df_red['compute_s'] = pd.to_numeric(df_red['compute_s'], errors='coerce')
        df_red = df_red.dropna(subset=['compute_s'])
        df_red = df_red[['method', 'dist', 'n', 'threads', 'compute_s']]
        dfs.append(df_red)
    
    
    if os.path.exists(ATOMIC_CSV):
        df_atom = pd.read_csv(ATOMIC_CSV)
        
        if 'compute_s' in df_atom.columns:
            df_atom['compute_s'] = pd.to_numeric(df_atom['compute_s'], errors='coerce')
            df_atom = df_atom[['method', 'dist', 'n', 'threads', 'compute_s']]
            
        elif 'median_ms' in df_atom.columns:
            df_atom['compute_s'] = pd.to_numeric(df_atom['median_ms'], errors='coerce') / 1000.0 
            
            if 'N' in df_atom.columns:
                df_atom['n'] = df_atom['N']
            if 'T' in df_atom.columns:
                df_atom['threads'] = df_atom['T']
                
            df_atom = df_atom[['method', 'dist', 'n', 'threads', 'compute_s']]
            
        # Loại bỏ các dòng trống hoặc lỗi
        df_atom = df_atom.dropna(subset=['compute_s'])
        dfs.append(df_atom)

    if not dfs:
        print("[LỖI] Không tìm thấy file CSV nào!")
        exit(1)
        
    # Gộp 2 bảng lại
    df = pd.concat(dfs, ignore_index=True)
    
    # Tính Speedup = Thời gian 1 luồng / Thời gian đa luồng
    baseline = df[df['threads'] == 1].groupby(['method', 'dist', 'n'])['compute_s'].mean().reset_index()
    baseline.rename(columns={'compute_s': 't_base'}, inplace=True)
    
    df = df.merge(baseline, on=['method', 'dist', 'n'], how='left')
    df['Speedup'] = df['t_base'] / df['compute_s']
    return df

def plot_speedup(df):
    plt.figure(figsize=(10, 6))
    
    n_max = df['n'].max()
    df_plot = df[df['n'] == n_max]
    
    sns.lineplot(data=df_plot, x='threads', y='Speedup', hue='method', style='dist', markers=True, dashes=False)
    
    plt.plot([1, 16], [1, 16], 'k--', label='Ideal Speedup')
    
    plt.title(f'Speedup Comparison (N={n_max})')
    plt.xlabel('Number of Threads')
    plt.ylabel('Speedup')
    plt.xticks([1, 2, 4, 8, 16])
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "compare_speedup_vs_T.png"), dpi=300)
    print("Đã lưu biểu đồ: compare_speedup_vs_T.png")

def plot_time_bar(df):
    plt.figure(figsize=(10, 6))
    
    n_max = df['n'].max()
    df_plot = df[(df['n'] == n_max) & (df['threads'] == 16)]
    
    sns.barplot(data=df_plot, x='dist', y='compute_s', hue='method')
    
    plt.title(f'Execution Time at 16 Threads (N={n_max})')
    plt.xlabel('Data Distribution')
    plt.ylabel('Execution Time (seconds)')
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "compare_time_bar.png"), dpi=300)
    print("Đã lưu biểu đồ: compare_time_bar.png")

if __name__ == "__main__":
    sns.set_theme(style="whitegrid")
    df = load_data()
    plot_speedup(df)
    plot_time_bar(df)