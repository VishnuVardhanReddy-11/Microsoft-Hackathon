import { useEffect, useState } from 'react'
import { CheckCircle2, CircleSlash, XCircle, Loader2 } from 'lucide-react'
import { getIntegrations } from '../services/api'

const STYLE = {
  ok: { Icon: CheckCircle2, cls: 'text-emerald-400', label: 'Connected' },
  unconfigured: { Icon: CircleSlash, cls: 'text-amber-400', label: 'Not configured' },
  unavailable: { Icon: XCircle, cls: 'text-rose-400', label: 'Unavailable' },
}
const TITLES = { database: 'PostgreSQL', hindsight: 'Hindsight memory', gemini: 'Gemini' }

export default function IntegrationHealth() {
  const [state, setState] = useState({ loading: true, data: null, error: null })

  useEffect(() => {
    getIntegrations()
      .then((data) => setState({ loading: false, data, error: null }))
      .catch(() => setState({ loading: false, data: null, error: 'Cannot reach the OpsRecall API.' }))
  }, [])

  if (state.loading)
    return <div className="flex items-center gap-2 text-slate-400"><Loader2 className="animate-spin" size={16} /> Checking integrations…</div>
  if (state.error)
    return <div role="alert" className="rounded-md border border-rose-500/40 bg-rose-500/10 p-4 text-rose-300">{state.error}</div>

  return (
    <ul className="grid gap-3 sm:grid-cols-3">
      {state.data.integrations.map((i) => {
        const { Icon, cls, label } = STYLE[i.status]
        return (
          <li key={i.name} className="rounded-lg border border-edge bg-ink-900 p-4">
            <div className="mb-1 text-sm text-slate-400">{TITLES[i.name] ?? i.name}</div>
            <div className={`flex items-center gap-2 font-medium ${cls}`}><Icon size={16} /> {label}</div>
            {i.detail && <div className="mt-1 text-xs text-slate-500">{i.detail}</div>}
          </li>
        )
      })}
    </ul>
  )
}
