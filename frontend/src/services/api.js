import axios from "axios";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 45000,
});

export function extractErrorMessage(err, fallback = "An unexpected error occurred.") {
  if (err?.response?.data?.detail) {
    const detail = err.response.data.detail;
    return typeof detail === "string" ? detail : JSON.stringify(detail);
  }
  if (err?.message) return err.message;
  return fallback;
}

export const mediAssistApi = {
  getHealth: async () => (await apiClient.get("/api/health")).data,
  getSettings: async () => (await apiClient.get("/api/settings")).data,
  getDashboardStats: async () => (await apiClient.get("/api/dashboard/stats")).data,

  uploadReport: async (file, metadata = {}, onUploadProgress) => {
    const formData = new FormData();
    formData.append("file", file);
    if (metadata.title) formData.append("title", metadata.title);
    if (metadata.category) formData.append("category", metadata.category);
    if (metadata.report_date) formData.append("report_date", metadata.report_date);
    if (metadata.patient_label) formData.append("patient_label", metadata.patient_label);

    const res = await apiClient.post("/api/reports/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress,
    });
    return res.data;
  },

  listReports: async (params = {}) => (await apiClient.get("/api/reports", { params })).data,
  getReport: async (reportId) => (await apiClient.get(`/api/reports/${reportId}`)).data,
  deleteReport: async (reportId) => (await apiClient.delete(`/api/reports/${reportId}`)).data,
  getExtractedData: async (reportId) => (await apiClient.get(`/api/reports/${reportId}/extracted-data`)).data,

  verifyReport: async (reportId, payload) =>
    (await apiClient.put(`/api/reports/${reportId}/verify`, payload)).data,

  explainReport: async (reportId, payload = { language: "english" }) =>
    (await apiClient.post(`/api/reports/${reportId}/explain`, payload)).data,

  fetchReportFileBlobUrl: async (reportId) => {
    const res = await apiClient.get(`/api/reports/${reportId}/file`, { responseType: "blob" });
    return URL.createObjectURL(res.data);
  },

  sendChatMessage: async (payload) => (await apiClient.post("/api/chat", payload)).data,
  getChatHistory: async (documentId = null) =>
    (await apiClient.get("/api/chat/history", { params: documentId ? { document_id: documentId } : {} })).data,
  clearChatHistory: async () => (await apiClient.delete("/api/chat/history")).data,

  getTimeline: async () => (await apiClient.get("/api/timeline")).data,

  generateConsultationQuestions: async (payload) =>
    (await apiClient.post("/api/consultation/questions", payload)).data,
  getConsultationPrep: async (reportId) =>
    (await apiClient.get(`/api/consultation/${reportId}`)).data,
  updateConsultationPrep: async (reportId, payload) =>
    (await apiClient.put(`/api/consultation/${reportId}`, payload)).data,
};
