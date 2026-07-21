# PROYA AI Beauty Agent 💄🤖

> 珀莱雅智能美妆导购与内容生成系统 | 基于DeepSeek + RAG 技术栈

## 🎯 项目简介

本项目是一个面向 C 端消费者的美妆 AI Agent，基于 **Prompt 工程优化**、**RAG 检索增强** 和 **DeepSeek大模型**，实现三大核心场景：

- 💬 **智能导购推荐**：多轮对话 → 精准产品匹配 → 成分解读
- 💋 **妆容分析设计**：肤质诊断 → 妆容教程 → 产品搭配
- ✍️ **内容创作辅助**：小红书/抖音/微博 种草文案一键生成

## 🏗️ 技术架构

```
Vue3 (前端)  <--HTTP-->  FastAPI (后端)  <--API-->  DeepSeek (LLM)
                              |
                        Chroma (向量数据库)
                              |
                    BGE-Large (Embedding 模型)
```

## 📦 项目结构

```
proya-ai-beauty-agent/
├── backend/
│   ├── app.py                 # FastAPI 主服务
│   ├── data/
│   │   ├── proya_product_kb.json      # 产品知识库
│   │   ├── proya_ingredient_kb.json   # 成分知识库
│   │   └── proya_qa_dataset.json      # 微调数据集
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── BeautyAgent.vue    # 主界面
│   │   ├── App.vue
│   │   └── main.js
│   ├── package.json
│   ├── vite.config.js
│   └── index.html
└── README.md
```

## 🚀 快速开始

### 前置要求

- Python 3.10+
- Node.js 18+
- Git

### 1. 获取 API Key

1. 访问 [DeepSeek](https://platform.deepseek.com/)
2. 注册账号 → 创建 API Key
3. 复制 Key 备用

### 2. 配置环境变量

```bash
cd backend
copy .env.example .env
```

用记事本打开 `.env`，把 `sk-your-api-key-here` 换成你的真实 API Key。

### 3. 启动后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
python app.py
```

首次运行会自动下载 BGE-Large 模型（约 1.3GB），请保持网络畅通。

### 4. 启动前端（另开一个 CMD）

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 5. 访问

打开浏览器访问 `http://localhost:5173`

## 📊 数据集说明

| 数据集 | 数量 | 说明 |
|--------|------|------|
| 产品知识库 | 10 条 | 珀莱雅核心产品信息 |
| 成分知识库 | 10 条 | 核心成分功效解读 |
| 问答数据集 | 170 条 | 导购/成分/妆容/内容四大场景 |

## 🔑 核心功能

### RAG 检索增强
- 基于 **Chroma** 向量数据库实现混合检索
- 使用 **BGE-Large** 中文 Embedding 模型
- 检索产品信息 + 成分知识作为 LLM 上下文

### Prompt 工程优化
- 三大场景独立 System Prompt
- Few-shot 示例注入（从数据集中动态匹配）
- 多轮对话历史保留

### 知识库覆盖
- 珀莱雅三大系列：红宝石（抗老）、双抗（抗氧化）、水漾（补水）
- 10 款核心产品 + 10 种明星成分
- 覆盖价格区间 ¥89-¥359

## 📝 使用示例

**智能导购场景：**
> 用户：我25岁，混油皮，预算300，想抗初老
> 
> Agent：推荐珀莱雅红宝石精华 2.0（¥349），含六重胜肽+超分子维A醇...

**妆容分析场景：**
> 用户：圆脸面试妆容怎么画
> 
> Agent：圆脸面试妆重点是拉长脸型、增加立体感...

**内容创作场景：**
> 用户：写一篇小红书种草红宝石精华
> 
> Agent：🌟 25+抗初老必入！珀莱雅红宝石精华真的绝了...

## 🔮 未来优化方向

- [ ] **LoRA 微调**：收集更多领域数据，对 Qwen 进行美妆领域适配
- [ ] **多模态能力**：接入图像识别，支持肤质照片分析
- [ ] **实时数据更新**：自动抓取珀莱雅新品和成分争议信息
- [ ] **用户画像系统**：记录用户偏好，实现个性化推荐

## 📄 License

MIT License
