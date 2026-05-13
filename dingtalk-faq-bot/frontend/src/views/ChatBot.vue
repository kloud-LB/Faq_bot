<template>
  <div class="chat-page">
    <van-nav-bar title="智能问答" fixed left-arrow @click-left="$router.back()" />

    <div class="category-bar">
      <van-dropdown-menu v-if="categoryOptions.length > 0">
        <van-dropdown-item
          v-model="categoryId"
          :options="categoryOptions"
          @change="onCategoryChange"
        />
      </van-dropdown-menu>
      <div v-else class="no-category">暂无可用产品线</div>
    </div>

    <div class="messages-container" ref="messagesRef">
      <div v-if="messages.length === 0 && !loading" class="welcome">
        <div class="welcome-icon">
          <van-icon name="chat-o" size="48" color="#c8c9cc" />
        </div>
        <div class="welcome-text">
          欢迎使用智能问答助手<br />
          请先选择产品线，然后发送您的问题
        </div>
      </div>

      <div v-for="msg in messages" :key="msg.id" class="msg-wrapper">
        <div :class="['msg-bubble', msg.type === 'user' ? 'msg-user' : 'msg-bot']">
          <div class="msg-avatar">
            <van-icon v-if="msg.type === 'user'" name="user-o" size="18" />
            <van-icon v-else name="service-o" size="18" />
          </div>
          <div class="msg-body">
            <div class="msg-text" v-html="msg.text"></div>
            <div v-if="msg.statusMessage" class="msg-status">{{ msg.statusMessage }}</div>
            <div
              v-if="msg.type === 'bot' && msg.conversationId && !msg.feedback"
              class="msg-feedback"
            >
              <span class="feedback-label">此回答有帮助吗？</span>
              <van-button
                size="small"
                type="default"
                @click="sendFeedback(msg, 'helpful')"
              >有帮助</van-button>
              <van-button
                size="small"
                type="default"
                @click="sendFeedback(msg, 'unhelpful')"
              >无帮助</van-button>
            </div>
            <div v-if="msg.feedback" class="msg-feedback-done">
              {{ msg.feedback === 'helpful' ? '感谢您的反馈！' : '感谢反馈，我们会尽快优化。' }}
            </div>
          </div>
        </div>
      </div>

      <div v-if="loading" class="msg-loading">
        <van-loading size="20" color="#1989fa" />
        <span>思考中...</span>
      </div>
    </div>

    <div class="input-bar">
      <van-field
        v-model="inputText"
        placeholder="请输入您的问题..."
        :disabled="loading || categoryId === 0"
        @keypress.enter="sendMessage"
        class="input-field"
      />
      <van-button
        type="primary"
        size="small"
        :loading="loading"
        :disabled="!inputText.trim() || categoryId === 0"
        @click="sendMessage"
        class="send-btn"
      >发送</van-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from "vue";
import { showToast } from "vant";
import {
  getChatSession,
  setChatCategory,
  sendChatMessage,
  submitChatFeedback,
} from "../api";

let msgIdCounter = 0;

const inputText = ref("");
const messages = ref([]);
const loading = ref(false);
const categoryId = ref(0);
const categoryOptions = ref([]);
const categoryName = ref("");
const messagesRef = ref(null);

// ── Lifecycle ───────────────────────────────────────────

onMounted(async () => {
  try {
    const res = await getChatSession();
    const data = res.data;
    categoryOptions.value = data.categories.map((c) => ({
      text: c.name,
      value: c.id,
    }));
    if (data.category_id) {
      categoryId.value = data.category_id;
      categoryName.value = data.category_name;
    }
  } catch (e) {}
});

// ── Category ────────────────────────────────────────────

async function onCategoryChange(value) {
  if (!value) return;
  try {
    const res = await setChatCategory(value);
    categoryName.value = res.data.category_name;
    addBotMessage(`已选择【${res.data.category_name}】产品线，请直接发送您的问题。`);
  } catch (e) {
    showToast("切换产品线失败");
  }
}

// ── Send message ────────────────────────────────────────

async function sendMessage() {
  const text = inputText.value.trim();
  if (!text || loading.value) return;
  if (categoryId.value === 0) {
    showToast("请先选择产品线");
    return;
  }

  addUserMessage(text);
  inputText.value = "";
  loading.value = true;
  await scrollToBottom();

  try {
    const res = await sendChatMessage(text);
    const data = res.data;
    const msg = {
      id: ++msgIdCounter,
      type: "bot",
      text: data.answer || data.status_message,
      status: data.status,
      statusMessage: data.status_message,
      conversationId: data.conversation_id || null,
      feedback: null,
      mode: data.mode || null,
    };
    messages.value.push(msg);
  } catch (e) {
    const detail = e?.response?.data?.detail || "请求失败，请重试。";
    addBotMessage(detail);
  } finally {
    loading.value = false;
    await scrollToBottom();
  }
}

// ── Feedback ────────────────────────────────────────────

async function sendFeedback(msg, feedback) {
  if (!msg.conversationId || msg.feedback) return;
  try {
    await submitChatFeedback(msg.conversationId, feedback);
    msg.feedback = feedback;
  } catch (e) {
    const detail = e?.response?.data?.detail || "反馈提交失败";
    showToast(detail);
  }
}

// ── Helpers ─────────────────────────────────────────────

function addUserMessage(text) {
  messages.value.push({
    id: ++msgIdCounter,
    type: "user",
    text: text,
    status: "",
    statusMessage: "",
    conversationId: null,
    feedback: null,
    mode: null,
  });
}

function addBotMessage(text) {
  messages.value.push({
    id: ++msgIdCounter,
    type: "bot",
    text: text,
    status: "",
    statusMessage: "",
    conversationId: null,
    feedback: null,
    mode: null,
  });
}

async function scrollToBottom() {
  await nextTick();
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight;
  }
}
</script>

<style scoped>
.chat-page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #f7f8fa;
}

.category-bar {
  position: sticky;
  top: 46px;
  z-index: 10;
  background: #fff;
}

.no-category {
  text-align: center;
  padding: 12px;
  color: #999;
  font-size: 13px;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  padding-bottom: 16px;
}

.welcome {
  text-align: center;
  padding-top: 80px;
}

.welcome-icon {
  margin-bottom: 16px;
}

.welcome-text {
  font-size: 14px;
  color: #999;
  line-height: 1.8;
}

.msg-wrapper {
  margin-bottom: 12px;
}

.msg-bubble {
  display: flex;
  gap: 8px;
  max-width: 90%;
}

.msg-user {
  margin-left: auto;
  flex-direction: row-reverse;
}

.msg-bot {
  margin-right: auto;
}

.msg-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #e8e8e8;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.msg-user .msg-avatar {
  background: #1989fa;
  color: #fff;
}

.msg-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.msg-text {
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.6;
  word-break: break-word;
}

.msg-user .msg-text {
  background: #1989fa;
  color: #fff;
  border-top-right-radius: 4px;
}

.msg-bot .msg-text {
  background: #fff;
  color: #323233;
  border-top-left-radius: 4px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

.msg-bot .msg-text :deep(img) {
  max-width: 100%;
  border-radius: 4px;
}

.msg-bot .msg-text :deep(a) {
  color: #1989fa;
}

.msg-status {
  font-size: 12px;
  color: #999;
  padding: 0 14px;
}

.msg-feedback {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 14px;
  flex-wrap: wrap;
}

.feedback-label {
  font-size: 12px;
  color: #999;
}

.msg-feedback-done {
  font-size: 12px;
  color: #07c160;
  padding: 4px 14px;
}

.msg-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px;
  color: #999;
  font-size: 13px;
}

.input-bar {
  position: sticky;
  bottom: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #fff;
  border-top: 1px solid #ebedf0;
}

.input-field {
  flex: 1;
  border-radius: 20px;
  background: #f5f5f5;
  padding: 0;
}

.send-btn {
  flex-shrink: 0;
  border-radius: 20px;
}
</style>
