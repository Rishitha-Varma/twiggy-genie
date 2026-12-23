import axios from "axios";

const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const api = axios.create({
  baseURL: API_URL,
  timeout: 120000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Automatically attach authentication token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("twiggy_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

// Handle expired or invalid tokens
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("twiggy_token");
      localStorage.removeItem("twiggy_user");

      window.dispatchEvent(new Event("twiggy:unauthorized"));
    }

    return Promise.reject(error);
  }
);

// ================================
// BACKEND HEALTH
// ================================

export const checkHealth = async () => {
  const response = await api.get("/health");
  return response.data;
};

// ================================
// AUTHENTICATION
// ================================

export const signup = async (userData) => {
  const response = await api.post("/api/signup", userData);
  return response.data;
};

export const login = async (credentials) => {
  const response = await api.post("/api/login", credentials);
  return response.data;
};

// ================================
// USER PROFILE
// ================================

export const getProfile = async () => {
  const response = await api.get("/api/profile");
  return response.data;
};

export const updateProfile = async (profileData) => {
  const response = await api.put("/api/profile", profileData);
  return response.data;
};

// ================================
// RESTAURANTS AND DISHES
// ================================

export const searchRestaurants = async (filters = {}) => {
  const response = await api.get("/api/restaurants/search", {
    params: filters,
  });

  return response.data;
};

export const getMenu = async (restaurantId, filters = {}) => {
  const response = await api.get(
    `/api/restaurants/${restaurantId}/menu`,
    {
      params: filters,
    }
  );

  return response.data;
};

export const searchDishes = async (filters = {}) => {
  const response = await api.get("/api/dishes/search", {
    params: filters,
  });

  return response.data;
};

// ================================
// SHOPPING CART
// ================================

export const getCart = async () => {
  const response = await api.get("/api/cart");
  return response.data;
};

export const addToCart = async (dishId, quantity = 1) => {
  const response = await api.post("/api/cart/add", {
    dish_id: dishId,
    quantity: quantity,
  });

  return response.data;
};

export const updateCart = async (dishId, quantity) => {
  const response = await api.put(`/api/cart/${dishId}`, {
    quantity: quantity,
  });

  return response.data;
};

export const removeFromCart = async (dishId) => {
  const response = await api.delete(
    `/api/cart/item/${dishId}`
  );

  return response.data;
};

export const clearCart = async () => {
  const response = await api.delete("/api/cart/clear");
  return response.data;
};

// ================================
// GENIE AI CHAT
// ================================

export const createChatSession = async () => {
  const response = await api.post("/api/chat/session");
  return response.data;
};

export const sendMessage = async (sessionId, message) => {
  const response = await api.post("/api/chat/message", {
    session_id: sessionId,
    message: message,
  });

  return response.data;
};

export const resetChatSession = async (sessionId) => {
  const response = await api.post(
    `/api/chat/session/${sessionId}/reset`
  );

  return response.data;
};

export const deleteChatSession = async (sessionId) => {
  const response = await api.delete(
    `/api/chat/session/${sessionId}`
  );

  return response.data;
};

// ================================
// ORDER MANAGEMENT
// ================================

export const getOrders = async () => {
  const response = await api.get("/api/orders");
  return response.data;
};

export const trackOrder = async (orderId) => {
  const response = await api.get(
    `/api/orders/${orderId}/track`
  );

  return response.data;
};

export const cancelOrder = async (orderId) => {
  const response = await api.post(
    `/api/orders/${orderId}/cancel`
  );

  return response.data;
};

// ================================
// ERROR HANDLING
// ================================

export const getErrorMessage = (error) => {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(", ");
  }

  if (error.code === "ECONNABORTED") {
    return "Request timed out. Please try again.";
  }

  if (!error.response) {
    return "Unable to connect to the backend server.";
  }

  return error.message || "Something went wrong.";
};
export async function streamMessage(
  sessionId,
  message,
  onEvent
) {

  const token = localStorage.getItem("twiggy_token");

  const response = await fetch(
    `${API_URL}/api/chat/stream`,
    {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "Authorization": `Bearer ${token}`
      },

      body: JSON.stringify({
        session_id: sessionId,
        message: message
      })
    }
  );

  if (response.status === 401) {

    localStorage.removeItem("twiggy_token");
    localStorage.removeItem("twiggy_user");

    window.dispatchEvent(
      new Event("twiggy:unauthorized")
    );

    throw new Error("Your session has expired.");

  }

  if (!response.ok) {

    const data = await response.json().catch(() => ({}));

    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : `Streaming request failed: ${response.status}`
    );

  }

  if (!response.body) {
    throw new Error("Streaming is not supported.");
  }

  const reader = response.body.getReader();

  const decoder = new TextDecoder();

  let buffer = "";
  let finalResult = null;

  try {

    while (true) {

      const { done, value } = await reader.read();

      if (done) {
        buffer += decoder.decode();
        break;
      }

      buffer += decoder.decode(
        value,
        { stream: true }
      );

      const events = buffer.split(/\r?\n\r?\n/);

      buffer = events.pop() || "";

      for (const block of events) {

        let eventType = "message";
        const dataLines = [];

        for (const line of block.split(/\r?\n/)) {

          if (line.startsWith("event:")) {

            eventType = line.slice(6).trim();

          }

          if (line.startsWith("data:")) {

            dataLines.push(
              line.slice(5).trimStart()
            );

          }

        }

        if (!dataLines.length) {
          continue;
        }

        const data = JSON.parse(
          dataLines.join("\n")
        );

        if (eventType === "error") {

          throw new Error(
            data.message || "Streaming failed"
          );

        }

        if (eventType === "complete") {
          finalResult = data;
        }

        onEvent?.(eventType, data);

      }

    }

    if (!finalResult) {

      throw new Error(
        "The stream ended unexpectedly. " +
        "Check your cart and orders before retrying."
      );

    }

    return finalResult;

  } finally {

    await reader.cancel().catch(() => {});
    reader.releaseLock();

  }

}

export default api;