const API_BASE = "http://127.0.0.1:8000";

interface RequestOptions extends RequestInit {
  bodyData?: any;
}

export async function apiRequest(endpoint: string, options: RequestOptions = {}) {
  const token = localStorage.getItem("token");
  
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  };
  
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  
  const config: RequestInit = {
    ...options,
    headers: {
      ...headers,
      ...options.headers,
    },
  };
  
  if (options.bodyData) {
    config.body = JSON.stringify(options.bodyData);
  }
  
  const response = await fetch(`${API_BASE}${endpoint}`, config);
  
  if (!response.ok) {
    const errText = await response.text();
    let errMsg = "Something went wrong";
    try {
      const errJson = JSON.parse(errText);
      errMsg = errJson.detail || errMsg;
    } catch {
      errMsg = errText || errMsg;
    }
    throw new Error(errMsg);
  }
  
  if (response.status === 204) {
    return null;
  }
  
  return await response.json();
}

export const api = {
  get: (endpoint: string, options?: RequestOptions) => 
    apiRequest(endpoint, { method: "GET", ...options }),
    
  post: (endpoint: string, body?: any, options?: RequestOptions) => 
    apiRequest(endpoint, { method: "POST", bodyData: body, ...options }),
    
  put: (endpoint: string, body?: any, options?: RequestOptions) => 
    apiRequest(endpoint, { method: "PUT", bodyData: body, ...options }),
    
  delete: (endpoint: string, options?: RequestOptions) => 
    apiRequest(endpoint, { method: "DELETE", ...options }),
};
