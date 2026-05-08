import { Message } from '../types'

interface Props {
  message: Message
  accentBg: string
}

export default function MessageBubble({ message, accentBg }: Props) {
  const isUser = message.role === 'user'

  const formatted = message.content
    .split('\n')
    .map((line, i) => (
      <span key={i}>
        {line}
        {i < message.content.split('\n').length - 1 && <br />}
      </span>
    ))

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
      <div
        className={`w-7 h-7 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-medium ${
          isUser ? `${accentBg} text-white` : 'bg-slate-700 text-slate-300'
        }`}
      >
        {isUser ? 'Moi' : 'IA'}
      </div>

      <div className={`max-w-[80%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        <div
          className={`rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
            isUser
              ? `${accentBg} text-white rounded-tr-sm`
              : 'bg-slate-800 text-slate-100 rounded-tl-sm'
          }`}
        >
          {formatted}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-600">
            {message.timestamp.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
          </span>
          {message.intent && (
            <span className="text-xs text-slate-600 bg-slate-800 px-1.5 py-0.5 rounded">
              {message.intent} {message.confidence != null && `(${Math.round(message.confidence * 100)}%)`}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}
