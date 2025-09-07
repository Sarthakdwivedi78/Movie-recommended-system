import pickle
import streamlit as st
import requests
import random

# --- Page Configuration ---
st.set_page_config(
    page_title="Cinematch | Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Apply Custom CSS ---
def local_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

local_css("style.css")

# --- API & Recommendation Logic ---
@st.cache_data
def fetch_movie_details(movie_id):
    """Fetches comprehensive movie details from TMDB API."""
    try:
        url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key=8265bd1679663a7ea12ac168da84d2e8&language=en-US"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        poster_path = data.get('poster_path')
        full_poster_path = f"https://image.tmdb.org/t/p/w500/{poster_path}" if poster_path else "https://via.placeholder.com/500x750.png?text=No+Poster"

        return {
            "title": data.get('title', 'N/A'),
            "overview": data.get('overview', 'No overview available.'),
            "poster": full_poster_path,
            "rating": data.get('vote_average', 0),
            "release_date": data.get('release_date', 'N/A'),
            "runtime": data.get('runtime', 0),
            "genres": [genre['name'] for genre in data.get('genres', [])],
            "tagline": data.get('tagline', ''),
            "id": movie_id
        }
    except requests.exceptions.RequestException:
        return None

@st.cache_data
def fetch_trending_movies():
    """Fetches trending movies for the day from TMDB API."""
    try:
        url = "https://api.themoviedb.org/3/trending/movie/day?api_key=8265bd1679663a7ea12ac168da84d2e8"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get('results', [])
    except requests.exceptions.RequestException:
        return []

def recommend(movie_title, num_recommendations):
    """Finds similar movies and fetches their details."""
    try:
        index = movies[movies['title'] == movie_title].index[0]
    except IndexError:
        return []

    distances = sorted(list(enumerate(similarity[index])), reverse=True, key=lambda x: x[1])
    
    recommended_movies_data = []
    for i in distances[1:num_recommendations + 1]:
        movie_id = movies.iloc[i[0]].movie_id
        details = fetch_movie_details(movie_id)
        if details:
            recommended_movies_data.append(details)
    return recommended_movies_data

# --- Load Data ---
try:
    movies = pickle.load(open('movie_list.pkl', 'rb'))
    similarity = pickle.load(open('similarity.pkl', 'rb'))
    movie_list = movies['title'].values
    GENRE_LIST = ['Action', 'Adventure', 'Animation', 'Comedy', 'Crime', 'Documentary', 'Drama', 'Family', 'Fantasy', 'History', 'Horror', 'Music', 'Mystery', 'Romance', 'Science Fiction', 'TV Movie', 'Thriller', 'War', 'Western']
except FileNotFoundError:
    st.error("Model files not found. Please ensure 'movie_list.pkl' and 'similarity.pkl' are present.")
    st.stop()

# --- Sidebar Controls ---
with st.sidebar:
    st.markdown("<h1>Cinematch 🎬</h1>", unsafe_allow_html=True)

    selected_movie = st.selectbox(
        "Choose a movie you like:",
        movie_list,
        key='selected_movie'
    )
    
    st.markdown("---")
    num_recs = st.slider("Number of Recommendations:", 3, 15, 5)
    selected_genres = st.multiselect("Filter by Genre:", GENRE_LIST)
    
    show_recommendations = st.button('✨ Get Recommendations', use_container_width=True, type="primary")

    # --- About Section in Sidebar ---
    st.markdown("---")
    with st.expander("ℹ️ About Cinematch"):
        st.markdown("""
        <div class="about-section">
        This app recommends movies based on content similarity, calculated using a dataset of 5,000 movies from The Movie Database (TMDb).
        <br><br>
        **How it works:** Movie descriptions and metadata are converted into numerical vectors. The app then finds movies with the most similar vectors to your selection.
        </div>
        """, unsafe_allow_html=True)

# --- Main Page ---
# Title and "Feeling Lucky?" button side-by-side
col1, col2 = st.columns([0.7, 0.3])
with col1:
    st.title("Discover Your Next Movie")
with col2:
    if st.button('🎲 Feeling Lucky?', use_container_width=True):
        st.session_state.selected_movie = random.choice(movie_list)
        st.rerun()

if show_recommendations:
    with st.spinner(f"Finding movies similar to '{st.session_state.selected_movie}'..."):
        recommendations = recommend(st.session_state.selected_movie, num_recs * 2) 
    
    if recommendations:
        if selected_genres:
            filtered_recs = [rec for rec in recommendations if any(genre in rec['genres'] for genre in selected_genres)]
        else:
            filtered_recs = recommendations

        final_recs = filtered_recs[:num_recs]

        if not final_recs:
            st.warning("No recommendations match your selected genre filters. Try selecting different genres or removing the filter.")
        else:
            st.subheader(f"Top Recommendations for '{st.session_state.selected_movie}'")
            num_cols = 5
            cols = st.columns(num_cols)
            for index, movie in enumerate(final_recs):
                with cols[index % num_cols]:
                    tmdb_url = f"https://www.themoviedb.org/movie/{movie['id']}"
                    st.markdown(f"""
                    <div class="movie-card">
                        <a href="{tmdb_url}" target="_blank">
                            <img src="{movie['poster']}" alt="{movie['title']} Poster">
                        </a>
                        <div class="movie-title">
                           <a href="{tmdb_url}" target="_blank">{movie['title']}</a>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    with st.expander("More Info"):
                        st.metric(label="Rating", value=f"{movie['rating']:.1f}/10")
                        st.write(f"**Released:** {movie['release_date']}")
                        st.write(movie['overview'])
else:
    # --- New Feature: Trending Movies on Homepage ---
    st.subheader("🔥 Trending Now")
    trending_movies = fetch_trending_movies()
    if trending_movies:
        num_cols = 5
        cols = st.columns(num_cols)
        for index, movie in enumerate(trending_movies[:num_cols]):
             with cols[index % num_cols]:
                poster_path = movie.get('poster_path')
                full_poster_path = f"https://image.tmdb.org/t/p/w500/{poster_path}" if poster_path else "https://via.placeholder.com/500x750.png?text=No+Poster"
                tmdb_url = f"https://www.themoviedb.org/movie/{movie.get('id', '')}"
                st.markdown(f"""
                <div class="movie-card">
                    <a href="{tmdb_url}" target="_blank">
                        <img src="{full_poster_path}" alt="{movie.get('title', '')} Poster">
                    </a>
                    <div class="movie-title">
                        <a href="{tmdb_url}" target="_blank">{movie.get('title', '')}</a>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                with st.expander("More Info"):
                    st.metric(label="Rating", value=f"{movie.get('vote_average', 0):.1f}/10")
                    st.write(movie.get('overview', ''))
    else:
        st.info("Select a movie from the sidebar and click 'Get Recommendations' to begin!")