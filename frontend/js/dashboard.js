let currentUser = null
let allMovies = []
let userRatings = {}
let genres = []
let isInitializing = false
let isInitialized = false

// Initialize dashboard
async function initDashboard() {
  // Prevent multiple simultaneous initializations
  if (isInitializing) {
    console.log('Already initializing, skipping...')
    return
  }
  if (isInitialized) {
    console.log('Already initialized, skipping...')
    return
  }
  
  isInitializing = true
  console.log('Initializing dashboard...')
  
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
  console.log('Current user:', currentUser)

  // Set user avatar
  const avatar = document.getElementById("user-avatar")
  if (avatar) {
    avatar.textContent = currentUser.email[0].toUpperCase()
  }

  // Add logout handler
  const userMenu = document.getElementById("user-menu")
  if (userMenu) {
    // Remove any existing listeners by cloning the element
    const newUserMenu = userMenu.cloneNode(true)
    userMenu.parentNode.replaceChild(newUserMenu, userMenu)
    
    newUserMenu.addEventListener("click", () => {
      if (confirm("Sign out?")) {
        localStorage.removeItem('authToken')
        localStorage.removeItem('currentUser')
        window.location.href = "login.html"
      }
    })
  }

  // Setup search functionality
  setupSearch()

  // Navbar scroll effect
  window.addEventListener("scroll", () => {
    const navbar = document.getElementById("navbar")
    if (navbar) {
      if (window.scrollY > 50) {
        navbar.classList.add("scrolled")
      } else {
        navbar.classList.remove("scrolled")
      }
    }
  })

  // Load data
  try {
    await loadMovies()
    isInitialized = true
    console.log('Dashboard loaded successfully!')
  } catch (error) {
    console.error('Dashboard initialization failed:', error)
    // Set flags even on error to prevent infinite retries
    isInitialized = true
  } finally {
    isInitializing = false
  }

  // Setup recommendation button
  const genBtn = document.getElementById("generate-btn")
  if (genBtn) {
    genBtn.addEventListener("click", generateRecommendations)
  }
}

// Load movies and ratings
async function loadMovies() {
  try {
    console.log('Loading movies...')
    const token = localStorage.getItem('authToken')
    
    // Load user ratings from backend
    try {
      const ratingsResponse = await fetch(`${API_BASE_URL}/api/ratings/my-ratings`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      if (ratingsResponse.ok) {
        const ratingsData = await ratingsResponse.json()
        userRatings = {}
        ratingsData.forEach(r => {
          userRatings[r.movie_id] = r.rating
        })
        // Also cache in localStorage
        localStorage.setItem('movieRatings', JSON.stringify(userRatings))
      } else {
        // Fallback to localStorage if backend fails
        userRatings = JSON.parse(localStorage.getItem('movieRatings') || '{}')
      }
    } catch (error) {
      console.error('Failed to load ratings from backend:', error)
      userRatings = JSON.parse(localStorage.getItem('movieRatings') || '{}')
    }

    // Fetch genres
    const genresResponse = await fetch(`${API_BASE_URL}/api/genres`)
    if (!genresResponse.ok) throw new Error('Failed to fetch genres')
    const genresData = await genresResponse.json()
    genres = genresData.genres

    // Fetch top rated movies
    const topRatedResponse = await fetch(`${API_BASE_URL}/api/movies/top-rated`)
    if (!topRatedResponse.ok) throw new Error('Failed to fetch top rated movies')
    const topRatedData = await topRatedResponse.json()
    
    // Fetch popular movies
    const popularResponse = await fetch(`${API_BASE_URL}/api/movies/popular`)
    if (!popularResponse.ok) throw new Error('Failed to fetch popular movies')
    const popularData = await popularResponse.json()

    // Combine and store all movies
    allMovies = [...(topRatedData.results || []), ...(popularData.results || [])]

    // Display movies
    displayTopRated((topRatedData.results || []).slice(0, 10))
    displayRatedMovies()
    await displayMoviesByGenre()
    
    console.log('Dashboard loaded successfully!')
  } catch (error) {
    console.error("Error loading movies:", error)
    // Show error message to user
    const container = document.getElementById("top-rated-movies")
    if (container) {
      container.innerHTML = `
        <p style="color: red; padding: 20px;">
          ❌ Error loading movies: ${error.message}<br><br>
          Make sure backend server is running on port 5000
        </p>`
    }
    // Re-throw to be caught by initDashboard
    throw error
  }
}

// Display top rated movies
function displayTopRated(movies) {
  const container = document.getElementById("top-rated-movies")
  if (!container) return
  
  if (!movies || movies.length === 0) {
    container.innerHTML = '<p style="color: white; padding: 20px;">No movies to display</p>'
    return
  }
  
  container.innerHTML = movies.map((movie) => createMovieCard(movie)).join("")
  attachRatingHandlers()
}

// Display rated movies
function displayRatedMovies() {
  const ratedMovieIds = Object.keys(userRatings).map(id => parseInt(id))
  const ratedMovies = allMovies.filter(m => ratedMovieIds.includes(m.id))
  
  const section = document.getElementById("rated-section")
  if (!section) return
  
  if (ratedMovies.length === 0) {
    section.style.display = "none"
    return
  }

  section.style.display = "block"
  const container = document.getElementById("rated-movies")
  if (container) {
    container.innerHTML = ratedMovies.map((movie) => createMovieCard(movie)).join("")
    attachRatingHandlers()
  }
}

// Display movies by genre
async function displayMoviesByGenre() {
  const container = document.getElementById("genre-sections")
  if (!container) return
  
  let sectionsHTML = ''

  // Show first 5 genres
  for (let genre of genres.slice(0, 5)) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/movies/genre/${genre.id}?page=1`)
      if (!response.ok) {
        continue
      }
      const data = await response.json()
      const genreMovies = (data.results || []).slice(0, 10)

      sectionsHTML += `
        <div class="movie-section">
          <div class="section-header">
            <h2>${genre.name}</h2>
          </div>
          <div class="movie-row">
            ${genreMovies.map((movie) => createMovieCard(movie)).join("")}
          </div>
        </div>
      `
    } catch (error) {
      console.error(`Error loading ${genre.name} movies:`, error)
    }
  }

  container.innerHTML = sectionsHTML
  attachRatingHandlers()
}

// Create movie card HTML
function createMovieCard(movie) {
  const userRating = userRatings[movie.id] || 0
  const posterUrl = movie.poster_path 
    ? `${TMDB_IMAGE_BASE}${movie.poster_path}` 
    : "https://via.placeholder.com/200x300/333/fff?text=No+Poster"
  const releaseYear = movie.release_date ? movie.release_date.split('-')[0] : ''
  const rating = movie.vote_average ? movie.vote_average.toFixed(1) : ''

  return `
    <div class="movie-card" data-movie-id="${movie.id}">
      <img src="${posterUrl}" 
           alt="${movie.title}" 
           class="movie-poster"
           loading="lazy"
           onerror="this.src='https://via.placeholder.com/200x300/333/fff?text=No+Poster'"
           onclick="showMovieDetails(${movie.id})"
           style="cursor: pointer;">
      ${
        userRating > 0
          ? `
        <div class="user-rating-badge">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"/>
          </svg>
          ${userRating}
        </div>
      `
          : ""
      }
      <div class="movie-overlay">
        <div class="movie-title">${movie.title}</div>
        <div class="movie-meta">
          ${releaseYear} ${rating ? "• ⭐ " + rating : ""}
        </div>
        <div class="rating-stars" data-movie-id="${movie.id}">
          ${[1, 2, 3, 4, 5]
            .map(
              (star) => `
            <div class="star" data-rating="${star}">
              <svg viewBox="0 0 24 24" fill="${star <= userRating ? "currentColor" : "none"}" 
                   stroke="currentColor" stroke-width="2" style="color: ${star <= userRating ? "#E50914" : "#808080"}">
                <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"/>
              </svg>
            </div>
          `,
            )
            .join("")}
        </div>
      </div>
    </div>
  `
}

// Attach rating handlers
function attachRatingHandlers() {
  document.querySelectorAll(".star").forEach((star) => {
    // Remove existing listeners by cloning
    const newStar = star.cloneNode(true)
    star.parentNode.replaceChild(newStar, star)
    
    newStar.addEventListener("click", async (e) => {
      e.preventDefault()
      e.stopPropagation()
      const rating = parseInt(newStar.dataset.rating)
      const movieId = parseInt(newStar.closest(".rating-stars").dataset.movieId)
      console.log('Rating movie:', movieId, 'with', rating, 'stars')
      await rateMovie(movieId, rating)
    })
  })
}

// Rate a movie
async function rateMovie(movieId, rating) {
  try {
    console.log('Saving rating:', { movieId, rating })
    const token = localStorage.getItem('authToken')
    
    if (!token) {
      console.error('No auth token found')
      alert('Please log in again')
      window.location.href = 'login.html'
      return
    }
    
    // Send rating to backend
    const response = await fetch(`${API_BASE_URL}/api/ratings`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ movie_id: movieId, rating })
    })

    console.log('Rating response status:', response.status)
    
    if (!response.ok) {
      const errorData = await response.json()
      console.error('Rating error:', errorData)
      throw new Error('Failed to save rating')
    }

    const result = await response.json()
    console.log('Rating saved:', result)

    // Also store in localStorage for quick access
    userRatings[movieId] = rating
    localStorage.setItem('movieRatings', JSON.stringify(userRatings))

    // Reload to update UI
    window.location.reload()
  } catch (error) {
    console.error("Error rating movie:", error)
    alert('Failed to save rating. Please try again.')
  }
}

// Generate recommendations
async function generateRecommendations() {
  const btn = document.getElementById("generate-btn")
  const text = document.getElementById("generate-text")
  const loading = document.getElementById("generate-loading")

  if (!btn || !text || !loading) return

  btn.disabled = true
  text.classList.add("hidden")
  loading.classList.remove("hidden")

  try {
    const token = localStorage.getItem('authToken')
    
    // Call hybrid recommendation API
    const response = await fetch(`${API_BASE_URL}/api/recommendations/hybrid?n=12&model_weight=0.5`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })

    if (!response.ok) {
      throw new Error('Failed to generate recommendations')
    }

    const data = await response.json()
    const recommendations = data.recommendations || []

    if (recommendations.length === 0) {
      const container = document.getElementById("recommendations-container")
      if (container) {
        container.innerHTML = `
          <div class="empty-state">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"/>
            </svg>
            <p>Rate some movies to get personalized recommendations!</p>
          </div>
        `
      }
      return
    }

    const container = document.getElementById("recommendations-container")
    if (container) {
      // Show recommendation method
      let methodBadge = ''
      if (data.recommendation_method === 'hybrid') {
        methodBadge = '<span style="background: #4CAF50; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px; margin-left: 10px;">🤖 AI + Collaborative</span>'
      } else if (data.recommendation_method === 'cold_start') {
        methodBadge = '<span style="background: #2196F3; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px; margin-left: 10px;">🌟 Popular Picks</span>'
      }
      
      container.innerHTML = `
        <div style="margin-bottom: 15px; color: #b3b3b3; font-size: 14px;">
          Based on your ratings${methodBadge}
        </div>
        <div class="movie-row" style="display: flex; gap: 8px; overflow-x: auto;">
          ${recommendations.map(movie => createMovieCard(movie)).join('')}
        </div>
      `
      attachRatingHandlers()
    }
  } catch (error) {
    console.error("Error generating recommendations:", error)
  } finally {
    btn.disabled = false
    text.classList.remove("hidden")
    loading.classList.add("hidden")
  }
}

// Setup search functionality
function setupSearch() {
  const searchBtn = document.getElementById('search-btn')
  const searchInput = document.getElementById('search-input')
  
  if (searchBtn && searchInput) {
    searchBtn.addEventListener('click', performSearch)
    searchInput.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') {
        performSearch()
      }
    })
  }
}

// Perform search
async function performSearch() {
  const searchInput = document.getElementById('search-input')
  const query = searchInput.value.trim()
  
  if (!query) return
  
  try {
    console.log('Searching for:', query)
    const response = await fetch(`${API_BASE_URL}/api/movies/search?query=${encodeURIComponent(query)}`)
    const data = await response.json()
    
    displaySearchResults(data.results, query)
  } catch (error) {
    console.error('Error searching movies:', error)
  }
}

// Display search results
function displaySearchResults(movies, query) {
  const mainContent = document.getElementById('main-content')
  
  if (!movies || movies.length === 0) {
    mainContent.innerHTML = `
      <div class="search-results">
        <h2>Search Results for "${query}"</h2>
        <p style="color: #808080; padding: 40px; text-align: center;">No movies found matching "${query}"</p>
        <button onclick="location.reload()" class="btn-secondary">Back to Dashboard</button>
      </div>
    `
    return
  }
  
  mainContent.innerHTML = `
    <div class="search-results">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
        <h2>Search Results for "${query}" (${movies.length} movies)</h2>
        <button onclick="location.reload()" class="btn-secondary">Back to Dashboard</button>
      </div>
      <div class="movie-grid">
        ${movies.map(movie => createMovieCard(movie)).join('')}
      </div>
    </div>
  `
  attachRatingHandlers()
}

// Show movie details
async function showMovieDetails(movieId) {
  try {
    console.log('Fetching movie details for:', movieId)
    
    // Fetch movie details from TMDB
    const response = await fetch(`https://api.themoviedb.org/3/movie/${movieId}?api_key=f2cbed614820967b5ec2a6b1ea56abd7&append_to_response=credits,videos`)
    const movie = await response.json()
    
    console.log('Movie details:', movie)
    
    // Create modal
    const modal = document.createElement('div')
    modal.className = 'movie-details-modal'
    modal.innerHTML = `
      <div class="modal-backdrop" onclick="closeMovieDetails()"></div>
      <div class="modal-content">
        <button class="modal-close" onclick="closeMovieDetails()">×</button>
        <div class="modal-body">
          <div class="modal-poster">
            <img src="${movie.poster_path ? TMDB_IMAGE_BASE + movie.poster_path : 'https://via.placeholder.com/300x450?text=No+Image'}" alt="${movie.title}">
          </div>
          <div class="modal-info">
            <h1>${movie.title}</h1>
            <div class="modal-meta">
              <span class="rating">⭐ ${movie.vote_average ? movie.vote_average.toFixed(1) : 'N/A'}/10</span>
              <span>${movie.release_date ? movie.release_date.split('-')[0] : 'N/A'}</span>
              <span>${movie.runtime ? movie.runtime + ' min' : ''}</span>
            </div>
            
            <div class="modal-section">
              <h3>Overview</h3>
              <p>${movie.overview || 'No overview available.'}</p>
            </div>
            
            ${movie.genres && movie.genres.length > 0 ? `
            <div class="modal-section">
              <h3>Genres</h3>
              <div class="genre-tags">
                ${movie.genres.map(g => `<span class="genre-tag">${g.name}</span>`).join('')}
              </div>
            </div>
            ` : ''}
            
            ${movie.credits && movie.credits.cast && movie.credits.cast.length > 0 ? `
            <div class="modal-section">
              <h3>Cast</h3>
              <div class="cast-list">
                ${movie.credits.cast.slice(0, 5).map(actor => `
                  <div class="cast-item">
                    <img src="${actor.profile_path ? 'https://image.tmdb.org/t/p/w185' + actor.profile_path : 'https://via.placeholder.com/80x120?text=No+Photo'}" alt="${actor.name}">
                    <div>
                      <div class="cast-name">${actor.name}</div>
                      <div class="cast-character">${actor.character}</div>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>
            ` : ''}
            
            ${movie.credits && movie.credits.crew ? `
            <div class="modal-section">
              <h3>Director</h3>
              <p>${movie.credits.crew.find(c => c.job === 'Director')?.name || 'N/A'}</p>
            </div>
            ` : ''}
            
            ${movie.videos && movie.videos.results && movie.videos.results.length > 0 ? `
            <div class="modal-actions">
              <button class="btn-secondary" onclick="window.open('https://www.youtube.com/watch?v=${movie.videos.results[0].key}', '_blank')">Watch Trailer</button>
            </div>
            ` : ''}
          </div>
        </div>
      </div>
    `
    
    document.body.appendChild(modal)
    document.body.style.overflow = 'hidden'
  } catch (error) {
    console.error('Error fetching movie details:', error)
    alert('Error loading movie details. Please try again.')
  }
}

// Close movie details modal
function closeMovieDetails() {
  const modal = document.querySelector('.movie-details-modal')
  if (modal) {
    modal.remove()
    document.body.style.overflow = 'auto'
  }
}

// Initialize on page load
;(function() {
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initDashboard, { once: true })
  } else {
    initDashboard()
  }
})()
