import { useState, useCallback } from 'react'
import { apiChat } from '../../api/client'
import ChatPanel from '../ChatPanel'
import { Message } from '../../types'

function newMsg(role: Message['role'], content: string, extra?: Partial<Message>): Message {
  return { id: crypto.randomUUID(), role, content, timestamp: new Date(), ...extra }
}

export default function FlashcardTab() {
  const [messages, setMessages] = useState<Message[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [text, setText] = useState('')
  const [numCards, setNumCards] = useState(10)
  const [deckName, setDeckName] = useState('Agent IA — Notes')

  const push = (msg: Message) => setMessages((prev) => [...prev, msg])

  const sendToAgent = useCallback(async (userText: string) => {
    push(newMsg('user', userText))
    setIsLoading(true)
    try {
      const data = await apiChat(userText)
      push(newMsg('assistant', data.response, { intent: data.intent, confidence: data.confidence }))
    } catch (err) {
      push(newMsg('assistant', `Erreur : ${(err as Error).message}`))
    } finally {
      setIsLoading(false)
    }
  }, [])

  const handleGenerate = () => {
    if (!text.trim()) return
    sendToAgent(
      `Génère exactement ${numCards} flashcards depuis ce texte source (deck : "${deckName}") :\n\n${text}`
    )
  }

  const handleExportAnki = () => {
    if (!text.trim()) return
    sendToAgent(
      `Génère ${numCards} flashcards puis exporte-les en fichier Anki (.apkg) avec le deck nommé "${deckName}". Texte source :\n\n${text}`
    )
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5" style={{ height: 'calc(100vh - 148px)' }}>
      {/* Form */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5 flex flex-col gap-5 overflow-y-auto scrollbar-thin lg:col-span-1">
        <h2 className="text-purple-400 font-semibold text-xs uppercase tracking-widest">Générateur de Flashcards</h2>

        <div className="flex flex-col gap-1.5">
          <label className="text-sm text-slate-400">Texte source</label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Collez votre texte, notes ou contenu ici…"
            rows={8}
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition-colors resize-none scrollbar-thin"
          />
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="flex justify-between text-sm text-slate-400">
            <span>Nombre de flashcards</span>
            <span className="text-purple-400 font-semibold">{numCards}</span>
          </label>
          <input
            type="range"
            min={3}
            max={30}
            value={numCards}
            onChange={(e) => setNumCards(Number(e.target.value))}
            className="w-full accent-purple-500"
          />
          <div className="flex justify-between text-xs text-slate-600">
            <span>3</span><span>30</span>
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-sm text-slate-400">Nom du deck Anki</label>
          <input
            type="text"
            value={deckName}
            onChange={(e) => setDeckName(e.target.value)}
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-purple-500 transition-colors"
          />
        </div>

        <div className="flex flex-col gap-2">
          <button
            onClick={handleGenerate}
            disabled={!text.trim() || isLoading}
            className="w-full bg-purple-600 hover:bg-purple-500 disabled:opacity-30 disabled:cursor-not-allowed text-white rounded-lg py-2.5 text-sm font-medium transition-colors"
          >
            Générer les flashcards
          </button>
          <button
            onClick={handleExportAnki}
            disabled={!text.trim() || isLoading}
            className="w-full bg-slate-700 hover:bg-slate-600 disabled:opacity-30 disabled:cursor-not-allowed text-slate-200 rounded-lg py-2.5 text-sm font-medium transition-colors"
          >
            Générer + Exporter Anki (.apkg)
          </button>
        </div>

        <div className="border-t border-slate-800 pt-4 flex flex-col gap-2">
          <p className="text-xs text-slate-500 font-medium uppercase tracking-widest">Actions rapides</p>
          {[
            ["Flashcards sur LangGraph", "Génère 8 flashcards sur LangGraph et ses concepts clés (graphes, nœuds, états, edges)."],
            ["Flashcards sur les Transformers", "Génère 10 flashcards sur l'architecture Transformer (attention, encodeur, décodeur, etc.)."],
          ].map(([label, msg]) => (
            <button
              key={label}
              onClick={() => sendToAgent(msg)}
              disabled={isLoading}
              className="text-left text-xs text-slate-500 hover:text-purple-400 disabled:opacity-30 transition-colors py-1 px-1 rounded"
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
          accentBg="bg-purple-600"
          placeholder="Demandez la génération de flashcards sur n'importe quel sujet…"
        />
      </div>
    </div>
  )
}
