import axios, { AxiosHeaders } from 'axios';

const configuredBase = import.meta.env.VITE_API_BASE_URL || '/api';
export const client = axios.create({
  baseURL: import.meta.env.DEV ? '/api' : configuredBase,
  allowAbsoluteUrls: false,
  timeout: 15_000,
});

let accessToken: string | null = null;
const listeners = new Set<() => void>();

export const tokenStore = {
  set(token: string) { accessToken = token; },
  clear() { accessToken = null; },
  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => { listeners.delete(listener); };
  },
};

client.interceptors.request.use((config) => {
  if (accessToken && !config.headers.has('Authorization') && config.url !== '/auth/token') {
    config.headers.set('Authorization', `Bearer ${accessToken}`);
  }
  return config;
}, undefined, { synchronous: true });

export class ApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message);
    this.name = 'ApiError';
  }
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  if (!axios.isAxiosError(error)) return new ApiError('Something went wrong. Please try again.');
  const status = error.response?.status;
  const detail: unknown = error.response?.data?.detail;
  if (status === 422 && Array.isArray(detail)) {
    // FastAPI validation objects can include the original input, including passwords.
    return new ApiError('Some fields are invalid. Check your entries and try again.', status);
  }
  if (status === 401) {
    return new ApiError(error.config?.url === '/auth/token'
      ? 'The email or password is incorrect, or your account is inactive.'
      : 'Your session is no longer valid. Sign in again.', status);
  }
  if (typeof detail === 'string' && detail.length <= 250 && status && status >= 400 && status < 500) {
    return new ApiError(detail, status);
  }
  if (status === 503 && detail === 'AI analysis is disabled.') return new ApiError(detail, status);
  if (status && status >= 500) return new ApiError('The service is temporarily unavailable. Try again shortly.', status);
  if (!status) return new ApiError('Could not reach PulseFlow AI. Check your connection and try again.');
  return new ApiError('The request could not be completed. Please try again.', status);
}

client.interceptors.response.use(undefined, (error: unknown) => {
  if (axios.isCancel(error)) return Promise.reject(error);
  const safeError = toApiError(error);
  if (safeError.status === 401 && axios.isAxiosError(error) && accessToken) {
    const sent = AxiosHeaders.from(error.config?.headers).get('Authorization');
    if (sent === `Bearer ${accessToken}`) {
      tokenStore.clear();
      listeners.forEach((listener) => listener());
    }
  }
  return Promise.reject(safeError);
});
