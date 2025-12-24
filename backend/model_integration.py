"""
Movie Recommendation Model Integration
Maps MovieLens dataset to TMDB API and provides hybrid recommendations
"""
from typing import List, Dict, Tuple
import pickle
import os
from difflib import SequenceMatcher

try:
    import pandas as pd
    import numpy as np
    from surprise import SVD
    HAS_ML_LIBS = True
except ImportError as e:
    print(f"⚠️ ML libraries not available: {e}")
    print("📋 Recommendation system will use API-only mode")
    HAS_ML_LIBS = False
    pd = None
    np = None
    SVD = None

class MovieRecommender:
    def __init__(self, model_dir='../model_files'):
        """Initialize the recommender with trained model"""
        self.model = None
        self.movies_df = None
        self.ratings_df = None
        self.movielens_to_tmdb_map = {}
        self.tmdb_to_movielens_map = {}
        self.has_model = False
        
        # Only load model files if ML libraries are available
        if not HAS_ML_LIBS:
            print("⚠️ ML libraries not available - using API-only mode")
            return
            
        # Load model files if exist
        try:
            model_path = os.path.join(model_dir, 'svd_model.pkl')
            movies_path = os.path.join(model_dir, 'movies.pkl')
            ratings_path = os.path.join(model_dir, 'ratings.pkl')
            
            if os.path.exists(model_path):
                with open(model_path, 'rb') as f:
                    self.model = pickle.load(f)
                print("✅ SVD Model loaded successfully")
            
            if os.path.exists(movies_path):
                with open(movies_path, 'rb') as f:
                    self.movies_df = pickle.load(f)
                print(f"✅ Movies data loaded: {len(self.movies_df)} movies")
            
            if os.path.exists(ratings_path):
                with open(ratings_path, 'rb') as f:
                    self.ratings_df = pickle.load(f)
                print(f"✅ Ratings data loaded: {len(self.ratings_df)} ratings")
            
            # Only set has_model if everything loaded successfully
            if self.model and self.movies_df is not None:
                self.has_model = True
                print("✅ Hybrid recommendation system ready")
            else:
                print("⚠️ Model files incomplete - using API-only mode")
                    
        except Exception as e:
            print(f"⚠️ Could not load model files: {e}")
            print("📋 Using API-only mode")
    
    def similarity_ratio(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings"""
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
    
    def map_tmdb_to_movielens(self, tmdb_movies: List[Dict]) -> Dict[int, int]:
        """
        Map TMDB movie IDs to MovieLens movie IDs using title matching
        Returns: {tmdb_id: movielens_id}
        """
        if self.movies_df is None:
            return {}
        
        mapping = {}
        
        for tmdb_movie in tmdb_movies:
            tmdb_title = tmdb_movie.get('title', '').lower().strip()
            tmdb_year = tmdb_movie.get('release_date', '')[:4] if tmdb_movie.get('release_date') else ''
            tmdb_id = tmdb_movie.get('id')
            
            best_match_id = None
            best_score = 0.0
            
            # Try to find best matching MovieLens movie
            for idx, row in self.movies_df.iterrows():
                ml_title = str(row.get('title', '')).lower().strip()
                
                # Remove year from MovieLens title if present (e.g., "Toy Story (1995)")
                if '(' in ml_title and ')' in ml_title:
                    ml_title_clean = ml_title.split('(')[0].strip()
                    ml_year = ml_title.split('(')[-1].split(')')[0]
                else:
                    ml_title_clean = ml_title
                    ml_year = ''
                
                # Calculate similarity
                title_similarity = self.similarity_ratio(tmdb_title, ml_title_clean)
                
                # Bonus if years match
                year_match = 1.0 if tmdb_year and ml_year and tmdb_year == ml_year else 0.0
                
                # Combined score
                score = title_similarity + (0.2 * year_match)
                
                if score > best_score and score > 0.8:  # 80% similarity threshold
                    best_score = score
                    best_match_id = row.get('movieId', idx)
            
            if best_match_id is not None:
                mapping[tmdb_id] = best_match_id
                self.tmdb_to_movielens_map[tmdb_id] = best_match_id
                self.movielens_to_tmdb_map[best_match_id] = tmdb_id
        
        print(f"✅ Mapped {len(mapping)} TMDB movies to MovieLens")
        return mapping
    
    def get_model_recommendations(self, user_ratings: Dict[int, int], n_recommendations: int = 10) -> List[int]:
        """
        Get recommendations from SVD model
        user_ratings: {tmdb_movie_id: rating}
        Returns: List of MovieLens movie IDs
        """
        if not self.model or self.movies_df is None:
            return []
        
        try:
            # Convert TMDB IDs to MovieLens IDs
            ml_ratings = {}
            for tmdb_id, rating in user_ratings.items():
                if tmdb_id in self.tmdb_to_movielens_map:
                    ml_id = self.tmdb_to_movielens_map[tmdb_id]
                    ml_ratings[ml_id] = rating
            
            if not ml_ratings:
                return []
            
            # Get all movie IDs from movies_df
            all_movie_ids = self.movies_df['movieId'].tolist()
            
            # Get movies user hasn't rated
            unrated_movies = [mid for mid in all_movie_ids if mid not in ml_ratings]
            
            # Predict ratings for unrated movies using SVD model
            predictions = []
            for movie_id in unrated_movies:
                # SVD model expects: model.predict(userId, movieId)
                # Since we don't have real userId, use dummy userId=999999
                pred = self.model.predict(999999, movie_id)
                predictions.append((movie_id, pred.est))
            
            # Sort by predicted rating
            predictions.sort(key=lambda x: x[1], reverse=True)
            
            # Return top N movie IDs
            return [movie_id for movie_id, _ in predictions[:n_recommendations]]
            
        except Exception as e:
            print(f"⚠️ Model prediction failed: {e}")
            return []
    
    def _content_based_recommendations(self, user_ratings: Dict[int, int], n: int) -> List[int]:
        """Simple content-based fallback"""
        if self.movies_df is None:
            return []
        
        # Get highly rated movies
        high_rated = [mid for mid, rating in user_ratings.items() if rating >= 4]
        
        if not high_rated:
            return []
        
        # Simple fallback: return random unrated movies
        all_movie_ids = self.movies_df['movieId'].tolist()
        unrated = [mid for mid in all_movie_ids if mid not in user_ratings]
        
        return unrated[:n] if unrated else []
    
    def get_hybrid_recommendations(
        self, 
        user_ratings: Dict[int, int],  # {tmdb_id: rating}
        all_tmdb_movies: List[Dict],
        n_recommendations: int = 10,
        model_weight: float = 0.5
    ) -> List[Dict]:
        """
        Get hybrid recommendations combining model and API-based filtering
        
        Args:
            user_ratings: User's ratings {tmdb_id: rating}
            all_tmdb_movies: All available TMDB movies
            n_recommendations: Total number of recommendations
            model_weight: Weight for model recommendations (0.5 = 50/50 split)
        
        Returns:
            List of TMDB movie objects with recommendation scores
        """
        recommended_movies = []
        used_ids = set()
        
        # If ML model not available, use API-only mode
        if not self.has_model:
            print("📋 Using API-only recommendations")
            return self._get_api_recommendations(user_ratings, all_tmdb_movies, n_recommendations, used_ids)
        
        # Map TMDB movies to MovieLens
        self.map_tmdb_to_movielens(all_tmdb_movies)
        
        # Calculate number from each source
        n_from_model = int(n_recommendations * model_weight)
        n_from_api = n_recommendations - n_from_model
        
        # 1. Get model-based recommendations
        if len(user_ratings) >= 3:
            try:
                ml_recommendations = self.get_model_recommendations(user_ratings, n_from_model * 2)
                
                # Convert back to TMDB movies
                for ml_id in ml_recommendations:
                    if ml_id in self.movielens_to_tmdb_map:
                        tmdb_id = self.movielens_to_tmdb_map[ml_id]
                        movie = next((m for m in all_tmdb_movies if m['id'] == tmdb_id), None)
                        
                        if movie and tmdb_id not in used_ids and tmdb_id not in user_ratings:
                            movie['recommendation_source'] = 'model'
                            movie['recommendation_score'] = 1.0
                            recommended_movies.append(movie)
                            used_ids.add(tmdb_id)
                            
                            if len(recommended_movies) >= n_from_model:
                                break
            except Exception as e:
                print(f"⚠️ Model recommendations failed: {e}")
        
        # 2. Get API-based collaborative recommendations
        api_recommendations = self._get_api_recommendations(
            user_ratings, 
            all_tmdb_movies, 
            n_from_api + (n_from_model - len(recommended_movies)),  # Fill remaining
            used_ids
        )
        
        recommended_movies.extend(api_recommendations)
        
        # If still not enough, add popular movies
        if len(recommended_movies) < n_recommendations:
            popular = [m for m in all_tmdb_movies 
                      if m['id'] not in used_ids 
                      and m['id'] not in user_ratings]
            popular.sort(key=lambda x: x.get('vote_average', 0) * x.get('popularity', 0), reverse=True)
            
            for movie in popular[:n_recommendations - len(recommended_movies)]:
                movie['recommendation_source'] = 'popular'
                movie['recommendation_score'] = 0.5
                recommended_movies.append(movie)
        
        return recommended_movies[:n_recommendations]
    
    def _get_api_recommendations(
        self, 
        user_ratings: Dict[int, int], 
        all_movies: List[Dict],
        n: int,
        exclude_ids: set
    ) -> List[Dict]:
        """
        Get recommendations based on genre and rating patterns
        """
        if not user_ratings:
            return []
        
        # Find user's favorite genres
        liked_movies = [m for m in all_movies if user_ratings.get(m['id'], 0) >= 4]
        
        genre_scores = {}
        for movie in liked_movies:
            for genre_id in movie.get('genre_ids', []):
                genre_scores[genre_id] = genre_scores.get(genre_id, 0) + user_ratings[movie['id']]
        
        if not genre_scores:
            return []
        
        # Find movies with similar genres
        recommendations = []
        for movie in all_movies:
            if movie['id'] in exclude_ids or movie['id'] in user_ratings:
                continue
            
            # Calculate genre match score
            score = 0
            for genre_id in movie.get('genre_ids', []):
                score += genre_scores.get(genre_id, 0)
            
            if score > 0:
                movie['recommendation_source'] = 'api'
                movie['recommendation_score'] = min(score / 20, 1.0)  # Normalize
                recommendations.append(movie)
        
        # Sort by score and rating
        recommendations.sort(
            key=lambda x: x['recommendation_score'] * x.get('vote_average', 0), 
            reverse=True
        )
        
        return recommendations[:n]
    
    def handle_cold_start(self, all_movies: List[Dict], n: int = 10) -> List[Dict]:
        """
        Handle new users with no ratings
        Returns popular highly-rated movies
        """
        # Get top rated popular movies
        popular_movies = [m for m in all_movies if m.get('vote_count', 0) > 100]
        popular_movies.sort(
            key=lambda x: x.get('vote_average', 0) * np.log1p(x.get('vote_count', 0)),
            reverse=True
        )
        
        for movie in popular_movies[:n]:
            movie['recommendation_source'] = 'cold_start'
            movie['recommendation_score'] = 0.8
        
        return popular_movies[:n]


# Global instance
recommender = MovieRecommender()
