import { useState, useCallback } from 'react'
import { apiChat } from '../../api/client'
import ChatPanel from '../ChatPanel'
import { Message } from '../../types'

function newMsg(role: Message['role'], content: string, extra?: Partial<Message>): Message {
  return { id: crypto.randomUUID(), role, content, timestamp: new Date(), ...extra }
}

export default function ArxivTab() {
  const [messages, setMessages] = useState<Message[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [query, setQuery] = useState('')
  const [maxResults, setMaxResults] = useState(5)
  const [arxivId, setArxivId] = useState('')

  const push = (msg: Message) => setMessages((prev) => [...prev, msg])

  const sendToAgent = useCallback(async (text: string) => {
    push(newMsg('user', text))
    setIsLoading(true)
    try {
      const data = await apiChat(text)
      push(newMsg('assistant', data.response, { intent: data.intent, confidence: data.confidence }))
    } catch (err) {
      push(newMsg('assistant', `Erreur : ${(err as Error).message}`))
    } finally {
      setIsLoading(false)
    }
  }, [])

  const handleSearch = () => {
    if (!query.trim()) return
    sendToAgent(`Recherche sur ArXiv : "${query}", max ${maxResults} résultats. Résume les articles trouvés.`)
  }

  const handleIndex = () => {
    if (!arxivId.trim()) return
    sendToAgent(`Indexe l'article ArXiv ${arxivId.trim()} dans le RAG.`)
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5" style={{ height: 'calc(100vh - 148px)' }}>
      {/* Form */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5 flex flex-col gap-5 overflow-y-auto scrollbar-thin lg:col-span-1">
        <h2 className="text-blue-400 font-semibold text-xs uppercase tracking-widest">Recherche ArXiv</h2>

        <div className="flex flex-col gap-1.5">
          <label className="text-sm text-slate-400">Requête</label>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="ex: vision transformer classification"
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500 transition-colors"
          />
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="flex justify-between text-sm text-slate-400">
            <span>Nombre de résultats</span>
            <span className="text-blue-400 font-semibold">{maxResults}</span>
          </label>
          <input
            type="range"
            min={1}
            max={20}
            value={maxResults}
            onChange={(e) => setMaxResults(Number(e.target.value))}
            className="w-full accent-blue-500"
          />
          <div className="flex justify-between text-xs text-slate-600">
            <span>1</span><span>20</span>
          </div>
        </div>

        <button
          onClick={handleSearch}
          disabled={!query.trim() || isLoading}
          className="w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-30 disabled:cursor-not-allowed text-white rounded-lg py-2.5 text-sm font-medium transition-colors"
        >
          Rechercher
        </button>

        <div className="border-t border-slate-800 pt-4 flex flex-col gap-3">
          <p className="text-xs text-slate-500 font-medium uppercase tracking-widest">Indexer dans RAG</p>
          <input
            type="text"
            value={arxivId}
            onChange={(e) => setArxivId(e.target.value)}
            placeholder="ID ArXiv (ex: 2301.07041)"
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500 transition-colors"
          />
          <button
            onClick={handleIndex}
            disabled={!arxivId.trim() || isLoading}
            className="w-full bg-slate-700 hover:bg-slate-600 disabled:opacity-30 disabled:cursor-not-allowed text-slate-200 rounded-lg py-2 text-sm font-medium transition-colors"
          >
            Indexer l'article
          </button>
        </div>

        <div className="border-t border-slate-800 pt-4 flex flex-col gap-2">
          <p className="text-xs text-slate-500 font-medium uppercase tracking-widest">Actions rapides</p>
          {[
            ["Résumer le dernier indexé", "Résume le dernier article ArXiv indexé dans le RAG."],
            ["Tendances récentes en IA", "Quelles sont les tendances récentes sur ArXiv en intelligence artificielle ? Cherche les 5 derniers papiers importants."],
          ].map(([label, msg]) => (
            <button
              key={label}
              onClick={() => sendToAgent(msg)}
              disabled={isLoading}
              className="text-left text-xs text-slate-500 hover:text-blue-400 disabled:opacity-30 transition-colors py-1 px-1 rounded"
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
          onSend={sendToAgent}
          isLoading={isLoading}
          accentBg="bg-blue-600"
          placeholder="Posez une question sur des articles ArXiv…"
        />
      </div>
    </div>
  )
}
