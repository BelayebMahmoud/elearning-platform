import axios from "axios";

const ACCESS = "elearn.access";
const REFRESH = "elearn.refresh";

export const tokens = {
  get access() {
    return localStorage.getItem(ACCESS);
  },
  get refresh() {
    return localStorage.getItem(REFRESH);
  },
  set({ access, refresh }) {
    if (access) localStorage.setItem(ACCESS, access);
    if (refresh) localStorage.setItem(REFRESH, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS);
    localStorage.removeItem(REFRESH);
  },
};

export const api = axios.create({ baseURL: "/api/v1" });

api.interceptors.request.use((config) => {
  if (tokens.access) config.headers.Authorization = `Bearer ${tokens.access}`;
  return config;
});

// Refresh the access token once on 401, sharing one refresh request between
// concurrent failures.
let refreshing = null;
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    if (error.response?.status !== 401 || original._retry || !tokens.refresh || original.url.includes("/auth/token")) {
      throw error;
    }
    original._retry = true;
    try {
      refreshing ??= axios.post("/api/v1/auth/token/refresh/", { refresh: tokens.refresh }).finally(() => {
        refreshing = null;
      });
      const { data } = await refreshing;
      tokens.set(data);
      return api(original);
    } catch (e) {
      tokens.clear();
      window.dispatchEvent(new Event("elearn:logout"));
      throw error;
    }
  },
);

/** Human-readable message from any API error. */
export function errorMessage(err) {
  const data = err?.response?.data;
  if (!data) return err?.message || "Something went wrong. Check your connection and try again.";
  if (typeof data === "string") return data.slice(0, 200);
  if (data.detail) return data.detail;
  const [field, msgs] = Object.entries(data)[0] || [];
  const msg = Array.isArray(msgs) ? msgs[0] : msgs;
  return field === "non_field_errors" ? msg : `${field.replaceAll("_", " ")}: ${msg}`;
}

/** Unwrap DRF paginated responses. */
export const rows = (data) => (Array.isArray(data) ? data : data?.results ?? []);

/** Send a plain object as multipart form data (skips null/undefined). */
export function toFormData(obj) {
  const fd = new FormData();
  Object.entries(obj).forEach(([k, v]) => {
    if (v === null || v === undefined || v === "") return;
    fd.append(k, v);
  });
  return fd;
}
