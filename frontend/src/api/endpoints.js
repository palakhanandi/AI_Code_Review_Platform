import api, { API_BASE_URL } from './client'

export const authApi = {
  githubLoginUrl: () => `${API_BASE_URL}/auth/github`,
  me: () => api.get('/auth/me'),
}

export const githubApi = {
  listRepos: () => api.get('/github/repos'),
  listPullRequests: (owner, repo, state = 'open') =>
    api.get(`/github/repos/${owner}/${repo}/pulls`, { params: { state } }),
  getPullRequest: (owner, repo, number) =>
    api.get(`/github/repos/${owner}/${repo}/pulls/${number}`),
}

export const reviewApi = {
  runReview: (owner, repo, prNumber) =>
    api.post('/review', { owner, repo, pr_number: prNumber }),
  getReview: (sessionId) => api.get(`/review/${sessionId}`),
   deleteHistory: (id) => api.delete(`/reviews/${id}`),
  downloadReport: (sessionId) =>
    api.get(`/review/${sessionId}/report`, { responseType: 'blob' }),
  getHistory: () => api.get('/history'),
}
