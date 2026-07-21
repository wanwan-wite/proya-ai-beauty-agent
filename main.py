"""
PROYA AI Beauty Agent - 后端主服务
技术栈: FastAPI + LangChain + Chroma + Qwen
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import json
import os

from langchain_chroma import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

app = FastAPI(title="PROYA AI Beauty Agent", version="1.0.0")

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 数据模型 ====================
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"
    context: Optional[Dict] = {}

class ChatResponse(BaseModel):
    reply: str
    recommended_products: Optional[List[Dict]] = []
    category: Optional[str] = "general"

class ProductQuery(BaseModel):
    skin_type: Optional[str] = None
    age_range: Optional[str] = None
    budget: Optional[int] = None
    concern: Optional[str] = None

# ==================== 知识库初始化 ====================
class KnowledgeBase:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name="BAAI/bge-large-zh-v1.5"  # 中文语义理解最佳
        )
        self.vector_store = None
        self.products = []
        self.ingredients = []
        self.load_data()
        self.build_vector_store()

    def load_data(self):
        """加载产品数据和成分数据"""
        with open("data/products.json", "r", encoding="utf-8") as f:
            self.products = json.load(f)
        with open("data/ingredients.json", "r", encoding="utf-8") as f:
            self.ingredients = json.load(f)

    def build_vector_store(self):
        """构建Chroma向量库"""
        documents = []

        # 产品文档
        for product in self.products:
            doc = Document(
                page_content=f"""
                产品名称：{product['name']}
                系列：{product['series']}
                类别：{product['category']}
                价格：¥{product['price']}
                核心成分：{'、'.join(product['core_ingredients'])}
                主要功效：{'、'.join(product['key_effects'])}
                适用肤质：{'、'.join(product['suitable_skin'])}
                注意事项：{'、'.join(product['cautions'])}
                使用建议：{product['usage']}
                质地描述：{product['texture']}
                最佳人群：{product['best_for']}
                竞品对比：{'、'.join(product['competitors'])}
                """,
                metadata={
                    "type": "product",
                    "product_id": product["product_id"],
                    "name": product["name"],
                    "price": product["price"],
                    "series": product["series"]
                }
            )
            documents.append(doc)

        # 成分文档
        for ingredient in self.ingredients:
            doc = Document(
                page_content=f"""
                成分名称：{ingredient['name']}
                分类：{ingredient['category']}
                功效：{ingredient['function']}
                安全等级：{ingredient['safety_level']}
                浓度范围：{ingredient['concentration_range']}
                适用肤质：{'、'.join(ingredient['suitable_skin'])}
                注意事项：{'、'.join(ingredient['cautions'])}
                常见产品：{'、'.join(ingredient['common_products'])}
                相关成分：{'、'.join(ingredient['related_ingredients'])}
                详细说明：{ingredient['description']}
                """,
                metadata={
                    "type": "ingredient",
                    "ingredient_id": ingredient["ingredient_id"],
                    "name": ingredient["name"]
                }
            )
            documents.append(doc)

        # 初始化Chroma（持久化存储）
        self.vector_store = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory="./chroma_db"
        )
        print(f"✅ 知识库构建完成：{len(documents)} 条文档")

    def search(self, query: str, filter_type: Optional[str] = None, k: int = 5):
        """混合检索：语义搜索 + 关键词过滤"""
        if filter_type:
            results = self.vector_store.similarity_search(
                query, k=k,
                filter={"type": filter_type}
            )
        else:
            results = self.vector_store.similarity_search(query, k=k)
        return results

    def get_product_by_name(self, name: str):
        """精确匹配产品"""
        for p in self.products:
            if name in p["name"] or p["name"] in name:
                return p
        return None

# 全局知识库实例
kb = KnowledgeBase()

# ==================== Prompt 模板 ====================
# 导购推荐 Prompt
SHOPPING_PROMPT = """你是一位专业的美妆顾问，精通珀莱雅全系列产品。请根据用户的问题和检索到的产品信息，给出专业、详细的推荐。

## 检索到的相关产品信息：
{context}

## 用户问题：
{question}

## 回答要求：
1. 先分析用户的肤质、需求和预算
2. 推荐1-3款最匹配的产品，说明推荐理由
3. 给出具体的使用建议
4. 语气亲切专业，像闺蜜推荐好物
5. 如果涉及成分，简要解释成分功效

请用中文回答："""

# 妆容分析 Prompt
MAKEUP_PROMPT = """你是一位资深美妆造型师，擅长根据肤质、脸型和场合设计妆容。请根据用户问题给出专业建议。

## 参考信息：
{context}

## 用户问题：
{question}

## 回答要求：
1. 分析用户的肤质/脸型特征
2. 推荐适合的妆容风格
3. 给出分步骤的化妆教程
4. 推荐搭配的珀莱雅产品
5. 分享实用小技巧

请用中文回答："""

# 内容创作 Prompt
CONTENT_PROMPT = """你是一位资深美妆内容创作者，擅长写种草文案和直播脚本。请根据用户要求生成高质量内容。

## 参考产品信息：
{context}

## 用户要求：
{question}

## 生成要求：
1. 如果是小红书笔记：标题吸睛、emoji丰富、结构清晰、带话题标签
2. 如果是直播脚本：包含开场、产品介绍、卖点、促单话术
3. 突出产品核心卖点和成分优势
4. 语言风格符合平台调性
5. 真实可信，不夸大宣传

请用中文回答："""

# 意图识别 Prompt
INTENT_PROMPT = """分析用户问题的意图，从以下类别中选择最匹配的一个：
- shopping：导购推荐、产品咨询、成分解读
- makeup：妆容分析、化妆教程、底妆选择
- content：种草文案、直播脚本、内容创作
- general：其他一般性问题

用户问题：{question}

请只返回类别名称（shopping/makeup/content/general）："""

# ==================== 核心服务 ====================
class BeautyAgent:
    def __init__(self):
        self.kb = kb
        # 这里接入Qwen模型（本地部署或API调用）
        # self.llm = QwenLLM(model_path="Qwen/Qwen2.5-7B-Instruct")

    def classify_intent(self, message: str) -> str:
        """意图识别"""
        # 简化版：关键词匹配 + 语义理解
        message_lower = message.lower()
        if any(kw in message_lower for kw in ["推荐", "买", "适合", "怎么选", "成分", "价格", "对比"]):
            return "shopping"
        elif any(kw in message_lower for kw in ["妆容", "化妆", "底妆", "眼影", "口红", "脸型", "肤质"]):
            return "makeup"
        elif any(kw in message_lower for kw in ["文案", "笔记", "脚本", "直播", "种草", "小红书", "抖音"]):
            return "content"
        return "general"

    def chat(self, message: str, context: Dict = {}) -> ChatResponse:
        """主对话接口"""
        intent = self.classify_intent(message)

        # 根据意图检索相关知识
        if intent == "shopping":
            results = self.kb.search(message, k=5)
            prompt = SHOPPING_PROMPT
        elif intent == "makeup":
            results = self.kb.search(message, k=3)
            prompt = MAKEUP_PROMPT
        elif intent == "content":
            results = self.kb.search(message, filter_type="product", k=3)
            prompt = CONTENT_PROMPT
        else:
            results = self.kb.search(message, k=3)
            prompt = SHOPPING_PROMPT

        # 构建上下文
        context_str = "\n\n".join([r.page_content for r in results])

        # 调用LLM生成回答（这里用占位符，实际接入Qwen）
        # response = self.llm.generate(prompt.format(context=context_str, question=message))

        # 简化版：返回检索结果摘要（实际项目中替换为LLM调用）
        reply = self._generate_reply(intent, message, results)

        # 提取推荐产品
        recommended = []
        for r in results:
            if r.metadata.get("type") == "product":
                product = self.kb.get_product_by_name(r.metadata.get("name", ""))
                if product:
                    recommended.append({
                        "name": product["name"],
                        "price": product["price"],
                        "series": product["series"],
                        "effects": product["key_effects"][:2]
                    })

        return ChatResponse(
            reply=reply,
            recommended_products=recommended[:3],
            category=intent
        )

    def _generate_reply(self, intent: str, message: str, results: List) -> str:
        """简化版回复生成（实际项目中使用LLM）"""
        if intent == "shopping":
            return f"【导购推荐】根据您的需求，我为您检索到以下产品信息：\n\n" + "\n---\n".join([r.page_content[:200] for r in results[:3]])
        elif intent == "makeup":
            return f"【妆容分析】针对您的妆容需求，建议如下：\n\n" + "\n---\n".join([r.page_content[:200] for r in results[:3]])
        elif intent == "content":
            return f"【内容创作】为您生成以下内容素材：\n\n" + "\n---\n".join([r.page_content[:200] for r in results[:3]])
        return "您好！我是珀莱雅AI美妆顾问，请问有什么可以帮您的？"

agent = BeautyAgent()

# ==================== API 路由 ====================
@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """主对话接口"""
    try:
        response = agent.chat(request.message, request.context)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/recommend")
async def recommend(query: ProductQuery):
    """产品推荐接口"""
    # 构建检索查询
    search_query = f""
    if query.skin_type:
        search_query += f"{query.skin_type} "
    if query.concern:
        search_query += f"{query.concern} "
    if query.budget:
        search_query += f"预算{query.budget}元"

    results = kb.search(search_query, filter_type="product", k=5)

    products = []
    for r in results:
        if r.metadata.get("type") == "product":
            p = kb.get_product_by_name(r.metadata.get("name", ""))
            if p and (not query.budget or p["price"] <= query.budget):
                products.append(p)

    return {"products": products[:5]}

@app.get("/api/products")
async def get_products(series: Optional[str] = None):
    """获取产品列表"""
    if series:
        return [p for p in kb.products if p["series"] == series]
    return kb.products

@app.get("/api/ingredients")
async def get_ingredients(category: Optional[str] = None):
    """获取成分列表"""
    if category:
        return [i for i in kb.ingredients if i["category"] == category]
    return kb.ingredients

@app.get("/api/ingredient/{name}")
async def get_ingredient_detail(name: str):
    """获取成分详情"""
    for i in kb.ingredients:
        if i["name"] == name:
            return i
    raise HTTPException(status_code=404, detail="成分未找到")

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "products_loaded": len(kb.products), "ingredients_loaded": len(kb.ingredients)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
