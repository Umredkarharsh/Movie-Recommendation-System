// Handle signup
if (document.getElementById("signup-form")) {
  document.getElementById("signup-form").addEventListener("submit", async (e) => {
    e.preventDefault()

    const email = document.getElementById("email").value
    const password = document.getElementById("password").value
    const fullName = document.getElementById("full-name").value

    const btn = document.getElementById("signup-btn")
    const text = document.getElementById("signup-text")
    const loading = document.getElementById("signup-loading")

    // Show loading state
    btn.disabled = true
    text.classList.add("hidden")
    loading.classList.remove("hidden")

    try {
      // Call backend API
      const response = await fetch(`${API_BASE_URL}/api/auth/signup`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ email, password, fullName })
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Signup failed')
      }

      const data = await response.json()
      
      // Store auth token and user info
      localStorage.setItem('authToken', data.token)
      localStorage.setItem('currentUser', JSON.stringify(data.user))
      // Clear previous user's ratings
      localStorage.removeItem('movieRatings')
      
      console.log('Signup successful, redirecting...')
      setTimeout(() => {
        window.location.href = "dashboard.html"
      }, 100)
    } catch (error) {
      console.error('Signup error:', error)
      const errorContainer = document.getElementById("error-container")
      errorContainer.innerHTML = `<div class="error-message">${error.message}</div>`

      btn.disabled = false
      text.classList.remove("hidden")
      loading.classList.add("hidden")
    }
  })
}

// Handle login
if (document.getElementById("login-form")) {
  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault()

    const email = document.getElementById("email").value
    const password = document.getElementById("password").value

    const btn = document.getElementById("login-btn")
    const text = document.getElementById("login-text")
    const loading = document.getElementById("login-loading")

    // Show loading state
    btn.disabled = true
    text.classList.add("hidden")
    loading.classList.remove("hidden")

    try {
      // Call backend API
      const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ email, password })
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Login failed')
      }

      const data = await response.json()
      
      // Store auth token and user info
      localStorage.setItem('authToken', data.token)
      localStorage.setItem('currentUser', JSON.stringify(data.user))
      // Clear previous user's ratings cache
      localStorage.removeItem('movieRatings')
      
      console.log('Login successful, redirecting...')
      setTimeout(() => {
        window.location.href = "dashboard.html"
      }, 100)
    } catch (error) {
      console.error('Login error:', error)
      const errorContainer = document.getElementById("error-container")
      errorContainer.innerHTML = `<div class="error-message">${error.message}</div>`

      btn.disabled = false
      text.classList.remove("hidden")
      loading.classList.add("hidden")
    }
  })
}
