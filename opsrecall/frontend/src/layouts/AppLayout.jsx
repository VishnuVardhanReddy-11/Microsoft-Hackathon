import { NavLink, Outlet } from 'react-router-dom'
import { Activity, LogOut, Settings } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const link = ({ isActive }) =>
  `flex items-center gap-2 rounded-md px-3 py-2 text-sm ${
    isActive ? 'bg-ink-800 text-accent' : 'text-slate-400 hover:text-slate-200'
  }`

export default function AppLayout() {
  const { user, logout } = useAuth()
  return (
    <div className="flex min-h-screen">
      <aside className="w-56 border-r border-edge bg-ink-900 p-4">
        <div className="mb-6 text-lg font-semibold tracking-tight">
          Ops<span className="text-accent">Recall</span>
        </div>
        <nav className="space-y-1">
          <NavLink to="/" end className={link}><Activity size={16} /> System status</NavLink>
          <NavLink to="/settings" className={link}><Settings size={16} /> Settings</NavLink>
        </nav>
        <div className="mt-8 border-t border-edge pt-4 text-xs text-slate-400">
          <div className="truncate text-slate-200">{user.name}</div>
          <div className="truncate">{user.organization.name} · {user.role}</div>
          <button onClick={logout} className="mt-2 flex items-center gap-1 hover:text-slate-200"><LogOut size={12} /> Sign out</button>
        </div>
      </aside>
      <main className="flex-1 p-8"><Outlet /></main>
    </div>
  )
}
