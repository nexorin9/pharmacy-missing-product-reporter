@echo off
REM 药房寻药启事生成器 - 演示脚本 (Windows)
REM 运行完整流程：加载数据 -> 分析差异 -> 生成寻药启事 -> 输出报告

setlocal enabledelayedexpansion

echo ==============================================
echo 药房寻药启事生成器 - 演示流程
echo ==============================================
echo.

cd /d "%~dp0"

REM 设置 Python 命令
set PYTHON_CMD=python

REM 检查 Python 是否可用
%PYTHON_CMD% --version >nul 2>&1
if errorlevel 1 (
    set PYTHON_CMD=py
)

%PYTHON_CMD% --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请安装 Python 3.8 或更高版本
    exit /b 1
)

REM 检查依赖
echo [1/4] 检查依赖...
%PYTHON_CMD% -c "import pandas, openpyxl" 2>nul
if errorlevel 1 (
    echo 错误: 缺少必要依赖，请运行: pip install -r requirements.txt
    exit /b 1
)
echo 依赖检查通过
echo.

REM 创建演示输出目录
set DEMO_OUTPUT=%~dp0output_demo
if not exist "%DEMO_OUTPUT%" mkdir "%DEMO_OUTPUT%"

REM 运行干运行模式演示（不调用 LLM API）
echo [2/4] 运行干运行模式演示...
echo ----------------------------------------------
%PYTHON_CMD% "%~dp0cli.py" ^
    --stock "%~dp0data\sample_stock.csv" ^
    --check "%~dp0data\sample_check.csv" ^
    --output-dir "%DEMO_OUTPUT%" ^
    --style news ^
    --dry-run ^
    --format both ^
    --verbose

echo.
echo ----------------------------------------------

REM 运行社交风格演示
echo.
echo [3/4] 运行社交风格演示...
echo ----------------------------------------------
%PYTHON_CMD% "%~dp0cli.py" ^
    --stock "%~dp0data\sample_stock.csv" ^
    --check "%~dp0data\sample_check.csv" ^
    --output-dir "%DEMO_OUTPUT%" ^
    --style social ^
    --dry-run ^
    --format both

echo.
echo ----------------------------------------------

REM 运行传统风格演示
echo.
echo [4/4] 运行传统风格演示...
echo ----------------------------------------------
%PYTHON_CMD% "%~dp0cli.py" ^
    --stock "%~dp0data\sample_stock.csv" ^
    --check "%~dp0data\sample_check.csv" ^
    --output-dir "%DEMO_OUTPUT%" ^
    --style classic ^
    --dry-run ^
    --format both

echo.
echo ----------------------------------------------

REM 显示输出结果
echo.
echo ==============================================
echo 演示完成！输出文件位于: %DEMO_OUTPUT%
echo ==============================================
echo.

REM 列出生成的文件
dir /b "%DEMO_OUTPUT%\*.md" >nul 2>&1
if not errorlevel 1 (
    echo 生成的 Markdown 报告:
    dir /b /o:n "%DEMO_OUTPUT%\*.md"
    echo.
)

dir /b "%DEMO_OUTPUT%\*.html" >nul 2>&1
if not errorlevel 1 (
    echo 生成的 HTML 报告:
    dir /b /o:n "%DEMO_OUTPUT%\*.html"
    echo.
)

echo 提示: 使用 --api-key 参数可调用真实 LLM API 生成更生动的寻药启事
echo       或设置环境变量 ANTHROPIC_API_KEY
echo.

endlocal
