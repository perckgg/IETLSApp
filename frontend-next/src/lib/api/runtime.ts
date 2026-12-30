"use client";

import { ApiClient } from "./client";

export const API_BASE_STORAGE_KEY = "linguistnews.apiBaseUrl";
export const DEFAULT_RUNTIME_API_BASE_URL = "http://localhost:8000/api";

export function getStoredApiBaseUrl(): string {
  if (process.env.NEXT_PUBLIC_API_BASE_URL) {
    return process.env.NEXT_PUBLIC_API_BASE_URL;
  }

  if (typeof window === "undefined") {
    return DEFAULT_RUNTIME_API_BASE_URL;
  }

  return (
    window.localStorage.getItem(API_BASE_STORAGE_KEY) ||
    DEFAULT_RUNTIME_API_BASE_URL
  );
}

export function saveApiBaseUrl(value: string): void {
  window.localStorage.setItem(API_BASE_STORAGE_KEY, value.trim().replace(/\/$/, ""));
}

let cachedClient: ApiClient | null = null;
let cachedBaseUrl: string | null = null;

export function runtimeApiClient(): ApiClient {
  const url = getStoredApiBaseUrl();
  if (!cachedClient || cachedBaseUrl !== url) {
    cachedClient = new ApiClient(url);
    cachedBaseUrl = url;
  }
  return cachedClient;
}
