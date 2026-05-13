import axios from "axios";
import { showToast } from "vant";

const request = axios.create({
  baseURL: "/",
  timeout: 30000,
});

request.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

request.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      const { status } = error.response;
      if (status === 401) {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        window.location.hash = "#/login";
      } else {
        const msg = error.response.data?.detail || "请求失败";
        showToast(msg);
      }
    } else {
      showToast("网络错误");
    }
    return Promise.reject(error);
  }
);

export default request;
