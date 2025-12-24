from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, List
from contextlib import asynccontextmanager
import requests
import os
from database import (
    init_database, 
    create_user, 
    authenticate_user, 
    get_user_by_id,
    add_or_update_rating,
    get_user_ratings,
    get_user_rating_for_movie,
    get_user_stats,
    get_all_users_ratings,
    generate_token,
    add_or_update_movie,
    get_movie_by_id,
    get_all_movies,
    search_movies_in_db,
    get_movies_by_genre_from_db,
    get_all_genres
)
from model_integration import recommender

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        init_database()
        print("✅ Database initialized and ready!")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
    yield
    # Shutdown
    print("Shutting down...")

app = FastAPI(lifespan=lifespan)

# In-memory token store (for production, use Redis or database)
active_tokens: Dict[str, int] = {}  # token -> user_id

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# TMDB Configuration
TMDB_API_KEY = "f2cbed614820967b5ec2a6b1ea56abd7"
BASE_URL = "https://api.themoviedb.org/3"

# Mock fallback data in case TMDB API is unavailable
MOCK_MOVIES = {
    "results": [
        {"id": 1, "title": "The Shawshank Redemption", "poster_path": "/q6y0Go1tsGEsmtFryDOJo3dEmqu.jpg", "vote_average": 8.7, "release_date": "1994-09-23", "genre_ids": [18, 80]},
        {"id": 2, "title": "The Godfather", "poster_path": "/3bhkrj58Vtu7enYsRolD1fZdja1.jpg", "vote_average": 8.7, "release_date": "1972-03-14", "genre_ids": [18, 80]},
        {"id": 3, "title": "The Dark Knight", "poster_path": "/qJ2tW6WMUDux911r6m7haRef0WH.jpg", "vote_average": 8.5, "release_date": "2008-07-16", "genre_ids": [28, 80, 18]},
        {"id": 4, "title": "Pulp Fiction", "poster_path": "/d5iIlFn5s0ImszYzBPb8JPIfbXD.jpg", "vote_average": 8.5, "release_date": "1994-09-10", "genre_ids": [80, 53]},
        {"id": 5, "title": "Forrest Gump", "poster_path": "/arw2vcBveWOVZr6pxd9XTd1TdQa.jpg", "vote_average": 8.8, "release_date": "1994-06-23", "genre_ids": [35, 18, 10749]},
        {"id": 6, "title": "Inception", "poster_path": "/9gk7adHYeDvHkCSEqAvQNLV5Uge.jpg", "vote_average": 8.4, "release_date": "2010-07-15", "genre_ids": [28, 878, 53]},
        {"id": 7, "title": "The Matrix", "poster_path": "/f89U3ADr1oiB1s9GkdPOEpXUk5H.jpg", "vote_average": 8.7, "release_date": "1999-03-30", "genre_ids": [28, 878]},
        {"id": 8, "title": "Interstellar", "poster_path": "/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg", "vote_average": 8.6, "release_date": "2014-11-05", "genre_ids": [12, 18, 878]},
        {"id": 9, "title": "The Lion King", "poster_path": "/sKCr78MXSLixwmZ8DyJLrpMsd15.jpg", "vote_average": 8.5, "release_date": "1994-06-15", "genre_ids": [12, 16, 18, 10751]},
        {"id": 10, "title": "Avengers: Endgame", "poster_path": "/or06FN3Dka5tukK1e9sl16pB3iy.jpg", "vote_average": 8.3, "release_date": "2019-04-24", "genre_ids": [28, 12, 878]}
    ],
    "page": 1,
    "total_pages": 100,
    "total_results": 2000
}

# Models
class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    fullName: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RatingRequest(BaseModel):
    movie_id: int
    rating: int  # Changed to int (1-5)

class MovieRating(BaseModel):
    movieId: int
    rating: float

# Helper function to cache movies to database
def cache_movies_to_db(movies_data: Dict):
    """Cache movies from TMDB API response to database"""
    try:
        if 'results' in movies_data:
            for movie in movies_data['results']:
                year = None
                if 'release_date' in movie and movie['release_date']:
                    year = int(movie['release_date'].split('-')[0]) if movie['release_date'] else None
                
                add_or_update_movie(
                    movie_id=movie.get('id'),
                    title=movie.get('title', 'Unknown'),
                    year=year,
                    poster_path=movie.get('poster_path'),
                    vote_average=movie.get('vote_average'),
                    overview=movie.get('overview'),
                    release_date=movie.get('release_date'),
                    genre_ids=movie.get('genre_ids', [])
                )
    except Exception as e:
        print(f"Error caching movies: {e}")

# TMDB API Functions
def get_popular_movies(page: int = 1):
    url = f"{BASE_URL}/movie/popular"
    params = {
        "api_key": TMDB_API_KEY,
        "page": page
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        cache_movies_to_db(data)  # Cache to database
        return data
    except Exception as e:
        print(f"TMDB API Error (popular): {e}. Using mock data.")
        return MOCK_MOVIES

def get_top_rated_movies(page: int = 1):
    url = f"{BASE_URL}/movie/top_rated"
    params = {
        "api_key": TMDB_API_KEY,
        "page": page
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        cache_movies_to_db(data)  # Cache to database
        return data
    except Exception as e:
        print(f"TMDB API Error (top rated): {e}. Using mock data.")
        return MOCK_MOVIES

def get_movies_by_genre(genre_id: int, page: int = 1):
    url = f"{BASE_URL}/discover/movie"
    params = {
        "api_key": TMDB_API_KEY,
        "with_genres": genre_id,
        "page": page,
        "sort_by": "popularity.desc"
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        cache_movies_to_db(data)  # Cache to database
        return data
    except Exception as e:
        print(f"TMDB API Error (genre {genre_id}): {e}. Using mock data.")
        # Filter mock movies by genre
        filtered = [m for m in MOCK_MOVIES["results"] if genre_id in m.get("genre_ids", [])]
        return {**MOCK_MOVIES, "results": filtered if filtered else MOCK_MOVIES["results"][:5]}

def search_movies(query: str, page: int = 1):
    url = f"{BASE_URL}/search/movie"
    params = {
        "api_key": TMDB_API_KEY,
        "query": query,
        "page": page
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        cache_movies_to_db(data)  # Cache to database
        return data
    except Exception as e:
        print(f"TMDB API Error (search): {e}. Using mock data.")
        # Filter by query
        filtered = [m for m in MOCK_MOVIES["results"] if query.lower() in m["title"].lower()]
        return {**MOCK_MOVIES, "results": filtered if filtered else MOCK_MOVIES["results"][:5]}

# API Endpoints
@app.get("/")
def root():
    return {"message": "MovieFlix API with TMDB Integration"}

@app.get("/api/movies/popular")
def get_popular(page: int = 1):
    return get_popular_movies(page)

@app.get("/api/movies/top-rated")
def get_top_rated(page: int = 1):
    return get_top_rated_movies(page)

@app.get("/api/movies/genre/{genre_id}")
def get_by_genre(genre_id: int, page: int = 1):
    return get_movies_by_genre(genre_id, page)

@app.get("/api/movies/search")
def search_movie(query: str, page: int = 1):
    return search_movies(query, page)

@app.get("/api/genres")
def get_genres():
    # TMDB Genre IDs
    return {
        "genres": [
            {"id": 28, "name": "Action"},
            {"id": 12, "name": "Adventure"},
            {"id": 16, "name": "Animation"},
            {"id": 35, "name": "Comedy"},
            {"id": 80, "name": "Crime"},
            {"id": 99, "name": "Documentary"},
            {"id": 18, "name": "Drama"},
            {"id": 10751, "name": "Family"},
            {"id": 14, "name": "Fantasy"},
            {"id": 36, "name": "History"},
            {"id": 27, "name": "Horror"},
            {"id": 10402, "name": "Music"},
            {"id": 9648, "name": "Mystery"},
            {"id": 10749, "name": "Romance"},
            {"id": 878, "name": "Science Fiction"},
            {"id": 10770, "name": "TV Movie"},
            {"id": 53, "name": "Thriller"},
            {"id": 10752, "name": "War"},
            {"id": 37, "name": "Western"}
        ]
    }

# Helper function to get user from token
def get_user_from_token(authorization: Optional[str] = Header(None)) -> Optional[int]:
    """Extract user_id from authorization header"""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.replace("Bearer ", "")
    return active_tokens.get(token)

# Authentication Endpoints
@app.post("/api/auth/signup")
def signup(request: SignupRequest):
    """Register a new user"""
    user = create_user(request.email, request.password, request.fullName)
    
    if not user:
        raise HTTPException(status_code=400, detail="User with this email already exists")
    
    # Generate token
    token = generate_token()
    active_tokens[token] = user["user_id"]
    
    return {
        "success": True,
        "token": token,
        "user": user
    }

@app.post("/api/auth/login")
def login(request: LoginRequest):
    """Login user"""
    user = authenticate_user(request.email, request.password)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Generate token
    token = generate_token()
    active_tokens[token] = user["user_id"]
    
    return {
        "success": True,
        "token": token,
        "user": user
    }

@app.post("/api/auth/logout")
def logout(authorization: Optional[str] = Header(None)):
    """Logout user"""
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "")
        if token in active_tokens:
            del active_tokens[token]
    
    return {"success": True, "message": "Logged out successfully"}

@app.get("/api/auth/me")
def get_current_user(authorization: Optional[str] = Header(None)):
    """Get current user info"""
    user_id = get_user_from_token(authorization)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    user = get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"user": user}

# Rating Endpoints
@app.post("/api/ratings")
def rate_movie(request: RatingRequest, authorization: Optional[str] = Header(None)):
    """Add or update a movie rating"""
    user_id = get_user_from_token(authorization)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    if request.rating < 1 or request.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    success = add_or_update_rating(user_id, request.movie_id, request.rating)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to save rating")
    
    return {
        "success": True,
        "message": "Rating saved successfully"
    }

@app.get("/api/ratings/user")
def get_my_ratings(authorization: Optional[str] = Header(None)):
    """Get all ratings for the current user"""
    user_id = get_user_from_token(authorization)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    ratings = get_user_ratings(user_id)
    
    return {
        "ratings": ratings,
        "total": len(ratings)
    }

@app.get("/api/ratings/movie/{movie_id}")
def get_rating_for_movie(movie_id: int, authorization: Optional[str] = Header(None)):
    """Get user's rating for a specific movie"""
    user_id = get_user_from_token(authorization)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    rating = get_user_rating_for_movie(user_id, movie_id)
    
    return {
        "movie_id": movie_id,
        "rating": rating
    }

@app.get("/api/user/stats")
def get_my_stats(authorization: Optional[str] = Header(None)):
    """Get user statistics"""
    user_id = get_user_from_token(authorization)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    stats = get_user_stats(user_id)
    user = get_user_by_id(user_id)
    
    return {
        "user": user,
        "stats": stats
    }

@app.get("/api/ratings/all")
def get_all_ratings():
    """Get all ratings from all users (for collaborative filtering model)"""
    ratings = get_all_users_ratings()
    
    return {
        "ratings": ratings,
        "total": len(ratings)
    }

# Database Movie Endpoints
@app.get("/api/db/movies")
def get_database_movies():
    """Get all movies from database"""
    movies = get_all_movies()
    return {
        "movies": movies,
        "total": len(movies)
    }

@app.get("/api/db/movies/{movie_id}")
def get_database_movie(movie_id: int):
    """Get specific movie from database"""
    movie = get_movie_by_id(movie_id)
    
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found in database")
    
    return {"movie": movie}

@app.get("/api/db/genres")
def get_database_genres():
    """Get all genres from database"""
    genres = get_all_genres()
    return {
        "genres": genres,
        "total": len(genres)
    }

# Hybrid Recommendation Endpoint
@app.get("/api/recommendations/hybrid")
def get_hybrid_recommendations(
    authorization: Optional[str] = Header(None),
    n: int = 10,
    model_weight: float = 0.5
):
    """
    Get hybrid recommendations combining ML model and API-based filtering
    model_weight: 0.5 = 50% model, 50% API (adjustable)
    """
    user_id = get_user_from_token(authorization)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # Get user's ratings
        user_ratings_list = get_user_ratings(user_id)
        user_ratings = {r['movie_id']: r['rating'] for r in user_ratings_list}
        
        # Get all available movies
        all_movies = []
        
        # Fetch from popular and top rated
        popular_data = get_popular_movies(page=1)
        top_rated_data = get_top_rated_movies(page=1)
        
        if popular_data and 'results' in popular_data:
            all_movies.extend(popular_data['results'])
        if top_rated_data and 'results' in top_rated_data:
            all_movies.extend(top_rated_data['results'])
        
        # Remove duplicates
        seen_ids = set()
        unique_movies = []
        for movie in all_movies:
            if movie['id'] not in seen_ids:
                unique_movies.append(movie)
                seen_ids.add(movie['id'])
        
        # Handle cold start (new users with no ratings)
        if len(user_ratings) < 3:
            recommendations = recommender.handle_cold_start(unique_movies, n)
        else:
            # Get hybrid recommendations
            recommendations = recommender.get_hybrid_recommendations(
                user_ratings=user_ratings,
                all_tmdb_movies=unique_movies,
                n_recommendations=n,
                model_weight=model_weight
            )
        
        return {
            "recommendations": recommendations,
            "total": len(recommendations),
            "user_ratings_count": len(user_ratings),
            "recommendation_method": "cold_start" if len(user_ratings) < 3 else "hybrid"
        }
        
    except Exception as e:
        print(f"Error generating recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

