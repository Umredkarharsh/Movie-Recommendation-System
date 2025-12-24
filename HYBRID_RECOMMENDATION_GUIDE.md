# Hybrid Recommendation System Integration

## Overview
This system combines your trained ML model (MovieLens dataset) with TMDB API data to provide hybrid recommendations.

## How It Works

### 1. Title Mapping Layer
- Matches MovieLens movies to TMDB movies using fuzzy title matching (80% similarity threshold)
- Considers release year for better accuracy
- Creates bidirectional mapping: `{tmdb_id <-> movielens_id}`

### 2. Hybrid Recommendations (50/50 by default)
- **50% from ML Model**: Uses your trained model on MovieLens data
- **50% from API**: Collaborative filtering based on genres and ratings
- Adjustable via `model_weight` parameter (0.0 to 1.0)

### 3. Cold Start Handling
- New users (< 3 ratings): Shows popular highly-rated movies
- Switches to hybrid mode once user has rated 3+ movies

### 4. Image Integration
- All recommendations use TMDB poster images
- MovieLens data provides predictions, TMDB provides visuals

## Setup Instructions

### Step 1: Export Your Model
In your Jupyter notebook, add this code:

```python
import pickle

# Export the model
model_data = {
    'model': your_trained_model,  # Your recommendation model
    'movies_df': movies_df,       # DataFrame with columns: movieId, title
    # Add predict() or recommend() method to your model
}

with open('movie_recommendation_model.pkl', 'wb') as f:
    pickle.dump(model_data, f)
```

### Step 2: Move Model to Backend
```bash
# Move the .pkl file to backend directory
mv movie_recommendation_model.pkl backend/
```

### Step 3: Model Requirements
Your model object must have ONE of these methods:
- `recommend(user_ratings_dict, n)` - Returns list of movieIds
- `predict_ratings(user_ratings_dict, n)` - Returns list of movieIds
- `predict(user_id, movie_id)` - Returns rating prediction

Example:
```python
class YourModel:
    def recommend(self, user_ratings, n=10):
        # user_ratings = {movieId: rating, ...}
        # Returns: [movieId1, movieId2, ...]
        pass
```

### Step 4: Test the Integration
1. Start backend: `python -m uvicorn main:app --reload --port 5000`
2. Rate some movies in the dashboard
3. Click "Get Recommendations"
4. Check console for mapping messages

## API Endpoints

### Get Hybrid Recommendations
```
GET /api/recommendations/hybrid?n=10&model_weight=0.5
Authorization: Bearer {token}

Response:
{
  "recommendations": [
    {
      "id": 123,
      "title": "Movie Title",
      "poster_path": "/path.jpg",
      "recommendation_source": "model",  // or "api" or "popular"
      "recommendation_score": 0.95
    }
  ],
  "total": 10,
  "user_ratings_count": 5,
  "recommendation_method": "hybrid"  // or "cold_start"
}
```

## Weights Tuning

Adjust the balance between model and API recommendations:

```javascript
// 70% model, 30% API
fetch(`${API_BASE_URL}/api/recommendations/hybrid?n=10&model_weight=0.7`)

// 30% model, 70% API  
fetch(`${API_BASE_URL}/api/recommendations/hybrid?n=10&model_weight=0.3`)

// 100% model
fetch(`${API_BASE_URL}/api/recommendations/hybrid?n=10&model_weight=1.0`)
```

## Troubleshooting

### Model not loading
- Check `movie_recommendation_model.pkl` exists in `backend/`
- Verify pickle format is compatible
- Check console for error messages

### No mappings found
- Ensure `movies_df` has columns: `movieId`, `title`
- MovieLens titles format: "Movie Name (Year)"
- Check similarity threshold (default 0.8)

### Poor recommendations
- Increase `model_weight` if API recommendations are weak
- Decrease `model_weight` if model predictions are inaccurate
- Check that model's `recommend()` method works correctly

## Architecture

```
User Rates Movies (TMDB IDs)
         ↓
   Backend receives ratings
         ↓
    ┌────────────────────┐
    │ Hybrid Recommender │
    └────────────────────┘
         ↓
    ┌─────────────┐
    │ Title Mapper│  Maps TMDB ↔ MovieLens
    └─────────────┘
         ↓
    ┌──────────────────────────┐
    │    50% ML Model          │  MovieLens predictions
    │    50% API Collab Filter │  Genre-based matching
    └──────────────────────────┘
         ↓
    Merge + Deduplicate
         ↓
    Add TMDB poster images
         ↓
    Return to Frontend
```

## Performance Notes

- Title mapping is cached after first run
- Recommendation generation: ~500ms for 10 movies
- Cold start response: ~200ms
- Model loading happens once at startup

## Future Enhancements

- [ ] Cache mappings in database
- [ ] Real-time model updates with new ratings
- [ ] A/B testing different weight configurations
- [ ] Ensemble multiple models
- [ ] Personalized weight tuning per user
