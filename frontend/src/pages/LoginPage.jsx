
import {
  Github,
  Code2,
  ShieldCheck,
  GitPullRequest,
  Sparkles,
  ArrowUpRight,
  ScanSearch,
  Bug,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useState } from 'react'

export default function LoginPage() {
  const { login } = useAuth()
  const [notice] = useState(() => {
    const message = sessionStorage.getItem('auth_notice')
    sessionStorage.removeItem('auth_notice')
    return message
  })

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080c18] text-white">

      {/* Background */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-[-180px] left-[15%] h-[420px] w-[420px] rounded-full bg-indigo-600/15 blur-[130px]" />
        <div className="absolute bottom-[-180px] right-[5%] h-[420px] w-[420px] rounded-full bg-violet-600/10 blur-[130px]" />

        <div
          className="absolute inset-0 opacity-[0.035]"
          style={{
            backgroundImage:
              'linear-gradient(rgba(255,255,255,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.5) 1px, transparent 1px)',
            backgroundSize: '44px 44px',
          }}
        />
      </div>

      <div className="relative z-10 min-h-screen flex flex-col">

        {/* Navbar */}
        <header className="flex items-center justify-between px-6 py-6 sm:px-10 lg:px-16">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-indigo-400/20 bg-indigo-500/10">
              <Code2 className="h-5 w-5 text-indigo-400" />
            </div>
            <span className="text-lg font-bold tracking-tight">
              ReviewForge <span className="text-indigo-400">AI</span>
            </span>
          </div>

          <div className="hidden sm:flex items-center gap-2 text-xs text-slate-400">
            <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_10px_#34d399]" />
            AI code intelligence
          </div>
        </header>

        {/* Main */}
        <section className="flex flex-1 items-center justify-center px-5 py-10 sm:px-8">
          <div className="grid w-full max-w-6xl items-center gap-14 lg:grid-cols-[1.1fr_0.9fr] lg:gap-20">

            {/* Left content */}
            <div className="hidden lg:block">
              <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-indigo-400/20 bg-indigo-500/[0.08] px-4 py-2 text-xs font-medium text-indigo-300">
                <Sparkles className="h-4 w-4" />
                Intelligent code review platform
              </div>

              <h1 className="max-w-xl text-5xl font-bold leading-[1.15] tracking-tight xl:text-6xl">
                Ship better code.
                <br />
                <span className="bg-gradient-to-r from-indigo-400 via-violet-400 to-purple-400 bg-clip-text text-transparent">
                  With confidence.
                </span>
              </h1>

              <p className="mt-6 max-w-lg text-base leading-8 text-slate-400">
                Bring AI-powered code intelligence into your pull request
                workflow. Detect potential bugs, analyze code changes and
                understand your code better.
              </p>

              {/* Feature highlights */}
              <div className="mt-10 grid max-w-lg grid-cols-2 gap-4">
                <div className="rounded-2xl border border-white/[0.07] bg-white/[0.025] p-4">
                  <Bug className="mb-3 h-5 w-5 text-rose-400" />
                  <p className="text-sm font-semibold">Bug Prediction</p>
                  <p className="mt-1 text-xs text-slate-500">
                    Identify potential code defects
                  </p>
                </div>

                <div className="rounded-2xl border border-white/[0.07] bg-white/[0.025] p-4">
                  <ScanSearch className="mb-3 h-5 w-5 text-indigo-400" />
                  <p className="text-sm font-semibold">AI Code Review</p>
                  <p className="mt-1 text-xs text-slate-500">
                    Understand code changes
                  </p>
                </div>
              </div>

              {/* Code decoration */}
              <div className="mt-8 flex items-center gap-3 text-xs text-slate-500">
                <ShieldCheck className="h-4 w-4 text-emerald-400" />
                Secure GitHub authentication
                <span className="text-slate-700">•</span>
                Built for developers
              </div>
            </div>

            {/* Login card */}
            <div className="mx-auto w-full max-w-md">
              <div className="rounded-[28px] border border-white/10 bg-[#101729]/90 p-7 shadow-2xl shadow-black/30 backdrop-blur-xl sm:p-9">

                <div className="mb-8">
                  {notice && (
                    <p role="alert" className="mb-4 rounded-lg border border-amber-400/20 bg-amber-400/10 px-3 py-2 text-sm text-amber-200">
                      {notice}
                    </p>
                  )}
                  <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.05]">
                    <Github className="h-7 w-7 text-white" />
                  </div>

                  <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-indigo-400">
                    Developer workspace
                  </p>

                  <h2 className="text-3xl font-bold tracking-tight">
                    Welcome to ReviewForge
                  </h2>

                  <p className="mt-3 text-sm leading-6 text-slate-400">
                    Connect your GitHub account to bring intelligent
                    code reviews into your development workflow.
                  </p>
                </div>

                <button
                  onClick={login}
                  className="group flex w-full items-center justify-between rounded-xl bg-white px-5 py-4 text-sm font-semibold text-slate-950 transition-all duration-200 hover:bg-indigo-50 hover:shadow-lg hover:shadow-indigo-500/10 active:scale-[0.98]"
                >
                  <span className="flex items-center gap-3">
                    <Github className="h-5 w-5" />
                    Continue with GitHub
                  </span>

                  <ArrowUpRight className="h-4 w-4 transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
                </button>

                <div className="my-7 flex items-center gap-3">
                  <div className="h-px flex-1 bg-white/10" />
                  <span className="text-[10px] font-medium tracking-[0.18em] text-slate-500">
                    WHY CONNECT?
                  </span>
                  <div className="h-px flex-1 bg-white/10" />
                </div>

                <div className="space-y-5">
                  <div className="flex gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-500/10">
                      <GitPullRequest className="h-4 w-4 text-indigo-400" />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-slate-200">
                        Pull request insights
                      </p>
                      <p className="mt-1 text-xs leading-5 text-slate-500">
                        Access authorized repositories and analyze code changes.
                      </p>
                    </div>
                  </div>

                  <div className="flex gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-emerald-500/10">
                      <ShieldCheck className="h-4 w-4 text-emerald-400" />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-slate-200">
                        Secure authorization
                      </p>
                      <p className="mt-1 text-xs leading-5 text-slate-500">
                        Sign in securely through GitHub OAuth.
                      </p>
                    </div>
                  </div>
                </div>

                <p className="mt-8 border-t border-white/[0.07] pt-5 text-center text-[11px] leading-5 text-slate-500">
                  By continuing, you authorize ReviewForge AI to access
                  the GitHub resources you approve.
                </p>
              </div>

              <p className="mt-6 text-center text-xs text-slate-600">
                ReviewForge AI · Intelligent Code Review Platform
              </p>
            </div>
          </div>
        </section>

        {/* Footer */}
        <footer className="px-6 py-5 text-center text-[11px] text-slate-600">
          © {new Date().getFullYear()} ReviewForge AI. Built for better code.
        </footer>
      </div>
    </main>
  )
}
