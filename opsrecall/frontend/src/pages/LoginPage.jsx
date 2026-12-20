import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { errorMessage } from '../services/api'

const input = 'w-full rounded-md border border-edge bg-ink-950 px-3 py-2 text-sm outline-none focus:border-accent'

export default function LoginPage() {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', organization_name: '', email: '', password: '' })
  const [show, setShow] = useState(false)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const isRegister = mode === 'register'

  async function submit(e) {
    e.preventDefault()
    setError(null)
    if (isRegister && form.password.length < 10) return setError('Password must be at least 10 characters.')
    setBusy(true)
    try {
      if (isRegister) await register(form)
      else await login(form.email, form.password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-xl border border-edge bg-ink-900 p-6">
        <div className="text-xl font-semibold">Ops<span className="text-accent">Recall</span></div>
        <p className="text-sm text-slate-400">{isRegister ? 'Create your organization' : 'Sign in to your workspace'}</p>
        {isRegister && (
          <>
            <label className="block text-sm">Your name<input className={input} value={form.name} onChange={set('name')} required /></label>
            <label className="block text-sm">Organization<input className={input} value={form.organization_name} onChange={set('organization_name')} required /></label>
          </>
        )}
        <label className="block text-sm">Email<input type="email" className={input} value={form.email} onChange={set('email')} required /></label>
        <label className="block text-sm">Password
          <div className="relative">
            <input type={show ? 'text' : 'password'} className={input} value={form.password} onChange={set('password')} required />
            <button type="button" aria-label={show ? 'Hide password' : 'Show password'} onClick={() => setShow(!show)}
              className="absolute right-2 top-2 text-slate-400">{show ? <EyeOff size={16} /> : <Eye size={16} />}</button>
          </div>
        </label>
        {error && <div role="alert" className="rounded-md border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">{error}</div>}
        <button disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-md bg-accent px-3 py-2 text-sm font-medium text-slate-900 disabled:opacity-60">
          {busy && <Loader2 size={14} className="animate-spin" />}{isRegister ? 'Create account' : 'Sign in'}
        </button>
        <button type="button" className="w-full text-sm text-slate-400 hover:text-slate-200"
          onClick={() => { setMode(isRegister ? 'login' : 'register'); setError(null) }}>
          {isRegister ? 'Have an account? Sign in' : 'New here? Create an organization'}
        </button>
      </form>
    </div>
  )
}
