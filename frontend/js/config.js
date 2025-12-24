// API configuration for backend
const API_BASE_URL = 'http://localhost:5000'
const TMDB_IMAGE_BASE = 'https://image.tmdb.org/t/p/w500'

// Check authentication
async function checkAuth() {
  const token = localStorage.getItem('authToken')
  const currentUser = localStorage.getItem('currentUser')
  
  if (!token || !currentUser) return null
  
  return { token, user: JSON.parse(currentUser) }
}

// Redirect if not authenticated
async function requireAuth() {
  const session = await checkAuth()
  if (!session) {
    window.location.href = "login.html"
  }
  return session
}

// Get current user
async function getCurrentUser() {
  const currentUser = localStorage.getItem('currentUser')
  return currentUser ? JSON.parse(currentUser) : null
}
