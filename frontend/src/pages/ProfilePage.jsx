
import { useAuth } from '../context/AuthContext'
import {
  User,
  Mail,
  Github,
  ShieldCheck,
  BrainCircuit,
  Code2,
  GitPullRequest,
  Activity,
  CalendarDays,
  ExternalLink,
} from 'lucide-react'

export default function ProfilePage() {
  const { user } = useAuth()

  const username = user?.username || 'GitHub User'
  const email = user?.email || 'No public email on GitHub'
  const avatar = user?.avatar_url
  const githubUrl = user?.html_url || (
    user?.username
      ? `https://github.com/${user.username}`
      : null
  )

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 p-4 sm:p-8">
      <div className="max-w-5xl mx-auto">

        {/* Page Header */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-3 rounded-xl bg-amber-100 dark:bg-amber-400/10">
              <User className="w-7 h-7 text-amber-600 dark:text-amber-400" />
            </div>

            <div>
              <h1 className="text-2xl sm:text-3xl font-bold text-slate-800 dark:text-slate-100">
                My Profile
              </h1>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                Manage and view your ReviewForge AI account.
              </p>
            </div>
          </div>
        </div>

        {/* Profile Card */}
        <div className="card p-6 sm:p-8 mb-6">
          <div className="flex flex-col sm:flex-row items-center sm:items-start gap-6">

            {/* Avatar */}
            <div className="shrink-0">
              {avatar ? (
                <img
                  src={avatar}
                  alt={`${username}'s profile`}
                  className="w-24 h-24 rounded-full object-cover border-4 border-amber-400/30"
                />
              ) : (
                <div className="w-24 h-24 rounded-full bg-amber-100 dark:bg-amber-400/10 flex items-center justify-center">
                  <User className="w-12 h-12 text-amber-600 dark:text-amber-400" />
                </div>
              )}
            </div>

            {/* User Information */}
            <div className="flex-1 text-center sm:text-left">
              <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2 mb-2">
                <h2 className="text-2xl font-bold text-slate-800 dark:text-slate-100">
                  {username}
                </h2>

                <span className="inline-flex items-center gap-1 text-xs font-medium px-3 py-1 rounded-full bg-emerald-100 text-emerald-700 dark:bg-emerald-400/10 dark:text-emerald-400">
                  <ShieldCheck size={14} />
                  GitHub Connected
                </span>
              </div>

              <p className="text-sm text-slate-500 dark:text-slate-400 flex items-center justify-center sm:justify-start gap-2">
                <Mail size={16} />
                {email}
              </p>

              {githubUrl && (
                <a
                  href={githubUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 mt-4 text-sm font-medium text-amber-600 dark:text-amber-400 hover:underline"
                >
                  <Github size={16} />
                  View GitHub Profile
                  <ExternalLink size={14} />
                </a>
              )}
            </div>
          </div>
        </div>

        {/* Account Details */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">

          <div className="card p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-400/10">
                <User className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              </div>
              <h3 className="font-semibold text-slate-800 dark:text-slate-100">
                Account Information
              </h3>
            </div>

            <div className="space-y-4">
              <div>
                <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">
                  Username
                </p>
                <p className="font-medium text-slate-800 dark:text-slate-100">
                  {username}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">
                  Email Address
                </p>
                <p className="font-medium text-slate-800 dark:text-slate-100 break-all">
                  {email}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">
                  Authentication
                </p>
                <p className="font-medium text-emerald-600 dark:text-emerald-400">
                  GitHub OAuth
                </p>
              </div>
            </div>
          </div>

          <div className="card p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 rounded-lg bg-purple-100 dark:bg-purple-400/10">
                <Activity className="w-5 h-5 text-purple-600 dark:text-purple-400" />
              </div>
              <h3 className="font-semibold text-slate-800 dark:text-slate-100">
                Platform Access
              </h3>
            </div>

            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <GitPullRequest className="w-5 h-5 text-slate-400" />
                <div>
                  <p className="font-medium text-slate-800 dark:text-slate-100">
                    GitHub Repositories
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Repository and pull-request integration
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3">
                <BrainCircuit className="w-5 h-5 text-slate-400" />
                <div>
                  <p className="font-medium text-slate-800 dark:text-slate-100">
                    AI Code Review
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Gemini-powered contextual code analysis
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3">
                <Code2 className="w-5 h-5 text-slate-400" />
                <div>
                  <p className="font-medium text-slate-800 dark:text-slate-100">
                    Code Intelligence
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    CodeBERT vulnerability and similarity analysis
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* About ReviewForge */}
        <div className="card p-6 sm:p-8">
          <div className="flex items-center gap-3 mb-5">
            <div className="p-2 rounded-lg bg-amber-100 dark:bg-amber-400/10">
              <BrainCircuit className="w-6 h-6 text-amber-600 dark:text-amber-400" />
            </div>

            <div>
              <h2 className="font-semibold text-lg text-slate-800 dark:text-slate-100">
                About ReviewForge AI
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                AI-powered code review and analysis platform
              </p>
            </div>
          </div>

          <div className="space-y-4 text-sm text-slate-600 dark:text-slate-300">

            <div className="flex items-start gap-3">
              <ShieldCheck className="w-5 h-5 shrink-0 text-emerald-500 mt-0.5" />
              <p>
                <strong className="text-slate-800 dark:text-slate-100">
                  Vulnerability Detection:
                </strong>{' '}
                Uses a fine-tuned CodeBERT model for source-code vulnerability prediction.
              </p>
            </div>

            <div className="flex items-start gap-3">
              <BrainCircuit className="w-5 h-5 shrink-0 text-purple-500 mt-0.5" />
              <p>
                <strong className="text-slate-800 dark:text-slate-100">
                  AI Code Review:
                </strong>{' '}
                Uses Google's Gemini API for contextual code review, including bugs, security, performance, and code quality.
              </p>
            </div>

            <div className="flex items-start gap-3">
              <Code2 className="w-5 h-5 shrink-0 text-blue-500 mt-0.5" />
              <p>
                <strong className="text-slate-800 dark:text-slate-100">
                  Code Similarity Detection:
                </strong>{' '}
                Uses a Siamese CodeBERT model to compare Python code snippets and identify potentially similar code.
              </p>
            </div>

            <div className="flex items-start gap-3">
              <Github className="w-5 h-5 shrink-0 text-slate-500 mt-0.5" />
              <p>
                <strong className="text-slate-800 dark:text-slate-100">
                  GitHub Integration:
                </strong>{' '}
                Fetches repository, branch, and pull-request information through GitHub OAuth and APIs.
              </p>
            </div>
          </div>

          <div className="mt-6 pt-5 border-t border-slate-200 dark:border-slate-700">
            <p className="text-xs text-slate-400 dark:text-slate-500">
              ReviewForge AI · Intelligent Code Review Platform
            </p>
          </div>
        </div>

      </div>
    </div>
  )
}
