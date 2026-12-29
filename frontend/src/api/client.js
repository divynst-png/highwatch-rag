const DEFAULT_API_URL = 'http://localhost:8000';

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || DEFAULT_API_URL
).replace(/\/+$/, '');

class ApiError extends Error {
  constructor(message, status = null, isNetworkError = false) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.isNetworkError = isNetworkError;
  }
}

async function request(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  try {
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
    });

    const contentType = response.headers.get('content-type') || '';
    const isJson = contentType.includes('application/json');
    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const detail =
        (isJson && data && (data.detail || data.message)) ||
        `Request failed with status ${response.status}`;
      throw new ApiError(detail, response.status, false);
    }

    return data;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError(
      `Cannot reach the Highwatch backend at ${API_BASE_URL}. Please make sure the FastAPI server is running.`,
      null,
      true
    );
  }
}

export async function checkHealth() {
  return request('/health');
}

export async function getStatus() {
  return request('/status');
}

export async function getDocuments() {
  return request('/documents');
}

export async function askQuestion({ query, topK = 5, filters = null, includeChunks = true }) {
  const cleanFilters = filters
    ? Object.fromEntries(Object.entries(filters).filter(([, v]) => Boolean(v)))
    : null;

  return request('/ask', {
    method: 'POST',
    body: JSON.stringify({
      query,
      top_k: topK,
      filters: cleanFilters && Object.keys(cleanFilters).length > 0 ? cleanFilters : null,
      include_chunks: includeChunks,
    }),
  });
}

export async function syncLocal({
  folderPath = 'data/nimbus_sample_data/drive_upload',
  source = 'local',
  forceFullSync = false,
} = {}) {
  return request('/sync-local', {
    method: 'POST',
    body: JSON.stringify({
      folder_path: folderPath,
      source,
      force_full_sync: forceFullSync,
    }),
  });
}

export async function syncDrive({ folderId = null, forceFullSync = false } = {}) {
  return request('/sync-drive', {
    method: 'POST',
    body: JSON.stringify({
      folder_id: folderId || null,
      force_full_sync: forceFullSync,
    }),
  });
}

export async function clearCache() {
  return request('/cache', { method: 'DELETE' });
}

export async function uploadDocuments(files, folder = 'Uploads') {
  const formData = new FormData();
  for (const file of files) {
    formData.append('files', file);
  }
  formData.append('folder', folder || 'Uploads');

  const url = `${API_BASE_URL}/upload`;
  try {
    const response = await fetch(url, {
      method: 'POST',
      body: formData,
    });

    const contentType = response.headers.get('content-type') || '';
    const isJson = contentType.includes('application/json');
    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const detail =
        (isJson && data && (data.detail || data.message)) ||
        `Upload failed with status ${response.status}`;
      throw new ApiError(detail, response.status, false);
    }

    return data;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError(
      `Cannot reach the Highwatch backend at ${API_BASE_URL}. Please make sure the FastAPI server is running.`,
      null,
      true
    );
  }
}
