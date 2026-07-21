<template>
  <div class="beauty-agent">
    <header class="header">
      <div class="logo">
        <span class="logo-icon">💄</span>
        <h1>PROYA AI Beauty Agent</h1>
      </div>
      <div class="scene-tabs">
        <button 
          v-for="scene in scenes" 
          :key="scene.key"
          :class="['tab', { active: currentScene === scene.key }]"
          @click="switchScene(scene.key)"
        >
          {{ scene.label }}
        </button>
      </div>
    </header>

    <div class="main-content">
      <div class="chat-area">
        <div class="messages" ref="messagesContainer">
          <div 
            v-for="(msg, index) in messages" 
            :key="index"
            :class="['message', msg.role]"
          >
            <div class="avatar">
              {{ msg.role === 'user' ? '👤' : '🤖' }}
            </div>
            <div class="bubble">
              <div class="text" v-html="formatMessage(msg.content)"></div>
              <div v-if="msg.products && msg.products.length" class="product-cards">
                <div v-for="p in msg.products" :key="p.id" class="product-card">
                  <div class="product-name">{{ p.name }}</div>
                  <div class="product-info">
                    <span class="price">¥{{ p.price }}</span>
                    <span class="spec">{{ p.spec }}</span>
                  </div>
                  <div class="product-tags">
                    <span v-for="tag in p['功效']" :key="tag" class="tag">{{ tag }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div v-if="loading" class="message assistant loading">
            <div class="avatar">🤖</div>
            <div class="bubble">
              <div class="typing">正在思考中<span class="dots">...</span></div>
            </div>
          </div>
        </div>

        <div class="input-area">
          <textarea 
            v-model="inputMessage" 
            @keydown.enter.prevent="sendMessage"
            placeholder="输入你的问题，例如：我25岁混油皮，想抗初老有什么推荐？"
            rows="2"
          ></textarea>
          <button @click="sendMessage" :disabled="loading || !inputMessage.trim()">
            发送
          </button>
        </div>
      </div>

      <div class="knowledge-panel">
        <h3>📚 知识库</h3>
        <div class="kb-section">
          <h4>热门产品</h4>
          <div class="product-list">
            <div 
              v-for="p in products" 
              :key="p.id" 
              class="product-item"
              @click="quickAsk(p.name)"
            >
              <span class="p-name">{{ p.name }}</span>
              <span class="p-price">¥{{ p.price }}</span>
            </div>
          </div>
        </div>
        <div class="kb-section">
          <h4>热门成分</h4>
          <div class="ingredient-list">
            <span 
              v-for="i in ingredients" 
              :key="i.id"
              class="ingredient-tag"
              @click="quickAsk(i.name + '是什么成分')"
            >
              {{ i.name }}
            </span>
          </div>
        </div>
        <div class="kb-section">
          <h4>快速提问</h4>
          <div class="quick-questions">
            <button 
              v-for="q in quickQuestions[currentScene]" 
              :key="q"
              @click="quickAsk(q)"
            >
              {{ q }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'

const API_BASE = 'http://localhost:8000'

const scenes = [
  { key: 'shopping', label: '💬 智能导购' },
  { key: 'makeup', label: '💋 妆容分析' },
  { key: 'content', label: '✍️ 内容创作' }
]

const currentScene = ref('shopping')
const messages = ref([
  {
    role: 'assistant',
    content: '你好！我是你的珀莱雅AI美妆顾问。告诉我你的肤质、年龄、预算和护肤需求，我帮你推荐最合适的产品！',
    products: []
  }
])
const inputMessage = ref('')
const loading = ref(false)
const messagesContainer = ref(null)

const products = ref([])
const ingredients = ref([])

const quickQuestions = {
  shopping: [
    '25岁混油皮抗初老推荐',
    '敏感肌可用的防晒',
    '红宝石精华和双抗精华怎么选',
    '早C晚A怎么搭配'
  ],
  makeup: [
    '圆脸面试妆容怎么画',
    '油皮夏天怎么定妆',
    '干皮冬天底妆不卡粉技巧',
    '方脸约会妆容建议'
  ],
  content: [
    '写一篇小红书种草红宝石精华',
    '写一篇抖音直播脚本介绍双抗精华',
    '写一篇微博测评对比两款精华',
    '写一篇小红书笔记推荐云朵防晒'
  ]
}

const switchScene = (scene) => {
  currentScene.value = scene
  messages.value = [{
    role: 'assistant',
    content: scene === 'shopping' 
      ? '你好！我是你的珀莱雅AI美妆顾问。告诉我你的肤质、年龄、预算和护肤需求，我帮你推荐最合适的产品！'
      : scene === 'makeup'
      ? '你好！我是你的AI化妆师。告诉我你的脸型、肤质和场合，我帮你设计最适合的妆容！'
      : '你好！我是你的美妆内容创作助手。告诉我你想创作的平台和主题，我帮你生成种草文案！',
    products: []
  }]
}

const sendMessage = async () => {
  if (!inputMessage.value.trim() || loading.value) return

  const userMsg = inputMessage.value.trim()
  inputMessage.value = ''

  messages.value.push({ role: 'user', content: userMsg, products: [] })
  loading.value = true
  scrollToBottom()

  try {
    const history = messages.value.slice(-6, -1).map(m => ({
      role: m.role,
      content: m.content
    }))

    const res = await fetch(API_BASE + '/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: userMsg,
        scene: currentScene.value,
        history: history
      })
    })

    const data = await res.json()

    messages.value.push({
      role: 'assistant',
      content: data.reply,
      products: data.retrieved_products || []
    })
  } catch (err) {
    messages.value.push({
      role: 'assistant',
      content: '抱歉，服务暂时不可用，请检查后端是否已启动（python app.py）',
      products: []
    })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

const quickAsk = (question) => {
  inputMessage.value = question
  sendMessage()
}

const formatMessage = (text) => {
  return text.replace(/\n/g, '<br>').replace(/#([^#]+)#/g, '<span class="hashtag">#$1#</span>')
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const loadKnowledge = async () => {
  try {
    const [pRes, iRes] = await Promise.all([
      fetch(API_BASE + '/api/products').then(r => r.json()),
      fetch(API_BASE + '/api/ingredients').then(r => r.json())
    ])
    products.value = pRes.products
    ingredients.value = iRes.ingredients
  } catch (err) {
    console.error('加载知识库失败:', err)
  }
}

onMounted(() => {
  loadKnowledge()
})
</script>

<style scoped>
.beauty-agent {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: linear-gradient(135deg, #fff0f3 0%, #f8f4ff 100%);
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

.header {
  background: linear-gradient(90deg, #e94560 0%, #c9184a 100%);
  color: white;
  padding: 16px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 12px rgba(233, 69, 96, 0.3);
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  font-size: 28px;
}

.logo h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.scene-tabs {
  display: flex;
  gap: 8px;
}

.tab {
  padding: 8px 20px;
  border: none;
  border-radius: 20px;
  background: rgba(255,255,255,0.2);
  color: white;
  cursor: pointer;
  transition: all 0.3s;
  font-size: 14px;
}

.tab:hover {
  background: rgba(255,255,255,0.35);
}

.tab.active {
  background: white;
  color: #c9184a;
  font-weight: 600;
}

.main-content {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 20px;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.message {
  display: flex;
  gap: 12px;
  max-width: 85%;
}

.message.user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  background: white;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  flex-shrink: 0;
}

.bubble {
  background: white;
  padding: 14px 18px;
  border-radius: 18px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.08);
  line-height: 1.6;
  font-size: 14px;
}

.message.user .bubble {
  background: linear-gradient(135deg, #e94560, #c9184a);
  color: white;
}

.product-cards {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.product-card {
  background: #fff5f7;
  border: 1px solid #ffd1dc;
  border-radius: 12px;
  padding: 12px;
}

.product-name {
  font-weight: 600;
  color: #c9184a;
  margin-bottom: 4px;
}

.product-info {
  display: flex;
  gap: 12px;
  margin-bottom: 6px;
}

.price {
  color: #e94560;
  font-weight: 700;
  font-size: 16px;
}

.spec {
  color: #888;
  font-size: 12px;
}

.product-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.tag {
  background: #e94560;
  color: white;
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 11px;
}

.input-area {
  display: flex;
  gap: 12px;
  padding: 16px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 -2px 12px rgba(0,0,0,0.05);
  margin-top: 12px;
}

.input-area textarea {
  flex: 1;
  border: 1px solid #e0e0e0;
  border-radius: 12px;
  padding: 12px 16px;
  resize: none;
  font-size: 14px;
  outline: none;
  transition: border-color 0.3s;
}

.input-area textarea:focus {
  border-color: #e94560;
}

.input-area button {
  padding: 12px 28px;
  background: linear-gradient(135deg, #e94560, #c9184a);
  color: white;
  border: none;
  border-radius: 12px;
  cursor: pointer;
  font-weight: 600;
  transition: all 0.3s;
}

.input-area button:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(233, 69, 96, 0.4);
}

.input-area button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.knowledge-panel {
  width: 280px;
  background: white;
  border-left: 1px solid #f0f0f0;
  padding: 20px;
  overflow-y: auto;
}

.knowledge-panel h3 {
  margin: 0 0 16px 0;
  color: #c9184a;
  font-size: 16px;
}

.kb-section {
  margin-bottom: 20px;
}

.kb-section h4 {
  margin: 0 0 10px 0;
  color: #666;
  font-size: 13px;
  font-weight: 500;
}

.product-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.product-item {
  display: flex;
  justify-content: space-between;
  padding: 10px;
  background: #fafafa;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 13px;
}

.product-item:hover {
  background: #fff0f3;
}

.p-name {
  color: #333;
  font-weight: 500;
}

.p-price {
  color: #e94560;
  font-weight: 600;
}

.ingredient-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.ingredient-tag {
  background: #f0f4ff;
  color: #4f46e5;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.ingredient-tag:hover {
  background: #4f46e5;
  color: white;
}

.quick-questions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quick-questions button {
  text-align: left;
  padding: 10px 14px;
  background: #fafafa;
  border: 1px solid #eee;
  border-radius: 10px;
  cursor: pointer;
  font-size: 13px;
  color: #555;
  transition: all 0.2s;
}

.quick-questions button:hover {
  background: #fff0f3;
  border-color: #e94560;
  color: #c9184a;
}

.typing {
  color: #888;
  font-style: italic;
}

.dots {
  animation: blink 1.5s infinite;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

.hashtag {
  color: #e94560;
  font-weight: 500;
}

@media (max-width: 768px) {
  .knowledge-panel {
    display: none;
  }
  .header h1 {
    font-size: 16px;
  }
}
</style>
