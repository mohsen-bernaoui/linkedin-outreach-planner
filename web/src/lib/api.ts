import createClient from 'openapi-fetch';

import type { components, paths } from './schema';

export type Schema = components['schemas'];
export type Person = Schema['Person'];
export type Message = Schema['Message'];
export type Change = Schema['Change'];
export type Task = Schema['Task'];

export const api = createClient<paths>({ baseUrl: window.location.origin, headers: { 'x-app': 'outreach' } });

function reason(error: unknown, status: number) {
  const detail = (error as { detail?: unknown } | undefined)?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((d: { loc?: unknown[]; msg: string }) => `${d.loc?.at(-1) ?? ''}: ${d.msg}`).join('. ');
  }
  return `The app did not answer (${status}). Check that Docker is running.`;
}

/** The data of a request, or an Error carrying the reason the server gave. */
export async function unwrap<T>(request: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const { data, error, response } = await request;
  if (!response.ok) throw new Error(reason(error, response.status));
  return data as T;
}

export async function uploadExport(file: File): Promise<Task> {
  const body = new FormData();
  body.append('file', file);
  const response = await fetch('/api/data/upload', { method: 'POST', body, headers: { 'x-app': 'outreach' } });
  const data = await response.json().catch(() => undefined);
  if (!response.ok) throw new Error(reason(data, response.status));
  return data;
}

export const fileUrl = (name: string) => `/api/documents/file/${name.split('/').map(encodeURIComponent).join('/')}`;
