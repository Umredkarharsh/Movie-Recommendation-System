# Add this cell to your Jupyter notebook to export the model

import pickle

# Export your trained model
# Replace 'your_model' with your actual model variable name
with open('movie_recommendation_model.pkl', 'wb') as f:
    pickle.dump({
        'model': your_model,  # Your trained recommendation model
        'movies_df': movies_df,  # MovieLens movies dataframe with columns: movieId, title
        'ratings_df': ratings_df,  # Optional: ratings dataframe
        # Add any other necessary data
    }, f)

print("✅ Model saved to movie_recommendation_model.pkl")
print("Move this file to the backend/ directory")
