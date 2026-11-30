@echo off
setlocal enabledelayedexpansion

echo =======================================================
echo          HE THONG BIEN DICH DU AN OPENMP (NHOM 17)
echo =======================================================

:: 1. Kiem tra trinh bien dich GCC
where gcc >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Khong tim thay trinh bien dich GCC trong PATH!
    echo Vui long kiem tra lai bien moi truong hoac cai dat MinGW-w64.
    exit /b 1
)

:: 2. Tao thu muc bin neu chua ton tai
if not exist bin (
    echo [INFO] Dang tao thu muc bin...
    mkdir bin
)

echo [GCC VERSION]
gcc --version | findstr /i "gcc"
echo -------------------------------------------------------

:: 3. Bien dich Bai chung A1 (Tich vo huong)
echo [1/2] Dang bien dich Bai chung A1 (bin\a1.exe)...
gcc -O3 -fopenmp -Wall ^
    src/a1_dot_product/main_a1.c ^
    src/a1_dot_product/dot_seq.c ^
    src/a1_dot_product/dot_omp.c ^
    -o bin/a1.exe

if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Bien dich Bai A1 that bai!
    exit /b %ERRORLEVEL%
)
echo      -^> Thanh cong: bin\a1.exe

:: 4. Bien dich Chu de 4 (Histogram)
echo [2/2] Dang bien dich Chu de 4 Histogram (bin\hist.exe)...

:: Kiem tra neu cac file that da duoc nop thi dung, chua co thi dung hist_stubs.c
set HIST_ATOMIC=src/histogram/hist_atomic.c
set HIST_REDUC=src/histogram/hist_reduction.c
set HIST_PARALLEL_SRC=src/histogram/hist_stubs.c

if exist "!HIST_ATOMIC!" if exist "!HIST_REDUC!" (
    echo      [INFO] Phat hien day du hist_atomic.c va hist_reduction.c. Dang lien ket ban that...
    set HIST_PARALLEL_SRC=!HIST_ATOMIC! !HIST_REDUC!
) else (
    echo      [INFO] Dang su dung hist_stubs.c lam ham gia lap lien ket...
)

gcc -O3 -fopenmp -Wall ^
    src/histogram/main_hist.c ^
    src/histogram/hist_seq.c ^
    !HIST_PARALLEL_SRC! ^
    src/common/data_gen.c ^
    -o bin/hist.exe

if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Bien dich Histogram that bai!
    exit /b %ERRORLEVEL%
)
echo      -^> Thanh cong: bin\hist.exe

echo =======================================================
echo          BIEN DICH TOAN BO HOAN TAT VA SAN SANG!
echo =======================================================