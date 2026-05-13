<template>
  <div class="home-page">
    <van-nav-bar title="FAQ 管理" fixed />
    <div class="content">
      <div class="user-bar">
        <span>{{ userStore.user?.name || '未登录' }}</span>
        <van-tag type="primary">{{ userStore.user?.role === 'admin' ? '管理员' : '产品经理' }}</van-tag>
      </div>

      <van-grid :column-num="2" :border="false">
        <van-grid-item>
          <van-icon name="description" size="24" color="#1989fa" />
          <div class="stat-num">{{ stats.total_published_faqs }}</div>
          <div class="stat-label">已发布FAQ</div>
        </van-grid-item>
        <van-grid-item>
          <van-icon name="chat-o" size="24" color="#07c160" />
          <div class="stat-num">{{ stats.today_questions }}</div>
          <div class="stat-label">今日问答</div>
        </van-grid-item>
        <van-grid-item>
          <van-icon name="pending-evaluate" size="24" color="#ff976a" />
          <div class="stat-num">{{ stats.pending_reviews }}</div>
          <div class="stat-label">待审核</div>
        </van-grid-item>
        <van-grid-item>
          <van-icon name="question-o" size="24" color="#ee0a24" />
          <div class="stat-num">{{ stats.unanswered_count }}</div>
          <div class="stat-label">未命中问题</div>
        </van-grid-item>
      </van-grid>

      <div class="helpful-rate">
        回答好评率：<strong>{{ stats.helpful_rate }}%</strong>
      </div>

      <van-grid :column-num="3" :border="false">
        <van-grid-item v-for="c in stats.by_category" :key="c.category_name">
          <div class="cat-num">{{ c.faq_count }}</div>
          <div class="cat-label">{{ c.category_name }}</div>
        </van-grid-item>
      </van-grid>

      <van-cell-group title="快捷入口" inset>
        <van-cell title="智能问答" is-link to="/chat" icon="chat-o" />
        <van-cell title="FAQ 列表" is-link to="/faq" icon="notes-o" />
        <van-cell title="待审核回答" is-link to="/review" icon="todo-list-o" />
        <van-cell title="上传资料" is-link to="/upload" icon="uploader-o" />
        <van-cell title="未命中问题" is-link to="/pending" icon="warning-o" />
      </van-cell-group>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useUserStore } from "../stores/user";
import { getStatsOverview } from "../api";

const userStore = useUserStore();
const stats = ref({
  total_published_faqs: 0,
  today_questions: 0,
  pending_reviews: 0,
  unanswered_count: 0,
  helpful_rate: 0,
  by_category: [],
});

onMounted(async () => {
  try {
    const res = await getStatsOverview();
    stats.value = res.data;
  } catch (e) {}
});
</script>

<style scoped>
.content {
  margin-top: 46px;
  padding: 12px;
}
.user-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  margin-bottom: 12px;
}
.stat-num {
  font-size: 22px;
  font-weight: bold;
}
.stat-label {
  font-size: 12px;
  color: #999;
  margin-top: 2px;
}
.cat-num {
  font-size: 16px;
  font-weight: bold;
}
.cat-label {
  font-size: 11px;
  color: #666;
}
.helpful-rate {
  text-align: center;
  padding: 8px;
  font-size: 14px;
  color: #07c160;
}
</style>
