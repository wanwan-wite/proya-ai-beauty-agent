@echo off
chcp 65001 >nul
echo.
echo ==========================================
echo    PROYA AI Beauty Agent
echo    珀莱雅智能美妆导购系统
echo ==========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [X] 错误：未检测到 Python
    echo     请先安装 Python 3.10+：
    echo     https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [OK] Python 已安装

REM 检查 Node
node --version >nul 2>&1
if errorlevel 1 (
    echo [X] 错误：未检测到 Node.js
    echo     请先安装 Node.js 18+：
    echo     https://nodejs.org/
    pause
    exit /b 1
)
echo [OK] Node.js 已安装

echo.
echo ==========================================
echo    正在启动后端服务...
echo ==========================================
cd backend

if not exist venv (
    echo [*] 正在创建 Python 虚拟环境...
    python -m venv venv
)

echo [*] 正在激活虚拟环境...
call venv\Scripts\activate.bat

echo [*] 正在安装后端依赖（首次需要几分钟）...
pip install -r requirements.txt

if not exist .env (
    echo [!] 警告：未找到 .env 文件
    echo     已自动复制 .env.example 为 .env
    echo     请用记事本打开 backend/.env 填入你的 API Key
    copy .env.example .env
)

echo [*] 正在启动后端服务...
start "后端服务" cmd /k "python app.py"

cd ..
echo [OK] 后端已启动

echo.
echo ==========================================
echo    正在启动前端服务...
echo ==========================================
cd frontend

echo [*] 正在安装前端依赖（首次需要几分钟）...
npm install

echo [*] 正在启动前端服务...
start "前端服务" cmd /k "npm run dev"

cd ..
echo [OK] 前端已启动

echo.
echo ==========================================
echo    项目启动成功！
echo ==========================================
echo    前端地址: http://localhost:5173
echo    后端地址: http://localhost:8000
echo    API文档:  http://localhost:8000/docs
echo ==========================================
echo.
echo 请打开浏览器访问 http://localhost:5173
echo.
pause
