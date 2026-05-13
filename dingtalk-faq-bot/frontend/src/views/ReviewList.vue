<template>
  <div class="review-list-page">
    <van-nav-bar title="待审核" left-arrow fixed @click-left="$router.back()" />
    <div class="content">
      <van-tabs v-model:active="activeTab" @change="onTabChange">
        <van-tab title="待处理" name="pending" />
        <van-tab title="已处理" name="approved" />
        <van-tab title="已拒绝" name="rejected" />
      </van-tabs>

      <van-pull-refresh v-model="refreshing" @refresh="onRefresh">
        <van-list v-model:loading="loading" :finished="finished" @load="fetchData">
          <van-cell v-for="item in tasks" :key="item.id" is-link
            :title="'问题: ' + (item.original_question || '(无)')"
            :label="'类型: ' + typeText(item.type) + ' | ' + item.created_at?.slice(0,16)"
            @click="$router.push('/review/' + item.id)" />
          <van-empty v-if="!loading && tasks.length === 0" description="暂无数据" />
        </van-list>
      </van-pull-refresh>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { getReviews } from "../api";

const tasks = ref([]);
const loading = ref(false);
const finished = ref(false);
const refreshing = ref(false);
const activeTab = ref("pending");
const page = ref(1);

function typeText(t) {
  return { answer_review: "回答审核", faq_review: "FAQ审核" }[t] || t;
}

async function fetchData() {
  if (refreshing.value) { page.value = 1; finished.value = false; }
  loading.value = true;
  try {
    const res = await getReviews({ status: activeTab.value, page: page.value, page_size: 20 });
    const items = res.data.items;
    if (page.value === 1) tasks.value = items;
    else tasks.value = tasks.value.concat(items);
    if (items.length < 20) finished.value = true;
    if (items.length > 0) page.value++;
  } catch (e) {} finally {
    loading.value = false;
    refreshing.value = false;
  }
}

function onTabChange() { page.value = 1; finished.value = false; tasks.value = []; fetchData(); }
function onRefresh() { refreshing.value = true; fetchData(); }
</script>

<style scoped>
.content { margin-top: 46px; padding-bottom: 20px; }
</style>
