import { createRouter, createWebHashHistory } from "vue-router";

const routes = [
  {
    path: "/login",
    name: "Login",
    component: () => import("../views/Login.vue"),
  },
  {
    path: "/",
    name: "Home",
    component: () => import("../views/Home.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/faq",
    name: "FAQList",
    component: () => import("../views/FAQList.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/faq/new",
    name: "FAQCreate",
    component: () => import("../views/FAQEdit.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/faq/:id/edit",
    name: "FAQEdit",
    component: () => import("../views/FAQEdit.vue"),
    meta: { requiresAuth: true },
    props: true,
  },
  {
    path: "/review",
    name: "ReviewList",
    component: () => import("../views/ReviewList.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/review/:id",
    name: "ReviewAnswer",
    component: () => import("../views/ReviewAnswer.vue"),
    meta: { requiresAuth: true },
    props: true,
  },
  {
    path: "/upload",
    name: "UploadDoc",
    component: () => import("../views/UploadDoc.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/chat",
    name: "ChatBot",
    component: () => import("../views/ChatBot.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/pending",
    name: "PendingQuestions",
    component: () => import("../views/PendingQuestions.vue"),
    meta: { requiresAuth: true },
  },
];

const router = createRouter({
  history: createWebHashHistory(),
  routes,
});

export default router;
