<template>
  <div class="faq-edit-page">
    <van-nav-bar :title="isNew ? '新建FAQ' : '编辑FAQ'" left-arrow fixed
      @click-left="$router.back()">
      <template #right>
        <van-button size="small" type="primary" @click="handleSave">保存</van-button>
      </template>
    </van-nav-bar>

    <div class="content">
      <van-cell-group title="基础信息" inset>
        <van-field label="类目" is-link readonly :model-value="categoryName"
          @click="showCategoryPicker = true" required />
        <van-field v-model="form.variant1" label="标准问法" placeholder="主要问题表述" required />
        <van-field v-model="form.variant2" label="相似问法1" placeholder="其他问法(可选)" />
        <van-field v-model="form.variant3" label="相似问法2" placeholder="其他问法(可选)" />
        <van-field label="状态">
          <template #input>
            <van-radio-group v-model="form.status" direction="horizontal">
              <van-radio name="draft">草稿</van-radio>
              <van-radio name="published">发布</van-radio>
            </van-radio-group>
          </template>
        </van-field>
      </van-cell-group>

      <div class="editor-section">
        <h4>标准答案（支持富文本）</h4>
        <RichTextEditor v-model="form.answer" />
      </div>

      <div style="padding: 16px">
        <van-button block type="primary" @click="handleSave">保存</van-button>
      </div>
    </div>

    <van-popup v-model:show="showCategoryPicker" position="bottom" round>
      <van-picker :columns="categories" value-key="name"
        @confirm="onCategoryConfirm" @cancel="showCategoryPicker = false" />
    </van-popup>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { getCategories, getFAQ, createFAQ, updateFAQ } from "../api";
import { showToast } from "vant";
import RichTextEditor from "../components/RichTextEditor.vue";

const route = useRoute();
const router = useRouter();
const isNew = computed(() => !route.params.id);
const faqId = computed(() => parseInt(route.params.id) || 0);

const categories = ref([]);
const showCategoryPicker = ref(false);
const selectedCategory = ref(null);
const categoryName = computed(() => selectedCategory.value?.name || "请选择");

const form = ref({
  variant1: "",
  variant2: "",
  variant3: "",
  answer: "",
  status: "draft",
});

onMounted(async () => {
  try {
    const res = await getCategories();
    categories.value = res.data;
  } catch (e) {}

  if (!isNew.value) {
    try {
      const res = await getFAQ(faqId.value);
      const f = res.data;
      const vars = f.question_variants || [];
      form.value.variant1 = vars[0] || "";
      form.value.variant2 = vars[1] || "";
      form.value.variant3 = vars[2] || "";
      form.value.answer = f.answer_rich_text || "";
      form.value.status = f.status;
      selectedCategory.value = categories.value.find((c) => c.id === f.category_id) || null;
    } catch (e) {
      showToast("加载FAQ失败");
      router.back();
    }
  }
});

function onCategoryConfirm({ selectedOptions }) {
  selectedCategory.value = selectedOptions[0];
  showCategoryPicker.value = false;
}

async function handleSave() {
  if (!selectedCategory.value) {
    showToast("请选择类目");
    return;
  }
  if (!form.value.variant1.trim()) {
    showToast("请填写标准问法");
    return;
  }

  const variants = [form.value.variant1, form.value.variant2, form.value.variant3]
    .filter(Boolean);

  const data = {
    category_id: selectedCategory.value.id,
    question_variants: variants,
    answer_rich_text: form.value.answer,
    status: form.value.status,
  };

  try {
    if (isNew.value) {
      await createFAQ(data);
      showToast("创建成功");
    } else {
      await updateFAQ(faqId.value, data);
      showToast("保存成功");
    }
    router.back();
  } catch (e) {}
}
</script>

<style scoped>
.content {
  margin-top: 46px;
  padding-bottom: 20px;
}
.editor-section {
  margin: 12px;
}
.editor-section h4 {
  margin-bottom: 8px;
  font-size: 14px;
  color: #323233;
}
</style>
