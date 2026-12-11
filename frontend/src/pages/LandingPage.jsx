
import {
  Code2,
  Github,
  ArrowRight,
  ShieldCheck,
  Sparkles,
  GitPullRequest,
  Bug,
  CheckCircle2,
  FileCode2,
  LockKeyhole,
  ChevronRight,
} from 'lucide-react'

import { useAuth } from '../context/AuthContext'

const FEATURES = [
  {
    icon: Bug,
    number: '01',
    tag: 'MACHINE LEARNING',
    title: 'CodeBERT Bug Prediction',
    description:
      'Identify potentially defective code patterns using transformer-based code analysis.',
  },
  {
    icon: Sparkles,
    number: '02',
    tag: 'GENERATIVE AI',
    title: 'Gemini Contextual Review',
    description:
      'Analyze logic, security, performance, readability and maintainability.',
  },
  {
    icon: GitPullRequest,
    number: '03',
    tag: 'GITHUB INTEGRATION',
    title: 'Pull Request Analysis',
    description:
      'Connect repositories and inspect real GitHub pull requests and code changes.',
  },
]


function ReviewPreview() {
  return (
    <div className="relative mx-auto w-full max-w-[510px] lg:ml-auto">
      <div className="absolute -inset-4 rounded-3xl bg-indigo-600/10 blur-3xl" />

      <div className="relative overflow-hidden rounded-xl border border-slate-700/80 bg-[#0b1220] shadow-2xl shadow-black/30">

        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-500/15">
              <Code2 size={16} className="text-indigo-400" />
            </div>

            <span className="text-xs font-bold text-white">
              ReviewForge <span className="text-indigo-400">AI</span>
            </span>
          </div>

          <span className="rounded-md border border-slate-700 px-2 py-1 text-[9px] text-slate-400">
            DASHBOARD PREVIEW
          </span>
        </div>

        <div className="space-y-3.5 p-4">

          {/* Pull request */}
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="mb-1 flex items-center gap-1.5 text-[10px] text-slate-500">
                <Github size={12} />
                developer / sample-project
              </p>

              <h3 className="text-sm font-semibold text-white">
                Improve authentication flow
              </h3>

              <p className="mt-1 text-[10px] text-slate-500">
                Pull Request #24
              </p>
            </div>

            <span className="flex shrink-0 items-center gap-1.5 rounded-md border border-emerald-500/20 bg-emerald-500/10 px-2 py-1.5 text-[9px] text-emerald-400">
              <GitPullRequest size={12} />
              Open PR
            </span>
          </div>

          {/* Code changes */}
          <div className="overflow-hidden rounded-lg border border-slate-700/70">
            <div className="flex items-center justify-between bg-[#142035] px-3 py-2">
              <span className="flex items-center gap-2 text-[11px] text-slate-300">
                <FileCode2 size={13} className="text-indigo-400" />
                auth_controller.py
              </span>

              <span className="text-[9px] text-slate-500">
                Diff view
              </span>
            </div>

            <div className="space-y-0.5 bg-[#080e19] px-3 py-2.5 font-mono text-[10px] leading-5">
              <div className="flex gap-3 text-slate-400">
                <span className="text-slate-600">18</span>
                <span>def authenticate_user(username):</span>
              </div>

              <div className="flex gap-3 bg-red-500/10 text-red-300">
                <span className="text-red-400">19</span>
                <span>- user = get_user(username)</span>
              </div>

              <div className="flex gap-3 bg-emerald-500/10 text-emerald-300">
                <span className="text-emerald-400">19</span>
                <span>+ user = get_user(username.strip())</span>
              </div>

              <div className="flex gap-3 text-slate-400">
                <span className="text-slate-600">20</span>
                <span>return authenticate(user)</span>
              </div>
            </div>

            <div className="flex gap-4 border-t border-slate-800 bg-[#101a2a] px-3 py-1.5 text-[9px]">
              <span className="text-emerald-400">+1 addition</span>
              <span className="text-red-400">-1 deletion</span>
            </div>
          </div>

          {/* AI review modules */}
          <div className="grid grid-cols-2 gap-2.5">

            <div className="rounded-lg border border-indigo-400/20 bg-indigo-500/[0.07] p-3">
              <div className="flex items-center gap-2">
                <Bug size={15} className="text-indigo-400" />
                <span className="text-xs font-semibold text-white">
                  CodeBERT
                </span>
              </div>

              <p className="mt-2 text-[10px] font-medium text-indigo-300">
                Bug Prediction
              </p>

              <p className="mt-1 text-[9px] leading-4 text-slate-400">
                Potential defect pattern analysis
              </p>
            </div>

            <div className="rounded-lg border border-purple-400/20 bg-purple-500/[0.07] p-3">
              <div className="flex items-center gap-2">
                <Sparkles size={15} className="text-purple-400" />
                <span className="text-xs font-semibold text-white">
                  Gemini AI
                </span>
              </div>

              <p className="mt-2 text-[10px] font-medium text-purple-300">
                Code Review
              </p>

              <p className="mt-1 text-[9px] leading-4 text-slate-400">
                Contextual code quality insights
              </p>
            </div>
          </div>

          {/* Bottom label */}
          <div className="flex items-center gap-2 border-t border-slate-800 pt-3">
            <ShieldCheck size={14} className="text-emerald-400" />
            <span className="text-[10px] text-slate-400">
              Hybrid AI + ML review architecture
            </span>
          </div>

        </div>
      </div>
    </div>
  )
}

export default function LandingPage() {
  const { login } = useAuth()

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080d19] text-white">

      {/* Background */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -left-40 top-20 h-80 w-80 rounded-full bg-indigo-600/10 blur-[110px]" />
        <div className="absolute -right-40 top-60 h-80 w-80 rounded-full bg-purple-600/10 blur-[110px]" />

        <div
          className="absolute inset-0 opacity-[0.08]"
          style={{
            backgroundImage:
              'linear-gradient(rgba(148,163,184,0.12) 1px, transparent 1px), linear-gradient(90deg, rgba(148,163,184,0.12) 1px, transparent 1px)',
            backgroundSize: '48px 48px',
            maskImage: 'linear-gradient(to bottom, black, transparent 85%)',
          }}
        />
      </div>

      {/* Navbar */}
      <header className="relative z-20 border-b border-white/[0.07] bg-[#080d19]/85 backdrop-blur-xl">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-5 py-3 sm:px-8 lg:px-10">

          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-indigo-400/20 bg-indigo-500/15">
              <Code2 size={22} className="text-indigo-300" />
            </div>

            <div>
              <p className="text-base font-bold tracking-tight text-white">
                ReviewForge <span className="text-indigo-400">AI</span>
              </p>

              <p className="text-[9px] font-medium uppercase tracking-[0.2em] text-slate-500">
                Intelligent Code Analysis
              </p>
            </div>
          </div>

          <button
            onClick={login}
            className="group inline-flex items-center gap-2 rounded-xl border border-indigo-400/30 bg-indigo-500 px-4 py-2.5 text-xs font-semibold text-white shadow-lg shadow-indigo-950/30 transition hover:-translate-y-0.5 hover:bg-indigo-400 sm:text-sm"
          >
            <Github size={16} />
            Connect GitHub
            <ArrowRight
              size={14}
              className="transition-transform group-hover:translate-x-1"
            />
          </button>

        </nav>
      </header>

      {/* Hero */}
      <section className="relative z-10 mx-auto grid max-w-7xl items-center gap-10 px-5 pb-14 pt-12 sm:px-8 sm:pt-16 lg:grid-cols-[0.9fr_1.1fr] lg:gap-10 lg:px-10 lg:pb-16 lg:pt-16">

        <div>
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-indigo-400/20 bg-indigo-500/[0.08] px-3 py-1.5">
            <span className="h-2 w-2 rounded-full bg-indigo-400" />

            <span className="text-[10px] font-semibold uppercase tracking-[0.15em] text-indigo-200">
              Hybrid AI + Machine Learning
            </span>
          </div>

          <h1 className="max-w-2xl text-4xl font-extrabold leading-[1.12] tracking-tight text-white sm:text-5xl lg:text-[3.5rem]">
            Your code deserves

            <span className="mt-2 block bg-gradient-to-r from-indigo-300 via-violet-400 to-purple-400 bg-clip-text text-transparent">
              a smarter review.
            </span>
          </h1>

          <p className="mt-5 max-w-xl text-sm leading-7 text-slate-400 sm:text-base">
            ReviewForge AI combines machine learning and generative AI
            to help developers examine code changes, identify potential
            defects and understand code quality through intelligent reviews.
          </p>

          <button
            onClick={login}
            className="group mt-7 inline-flex items-center justify-center gap-3 rounded-xl bg-indigo-500 px-5 py-3 text-sm font-semibold text-white shadow-xl shadow-indigo-950/40 transition hover:-translate-y-1 hover:bg-indigo-400"
          >
            <Github size={18} />
            Get Started with GitHub

            <ArrowRight
              size={16}
              className="transition-transform group-hover:translate-x-1"
            />
          </button>

          <div className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-[11px] text-slate-500">
            <span className="flex items-center gap-1.5">
              <CheckCircle2 size={13} className="text-emerald-400" />
              GitHub integration
            </span>

            <span className="flex items-center gap-1.5">
              <CheckCircle2 size={13} className="text-emerald-400" />
              AI-powered insights
            </span>
          </div>
        </div>

        <ReviewPreview />

      </section>

      {/* Technology strip */}
      <section className="relative z-10 border-y border-white/[0.07] bg-white/[0.02]">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-center gap-x-8 gap-y-4 px-5 py-4 sm:px-8 lg:justify-between lg:px-10">

          <p className="text-[9px] font-semibold uppercase tracking-[0.18em] text-slate-500">
            Technology behind the platform
          </p>

          <div className="flex flex-wrap items-center justify-center gap-6 sm:gap-9">
            <span className="flex items-center gap-2 text-xs font-semibold text-slate-300">
              <Bug size={15} className="text-indigo-400" />
              CodeBERT
            </span>

            <span className="flex items-center gap-2 text-xs font-semibold text-slate-300">
              <Sparkles size={15} className="text-purple-400" />
              Gemini AI
            </span>

            <span className="flex items-center gap-2 text-xs font-semibold text-slate-300">
              <Github size={15} />
              GitHub API
            </span>

            <span className="flex items-center gap-2 text-xs font-semibold text-slate-300">
              <LockKeyhole size={15} className="text-emerald-400" />
              Secure Authentication
            </span>
          </div>

        </div>
      </section>

      {/* Features */}
      <section className="relative z-10 mx-auto max-w-7xl px-5 py-12 sm:px-8 lg:px-10 lg:py-14">

        <div className="mb-8">
          <p className="mb-2 text-[10px] font-bold uppercase tracking-[0.2em] text-indigo-400">
            Core Capabilities
          </p>

          <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Intelligent code analysis, simplified.
          </h2>

          <p className="mt-2 max-w-xl text-sm text-slate-400">
            Two complementary AI approaches connected to your GitHub workflow.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          {FEATURES.map((feature) => {
            const Icon = feature.icon

            return (
              <div
                key={feature.number}
                className="group rounded-2xl border border-slate-800 bg-[#0d1525] p-5 transition duration-300 hover:-translate-y-1 hover:border-indigo-400/40 hover:bg-[#111c30]"
              >
                <div className="mb-5 flex items-center justify-between">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-indigo-400/20 bg-indigo-500/10">
                    <Icon size={20} className="text-indigo-300" />
                  </div>

                  <span className="text-xs font-bold tracking-widest text-slate-600">
                    {feature.number}
                  </span>
                </div>

                <p className="mb-2 text-[9px] font-bold tracking-[0.15em] text-indigo-400">
                  {feature.tag}
                </p>

                <h3 className="text-base font-bold text-white">
                  {feature.title}
                </h3>

                <p className="mt-2 text-xs leading-6 text-slate-400">
                  {feature.description}
                </p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/[0.07]">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-5 py-4 text-center sm:flex-row sm:px-8 sm:text-left lg:px-10">

          <div className="flex items-center gap-2">
            <Code2 size={16} className="text-indigo-400" />

            <span className="text-xs font-semibold text-slate-300">
              ReviewForge AI
            </span>
          </div>

          <p className="text-[10px] text-slate-500">
            Hybrid AI Code Review &amp; Bug Prediction
          </p>

        </div>
      </footer>

    </main>
  )
}
