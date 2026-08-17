const BASE_URL = "http://localhost:8000";

// Token storage helpers
export const getAccessToken = () => localStorage.getItem("access_token");
export const getRefreshToken = () => localStorage.getItem("refresh_token");

export const saveTokens = (access, refresh) => {
  localStorage.setItem("access_token", access);
  localStorage.setItem("refresh_token", refresh);
};

export const clearTokens = () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
};

// Check if JWT token is expired
const isTokenExpired = (token) => {
  if (!token) return true;
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    const now = Math.floor(Date.now() / 1000);
    // Buffer of 10 seconds before actual expiration
    return payload.exp - now < 10;
  } catch (e) {
    return true;
  }
};

// Refresh Access Token
async function refreshAccessToken() {
  const refresh = getRefreshToken();
  if (!refresh) throw new Error("No refresh token available");

  const response = await fetch(`${BASE_URL}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refresh }),
  });

  if (!response.ok) {
    clearTokens();
    throw new Error("Session expired. Please log in again.");
  }

  const data = await response.json();
  saveTokens(data.access_token, data.refresh_token);
  return data.access_token;
}

// Global fetch wrapper with automatic JWT refresh interception
export async function apiRequest(endpoint, options = {}) {
  let token = getAccessToken();

  // If token is expired, try to refresh before making the request
  if (token && isTokenExpired(token)) {
    try {
      token = await refreshAccessToken();
    } catch (e) {
      window.dispatchEvent(new Event("unauthorized"));
      throw e;
    }
  }

  // Inject headers
  options.headers = {
    ...options.headers,
  };
  if (token) {
    options.headers["Authorization"] = `Bearer ${token}`;
  }

  let response = await fetch(`${BASE_URL}${endpoint}`, options);

  // If request failed with 401, double check by attempting a refresh
  if (response.status === 401) {
    try {
      token = await refreshAccessToken();
      options.headers["Authorization"] = `Bearer ${token}`;
      response = await fetch(`${BASE_URL}${endpoint}`, options);
    } catch (e) {
      window.dispatchEvent(new Event("unauthorized"));
      throw e;
    }
  }

  if (!response.ok) {
    const errText = await response.text();
    let errMsg = "API error occurred";
    try {
      const errJson = JSON.parse(errText);
      errMsg = errJson.detail || errMsg;
    } catch (e) {
      errMsg = errText || errMsg;
    }
    throw new Error(errMsg);
  }

  return response.json();
}

// API methods
export const api = {
  // Authentication
  register: async (username, password) => {
    return apiRequest("/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
  },

  login: async (username, password) => {
    // OAuth2PasswordRequestForm expects form-urlencoded body
    const params = new URLSearchParams();
    params.append("username", username);
    params.append("password", password);

    const response = await fetch(`${BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: params.toString(),
    });

    if (!response.ok) {
      const errText = await response.text();
      let errMsg = "Login failed";
      try {
        const errJson = JSON.parse(errText);
        errMsg = errJson.detail || errMsg;
      } catch (e) {
        errMsg = errText || errMsg;
      }
      throw new Error(errMsg);
    }

    const data = await response.json();
    saveTokens(data.access_token, data.refresh_token);
    return data;
  },

  logout: async () => {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } catch (e) {
      console.warn("Failed to notify backend of logout:", e.message);
    } finally {
      clearTokens();
    }
  },

  // Market Data
  getPrice: async (symbol) => {
    return apiRequest(`/market/price/${symbol.toUpperCase()}`);
  },

  searchStocks: async (query = "") => {
    return apiRequest(`/market/stocks/search?q=${encodeURIComponent(query)}`);
  },

  getCandles: async (symbol, timeframe = "1m", limit = 150) => {
    return apiRequest(`/market/candles/${symbol}?timeframe=${timeframe}&limit=${limit}`);
  },

  // Portfolio
  getBalance: async () => {
    return apiRequest("/portfolio/balance");
  },

  getHoldings: async () => {
    return apiRequest("/portfolio/holdings");
  },

  getHistory: async () => {
    return apiRequest("/portfolio/history");
  },

  // Orders
  placeOrder: async (symbol, side, quantity) => {
    return apiRequest("/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        symbol: symbol.toUpperCase(),
        side: side.toUpperCase(),
        quantity: parseInt(quantity),
      }),
    });
  },
};
