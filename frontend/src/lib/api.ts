import axios from "axios";

// In production (Vercel): set VITE_API_URL to your Render backend URL, e.g. https://mynews-backend.onrender.com
// In local dev: leave unset – Vite proxies /api → localhost:8000
const rawApiUrl = (import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || "")
  .trim()
  .replace(/\/+$/, "");
const API_BASE_URL = rawApiUrl
  ? rawApiUrl.endsWith("/api")
    ? rawApiUrl
    : `${rawApiUrl}/api`
  : "/api";

export function extractApiError(err: unknown, fallback: string): string {
  const axiosErr = err as {
    message?: string;
    response?: { status?: number; data?: unknown };
  };
  if (!axiosErr?.response) {
    if (err instanceof Error && err.message && err.message !== "Network Error") {
      return err.message;
    }
    return "Cannot reach the backend server. Check VITE_API_URL, CORS_ORIGINS, or wait 30s if Render is waking up.";
  }
  const { status, data } = axiosErr.response;
  if (typeof data === "string") {
    return status && status >= 500
      ? `Server error (${status}). Please wait a moment and try again.`
      : "Unexpected non-JSON response from server. Check that VITE_API_URL points to your Render backend.";
  }
  const detail = (data as { detail?: unknown })?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail)) {
    const msgs = detail
      .map((item) => (item as { msg?: string })?.msg)
      .filter((m): m is string => Boolean(m));
    if (msgs.length > 0) return msgs.join(", ");
  }
  return fallback;
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

const ACCESS_KEY = "mynews_access_token";
const REFRESH_KEY = "mynews_refresh_token";

export function getStoredTokens() {
  return {
    accessToken: localStorage.getItem(ACCESS_KEY),
    refreshToken: localStorage.getItem(REFRESH_KEY),
  };
}

export function setStoredTokens(accessToken: string, refreshToken: string) {
  localStorage.setItem(ACCESS_KEY, accessToken);
  localStorage.setItem(REFRESH_KEY, refreshToken);
}

export function clearStoredTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

api.interceptors.request.use((config) => {
  const { accessToken } = getStoredTokens();
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

let isRefreshing = false;
let refreshQueue: Array<(token: string | null) => void> = [];

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry && !original.url?.includes("/auth/")) {
      const { refreshToken } = getStoredTokens();
      if (!refreshToken) {
        clearStoredTokens();
        return Promise.reject(error);
      }
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          refreshQueue.push((newToken) => {
            if (!newToken) return reject(error);
            original.headers.Authorization = `Bearer ${newToken}`;
            resolve(api(original));
          });
        });
      }
      original._retry = true;
      isRefreshing = true;
      try {
        const resp = await axios.post(`${API_BASE_URL}/auth/refresh`, { refresh_token: refreshToken });
        const { access_token, refresh_token } = resp.data;
        setStoredTokens(access_token, refresh_token);
        refreshQueue.forEach((cb) => cb(access_token));
        refreshQueue = [];
        original.headers.Authorization = `Bearer ${access_token}`;
        return api(original);
      } catch (refreshErr) {
        clearStoredTokens();
        refreshQueue.forEach((cb) => cb(null));
        refreshQueue = [];
        return Promise.reject(refreshErr);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);
