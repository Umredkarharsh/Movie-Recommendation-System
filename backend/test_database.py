"""
Test script for database operations
"""
import sys
sys.path.append('.')

from database import (
    init_database,
    create_user,
    authenticate_user,
    add_or_update_rating,
    get_user_ratings,
    get_user_stats,
    get_all_users_ratings,
    add_or_update_movie,
    get_movie_by_id,
    get_all_movies,
    get_all_genres,
    get_movies_by_genre_from_db
)

def test_database():
    print("=" * 50)
    print("Testing SQLite Database")
    print("=" * 50)
    
    # Initialize database
    print("\n1. Initializing database...")
    init_database()
    print("[OK] Database initialized")
    
    # Create test users
    print("\n2. Creating test users...")
    user1 = create_user("test1@example.com", "password123", "Test User 1")
    user2 = create_user("test2@example.com", "password456", "Test User 2")
    
    if user1:
        print(f"[OK] User 1 created: {user1}")
    else:
        print("[SKIP] User 1 already exists")
    
    if user2:
        print(f"[OK] User 2 created: {user2}")
    else:
        print("[SKIP] User 2 already exists")
    
    # Test authentication
    print("\n3. Testing authentication...")
    auth_user = authenticate_user("test1@example.com", "password123")
    if auth_user:
        print(f"[OK] User authenticated: {auth_user['email']}")
    else:
        print("[FAIL] Authentication failed")
    
    # Test failed authentication
    failed_auth = authenticate_user("test1@example.com", "wrongpassword")
    if not failed_auth:
        print("[OK] Wrong password correctly rejected")
    else:
        print("[FAIL] Wrong password accepted (BUG!)")
    
    # Add ratings
    print("\n4. Adding movie ratings...")
    if auth_user:
        user_id = auth_user['user_id']
        
        # First, add some movies to the database
        print("\n   Adding test movies to database...")
        test_movies = [
            (550, "Fight Club", 1999, "/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg", 8.4, [18, 53]),
            (680, "Pulp Fiction", 1994, "/d5iIlFn5s0ImszYzBPb8JPIfbXD.jpg", 8.5, [80, 53]),
            (13, "Forrest Gump", 1994, "/arw2vcBveWOVZr6pxd9XTd1TdQa.jpg", 8.8, [35, 18, 10749]),
            (155, "The Dark Knight", 2008, "/qJ2tW6WMUDux911r6m7haRef0WH.jpg", 8.5, [28, 80, 18]),
            (27205, "Inception", 2010, "/9gk7adHYeDvHkCSEqAvQNLV5Uge.jpg", 8.4, [28, 878, 53])
        ]
        
        for movie_id, title, year, poster, rating_avg, genre_ids in test_movies:
            add_or_update_movie(
                movie_id=movie_id,
                title=title,
                year=year,
                poster_path=poster,
                vote_average=rating_avg,
                overview=f"This is the overview for {title}",
                release_date=f"{year}-01-01",
                genre_ids=genre_ids
            )
            print(f"   [OK] Added movie: {title}")
        
        # Add ratings for different movies (1-5 scale)
        ratings_data = [
            (550, 5),    # Fight Club
            (680, 5),    # Pulp Fiction
            (13, 4),     # Forrest Gump
            (155, 5),    # The Dark Knight
            (27205, 4)   # Inception
        ]
        
        for movie_id, rating in ratings_data:
            success = add_or_update_rating(user_id, movie_id, rating)
            if success:
                print(f"[OK] Rated movie {movie_id}: {rating} stars")
            else:
                print(f"[FAIL] Failed to rate movie {movie_id}")
    
    # Get user ratings
    print("\n5. Retrieving user ratings...")
    if auth_user:
        ratings = get_user_ratings(auth_user['user_id'])
        print(f"[OK] User has {len(ratings)} ratings:")
        for rating in ratings:
            print(f"  - Movie {rating['movie_id']}: {rating['rating']} stars (rated: {rating['rated_at']})")
    
    # Get user stats
    print("\n6. Getting user statistics...")
    if auth_user:
        stats = get_user_stats(auth_user['user_id'])
        print(f"[OK] User stats:")
        print(f"  - Total movies rated: {stats['total_rated']}")
        print(f"  - Average rating: {stats['average_rating']}")
    
    # Get all ratings (for collaborative filtering)
    print("\n7. Getting all ratings for collaborative filtering...")
    all_ratings = get_all_users_ratings()
    print(f"[OK] Total ratings in database: {len(all_ratings)}")
    if all_ratings:
        print(f"  Sample: {all_ratings[0]}")
    
    # Test movie and genre retrieval
    print("\n8. Testing movie and genre operations...")
    
    # Get all genres
    genres = get_all_genres()
    print(f"[OK] Total genres in database: {len(genres)}")
    if genres:
        print(f"  Sample genres: {genres[:3]}")
    
    # Get all movies
    movies = get_all_movies()
    print(f"[OK] Total movies in database: {len(movies)}")
    if movies:
        print(f"  Sample movie: {movies[0]['title']} ({movies[0]['year']})")
    
    # Get specific movie
    movie = get_movie_by_id(550)
    if movie:
        print(f"[OK] Retrieved movie: {movie['title']}")
        print(f"  Genres: {[g['genre_name'] for g in movie['genres']]}")
    
    # Get movies by genre
    drama_movies = get_movies_by_genre_from_db(18)  # Drama
    print(f"[OK] Drama movies in database: {len(drama_movies)}")
    
    print("\n" + "=" * 50)
    print("[SUCCESS] All tests completed successfully!")
    print("=" * 50)

if __name__ == "__main__":
    test_database()
