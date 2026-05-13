<template>
  <div class="pending-page">
    <van-nav-bar title="未命中问题" left-arrow fixed @click-left="$router.back()" />
    <div class="content">
      <van-pull-refresh v-model="refreshing" @refresh="onRefresh">
        <van-list v-model:loading="loading" :finished="finished" @load="fetchData">
          <van-cell v-for="item in questions" :key="item.id"
            :title="item.question"
            :label="'频率: ' + item.frequency + ' | 类目: ' + item.category_name" />
          <van-empty v-if="!loading && questions.length === 0"
            description="暂无未命中问题" />
        </van-list>
      </van-pull-refresh>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { getUnansweredQuestions } from "../api";

const questions = ref([]);
const loading = ref(false);
const finished = ref(false);
const refreshing = ref(false);

async function fetchData() {
  loading.value = true;
  try {
    const res = await getUnansweredQuestions(20);
    questions.value = res.data;
    finished.value = true;
  } catch (e) {} finally {
    loading.value = false;
    refreshing.value = false;
  }
}

function onRefresh() { refreshing.value = true; fetchData(); }
</script>

<style scoped>
.content { margin-top: 46px; }
</style>
