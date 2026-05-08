export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  intent?: string;
  confidence?: number;
}

export interface ChatApiResponse {
  response: string;
  session_id: string;
  intent: string;
  confidence: number;
}

export interface GeminiApiResponse {
  response: string;
  model: string;
  session_id: string;
}
