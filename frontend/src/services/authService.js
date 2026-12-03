import api from "./api";

export const authService = {
  register: (payload) => api.post("/auth/register/", payload).then((r) => r.data),
  login: (payload) => api.post("/auth/login/", payload).then((r) => r.data),
  logout: (refresh) => api.post("/auth/logout/", { refresh }).then((r) => r.data),
  getProfile: () => api.get("/auth/profile/").then((r) => r.data),
  updateProfile: (payload) => api.put("/auth/profile/", payload).then((r) => r.data),
  changePassword: (payload) =>
    api.post("/auth/change-password/", payload).then((r) => r.data),
  forgotPassword: (email) =>
    api.post("/auth/forgot-password/", { email }).then((r) => r.data),
  resetPassword: (payload) =>
    api.post("/auth/reset-password/", payload).then((r) => r.data),
};
