<template>
  <div class="upload-page">
    <van-nav-bar title="上传资料" left-arrow fixed @click-left="$router.back()" />
    <div class="content">
      <van-cell-group title="上传 Word / PPT 文件" inset>
        <van-uploader :after-read="onFileRead" accept=".docx,.pptx"
          :max-count="1" result-type="file" />
        <div class="hint">支持 .docx 和 .pptx 格式，每次上传一个文件</div>
      </van-cell-group>

      <van-cell-group v-if="extracted" title="提取的文本内容" inset>
        <div class="text-box">{{ extracted }}</div>
      </van-cell-group>

      <van-cell-group v-if="candidates.length > 0" title="候选FAQ段落" inset>
        <div v-for="(c, idx) in candidates" :key="idx" class="candidate-item">
          <div class="candidate-text">{{ c }}</div>
          <van-button size="small" type="primary" @click="importAsFAQ(c)">
            导入为FAQ草稿
          </van-button>
        </div>
      </van-cell-group>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { uploadDocument } from "../api";
import { showToast, showLoadingToast, closeToast } from "vant";

const router = useRouter();
const extracted = ref("");
const candidates = ref([]);

async function onFileRead(file) {
  showLoadingToast({ message: "解析中...", forbidClick: true });
  try {
    const res = await uploadDocument(file.file, true);
    extracted.value = res.data.text;
    candidates.value = res.data.candidates || [];
  } catch (e) {} finally {
    closeToast();
  }
}

function importAsFAQ(text) {
  // Navigate to new FAQ page with pre-filled content
  router.push({ path: "/faq/new", query: { content: text } });
}
</script>

<style scoped>
.content { margin-top: 46px; padding-bottom: 20px; }
.hint { padding: 8px 16px; font-size: 12px; color: #999; }
.text-box {
  padding: 12px; font-size: 13px; line-height: 1.6; white-space: pre-wrap;
  background: #f7f8fa; margin: 8px; border-radius: 6px; max-height: 300px; overflow-y: auto;
}
.candidate-item {
  padding: 12px; margin: 8px; background: #f7f8fa; border-radius: 6px;
}
.candidate-text {
  font-size: 13px; line-height: 1.5; margin-bottom: 8px;
  max-height: 100px; overflow-y: auto;
}
</style>
