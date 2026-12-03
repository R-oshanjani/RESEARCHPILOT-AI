import api from "./api";

export const researchService = {
  getStats: () => api.get("/research/stats/").then((r) => r.data),
  list: (params = {}) => api.get("/research/", { params }).then((r) => r.data),
  create: (payload) => api.post("/research/", payload).then((r) => r.data),
  get: (id) => api.get(`/research/${id}/`).then((r) => r.data),
  remove: (id) => api.delete(`/research/${id}/`).then((r) => r.data),
  start: (id) => api.post(`/research/${id}/start/`).then((r) => r.data),
  approve: (id, payload) =>
    api.post(`/research/${id}/approve/`, payload).then((r) => r.data),
  getStatus: (id) => api.get(`/research/${id}/status/`).then((r) => r.data),
  getAgents: (id) => api.get(`/research/${id}/agents/`).then((r) => r.data),
  getSources: (id, params = {}) =>
    api.get(`/research/${id}/sources/`, { params }).then((r) => r.data),
  getReport: (id) => api.get(`/research/${id}/report/`).then((r) => r.data),
  regenerateReport: (id, instructions = "") =>
    api
      .post(`/research/${id}/report/regenerate/`, { instructions })
      .then((r) => r.data),
  downloadPdf: async (id, filename = "research_report.pdf") => {
    const response = await api.get(`/research/${id}/download/`, {
      responseType: "blob",
    });
    const blob = new Blob([response.data], { type: "application/pdf" });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
