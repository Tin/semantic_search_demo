# Semantic Search Demo

A Python project demonstrating semantic search using SQLite for vector storage and Sentence Transformers for embeddings. Includes both simple sentence search and a movie recommendation system powered by plot similarity.

## Overview

This project implements semantic search by:
1. Storing sentences and their embeddings in a SQLite database
2. Storing movies with plot embeddings for semantic search
3. Using the `all-MiniLM-L6-v2` sentence transformer model to generate 384-dimensional embeddings
4. Performing similarity searches using cosine distance metrics

## Project Setup

**Python Version:** 3.14+ (pinned in `.python-version` and `pyproject.toml`)

**Package Manager:** [uv](https://github.com/astral-sh/uv)

### Installation

```bash
# Install dependencies
uv sync

# Generate movie data and populate database
uv run python insert_data.py

# Run the demo
uv run python search.py
```

## Files

### Core Files

- **`search.py`** - Main application with semantic search functionality for both sentences and movies
- **`insert_data.py`** - Database initialization and movie data insertion script
- **`generate_movies.py`** - Script to generate sample IMDB-like movie data as CSV
- **`movies.csv`** - Generated dataset with 2000 movies (created by `generate_movies.py`)
- **`sentences.db`** - SQLite database (created automatically on first run)

## Dependencies

- **sentence-transformers** (v5.2.2+) - State-of-the-art sentence embeddings
- **scipy** (v1.17.0+) - For cosine distance calculations
- **numpy** (v2.4.2+) - Vector operations
- **sqlite-vec** (v0.1.6+) - SQLite vector extension support

See `pyproject.toml` for exact versions.

## Features

### Movie Dataset

The project includes a generated dataset of 2000 movies with the following fields:

```
imdb_id        - IMDB identifier (tt0000001, tt0000002, etc.)
title          - Movie title
year           - Release year (1950-2024)
runtime_minutes - Duration in minutes (80-180)
genres         - Comma-separated list of genres
rating         - IMDB rating (0.0-10.0)
votes          - Number of votes
director       - Director name
main_cast      - Comma-separated list of main actors
plot           - Short plot description
plot_embedding - Vector embedding of the plot (384 dimensions)
```

### Database Schema

**movies table:**
```sql
CREATE TABLE movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    imdb_id TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    year INTEGER,
    runtime_minutes INTEGER,
    genres TEXT,
    rating REAL,
    votes INTEGER,
    director TEXT,
    main_cast TEXT,
    plot TEXT,
    plot_embedding TEXT NOT NULL
)
```

**sentences table:**
```sql
CREATE TABLE sentences (
    id INTEGER PRIMARY KEY,
    text TEXT NOT NULL,
    embedding TEXT NOT NULL
)
```

### Core Functions

#### Movie Search

**`search_movies_by_plot(query: str, top_k: int = 5)`**

Search for movies by plot similarity using semantic search.

```python
from search import search_movies_by_plot

results = search_movies_by_plot("adventure and mystery", top_k=3)
for movie_id, title, year, rating, plot, similarity in results:
    print(f"{title} ({year}) - {similarity:.4f}")
```

Returns a list of tuples: `(movie_id, title, year, rating, plot, similarity_score)`

#### Database Management

**`get_movie_count()`** - Get total number of movies in database

**`list_sample_movies(limit=10)`** - List sample movies

#### Sentence Search

**`semantic_search(query: str, top_k: int = 3)`**

Search for similar sentences using cosine similarity.

Returns a list of tuples: `(sentence_id, text, similarity_score)`

### Data Generation

**`generate_movies_csv(filename="movies.csv", num_movies=2000)`**

Generates realistic movie data with:
- Random titles from word combinations
- Years from 1950-2024
- Ratings from 4.0-9.5
- Random directors and actors
- Genre-based plot summaries

```python
from generate_movies import generate_movies_csv

generate_movies_csv("movies.csv", num_movies=5000)
```

### Data Insertion

**`insert_movies_from_csv(csv_path="movies.csv", batch_size=100)`**

Reads movie data from CSV and inserts into SQLite with embeddings.

- Automatically generates embeddings for each plot
- Processes in batches for efficiency
- Skips duplicates gracefully
- Reports progress and statistics

```python
from insert_data import create_movies_table, insert_movies_from_csv

create_movies_table()
insert_movies_from_csv("movies.csv")
```

## Usage Examples

### Movie Search Demo

```bash
uv run python search.py
```

Output:
```
======================================================================
Movie Semantic Search Demo
======================================================================

✓ Database loaded with 2000 movies

======================================================================
Sample Movies in Database
======================================================================
  1. [tt0000001] Return Found Rise Return (1963)
      Rating: 4.2/10 | Director: David Fincher

...

======================================================================
Movie Search by Plot Similarity
======================================================================

🔍 Query: 'adventure and mystery'
----------------------------------------------------------------------
1. [85%] Found Secret Lost Rise 3 (2000)
   Rating: 5.9/10
   Plot: A adventure film about mystery.
2. [85%] Timeless Rise Found Infinite (2000)
   Rating: 7.5/10
   Plot: A adventure film about mystery.
3. [85%] Hidden Fall (1964)
   Rating: 7.5/10
   Plot: A adventure film about mystery.
```

### Generate New Movie Data

```bash
uv run python generate_movies.py
```

### Populate Database

```bash
uv run python insert_data.py
```

Output:
```
=== Movie Database Setup ===

Created movies table

Inserting movies from CSV...
Inserted 100 movies...
Inserted 200 movies...
...
Inserted 2000 movies...

✓ Successfully inserted 2000 movies
⊘ Skipped 0 movies (duplicates or errors)
Total: 2000 rows processed

=== Database Statistics ===
Total movies in database: 2000
```

## How It Works

### Embedding Generation

The project uses the `all-MiniLM-L6-v2` model from Sentence Transformers, which:
- Generates 384-dimensional dense vectors
- Is optimized for semantic similarity tasks
- Automatically downloads on first use
- Works for both short plots and query sentences

### Similarity Calculation

Cosine similarity is used to find semantically similar movies:
```
similarity = 1 - cosine_distance(query_embedding, movie_plot_embedding)
```

Similarity scores range from -1 to 1 (with 1 being identical).

### Storage

Embeddings are stored as JSON strings in SQLite for:
- Easy serialization/deserialization
- Compatibility with any database
- Flexibility for future extensions
- No external dependencies for vector storage

## File Structure

```
semantic_search_demo/
├── search.py                # Main application with search functionality
├── insert_data.py           # Database initialization and data insertion
├── generate_movies.py       # Movie data generation script
├── movies.csv              # Generated movie dataset (2000 movies)
├── sentences.db            # SQLite database
├── pyproject.toml          # Project configuration
├── .python-version         # Python 3.14 pinning
├── README.md              # This file
└── .gitignore             # Git ignore rules
```

## Performance Notes

- **Embedding Generation:** ~0.5-1ms per movie plot
- **Search Speed:** O(n) where n = number of movies (scans all embeddings)
- **Database Size:** ~2000 movies ≈ 800MB with embeddings stored as JSON
- **Batch Insertion:** Configured to commit every 100 rows for efficiency

For large-scale deployments (>100k movies), consider:
- Using a dedicated vector database (Pinecone, Weaviate, Milvus)
- Implementing approximate nearest neighbor search (FAISS, Annoy)
- Indexing embeddings for faster retrieval

## Future Enhancements

- Add vector indexing for faster searches (FAISS, Annoy)
- Support for different embedding models
- Web API interface (FastAPI)
- Movie filtering by year, rating, genre
- Batch query processing
- Caching for frequently searched queries
- Integration with real IMDB API
- Advanced ranking (hybrid scoring with ratings)
- User preference learning

## License

MIT
