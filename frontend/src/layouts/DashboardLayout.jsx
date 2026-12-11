
import { NavLink, Outlet } from 'react-router-dom'
import {
  LayoutDashboard,
  GitPullRequest,
  History,
  User,
  LogOut,
  Code2,
  Moon,
  Sun,
  Upload,
  ScanSearch,
} from 'lucide-react'

import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/repositories', label: 'Repositories', icon: GitPullRequest },
  { to: '/start-review', label: 'Upload Code', icon: Upload },
  {
    to: '/similarity-detection',
    label: 'Similarity Detection',
    icon: ScanSearch,
  },
  { to: '/history', label: 'Review History', icon: History },
  { to: '/profile', label: 'Profile', icon: User },
]

export default function DashboardLayout() {
  const { user, logout } = useAuth()

  const [dark, setDark] = useState(
    () => localStorage.getItem('theme') === 'dark'
  )

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, [dark])

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950">

      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-col">

        {/* Logo */}
        <div className="h-16 flex items-center gap-2 px-5 border-b border-slate-200 dark:border-slate-800">
          <Code2 className="w-6 h-6 text-brand-600" />

          <span className="font-bold text-slate-800 dark:text-slate-100 text-sm leading-tight">
            AI Code Review
            <br />
            &amp; Bug Prediction
          </span>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-4 px-3 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Bottom Section */}
        <div className="p-3 border-t border-slate-200 dark:border-slate-800 space-y-2">

          {/* Theme Toggle */}
          <button
            type="button"
            onClick={() => setDark((d) => !d)}
            className="btn-secondary w-full justify-center text-sm"
          >
            {dark ? (
              <Sun className="w-4 h-4" />
            ) : (
              <Moon className="w-4 h-4" />
            )}

            {dark ? 'Light mode' : 'Dark mode'}
          </button>

          {/* User Profile */}
          <NavLink
            to="/profile"
            className="flex items-center gap-3 px-2 py-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            {user?.avatar_url ? (
              <img
                src={user.avatar_url}
                alt={user.username || 'User'}
                className="w-8 h-8 rounded-full object-cover"
              />
            ) : (
              <div className="w-8 h-8 rounded-full bg-brand-100 dark:bg-brand-900 flex items-center justify-center">
                <User className="w-4 h-4 text-brand-600 dark:text-brand-300" />
              </div>
            )}

            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium truncate text-slate-800 dark:text-slate-100">
                {user?.username || 'User'}
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                View Profile
              </p>
            </div>
          </NavLink>

          {/* Logout */}
          <button
            type="button"
            onClick={logout}
            title="Sign out"
            className="flex items-center gap-3 w-full px-3 py-2 rounded-lg text-sm text-slate-500 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-400/10 transition-colors"
          >
            <LogOut className="w-4 h-4" />
            Sign Out
          </button>

        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0">
        <Outlet />
      </main>

    </div>
  )
}
