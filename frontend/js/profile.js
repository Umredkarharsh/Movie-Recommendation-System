let currentUser = null

// Initialize profile page
async function initProfile() {
  const token = localStorage.getItem('authToken')
  if (!token) {
    window.location.href = "login.html"
    return
  }

  // Get current user from localStorage
  const userStr = localStorage.getItem('currentUser')
  if (!userStr) {
    window.location.href = "login.html"
    return
  }
  currentUser = JSON.parse(userStr)

  // Set user avatar
  const avatar = document.getElementById("user-avatar")
  const profileAvatar = document.getElementById("profile-avatar")
  const initial = currentUser.email[0].toUpperCase()
  avatar.textContent = initial
  profileAvatar.textContent = initial

  // Add logout handler
  document.getElementById("user-menu").addEventListener("click", () => {
    if (confirm("Sign out?")) {
      localStorage.removeItem('authToken')
      localStorage.removeItem('currentUser')
      window.location.href = "login.html"
    }
  })

  document.getElementById("logout-btn").addEventListener("click", async () => {
    localStorage.removeItem('authToken')
    localStorage.removeItem('currentUser')
    window.location.href = "login.html"
  })

  // Load profile data
  await loadProfileData()
}

// Load profile data
async function loadProfileData() {
  try {
    // Set profile name and email
    document.getElementById("profile-name").textContent = currentUser.fullName || currentUser.email
    document.getElementById("profile-email").textContent = currentUser.email

    // Get user ratings from localStorage
    const userRatings = JSON.parse(localStorage.getItem('movieRatings') || '{}')
    const ratedMovieIds = Object.keys(userRatings).map(id => parseInt(id))

    // Calculate statistics
    const moviesRated = ratedMovieIds.length
    const ratingsArray = Object.values(userRatings)
    const avgRating = moviesRated > 0 
      ? (ratingsArray.reduce((sum, r) => sum + r, 0) / moviesRated).toFixed(1) 
      : 0

    // Update stats
    document.getElementById("movies-rated").textContent = moviesRated
    document.getElementById("avg-rating").textContent = avgRating
    document.getElementById("favorite-genre").textContent = "-"

    // Fetch rated movies details from TMDB
    if (ratedMovieIds.length > 0) {
      const moviePromises = ratedMovieIds.slice(0, 10).map(async (movieId) => {
        try {
          const response = await fetch(`https://api.themoviedb.org/3/movie/${movieId}?api_key=f2cbed614820967b5ec2a6b1ea56abd7`)
          return await response.json()
        } catch (error) {
          console.error('Error fetching movie:', movieId, error)
          return null
        }
      })

      const movies = await Promise.all(moviePromises)
      const validMovies = movies.filter(m => m !== null)
      
      // Display recent movies
      displayRecentMovies(validMovies)
    } else {
      document.getElementById("recent-movies").innerHTML = '<p style="padding: 20px; color: #808080;">No rated movies yet.</p>'
    }
  } catch (error) {
    console.error("Error loading profile:", error)
  }
}

// Display recent movies
function displayRecentMovies(movies) {
  const container = document.getElementById("recent-movies")
  const userRatings = JSON.parse(localStorage.getItem('movieRatings') || '{}')

  if (movies.length === 0) {
    container.innerHTML = '<p style="color: var(--netflix-gray); padding: 20px;">No rated movies yet.</p>'
    return
  }

  container.innerHTML = movies
    .map((movie) => {
      if (!movie) return ""
      const posterUrl = movie.poster_path 
        ? `${TMDB_IMAGE_BASE}${movie.poster_path}` 
        : "/placeholder.svg?height=300&width=200"
      const releaseYear = movie.release_date ? movie.release_date.split('-')[0] : ''
      const rating = userRatings[movie.id] || 0

      return `
      <div class="movie-card">
        <img src="${posterUrl}" 
             alt="${movie.title}" 
             class="movie-poster"
             loading="lazy">
        <div class="user-rating-badge">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"/>
          </svg>
          ${rating}
        </div>
        <div class="movie-overlay">
          <div class="movie-title">${movie.title}</div>
          <div class="movie-meta">
            ${releaseYear} ${movie.vote_average ? "• ⭐ " + movie.vote_average.toFixed(1) : ""}
          </div>
        </div>
      </div>
    `
    })
    .join("")
}

// Initialize on page load
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initProfile)
} else {
  initProfile()
}
