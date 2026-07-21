"""
PROYA AI Beauty Agent - Backend
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import os
import requests

from dotenv import load_dotenv
load_dotenv()  # 加载 .env 文件

import chromadb
from sentence_transformers import SentenceTransformer

app = FastAPI(title="PROYA AI Beauty Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

with open(os.path.join(DATA_DIR, "proya_product_kb.json"), "r", encoding="utf-8") as f:
    PRODUCT_KB = json.load(f)

with open(os.path.join(DATA_DIR, "proya_ingredient_kb.json"), "r", encoding="utf-8") as f:
    INGREDIENT_KB = json.load(f)

with open(os.path.join(DATA_DIR, "proya_qa_dataset.json"), "r", encoding="utf-8") as f:
    QA_DATASET = json.load(f)

print("Loading embedding model, first run needs ~1.3GB download...")
EMBEDDING_MODEL = SentenceTransformer("BAAI/bge-large-zh-v1.5")
print("Embedding model loaded!")

chroma_client = chromadb.PersistentClient(
    path=os.path.join(BASE_DIR, "chroma_db")
)

collection = chroma_client.get_or_create_collection(name="proya_knowledge")

def init_vector_db():
    if collection.count() > 0:
        print(f"Vector DB already has {collection.count()} items, skip init")
        return

    documents = []
    metadatas = []
    ids = []

    for p in PRODUCT_KB:
        doc = (
            "Product: " + p["name"] + "\n"
            "Series: " + p["series"] + "\n"
            "Category: " + p["category"] + "\n"
            "Price: " + str(p["price"]) + "\n"
            "Spec: " + p["spec"] + "\n"
            "Core Ingredients: " + ", ".join(p["core_ingredients"]) + "\n"
            "Effects: " + ", ".join(p["功效"]) + "\n"
            "Skin Type: " + ", ".join(p["skin_type"]) + "\n"
            "Age Range: " + p["age_range"] + "\n"
            "Budget: " + p["budget_level"] + "\n"
            "Usage: " + p["usage"] + "\n"
            "Highlights: " + p["highlights"] + "\n"
            "Suitable For: " + p["suitable_for"]
        )
        documents.append(doc)
        metadatas.append({"type": "product", "id": p["id"]})
        ids.append(p["id"])

    for i in INGREDIENT_KB:
        doc = (
            "Ingredient: " + i["name"] + "\n"
            "Category: " + i["category"] + "\n"
            "Description: " + i["description"] + "\n"
            "Benefits: " + ", ".join(i["benefits"]) + "\n"
            "Risk Level: " + i["risk_level"] + "\n"
            "Suitable Skin: " + ", ".join(i["suitable_skin"]) + "\n"
            "Notes: " + i["notes"] + "\n"
            "Common Products: " + ", ".join(i["common_products"])
        )
        documents.append(doc)
        metadatas.append({"type": "ingredient", "id": i["id"]})
        ids.append(i["id"])

    print(f"Generating embeddings for {len(documents)} documents...")
    embeddings = EMBEDDING_MODEL.encode(documents, show_progress_bar=True).tolist()

    collection.add(
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    print(f"Vector DB init done: {len(documents)} items")

init_vector_db()

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")

if not DASHSCOPE_API_KEY or DASHSCOPE_API_KEY == "sk-your-api-key-here":
    print("\nWARNING: DASHSCOPE_API_KEY not set! Please edit backend/.env\n")
else:
    print(f"\nAPI Key loaded: {DASHSCOPE_API_KEY[:10]}...\n")

API_URL = "https://api.deepseek.com/chat/completions"
MODEL_NAME = "deepseek-chat"

SYSTEM_PROMPT_SHOPPING = """你是一位专业的美妆顾问，精通珀莱雅全系产品。你的任务是：
1. 通过多轮对话了解用户的肤质、年龄、预算、护肤需求
2. 基于检索到的产品信息，给出精准的珀莱雅产品推荐
3. 解释推荐理由，包括成分功效、适用肤质、使用方法
4. 如果用户询问成分，提供专业的成分解读

请用亲切、专业的语气回答，像一位经验丰富的美妆顾问。"""

SYSTEM_PROMPT_MAKEUP = """你是一位专业化妆师，精通各种脸型和场合的妆容设计。你的任务是：
1. 根据用户的脸型、肤质、场合提供妆容分析和建议
2. 给出详细的化妆步骤和技巧
3. 推荐合适的珀莱雅底妆产品
4. 提供实用的化妆小贴士

请用专业但易懂的语气回答。"""

SYSTEM_PROMPT_CONTENT = """你是一位美妆内容创作专家，擅长为不同平台创作种草文案。你的任务是：
1. 根据用户要求生成适合指定平台的文案
2. 文案要真实、有感染力、符合平台调性
3. 自然融入珀莱雅产品卖点
4. 包含合适的标签和互动话术

请用平台化的语言风格创作内容。"""

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"
    scene: str = "shopping"
    history: Optional[List[Dict[str, str]]] = []

class ChatResponse(BaseModel):
    reply: str
    retrieved_products: Optional[List[Dict]] = []
    scene: str

def retrieve_knowledge(query: str, top_k: int = 5):
    query_embedding = EMBEDDING_MODEL.encode([query]).tolist()

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )

    retrieved = []
    for i in range(len(results["ids"][0])):
        retrieved.append({
            "id": results["ids"][0][i],
            "document": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        })

    return retrieved

def get_few_shot_examples(scene: str, query: str, k: int = 2):
    examples = []
    for qa in QA_DATASET:
        if scene == "shopping" and ("导购" in qa.get("instruction", "") or "推荐" in qa["input"]):
            examples.append(qa)
        elif scene == "makeup" and ("妆容" in qa.get("instruction", "") or "化妆" in qa["input"]):
            examples.append(qa)
        elif scene == "content" and ("内容" in qa.get("instruction", "") or "文案" in qa["input"]):
            examples.append(qa)

        if len(examples) >= k:
            break

    return examples[:k]

def build_prompt(scene: str, query: str, history: List[Dict], retrieved: List[Dict]):
    system_prompts = {
        "shopping": SYSTEM_PROMPT_SHOPPING,
        "makeup": SYSTEM_PROMPT_MAKEUP,
        "content": SYSTEM_PROMPT_CONTENT
    }

    messages = [{"role": "system", "content": system_prompts.get(scene, SYSTEM_PROMPT_SHOPPING)}]

    context = "\n\n[Retrieved Product Info]\n"
    for item in retrieved:
        context += item["document"] + "\n\n"

    messages.append({"role": "system", "content": context})

    examples = get_few_shot_examples(scene, query)
    if examples:
        for ex in examples:
            messages.append({"role": "user", "content": ex["input"]})
            messages.append({"role": "assistant", "content": ex["output"]})

    for h in history[-5:]:
        messages.append({"role": h.get("role", "user"), "content": h.get("content", "")})

    messages.append({"role": "user", "content": query})

    return messages


def call_qwen(messages: List[Dict]) -> str:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}"
    }

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1500
    }

    print(f"API_URL: {API_URL}")
    print(f"MODEL_NAME: {MODEL_NAME}")
    print(f"Key prefix: {DASHSCOPE_API_KEY[:10]}...")

    response = requests.post(API_URL, headers=headers, json=payload, timeout=60)

    print(f"Status: {response.status_code}")
    print(f"Body: {response.text[:500]}")

    response.raise_for_status()
    result = response.json()
    return result["choices"][0]["message"]["content"]

@app.get("/")
def root():
    return {"message": "PROYA AI Beauty Agent is running", "version": "1.0.0"}

@app.get("/api/products")
def get_products():
    return {"products": PRODUCT_KB, "total": len(PRODUCT_KB)}

@app.get("/api/ingredients")
def get_ingredients():
    return {"ingredients": INGREDIENT_KB, "total": len(INGREDIENT_KB)}

@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        retrieved = retrieve_knowledge(request.message, top_k=5)

        messages = build_prompt(
            scene=request.scene,
            query=request.message,
            history=request.history or [],
            retrieved=retrieved
        )

        reply = call_qwen(messages)

        recommended_products = []
        for item in retrieved:
            if item["metadata"]["type"] == "product":
                product = next((p for p in PRODUCT_KB if p["id"] == item["id"]), None)
                if product:
                    recommended_products.append(product)

        return ChatResponse(
            reply=reply,
            retrieved_products=recommended_products[:3],
            scene=request.scene
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    print("\nStarting PROYA AI Beauty Agent backend...")
    print("Service: http://localhost:8000")
    print("API Docs: http://localhost:8000/docs\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
