<template>
  <div class="login-page">
    <div class="login-card">
      <h2>FAQ 管理后台</h2>
      <p>请通过钉钉工作台打开</p>
      <van-button type="primary" block :loading="loading" @click="handleLogin">
        钉钉免登
      </van-button>
      <van-divider />
      <van-button type="default" block :loading="devLoading" @click="handleDevLogin">
        开发模式登录 (Admin)
      </van-button>
      <p class="hint" v-if="errorMsg">{{ errorMsg }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useUserStore } from "../stores/user";
import { loginWithDingTalk, devLogin } from "../api";
import { showToast } from "vant";

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();
const loading = ref(false);
const devLoading = ref(false);
const errorMsg = ref("");

onMounted(async () => {
  const code = route.query.code || route.query.auth_code;
  if (code) {
    await doLogin(code);
  }
});

async function handleLogin() {
  const code = route.query.code || route.query.auth_code;
  if (!code) {
    errorMsg.value = "请在钉钉工作台中打开此页面";
    return;
  }
  await doLogin(code);
}

async function handleDevLogin() {
  devLoading.value = true;
  errorMsg.value = "";
  try {
    const res = await devLogin("dev_admin");
    userStore.setAuth(res.data.token, {
      user_id: res.data.user_id,
      name: res.data.name,
      role: res.data.role,
      managed_category_ids: res.data.managed_category_ids,
    });
    router.replace("/");
  } catch (e) {
    errorMsg.value = "开发登录失败，请确认服务已启动且 APP_DEBUG=true";
  } finally {
    devLoading.value = false;
  }
}

async function doLogin(code) {
  loading.value = true;
  errorMsg.value = "";
  try {
    const res = await loginWithDingTalk(code);
    userStore.setAuth(res.data.token, {
      user_id: res.data.user_id,
      name: res.data.name,
      role: res.data.role,
      managed_category_ids: res.data.managed_category_ids,
    });
    router.replace("/");
  } catch (e) {
    errorMsg.value = "登录失败，请重试";
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.login-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: #f7f8fa;
}
.login-card {
  width: 300px;
  text-align: center;
  padding: 24px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.08);
}
.login-card h2 {
  margin-bottom: 8px;
  font-size: 20px;
}
.login-card p {
  color: #999;
  margin-bottom: 20px;
}
.hint {
  color: #e74c3c;
  margin-top: 12px;
}
</style>
