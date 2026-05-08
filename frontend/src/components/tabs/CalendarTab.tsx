import { useState, useCallback } from 'react'
import { apiChat } from '../../api/client'
import ChatPanel from '../ChatPanel'
import { Message } from '../../types'

function newMsg(role: Message['role'], content: string, extra?: Partial<Message>): Message {
  return { id: crypto.randomUUID(), role, content, timestamp: new Date(), ...extra }
}

export default function CalendarTab() {
  const [messages, setMessages] = useState<Message[]>([])
  const [isLoading, setIsLoading] = useState(false)

  const [title, setTitle] = useState('')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [description, setDescription] = useState('')
  const [location, setLocation] = useState('')
  const [deleteId, setDeleteId] = useState('')
  const [maxEvents, setMaxEvents] = useState(10)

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

  const handleListEvents = () => {
    sendToAgent(`Liste mes ${maxEvents} prochains événements Google Calendar.`)
  }

  const handleCreateEvent = () => {
    if (!title.trim() || !start || !end) return
    let msg = `Crée un événement Google Calendar intitulé "${title}" du ${start} au ${end}`
    if (description.trim()) msg += `, description : "${description}"`
    if (location.trim()) msg += `, lieu : "${location}"`
    msg += '.'
    sendToAgent(msg)
  }

  const handleDeleteEvent = () => {
    if (!deleteId.trim()) return
    sendToAgent(`Supprime l'événement Google Calendar avec l'ID : ${deleteId.trim()}`)
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5" style={{ height: 'calc(100vh - 148px)' }}>
      {/* Form */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5 flex flex-col gap-5 overflow-y-auto scrollbar-thin lg:col-span-1">
        <h2 className="text-emerald-400 font-semibold text-xs uppercase tracking-widest">Google Calendar</h2>

        {/* List events */}
        <div className="flex flex-col gap-3 border border-slate-800 rounded-lg p-3">
          <p className="text-sm font-medium text-slate-300">Voir les événements</p>
          <div className="flex flex-col gap-1.5">
            <label className="flex justify-between text-xs text-slate-400">
              <span>Nombre max</span>
              <span className="text-emerald-400 font-semibold">{maxEvents}</span>
            </label>
            <input
              type="range"
              min={1}
              max={25}
              value={maxEvents}
              onChange={(e) => setMaxEvents(Number(e.target.value))}
              className="w-full accent-emerald-500"
            />
          </div>
          <button
            onClick={handleListEvents}
            disabled={isLoading}
            className="w-full bg-emerald-700 hover:bg-emerald-600 disabled:opacity-30 disabled:cursor-not-allowed text-white rounded-lg py-2 text-sm font-medium transition-colors"
          >
            Afficher les événements
          </button>
        </div>

        {/* Create event */}
        <div className="flex flex-col gap-3 border border-slate-800 rounded-lg p-3">
          <p className="text-sm font-medium text-slate-300">Créer un événement</p>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Titre de l'événement *"
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-emerald-500 transition-colors"
          />
          <div className="grid grid-cols-1 gap-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs text-slate-500">Début *</label>
              <input
                type="datetime-local"
                value={start}
                onChange={(e) => setStart(e.target.value)}
                className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-emerald-500 transition-colors"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs text-slate-500">Fin *</label>
              <input
                type="datetime-local"
                value={end}
                onChange={(e) => setEnd(e.target.value)}
                className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-emerald-500 transition-colors"
              />
            </div>
          </div>
          <input
            type="text"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Lieu (optionnel)"
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-emerald-500 transition-colors"
          />
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Description (optionnel)"
            rows={2}
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-emerald-500 transition-colors resize-none"
          />
          <button
            onClick={handleCreateEvent}
            disabled={!title.trim() || !start || !end || isLoading}
            className="w-full bg-emerald-600 hover:bg-emerald-500 disabled:opacity-30 disabled:cursor-not-allowed text-white rounded-lg py-2 text-sm font-medium transition-colors"
          >
            Créer l'événement
          </button>
        </div>

        {/* Delete event */}
        <div className="flex flex-col gap-3 border border-slate-800 rounded-lg p-3">
          <p className="text-sm font-medium text-slate-300">Supprimer un événement</p>
          <input
            type="text"
            value={deleteId}
            onChange={(e) => setDeleteId(e.target.value)}
            placeholder="ID de l'événement"
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-red-500 transition-colors"
          />
          <button
            onClick={handleDeleteEvent}
            disabled={!deleteId.trim() || isLoading}
            className="w-full bg-red-700 hover:bg-red-600 disabled:opacity-30 disabled:cursor-not-allowed text-white rounded-lg py-2 text-sm font-medium transition-colors"
          >
            Supprimer
          </button>
        </div>
      </div>

      {/* Chat */}
      <div className="lg:col-span-2 min-h-0">
        <ChatPanel
          messages={messages}
          onSend={sendToAgent}
          isLoading={isLoading}
          accentBg="bg-emerald-600"
          placeholder="Gérez votre calendrier en langage naturel…"
        />
      </div>
    </div>
  )
}
