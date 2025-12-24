import requests
import os

TMDB_API_KEY = os.getenv("f2cbed614820967b5ec2a6b1ea56abd7")
BASE_URL = "https://api.themoviedb.org/3"

def search_movies(query):
    url = f"{BASE_URL}/search/movie"
    params = {
        "api_key": TMDB_API_KEY,
        "query": query
    }
    response = requests.get(url, params=params)
    return response.json()["results"]
