import axios from 'axios';
import { QueryResponse } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export async function queryAnalyst(question: string, userId: string): Promise<QueryResponse> {
  const response = await api.post<QueryResponse>('/api/query', {
    question,
    user_id: userId,
    show_sql: true,
    show_transparency: true,
  });

  return response.data;
}

export async function healthCheck(): Promise<{ status: string }> {
  const response = await api.get('/health');
  return response.data;
}
