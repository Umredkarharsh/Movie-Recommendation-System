import sqlite3
from datetime import datetime
import hashlib
import secrets
from typing import Optional, List, Dict

DATABASE_NAME = "movieflix.db"

def get_db_connection():
    """Create and return a database connection"""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Initialize database with required tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    """)
    
    # Movies table - cache movie data from TMDB API
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            movie_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            year INTEGER,
            poster_path TEXT,
            vote_average REAL,
            overview TEXT,
            release_date TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Genres table - all movie genres from TMDB
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS genres (
            genre_id INTEGER PRIMARY KEY,
            genre_name TEXT NOT NULL
        )
    """)
    
    # Movie-Genre junction table (many-to-many relationship)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movie_genres (
            movie_id INTEGER NOT NULL,
            genre_id INTEGER NOT NULL,
            PRIMARY KEY (movie_id, genre_id),
            FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE,
            FOREIGN KEY (genre_id) REFERENCES genres(genre_id) ON DELETE CASCADE
        )
    """)
    
    # Movie ratings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movie_ratings (
            rating_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
            rated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE,
            UNIQUE(user_id, movie_id)
        )
    """)
    
    # Create indexes for faster queries
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_user_ratings 
        ON movie_ratings(user_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_movie_ratings 
        ON movie_ratings(movie_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_movie_genres 
        ON movie_genres(movie_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_genre_movies 
        ON movie_genres(genre_id)
    """)
    
    # Insert default genres from TMDB API
    genres_data = [
        (28, "Action"),
        (12, "Adventure"),
        (16, "Animation"),
        (35, "Comedy"),
        (80, "Crime"),
        (99, "Documentary"),
        (18, "Drama"),
        (10751, "Family"),
        (14, "Fantasy"),
        (36, "History"),
        (27, "Horror"),
        (10402, "Music"),
        (9648, "Mystery"),
        (10749, "Romance"),
        (878, "Science Fiction"),
        (10770, "TV Movie"),
        (53, "Thriller"),
        (10752, "War"),
        (37, "Western")
    ]
    
    cursor.executemany("""
        INSERT OR IGNORE INTO genres (genre_id, genre_name)
        VALUES (?, ?)
    """, genres_data)
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

def hash_password(password: str) -> str:
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def generate_token() -> str:
    """Generate a random token for authentication"""
    return secrets.token_hex(32)

# User operations
def create_user(email: str, password: str, full_name: str = None) -> Optional[Dict]:
    """Create a new user"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        password_hash = hash_password(password)
        
        cursor.execute("""
            INSERT INTO users (email, password_hash, full_name)
            VALUES (?, ?, ?)
        """, (email, password_hash, full_name))
        
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return {
            "user_id": user_id,
            "email": email,
            "full_name": full_name
        }
    except sqlite3.IntegrityError:
        return None  # User already exists

def authenticate_user(email: str, password: str) -> Optional[Dict]:
    """Authenticate user and return user data"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    password_hash = hash_password(password)
    
    cursor.execute("""
        SELECT user_id, email, full_name, created_at
        FROM users
        WHERE email = ? AND password_hash = ?
    """, (email, password_hash))
    
    user = cursor.fetchone()
    
    if user:
        # Update last login
        cursor.execute("""
            UPDATE users
            SET last_login = CURRENT_TIMESTAMP
            WHERE user_id = ?
        """, (user["user_id"],))
        conn.commit()
        
        user_dict = {
            "user_id": user["user_id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "created_at": user["created_at"]
        }
        conn.close()
        return user_dict
    
    conn.close()
    return None

def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Get user by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT user_id, email, full_name, created_at, last_login
        FROM users
        WHERE user_id = ?
    """, (user_id,))
    
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return dict(user)
    return None

def get_user_by_email(email: str) -> Optional[Dict]:
    """Get user by email"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT user_id, email, full_name, created_at, last_login
        FROM users
        WHERE email = ?
    """, (email,))
    
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return dict(user)
    return None

# Rating operations
def add_or_update_rating(user_id: int, movie_id: int, rating: int) -> bool:
    """Add or update a movie rating for a user (rating must be 1-5)"""
    try:
        if rating < 1 or rating > 5:
            print(f"Invalid rating: {rating}. Must be between 1 and 5")
            return False
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO movie_ratings (user_id, movie_id, rating)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, movie_id) 
            DO UPDATE SET rating = ?, rated_at = CURRENT_TIMESTAMP
        """, (user_id, movie_id, rating, rating))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error adding rating: {e}")
        return False

def get_user_ratings(user_id: int) -> List[Dict]:
    """Get all ratings for a user"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT rating_id, movie_id, rating, rated_at
        FROM movie_ratings
        WHERE user_id = ?
        ORDER BY rated_at DESC
    """, (user_id,))
    
    ratings = cursor.fetchall()
    conn.close()
    
    return [dict(rating) for rating in ratings]

def get_movie_ratings(movie_id: int) -> List[Dict]:
    """Get all ratings for a movie"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT rating_id, user_id, rating, rated_at
        FROM movie_ratings
        WHERE movie_id = ?
        ORDER BY rated_at DESC
    """, (movie_id,))
    
    ratings = cursor.fetchall()
    conn.close()
    
    return [dict(rating) for rating in ratings]

def get_user_rating_for_movie(user_id: int, movie_id: int) -> Optional[int]:
    """Get a specific user's rating for a movie"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT rating
        FROM movie_ratings
        WHERE user_id = ? AND movie_id = ?
    """, (user_id, movie_id))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return result["rating"]
    return None

def delete_rating(user_id: int, movie_id: int) -> bool:
    """Delete a rating"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            DELETE FROM movie_ratings
            WHERE user_id = ? AND movie_id = ?
        """, (user_id, movie_id))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error deleting rating: {e}")
        return False

def get_user_stats(user_id: int) -> Dict:
    """Get user statistics"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total movies rated
    cursor.execute("""
        SELECT COUNT(*) as total_rated
        FROM movie_ratings
        WHERE user_id = ?
    """, (user_id,))
    total_rated = cursor.fetchone()["total_rated"]
    
    # Average rating
    cursor.execute("""
        SELECT AVG(rating) as avg_rating
        FROM movie_ratings
        WHERE user_id = ?
    """, (user_id,))
    avg_rating = cursor.fetchone()["avg_rating"]
    
    conn.close()
    
    return {
        "total_rated": total_rated,
        "average_rating": round(avg_rating, 2) if avg_rating else 0.0
    }

def get_all_users_ratings() -> List[Dict]:
    """Get all ratings from all users (for collaborative filtering)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT user_id, movie_id, rating
        FROM movie_ratings
        ORDER BY user_id, rated_at DESC
    """)
    
    ratings = cursor.fetchall()
    conn.close()
    
    return [dict(rating) for rating in ratings]

# Movie operations
def add_or_update_movie(movie_id: int, title: str, year: int = None, 
                        poster_path: str = None, vote_average: float = None,
                        overview: str = None, release_date: str = None,
                        genre_ids: List[int] = None) -> bool:
    """Add or update a movie with its details from TMDB API"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO movies (movie_id, title, year, poster_path, vote_average, overview, release_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(movie_id) 
            DO UPDATE SET 
                title = ?,
                year = ?,
                poster_path = ?,
                vote_average = ?,
                overview = ?,
                release_date = ?,
                last_updated = CURRENT_TIMESTAMP
        """, (movie_id, title, year, poster_path, vote_average, overview, release_date,
              title, year, poster_path, vote_average, overview, release_date))
        
        # Update genre associations if provided
        if genre_ids:
            # Delete existing genre associations
            cursor.execute("DELETE FROM movie_genres WHERE movie_id = ?", (movie_id,))
            
            # Insert new genre associations
            for genre_id in genre_ids:
                cursor.execute("""
                    INSERT OR IGNORE INTO movie_genres (movie_id, genre_id)
                    VALUES (?, ?)
                """, (movie_id, genre_id))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error adding movie: {e}")
        return False

def get_movie_by_id(movie_id: int) -> Optional[Dict]:
    """Get movie details by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT movie_id, title, year, poster_path, vote_average, overview, release_date, last_updated
        FROM movies
        WHERE movie_id = ?
    """, (movie_id,))
    
    movie = cursor.fetchone()
    
    if movie:
        movie_dict = dict(movie)
        
        # Get genres for this movie
        cursor.execute("""
            SELECT g.genre_id, g.genre_name
            FROM genres g
            JOIN movie_genres mg ON g.genre_id = mg.genre_id
            WHERE mg.movie_id = ?
        """, (movie_id,))
        
        genres = cursor.fetchall()
        movie_dict['genres'] = [dict(g) for g in genres]
        
        conn.close()
        return movie_dict
    
    conn.close()
    return None

def get_all_movies() -> List[Dict]:
    """Get all movies from database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT movie_id, title, year, poster_path, vote_average, release_date
        FROM movies
        ORDER BY title
    """)
    
    movies = cursor.fetchall()
    conn.close()
    
    return [dict(movie) for movie in movies]

def search_movies_in_db(query: str) -> List[Dict]:
    """Search movies by title in database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT movie_id, title, year, poster_path, vote_average, release_date
        FROM movies
        WHERE title LIKE ?
        ORDER BY vote_average DESC
        LIMIT 20
    """, (f"%{query}%",))
    
    movies = cursor.fetchall()
    conn.close()
    
    return [dict(movie) for movie in movies]

def get_movies_by_genre_from_db(genre_id: int) -> List[Dict]:
    """Get movies by genre from database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT m.movie_id, m.title, m.year, m.poster_path, m.vote_average, m.release_date
        FROM movies m
        JOIN movie_genres mg ON m.movie_id = mg.movie_id
        WHERE mg.genre_id = ?
        ORDER BY m.vote_average DESC
        LIMIT 20
    """, (genre_id,))
    
    movies = cursor.fetchall()
    conn.close()
    
    return [dict(movie) for movie in movies]

# Genre operations
def get_all_genres() -> List[Dict]:
    """Get all genres from database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT genre_id, genre_name
        FROM genres
        ORDER BY genre_name
    """)
    
    genres = cursor.fetchall()
    conn.close()
    
    return [dict(genre) for genre in genres]

def get_genre_by_id(genre_id: int) -> Optional[Dict]:
    """Get genre by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT genre_id, genre_name
        FROM genres
        WHERE genre_id = ?
    """, (genre_id,))
    
    genre = cursor.fetchone()
    conn.close()
    
    if genre:
        return dict(genre)
    return None

# Initialize database when module is imported
if __name__ == "__main__":
    init_database()
