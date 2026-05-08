import { useState, useCallback } from 'react'
import { apiGemini } from '../../api/client'
import ChatPanel from '../ChatPanel'
import { Message } from '../../types'

const MODELS = [
  { id: 'gemini-2.5-flash',     label: 'Gemini 2.5 Flash (défaut)' },
  { id: 'gemini-2.5-pro',       label: 'Gemini 2.5 Pro (puissant)' },
  { id: 'gemini-2.0-flash',     label: 'Gemini 2.0 Flash' },
  { id: 'gemini-2.0-flash-lite', label: 'Gemini 2.0 Flash-Lite (léger)' },
  { id: 'gemini-3-flash-preview', label: 'Gemini 3 Flash (preview)' },
]

function newMsg(role: Message['role'], content: string, extra?: Partial<Message>): Message {
  return { id: crypto.randomUUID(), role, content, timestamp: new Date(), ...extra }
}

export default function GeminiTab() {
  const [messages, setMessages] = useState<Message[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [model, setModel] = useState('gemini-2.5-flash')
  const [temperature, setTemperature] = useState(0.7)
  const [systemPrompt, setSystemPrompt] = useState('')

  const push = (msg: Message) => setMessages((prev) => [...prev, msg])

  const sendToGemini = useCallback(
    async (text: string) => {
      push(newMsg('user', text))
      setIsLoading(true)
      try {
        const data = await apiGemini(text, model, temperature, systemPrompt || undefined)
        push(newMsg('assistant', data.response))
      } catch (err) {
        push(newMsg('assistant', `Erreur : ${(err as Error).message}`))
      } finally {
        setIsLoading(false)
      }
    },
    [model, temperature, systemPrompt]
  )

  const clearChat = () => setMessages([])

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5" style={{ height: 'calc(100vh - 148px)' }}>
      {/* Config panel */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5 flex flex-col gap-5 overflow-y-auto scrollbar-thin lg:col-span-1">
        <div className="flex items-center justify-between">
          <h2 className="text-amber-400 font-semibold text-xs uppercase tracking-widest">Gemini Direct</h2>
          <span className="text-xs text-slate-500 bg-slate-800 px-2 py-0.5 rounded">Google AI</span>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-sm text-slate-400">Modèle</label>
          <select
            value={model}
            onChange={(e) => setModel(e.target.value)}
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-amber-500 transition-colors"
          >
            {MODELS.map((m) => (
              <option key={m.id} value={m.id}>{m.label}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="flex justify-between text-sm text-slate-400">
            <span>Température</span>
            <span className="text-amber-400 font-semibold">{temperature.toFixed(1)}</span>
          </label>
          <input
            type="range"
            min={0}
            max={1}
            step={0.1}
            value={temperature}
            onChange={(e) => setTemperature(Number(e.target.value))}
            className="w-full accent-amber-500"
          />
          <div className="flex justify-between text-xs text-slate-600">
            <span>Précis (0)</span><span>Créatif (1)</span>
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-sm text-slate-400">Prompt système (optionnel)</label>
          <textarea
            value={systemPrompt}
            onChange={(e) => setSystemPrompt(e.target.value)}
            placeholder="Tu es un assistant expert en…"
            rows={5}
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-amber-500 transition-colors resize-none scrollbar-thin"
          />
        </div>

        <button
          onClick={clearChat}
          disabled={messages.length === 0}
          className="w-full bg-slate-800 hover:bg-slate-700 disabled:opacity-30 disabled:cursor-not-allowed text-slate-300 rounded-lg py-2 text-sm font-medium transition-colors"
        >
          Effacer la conversation
        </button>

        <div className="border-t border-slate-800 pt-4 flex flex-col gap-2">
          <p className="text-xs text-slate-500 font-medium uppercase tracking-widest">Prompts rapides</p>
          {[
            ["Résumé exécutif", "Résume le concept d'intelligence artificielle générative en 5 points clés pour un directeur non technique."],
            ["Code Python", "Écris une fonction Python qui fait de la recherche binaire avec des types et des docstrings."],
            ["Brainstorm", "Propose 10 idées innovantes d'applications pour les agents IA autonomes dans l'éducation."],
          ].map(([label, msg]) => (
            <button
              key={label}
              onClick={() => sendToGemini(msg)}
              disabled={isLoading}
              className="text-left text-xs text-slate-500 hover:text-amber-400 disabled:opacity-30 transition-colors py-1 px-1 rounded"
            >
              → {label}
            </button>
          ))}
        </div>
      </div>

      {/* Chat */}
      <div className="lg:col-span-2 min-h-0">
        <ChatPanel
          messages={messages}
          onSend={sendToGemini}
          isLoading={isLoading}
          accentBg="bg-amber-500"
          placeholder="Discutez directement avec Gemini…"
        />
      </div>
    </div>
  )
}
