#!/bin/bash

echo "🚀 启动 PROYA AI Beauty Agent"
echo "================================"

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 请先安装 Python 3.10+"
    exit 1
fi

# 检查 Node
if ! command -v node &> /dev/null; then
    echo "❌ 请先安装 Node.js 18+"
    exit 1
fi

# 启动后端
echo "📦 启动后端服务..."
cd backend
if [ ! -d "venv" ]; then
    echo "  创建虚拟环境..."
    python3 -m venv venv
fi
source venv/bin/activate
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
    echo "⚠️  请复制 .env.example 为 .env 并填入 API Key"
    cp .env.example .env
fi

python app.py &
BACKEND_PID=$!
echo "  ✅ 后端已启动 (PID: $BACKEND_PID)"
cd ..

# 启动前端
echo "🎨 启动前端服务..."
cd frontend
npm install -q
npm run dev &
FRONTEND_PID=$!
echo "  ✅ 前端已启动 (PID: $FRONTEND_PID)"
cd ..

echo ""
echo "================================"
echo "🎉 项目已启动！"
echo "   前端: http://localhost:5173"
echo "   后端: http://localhost:8000"
echo "================================"
echo "按 Ctrl+C 停止所有服务"

wait
