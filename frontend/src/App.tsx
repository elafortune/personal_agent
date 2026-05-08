import { useState, useEffect } from 'react'
import { apiHealth } from './api/client'
import ArxivTab from './components/tabs/ArxivTab'
import FlashcardTab from './components/tabs/FlashcardTab'
import CalendarTab from './components/tabs/CalendarTab'
import GeminiTab from './components/tabs/GeminiTab'

type Tab = 'arxiv' | 'flashcard' | 'calendar' | 'gemini'

const TABS: { id: Tab; label: string; emoji: string; activeClass: string; dotClass: string }[] = [
  { id: 'arxiv',     label: 'ArXiv',      emoji: '📄', activeClass: 'border-blue-500 text-blue-400',    dotClass: 'bg-blue-500' },
  { id: 'flashcard', label: 'Flashcards', emoji: '🃏', activeClass: 'border-purple-500 text-purple-400', dotClass: 'bg-purple-500' },
  { id: 'calendar',  label: 'Calendrier', emoji: '📅', activeClass: 'border-emerald-500 text-emerald-400', dotClass: 'bg-emerald-500' },
  { id: 'gemini',    label: 'Gemini',     emoji: '✨', activeClass: 'border-amber-500 text-amber-400',   dotClass: 'bg-amber-500' },
]

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>('arxiv')
  const [llmConnected, setLlmConnected] = useState<boolean | null>(null)

  useEffect(() => {
    apiHealth().then((data) => setLlmConnected(data.llm_connected))
  }, [])

  return (
    <div className="min-h-screen flex flex-col bg-slate-950">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-lg font-bold text-slate-100">Agent IA</span>
            <span className="text-slate-600 text-sm hidden sm:block">— Dashboard</span>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span
              className={`w-2 h-2 rounded-full ${
                llmConnected === null
                  ? 'bg-slate-500 animate-pulse'
                  : llmConnected
                  ? 'bg-emerald-500'
                  : 'bg-red-500'
              }`}
            />
            <span className="text-slate-400">
              {llmConnected === null ? 'Vérification…' : llmConnected ? 'LLM connecté' : 'LLM hors ligne'}
            </span>
          </div>
        </div>
      </header>

      {/* Tab bar */}
      <div className="border-b border-slate-800 bg-slate-900/50">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex overflow-x-auto">
            {TABS.map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`flex items-center gap-2 px-5 py-3.5 text-sm font-medium border-b-2 transition-all whitespace-nowrap ${
                  activeTab === t.id
                    ? t.activeClass
                    : 'border-transparent text-slate-500 hover:text-slate-300'
                }`}
              >
                <span>{t.emoji}</span>
                {t.label}
                {activeTab === t.id && (
                  <span className={`w-1.5 h-1.5 rounded-full ${t.dotClass}`} />
                )}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-5">
        {activeTab === 'arxiv'     && <ArxivTab />}
        {activeTab === 'flashcard' && <FlashcardTab />}
        {activeTab === 'calendar'  && <CalendarTab />}
        {activeTab === 'gemini'    && <GeminiTab />}
      </main>
    </div>
  )
}
