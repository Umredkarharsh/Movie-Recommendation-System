import requests
import time

print("Testing MovieFlix API...")
time.sleep(2)  # Wait for server to be ready

try:
    # Test genres
    print("\n1. Testing /api/genres...")
    response = requests.get("http://localhost:5000/api/genres", timeout=5)
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Genres found: {len(data.get('genres', []))}")
    print(f"Sample: {data.get('genres', [])[:3]}")
except Exception as e:
    print(f"ERROR: {e}")

try:
    # Test top rated movies
    print("\n2. Testing /api/movies/top-rated...")
    response = requests.get("http://localhost:5000/api/movies/top-rated", timeout=10)
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Movies found: {len(data.get('results', []))}")
    if data.get('results'):
        print(f"Sample: {data['results'][0]['title']}")
except Exception as e:
    print(f"ERROR: {e}")

try:
    # Test popular movies
    print("\n3. Testing /api/movies/popular...")
    response = requests.get("http://localhost:5000/api/movies/popular", timeout=10)
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Movies found: {len(data.get('results', []))}")
    if data.get('results'):
        print(f"Sample: {data['results'][0]['title']}")
except Exception as e:
    print(f"ERROR: {e}")

print("\n✅ API test complete!")
