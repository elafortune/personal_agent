const BASE = '/api/v1';

async function handleResponse(res: Response) {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function apiChat(message: string) {
  return handleResponse(
    await fetch(`${BASE}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    })
  );
}

export async function apiGemini(
  message: string,
  model: string,
  temperature: number,
  systemPrompt?: string
) {
  return handleResponse(
    await fetch(`${BASE}/gemini`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, model, temperature, system_prompt: systemPrompt || undefined }),
    })
  );
}

export async function apiHealth() {
  return fetch(`${BASE}/health`)
    .then((r) => r.json())
    .catch(() => ({ llm_connected: false, status: 'error' }));
}
