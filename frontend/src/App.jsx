import { Routes, Route } from 'react-router-dom'
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import AuthCallbackPage from './pages/AuthCallbackPage'
import DashboardPage from './pages/DashboardPage'
import RepositoriesPage from './pages/RepositoriesPage'
import PullRequestsPage from './pages/PullRequestsPage'
import CodeReviewPage from './pages/CodeReviewPage'
import ReviewResultsPage from './pages/ReviewResultsPage'
import ReviewHistoryPage from './pages/ReviewHistoryPage'

import NotFoundPage from './pages/NotFoundPage'
import SimilarityDetection from "./pages/SimilarityDetection";
import DashboardLayout from './layouts/DashboardLayout'
import StartReview from "./pages/StartReview"
import ProfilePage from './pages/ProfilePage'
import ProtectedRoute from './components/ProtectedRoute'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/auth/callback" element={<AuthCallbackPage />} />

      <Route
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/repositories" element={<RepositoriesPage />} />
        <Route path="/repositories/:owner/:repo/pulls" element={<PullRequestsPage />} />
        <Route path="/repositories/:owner/:repo/pulls/:number" element={<CodeReviewPage />} />
        <Route path="/review/:sessionId" element={<ReviewResultsPage />} />
        <Route path="/history" element={<ReviewHistoryPage />} />

        
        <Route
          path="/similarity-detection"
          element={<SimilarityDetection />}
        />
        <Route path="/start-review" element={<StartReview />} />
        <Route path="/profile" element={<ProfilePage />} />
        
      </Route>

      <Route path="*" element={<NotFoundPage />} />

    </Routes>
  )
}
