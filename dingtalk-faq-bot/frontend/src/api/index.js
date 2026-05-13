import request from "./request";

// Auth
export function loginWithDingTalk(authCode) {
  return request.post("/api/auth/dingtalk-login", { auth_code: authCode });
}

export function devLogin(username = "dev_admin") {
  return request.post("/api/auth/dev-login", { username });
}

// FAQ
export function getCategories() {
  return request.get("/api/faq/categories");
}

export function getFAQs(params) {
  return request.get("/api/faq", { params });
}

export function getFAQ(id) {
  return request.get(`/api/faq/${id}`);
}

export function createFAQ(data) {
  return request.post("/api/faq", data);
}

export function updateFAQ(id, data) {
  return request.put(`/api/faq/${id}`, data);
}

export function deleteFAQ(id) {
  return request.delete(`/api/faq/${id}`);
}

export function batchImportFAQs(items) {
  return request.post("/api/faq/batch-import", { items });
}

export function downloadTemplate() {
  return request.get("/api/faq/template", { responseType: "blob" });
}

export function batchImportExcel(file) {
  const form = new FormData();
  form.append("file", file);
  return request.post("/api/faq/batch-import-excel", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
}

// Review
export function getReviews(params) {
  return request.get("/api/review", { params });
}

export function getReviewDetail(id) {
  return request.get(`/api/review/${id}`);
}

export function approveReview(id, finalAnswer) {
  return request.post(`/api/review/${id}/action`, {
    action: "approve",
    final_answer: finalAnswer,
  });
}

export function rejectReview(id) {
  return request.post(`/api/review/${id}/action`, { action: "reject" });
}

// Upload
export function uploadDocument(file, generateCandidates = true) {
  const form = new FormData();
  form.append("file", file);
  form.append("generate_candidates", generateCandidates);
  return request.post("/api/upload/document", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
}

// Chat
export function sendChatMessage(text) {
  return request.post("/api/chat/message", { text });
}

export function setChatCategory(categoryId) {
  return request.post("/api/chat/category", { category_id: categoryId });
}

export function getChatSession() {
  return request.get("/api/chat/session");
}

export function submitChatFeedback(conversationId, feedback) {
  return request.post("/api/chat/feedback", {
    conversation_id: conversationId,
    feedback,
  });
}

// Stats
export function getStatsOverview() {
  return request.get("/api/stats/overview");
}

export function getUnansweredQuestions(limit = 10) {
  return request.get("/api/stats/unanswered", { params: { limit } });
}

export function getFeedbackStats() {
  return request.get("/api/stats/feedback");
}
