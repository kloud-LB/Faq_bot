<template>
  <div class="faq-list-page">
    <van-nav-bar title="FAQ 列表" left-arrow fixed @click-left="$router.back()" />
    <div class="content">
      <van-search v-model="keyword" placeholder="搜索FAQ" @search="onSearch" />

      <div class="toolbar">
        <van-button size="small" plain type="primary" @click="handleDownloadTemplate">
          下载批量导入模板
        </van-button>
        <van-button size="small" type="primary" @click="handleImportExcel">
          批量导入
        </van-button>
        <input ref="fileInput" type="file" accept=".xlsx" style="display:none"
          @change="onFileSelected" />
      </div>

      <van-tabs v-model:active="activeTab" @change="onTabChange">
        <van-tab title="全部" name="" />
        <van-tab title="已发布" name="published" />
        <van-tab title="草稿" name="draft" />
      </van-tabs>

      <van-dropdown-menu v-if="userStore.isAdmin">
        <van-dropdown-item v-model="filterCategoryId" :options="categoryOptions"
          @change="fetchData" title="类目" />
      </van-dropdown-menu>

      <van-pull-refresh v-model="refreshing" @refresh="onRefresh">
        <van-list v-model:loading="loading" :finished="finished" @load="fetchData">
          <van-swipe-cell v-for="item in faqs" :key="item.id">
            <van-cell :title="item.question_variants[0] || '(无问题)'"
              :label="'类目: ' + item.category_name + ' | 状态: ' + statusText(item.status)"
              is-link @click="$router.push('/faq/' + item.id + '/edit')" />
            <template #right>
              <van-button square type="danger" text="删除" @click="handleDelete(item)" />
            </template>
          </van-swipe-cell>
        </van-list>
      </van-pull-refresh>
    </div>

    <div class="fab-btn" @click="$router.push('/faq/new')">
      <van-icon name="plus" size="24" color="#fff" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useUserStore } from "../stores/user";
import { getFAQs, getCategories, deleteFAQ, downloadTemplate, batchImportExcel } from "../api";
import { showConfirmDialog, showToast, showLoadingToast, closeToast, showDialog } from "vant";

const userStore = useUserStore();
const faqs = ref([]);
const loading = ref(false);
const finished = ref(false);
const refreshing = ref(false);
const page = ref(1);
const keyword = ref("");
const activeTab = ref("");
const filterCategoryId = ref(null);
const categoryOptions = ref([{ text: "全部", value: null }]);
const fileInput = ref(null);

onMounted(async () => {
  try {
    const res = await getCategories();
    categoryOptions.value = [{ text: "全部", value: null }].concat(
      res.data.map((c) => ({ text: c.name, value: c.id }))
    );
  } catch (e) {}
  fetchData();
});

function statusText(s) {
  return { draft: "草稿", published: "已发布", archived: "已归档" }[s] || s;
}

async function fetchData() {
  if (refreshing.value) {
    page.value = 1;
    finished.value = false;
  }
  loading.value = true;
  try {
    const params = { page: page.value, page_size: 20 };
    if (activeTab.value) params.status = activeTab.value;
    if (keyword.value) params.keyword = keyword.value;
    if (filterCategoryId.value) params.category_id = filterCategoryId.value;
    const res = await getFAQs(params);
    if (page.value === 1) {
      faqs.value = res.data.items;
    } else {
      faqs.value = faqs.value.concat(res.data.items);
    }
    if (res.data.items.length < 20) finished.value = true;
    if (res.data.items.length > 0) page.value++;
  } catch (e) {} finally {
    loading.value = false;
    refreshing.value = false;
  }
}

function onSearch() {
  page.value = 1;
  finished.value = false;
  faqs.value = [];
  fetchData();
}

function onTabChange() {
  page.value = 1;
  finished.value = false;
  faqs.value = [];
  fetchData();
}

function onRefresh() {
  refreshing.value = true;
  fetchData();
}

async function handleDelete(item) {
  try {
    await showConfirmDialog({ title: "确认删除", message: "删除后无法恢复" });
    await deleteFAQ(item.id);
    showToast("已删除");
    faqs.value = faqs.value.filter((f) => f.id !== item.id);
  } catch (e) {}
}

async function handleDownloadTemplate() {
  try {
    showLoadingToast({ message: "下载中...", forbidClick: true });
    const res = await downloadTemplate();
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "FAQ批量导入模板.xlsx";
    a.click();
    URL.revokeObjectURL(url);
  } catch (e) {} finally {
    closeToast();
  }
}

function handleImportExcel() {
  fileInput.value?.click();
}

async function onFileSelected(e) {
  const file = e.target.files[0];
  if (!file) return;
  showLoadingToast({ message: "正在导入...", forbidClick: true });
  try {
    const res = await batchImportExcel(file);
    const result = res.data;
    const msg = `导入完成：成功 ${result.success} 条`;
    if (result.errors && result.errors.length > 0) {
      const details = result.errors
        .slice(0, 10)
        .map((e) => `第${e.row}行: ${e.reason}`)
        .join("\n");
      await showDialog({
        title: msg,
        message: `失败 ${result.errors.length} 条：\n${details}`,
        confirmButtonText: "确定",
      });
    } else {
      showToast(msg);
    }
    // Refresh list
    page.value = 1;
    finished.value = false;
    faqs.value = [];
    fetchData();
  } catch (e) {} finally {
    closeToast();
    // Reset file input so same file can be re-selected
    if (fileInput.value) fileInput.value.value = "";
  }
}
</script>

<style scoped>
.content {
  margin-top: 46px;
  padding-bottom: 60px;
}
.toolbar {
  display: flex;
  gap: 8px;
  padding: 8px 12px;
  background: #fff;
}
.fab-btn {
  position: fixed;
  right: 16px;
  bottom: 80px;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: #1989fa;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.25);
  z-index: 100;
}
</style>
