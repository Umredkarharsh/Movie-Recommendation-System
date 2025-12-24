# 🎬 Movie Recommendation System (Hybrid)

A real-world **Hybrid Movie Recommendation System** combining:

- 🔹 Content-Based Filtering (TMDB metadata)
- 🔹 Collaborative Filtering (user ratings)
- 🔹 FastAPI backend
- 🔹 HTML/CSS/JS frontend

## 🚀 Features
- User signup & login
- Movie browsing with posters (TMDB)
- Rate movies (1–5)
- Personalized recommendations
- Cold-start handling
- Hybrid recommendation logic

## 🧠 Tech Stack
**Backend**
- Python
- FastAPI
- SQLite
- Scikit-learn

**Frontend**
- HTML, CSS, JavaScript

**Data**
- TMDB Movies Dataset
- TMDB API

## ▶️ Run Locally

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 5000
