<template>
  <div class="beauty-agent">
    <!-- 顶部导航 -->
    <header class="header">
      <div class="logo">
        <span class="logo-icon">💎</span>
        <span class="logo-text">PROYA AI Beauty Agent</span>
      </div>
      <nav class="nav-tabs">
        <button 
          v-for="tab in tabs" 
          :key="tab.id"
          :class="['tab-btn', { active: currentTab === tab.id }]"
          @click="currentTab = tab.id"
        >
          {{ tab.name }}
        </button>
      </nav>
    </header>

    <!-- 主内容区 -->
    <main class="main-content">
      <!-- 智能导购 -->
      <div v-if="currentTab === 'shopping'" class="tab-panel">
        <div class="chat-container">
          <div class="chat-messages" ref="chatMessages">
            <div v-for="(msg, index) in shoppingMessages" :key="index" 
                 :class="['message', msg.role]">
              <div class="avatar">{{ msg.role === 'user' ? '👤' : '💎' }}</div>
              <div class="message-content">
                <div class="text" v-html="formatMessage(msg.content)"></div>
                <!-- 推荐产品卡片 -->
                <div v-if="msg.products && msg.products.length" class="product-cards">
                  <div v-for="product in msg.products" :key="product.name" class="product-card">
                    <div class="product-name">{{ product.name }}</div>
                    <div class="product-price">¥{{ product.price }}</div>
                    <div class="product-effects">
                      <span v-for="effect in product.effects" :key="effect" class="effect-tag">
                        {{ effect }}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 快捷输入 -->
          <div class="quick-buttons">
            <button v-for="btn in quickButtons" :key="btn" @click="sendQuick(btn)">
              {{ btn }}
            </button>
          </div>

          <!-- 输入框 -->
          <div class="input-area">
            <input 
              v-model="inputMessage" 
              @keyup.enter="sendMessage"
              placeholder="描述您的肤质、需求和预算，例如：我是混油皮，25岁，预算300，想抗初老..."
            />
            <button @click="sendMessage" :disabled="loading">
              {{ loading ? '思考中...' : '发送' }}
            </button>
          </div>
        </div>
      </div>

      <!-- 妆容分析 -->
      <div v-if="currentTab === 'makeup'" class="tab-panel">
        <div class="makeup-analyzer">
          <h2>🎨 妆容风格分析</h2>
          <div class="form-group">
            <label>您的脸型</label>
            <select v-model="makeupForm.faceShape">
              <option v-for="shape in faceShapes" :key="shape" :value="shape">{{ shape }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>肤色类型</label>
            <select v-model="makeupForm.skinTone">
              <option v-for="tone in skinTones" :key="tone" :value="tone">{{ tone }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>场合</label>
            <select v-model="makeupForm.occasion">
              <option v-for="occ in occasions" :key="occ" :value="occ">{{ occ }}</option>
            </select>
          </div>
          <button class="analyze-btn" @click="analyzeMakeup" :disabled="loading">
            {{ loading ? '分析中...' : '生成妆容方案' }}
          </button>

          <div v-if="makeupResult" class="makeup-result">
            <h3>推荐妆容：{{ makeupResult.style }}</h3>
            <div class="makeup-steps">
              <div v-for="(step, i) in makeupResult.steps" :key="i" class="step">
                <div class="step-num">{{ i + 1 }}</div>
                <div class="step-content">{{ step }}</div>
              </div>
            </div>
            <div class="recommended-products">
              <h4>推荐产品</h4>
              <div class="product-list">
                <div v-for="p in makeupResult.products" :key="p.name" class="product-item">
                  {{ p.name }} - ¥{{ p.price }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 内容创作 -->
      <div v-if="currentTab === 'content'" class="tab-panel">
        <div class="content-creator">
          <h2>✍️ 内容创作助手</h2>
          <div class="form-group">
            <label>选择产品</label>
            <select v-model="contentForm.product">
              <option v-for="p in products" :key="p.product_id" :value="p.name">
                {{ p.name }}
              </option>
            </select>
          </div>
          <div class="form-group">
            <label>平台</label>
            <select v-model="contentForm.platform">
              <option v-for="p in platforms" :key="p" :value="p">{{ p }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>内容类型</label>
            <select v-model="contentForm.type">
              <option v-for="t in contentTypes" :key="t" :value="t">{{ t }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>风格</label>
            <select v-model="contentForm.style">
              <option v-for="s in contentStyles" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>
          <button class="generate-btn" @click="generateContent" :disabled="loading">
            {{ loading ? '生成中...' : '生成内容' }}
          </button>

          <div v-if="contentResult" class="content-result">
            <div class="content-preview" v-html="formatMessage(contentResult)"></div>
            <button class="copy-btn" @click="copyContent">复制文案</button>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script>
export default {
  name: 'BeautyAgent',
  data() {
    return {
      currentTab: 'shopping',
      tabs: [
        { id: 'shopping', name: '💬 智能导购' },
        { id: 'makeup', name: '🎨 妆容分析' },
        { id: 'content', name: '✍️ 内容创作' }
      ],
      inputMessage: '',
      loading: false,
      shoppingMessages: [
        { 
          role: 'assistant', 
          content: '你好！我是珀莱雅AI美妆顾问💎

我可以帮你：
✨ 根据肤质推荐合适的珀莱雅产品
🧪 解读产品成分和功效
💰 在预算内找到最优选择
🔍 对比竞品，给出专业建议

请告诉我你的肤质、年龄、预算和护肤需求吧！',
          products: []
        }
      ],
      quickButtons: [
        '混油皮抗初老推荐',
        '敏感肌能用A醇吗？',
        '红宝石和双抗怎么选？',
        '300元以内全套护肤'
      ],
      // 妆容分析
      faceShapes: ['圆脸', '方脸', '长脸', '鹅蛋脸', '菱形脸', '心形脸'],
      skinTones: ['冷白皮', '暖黄皮', '中性皮', '小麦色', '橄榄皮'],
      occasions: ['日常通勤', '约会', '面试', '婚礼', '旅行', '熬夜急救'],
      makeupForm: { faceShape: '圆脸', skinTone: '暖黄皮', occasion: '日常通勤' },
      makeupResult: null,
      // 内容创作
      products: [],
      platforms: ['小红书', '抖音', '微博'],
      contentTypes: ['种草笔记', '测评对比', '使用心得', '直播脚本'],
      contentStyles: ['真实分享', '专业测评', '种草安利', '成分党'],
      contentForm: { product: '', platform: '小红书', type: '种草笔记', style: '真实分享' },
      contentResult: '',
      apiBase: 'http://localhost:8000'
    }
  },
  mounted() {
    this.loadProducts()
  },
  methods: {
    async loadProducts() {
      try {
        const res = await fetch(`${this.apiBase}/api/products`)
        this.products = await res.json()
        if (this.products.length > 0) {
          this.contentForm.product = this.products[0].name
        }
      } catch (e) {
        console.error('加载产品失败', e)
      }
    },

    async sendMessage() {
      if (!this.inputMessage.trim() || this.loading) return

      const userMsg = this.inputMessage.trim()
      this.shoppingMessages.push({ role: 'user', content: userMsg, products: [] })
      this.inputMessage = ''
      this.loading = true

      try {
        const res = await fetch(`${this.apiBase}/api/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: userMsg })
        })
        const data = await res.json()
        this.shoppingMessages.push({
          role: 'assistant',
          content: data.reply,
          products: data.recommended_products || []
        })
      } catch (e) {
        this.shoppingMessages.push({
          role: 'assistant',
          content: '抱歉，服务暂时不可用，请稍后再试。',
          products: []
        })
      } finally {
        this.loading = false
        this.$nextTick(() => {
          this.$refs.chatMessages.scrollTop = this.$refs.chatMessages.scrollHeight
        })
      }
    },

    sendQuick(text) {
      this.inputMessage = text
      this.sendMessage()
    },

    async analyzeMakeup() {
      this.loading = true
      const query = `我是${this.makeupForm.faceShape}，${this.makeupForm.skinTone}，想画${this.makeupForm.occasion}的妆容，推荐产品和步骤`
      try {
        const res = await fetch(`${this.apiBase}/api/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: query })
        })
        const data = await res.json()
        this.makeupResult = {
          style: this.makeupForm.occasion + '妆容',
          steps: data.reply.split('\n').filter(s => s.trim()),
          products: data.recommended_products || []
        }
      } catch (e) {
        alert('分析失败，请重试')
      } finally {
        this.loading = false
      }
    },

    async generateContent() {
      this.loading = true
      const query = `帮我写一篇${this.contentForm.product}的${this.contentForm.platform}${this.contentForm.type}，${this.contentForm.style}风格`
      try {
        const res = await fetch(`${this.apiBase}/api/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: query })
        })
        const data = await res.json()
        this.contentResult = data.reply
      } catch (e) {
        alert('生成失败，请重试')
      } finally {
        this.loading = false
      }
    },

    formatMessage(text) {
      return text.replace(/\n/g, '<br>')
                 .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                 .replace(/\*(.*?)\*/g, '<em>$1</em>')
    },

    copyContent() {
      const text = this.contentResult.replace(/<br>/g, '\n').replace(/<[^>]+>/g, '')
      navigator.clipboard.writeText(text).then(() => alert('已复制到剪贴板！'))
    }
  }
}
</script>

<style scoped>
.beauty-agent {
  max-width: 1200px;
  margin: 0 auto;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  color: #1a1a2e;
}

.header {
  background: linear-gradient(135deg, #e94560 0%, #c9184a 100%);
  color: white;
  padding: 20px;
  border-radius: 0 0 20px 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo { display: flex; align-items: center; gap: 10px; font-size: 20px; font-weight: bold; }
.logo-icon { font-size: 28px; }

.nav-tabs { display: flex; gap: 10px; }
.tab-btn {
  background: rgba(255,255,255,0.2);
  border: none;
  color: white;
  padding: 10px 20px;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.3s;
}
.tab-btn:hover, .tab-btn.active { background: white; color: #e94560; }

.main-content { padding: 20px; }

/* 聊天界面 */
.chat-container {
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.08);
  height: 600px;
  display: flex;
  flex-direction: column;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.message.user { flex-direction: row-reverse; }
.message.user .message-content { background: #e94560; color: white; }

.avatar {
  width: 40px; height: 40px;
  border-radius: 50%;
  background: #f0f0f0;
  display: flex; align-items: center; justify-content: center;
  font-size: 20px;
}

.message-content {
  max-width: 70%;
  background: #f8f9fa;
  padding: 14px 18px;
  border-radius: 18px;
  line-height: 1.6;
}

.product-cards {
  display: flex;
  gap: 10px;
  margin-top: 12px;
  flex-wrap: wrap;
}

.product-card {
  background: white;
  border: 1px solid #eee;
  border-radius: 12px;
  padding: 12px;
  min-width: 150px;
}

.product-name { font-weight: bold; color: #e94560; }
.product-price { color: #666; font-size: 14px; margin: 4px 0; }
.effect-tag {
  background: #ffe4ec;
  color: #c9184a;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
  margin-right: 4px;
}

.quick-buttons {
  display: flex;
  gap: 10px;
  padding: 10px 20px;
  border-top: 1px solid #eee;
  overflow-x: auto;
}

.quick-buttons button {
  background: #f0f0f5;
  border: none;
  padding: 8px 16px;
  border-radius: 20px;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}

.quick-buttons button:hover { background: #e94560; color: white; }

.input-area {
  display: flex;
  gap: 10px;
  padding: 15px 20px;
  border-top: 1px solid #eee;
}

.input-area input {
  flex: 1;
  border: 1px solid #ddd;
  border-radius: 24px;
  padding: 12px 20px;
  font-size: 14px;
  outline: none;
}

.input-area input:focus { border-color: #e94560; }

.input-area button {
  background: #e94560;
  color: white;
  border: none;
  padding: 12px 24px;
  border-radius: 24px;
  cursor: pointer;
  font-weight: bold;
}

.input-area button:disabled { background: #ccc; }

/* 妆容分析 */
.makeup-analyzer, .content-creator {
  background: white;
  border-radius: 16px;
  padding: 30px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.08);
  max-width: 600px;
  margin: 0 auto;
}

.form-group { margin-bottom: 20px; }
.form-group label { display: block; margin-bottom: 8px; font-weight: 600; color: #333; }
.form-group select {
  width: 100%;
  padding: 12px;
  border: 1px solid #ddd;
  border-radius: 10px;
  font-size: 14px;
  outline: none;
}

.analyze-btn, .generate-btn {
  width: 100%;
  background: linear-gradient(135deg, #e94560, #c9184a);
  color: white;
  border: none;
  padding: 14px;
  border-radius: 12px;
  font-size: 16px;
  font-weight: bold;
  cursor: pointer;
  transition: transform 0.2s;
}

.analyze-btn:hover, .generate-btn:hover { transform: translateY(-2px); }
.analyze-btn:disabled, .generate-btn:disabled { background: #ccc; transform: none; }

.makeup-result, .content-result {
  margin-top: 30px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 12px;
}

.makeup-steps { margin-top: 15px; }
.step {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
  align-items: flex-start;
}

.step-num {
  width: 28px; height: 28px;
  background: #e94560;
  color: white;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: bold; font-size: 14px;
  flex-shrink: 0;
}

.step-content { flex: 1; line-height: 1.6; }

.content-preview {
  background: white;
  padding: 20px;
  border-radius: 10px;
  line-height: 1.8;
  white-space: pre-wrap;
}

.copy-btn {
  margin-top: 15px;
  background: #4f46e5;
  color: white;
  border: none;
  padding: 10px 20px;
  border-radius: 8px;
  cursor: pointer;
}
</style>
