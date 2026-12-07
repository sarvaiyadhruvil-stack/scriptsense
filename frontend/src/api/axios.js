import axios from 'axios';

// Dev (npm run dev): talk to the local backend on :8000.
// Production build (npm run build): use the same origin that serves the site — the FastAPI
// app serves this frontend, so relative URLs ("/api/...") hit the backend directly.
// An explicit VITE_API_BASE_URL always wins if set.
const baseURL =
    import.meta.env.VITE_API_BASE_URL ??
    (import.meta.env.DEV ? 'http://localhost:8000' : '');

const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
    const token = localStorage.getItem('token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

export default api;
