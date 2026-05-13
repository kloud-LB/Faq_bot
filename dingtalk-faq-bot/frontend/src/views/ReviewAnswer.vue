<template>
  <div class="review-answer-page">
    <van-nav-bar title="审核回答" left-arrow fixed @click-left="$router.back()" />
    <div class="content">
      <van-cell-group title="用户问题" inset>
        <van-cell :value="task.original_question || '(无)'" />
      </van-cell-group>

      <van-cell-group title="草稿回答" inset>
        <div class="answer-box" v-html="task.draft_answer || '(空)'"></div>
      </van-cell-group>

      <van-cell-group title="修改回答（可选）" inset>
        <RichTextEditor v-model="editedAnswer" />
      </van-cell-group>

      <div class="actions">
        <van-button type="danger" block @click="handleReject">拒绝</van-button>
        <van-button type="primary" block style="margin-top:12px" @click="handleApprove">
          审核通过并发送
        </van-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { getReviewDetail, approveReview, rejectReview } from "../api";
import { showToast } from "vant";
import RichTextEditor from "../components/RichTextEditor.vue";

const route = useRoute();
const router = useRouter();

const task = ref({});
const editedAnswer = ref("");

onMounted(async () => {
  try {
    const res = await getReviewDetail(route.params.id);
    task.value = res.data;
    editedAnswer.value = res.data.draft_answer || "";
  } catch (e) {
    showToast("加载失败");
    router.back();
  }
});

async function handleApprove() {
  try {
    const final = editedAnswer.value || task.value.draft_answer;
    await approveReview(route.params.id, final);
    showToast("已通过并发送");
    router.back();
  } catch (e) {}
}

async function handleReject() {
  try {
    await rejectReview(route.params.id);
    showToast("已拒绝");
    router.back();
  } catch (e) {}
}
</script>

<style scoped>
.content { margin-top: 46px; padding-bottom: 20px; }
.answer-box {
  padding: 12px;
  background: #f7f8fa;
  margin: 8px;
  border-radius: 6px;
  font-size: 14px;
  line-height: 1.6;
}
.answer-box :deep(img) { max-width: 100%; }
.actions { padding: 16px; }
</style>
