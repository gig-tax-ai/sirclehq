const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const API_TIMEOUT_MS = Number(import.meta.env.VITE_API_TIMEOUT_MS || 30000);

export const getToken = () => {
  return localStorage.getItem('token');
};

export const getRefreshToken = () => {
  return localStorage.getItem('refresh_token');
};

export const saveTokens = (
  accessToken: string,
  refreshToken?: string
) => {
  localStorage.setItem('token', accessToken);

  if (refreshToken) {
    localStorage.setItem('refresh_token', refreshToken);
  }
};

export const clearTokens = () => {
  localStorage.removeItem('token');
  localStorage.removeItem('refresh_token');
};

const handleSessionExpired = () => {
  clearTokens();
  window.location.href = '/';
};

const safeJson = async (response: Response) => {
  try {
    return await response.json();
  } catch {
    return {};
  }
};

const fetchWithTimeout = async (
  url: string,
  options: RequestInit = {}
) => {
  const controller = new AbortController();

  const timeoutId = window.setTimeout(
    () => controller.abort(),
    API_TIMEOUT_MS
  );

  try {
    return await fetch(url, {
      ...options,
      signal: controller.signal
    });
  } finally {
    window.clearTimeout(timeoutId);
  }
};

export const logout = async () => {
  const refreshToken = getRefreshToken();

  try {
    if (refreshToken) {
      await fetchWithTimeout(`${API_BASE_URL}/logout`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          refresh_token: refreshToken
        })
      });
    }
  } catch (error) {
    console.error('Logout request failed:', error);
  } finally {
    clearTokens();
    window.location.href = '/';
  }
};

const refreshAccessToken = async () => {
  const refreshToken = getRefreshToken();

  if (!refreshToken) {
    throw new Error('No refresh token available.');
  }

  const response = await fetchWithTimeout(`${API_BASE_URL}/refresh-token`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      refresh_token: refreshToken
    })
  });

  const data = await safeJson(response);

  if (!response.ok || data.error) {
    throw new Error(
      data.error || data.detail || 'Session expired. Please log in again.'
    );
  }

  saveTokens(
    data.access_token,
    data.refresh_token
  );

  return data.access_token;
};

const buildHeaders = (
  options: RequestInit = {},
  includeJson: boolean = true
) => {
  const token = getToken();

  return {
    ...(includeJson ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {})
  };
};

export const apiFetch = async (
  endpoint: string,
  options: RequestInit = {},
  retry = true
): Promise<any> => {
  let response = await fetchWithTimeout(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: buildHeaders(options, true)
  });

  if (response.status === 401 && retry) {
    try {
      const newAccessToken = await refreshAccessToken();

      response = await fetchWithTimeout(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers: {
          ...buildHeaders(options, true),
          Authorization: `Bearer ${newAccessToken}`
        }
      });
    } catch (error) {
      handleSessionExpired();
      throw error;
    }
  }

  const data = await safeJson(response);

  if (!response.ok || data.error) {
    throw new Error(data.error || data.detail || 'Request failed.');
  }

  return data;
};

export const apiFormFetch = async (
  endpoint: string,
  formData: FormData,
  retry = true
): Promise<any> => {
  let token = getToken();

  let response = await fetchWithTimeout(`${API_BASE_URL}${endpoint}`, {
    method: 'POST',
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    },
    body: formData
  });

  if (response.status === 401 && retry) {
    try {
      token = await refreshAccessToken();

      response = await fetchWithTimeout(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`
        },
        body: formData
      });
    } catch (error) {
      handleSessionExpired();
      throw error;
    }
  }

  const data = await safeJson(response);

  if (!response.ok || data.error) {
    throw new Error(data.error || data.detail || 'Request failed.');
  }

  return data;
};
