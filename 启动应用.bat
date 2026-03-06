@echo off
echo ========================================
echo   核磁共振 T₂ 谱分析工具 - 启动脚本
echo ========================================
echo.

REM 检查虚拟环境是否存在
if not exist ".venv\Scripts\activate.bat" (
    echo [错误] 虚拟环境不存在，正在创建...
    python -m venv .venv
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败，请检查 Python 是否已安装
        pause
        exit /b 1
    )
    echo [成功] 虚拟环境创建完成
)

REM 激活虚拟环境
echo [信息] 正在激活虚拟环境...
call .venv\Scripts\activate.bat

REM 检查依赖是否已安装
echo [信息] 检查依赖包...
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo [信息] 正在安装依赖包...
    pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    if errorlevel 1 (
        echo [错误] 安装依赖包失败
        pause
        exit /b 1
    )
    echo [成功] 依赖包安装完成
)

REM 启动应用
echo.
echo [信息] 正在启动应用...
echo [提示] 应用将在浏览器中自动打开
echo [提示] 按 Ctrl+C 停止应用
echo.
streamlit run nmr_t2_analyzer.py

pause