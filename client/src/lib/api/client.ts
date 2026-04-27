import axios from "axios";

const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1",
  headers: { "Content-Type": "application/json" },
});

// Module-scoped refresh state to prevent concurrent refresh attempts
let isRefreshing = false;
let failedQueue: Array<{
  resolve: (token: string) => void;
  reject: (error: unknown) => void;
}> = [];

function processQueue(error: unknown, token: string | null) {
  failedQueue.forEach((p) => {
    if (error) p.reject(error);
    else p.resolve(token!);
  });
  failedQueue = [];
}

// Request interceptor: attach JWT
apiClient.interceptors.request.use((config) => {
  // Dynamic import to avoid circular dependency at module load
  const token =
    typeof window !== "undefined"
      ? JSON.parse(localStorage.getItem("medflow-auth") || "{}")?.state
          ?.accessToken
      : null;

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor: handle 401 + token refresh
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status !== 401 || originalRequest._retry) {
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        failedQueue.push({
          resolve: (token: string) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            resolve(apiClient(originalRequest));
          },
          reject,
        });
      });
    }

    originalRequest._retry = true;
    isRefreshing = true;

    try {
      const authState = JSON.parse(
        localStorage.getItem("medflow-auth") || "{}"
      )?.state;
      const refreshToken = authState?.refreshToken;

      if (!refreshToken) throw new Error("No refresh token");

      const { data } = await axios.post(
        `${apiClient.defaults.baseURL}/auth/refresh`,
        {},
        { headers: { Authorization: `Bearer ${refreshToken}` } }
      );

      const newToken = data.access_token;

      // Update zustand persisted state
      const currentState = JSON.parse(
        localStorage.getItem("medflow-auth") || "{}"
      );
      if (currentState.state) {
        currentState.state.accessToken = newToken;
        localStorage.setItem("medflow-auth", JSON.stringify(currentState));
      }

      // Also update cookie for middleware
      document.cookie = `medflow-token=${newToken}; path=/; max-age=${30 * 60}; SameSite=Lax`;

      processQueue(null, newToken);
      originalRequest.headers.Authorization = `Bearer ${newToken}`;
      return apiClient(originalRequest);
    } catch (refreshError) {
      processQueue(refreshError, null);
      // Clear auth state
      localStorage.removeItem("medflow-auth");
      document.cookie =
        "medflow-token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT";
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  }
);

export default apiClient;
