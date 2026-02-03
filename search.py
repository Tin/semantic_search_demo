"""Semantic search for movies using embeddings."""

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cosine
from sentence_transformers import SentenceTransformer

# Initialize the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

DB_PATH = Path("sentences.db")


def init_database():
    """Initialize SQLite database with vector storage."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create the sentences table with vector column
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sentences (
            id INTEGER PRIMARY KEY,
            text TEXT NOT NULL,
            embedding TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def populate_database(sentences):
    """Insert sentences and their embeddings into the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Generate embeddings
    embeddings = model.encode(sentences, convert_to_numpy=True)

    # Insert sentences and embeddings
    for i, (sentence, embedding) in enumerate(zip(sentences, embeddings)):
        # Store embedding as JSON
        embedding_json = json.dumps(embedding.tolist())

        cursor.execute(
            "INSERT INTO sentences (id, text, embedding) VALUES (?, ?, ?)",
            (i, sentence, embedding_json),
        )

    conn.commit()
    conn.close()
    print(f"Inserted {len(sentences)} sentences into database.")


def semantic_search(query: str, top_k: int = 3):
    """Search for similar sentences using semantic similarity."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Generate embedding for query
    query_embedding = model.encode(query, convert_to_numpy=True)

    # Fetch all sentences and their embeddings
    cursor.execute("SELECT id, text, embedding FROM sentences")
    results = cursor.fetchall()
    conn.close()

    # Calculate similarity scores for all stored sentences
    similarities = []
    for sentence_id, text, embedding_json in results:
        stored_embedding = np.array(json.loads(embedding_json))
        # Using cosine similarity (1 - cosine distance)
        similarity = 1 - cosine(query_embedding, stored_embedding)
        similarities.append((sentence_id, text, similarity))

    # Sort by similarity (descending) and return top_k
    similarities.sort(key=lambda x: x[2], reverse=True)
    return similarities[:top_k]


def search_movies_by_plot(query: str, top_k: int = 10):
    """Search for movies by plot similarity.

    Args:
        query: Search query string
        top_k: Number of top results to return

    Returns:
        List of tuples with movie data sorted by similarity
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Generate embedding for query
    query_embedding = model.encode(query, convert_to_numpy=True)

    # Fetch all movies and their plot embeddings
    cursor.execute("""SELECT id, imdb_id, title, year, rating, votes, director, genres,
                  plot, plot_embedding FROM movies""")
    results = cursor.fetchall()
    conn.close()

    if not results:
        return []

    # Calculate similarity scores
    similarities = []
    for (
        movie_id,
        imdb_id,
        title,
        year,
        rating,
        votes,
        director,
        genres,
        plot,
        embedding_json,
    ) in results:
        stored_embedding = np.array(json.loads(embedding_json))
        # Using cosine similarity (1 - cosine distance)
        similarity = 1 - cosine(query_embedding, stored_embedding)
        similarities.append(
            (movie_id, imdb_id, title, year, rating, votes, director, genres, plot, similarity)
        )

    # Sort by similarity (descending) and return top_k
    similarities.sort(key=lambda x: x[9], reverse=True)
    return similarities[:top_k]


def list_sample_movies(limit=10):
    """List sample movies from the database.

    Args:
        limit: Maximum number of movies to return

    Returns:
        List of movie tuples with (id, imdb_id, title, year, rating, director)
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, imdb_id, title, year, rating, director
        FROM movies
        LIMIT ?
    """,
        (limit,),
    )

    results = cursor.fetchall()
    conn.close()

    return results


def get_movie_count():
    """Get the total number of movies in the database.

    Returns:
        Integer count of movies
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM movies")
    count = cursor.fetchone()[0]
    conn.close()

    return count


def _truncate_string(text, max_length=25):
    """Truncate string if longer than max_length.

    Args:
        text: String to truncate
        max_length: Maximum length before truncation

    Returns:
        Truncated string with ellipsis if needed
    """
    if len(text) > max_length:
        return text[:max_length] + "..."
    return text


def format_markdown_table(results, query: str):
    """Format search results as a markdown table with nice padding.

    Args:
        results: List of movie result tuples
        query: The search query string

    Returns:
        Formatted markdown table as string
    """
    if not results:
        return "No results found."

    # Prepare table data
    rows = []
    for i, (
        movie_id,
        imdb_id,
        title,
        year,
        rating,
        votes,
        director,
        genres,
        plot,
        similarity,
    ) in enumerate(results, 1):
        similarity_pct = int(similarity * 100)
        rows.append(
            {
                "Rank": str(i),
                "Title": f"{title} ({year})",
                "IMDb ID": imdb_id,
                "Rating": f"{rating}/10",
                "Match %": f"{similarity_pct}%",
                "Director": _truncate_string(director, 20),
                "Genres": _truncate_string(genres, 25),
            }
        )

    # Calculate column widths
    headers = ["Rank", "Title", "IMDb ID", "Rating", "Match %", "Director", "Genres"]
    col_widths = {}

    for header in headers:
        col_widths[header] = max(
            len(header), max(len(str(row[header])) for row in rows) if rows else 0
        )

    # Build markdown table
    lines = []
    lines.append(f"Search Query: **{query}**\n")

    # Header row
    header_line = "| " + " | ".join(h.center(col_widths[h]) for h in headers) + " |"
    lines.append(header_line)

    # Separator row
    separator_line = "|" + "|".join("-" * (col_widths[h] + 2) for h in headers) + "|"
    lines.append(separator_line)

    # Data rows
    for row in rows:
        data_line = "| " + " | ".join(str(row[h]).center(col_widths[h]) for h in headers) + " |"
        lines.append(data_line)

    return "\n".join(lines)


def display_results(query: str, top_k: int = 10):
    """Display search results in markdown table format.

    Args:
        query: The search query string
        top_k: Number of results to return
    """
    results = search_movies_by_plot(query, top_k=top_k)

    if not results:
        print(f"⚠️  No results found for query: '{query}'")
        return

    table = format_markdown_table(results, query)
    print(table)
    print(f"\nFound {len(results)} results")


def _show_usage():
    """Display usage information."""
    usage = """
╔════════════════════════════════════════════════════════════════╗
║          🎬 Movie Semantic Search - Usage Guide               ║
╚════════════════════════════════════════════════════════════════╝

COMMANDS:

  uv run search.py <query>
    Search the movie database by plot similarity

    Examples:
      uv run search.py "Sci-Fi"
      uv run search.py "adventure and mystery"
      uv run search.py "love romance action"
      uv run search.py "thriller suspense"

    Output: Markdown table with top 10 matching movies
    Columns: Rank | Title | IMDb ID | Rating | Match % | Director | Genres

  uv run search.py demo
    Run interactive demo with predefined search queries
    Shows sample movies and 3 example searches

  uv run search.py --help or uv run search.py -h
    Show this help message

SEARCH FEATURES:

  • Searches 2,000+ movies in real-time
  • Uses semantic embeddings for intelligent matching
  • Results ranked by similarity score (0-100%)
  • Support for multi-word queries
  • Beautiful markdown-formatted output
  • Movie information includes: Title, Year, Rating, Director, Genres

EXAMPLES:

  Find action movies:
    $ uv run search.py "action"

  Find romance dramas:
    $ uv run search.py "romance drama"

  Find scary movies:
    $ uv run search.py "horror thriller fear"

DATABASE:

  Location: sentences.db
  Movies: 2,000+ with embeddings

  Note: If database doesn't exist, run:
    uv run python insert_data.py

═════════════════════════════════════════════════════════════════
"""
    print(usage)


def demo():
    """Run the interactive demo."""
    print("=" * 70)
    print("Movie Semantic Search Demo")
    print("=" * 70)

    # Check if movies table exists
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='movies'")
    table_exists = cursor.fetchone() is not None
    conn.close()

    if not table_exists:
        print("\n⚠️  No movies table found in database!")
        print("Please run: uv run python insert_data.py")
        print("\nThis will:")
        print("  1. Create a movies table")
        print("  2. Generate 2000 sample movies")
        print("  3. Generate embeddings for movie plots")
        print("  4. Insert everything into SQLite")
        return

    # Get database statistics
    total_movies = get_movie_count()
    print(f"\n✓ Database loaded with {total_movies} movies\n")

    # Show sample movies
    print("=" * 70)
    print("Sample Movies in Database")
    print("=" * 70)
    samples = list_sample_movies(5)
    for movie_id, imdb_id, title, year, rating, director in samples:
        print(f"{movie_id:3d}. [{imdb_id}] {title} ({year})")
        print(f"      Rating: {rating}/10 | Director: {director}\n")

    # Perform movie searches by plot
    print("=" * 70)
    print("Movie Search by Plot Similarity")
    print("=" * 70)

    movie_queries = [
        "adventure and mystery",
        "love and romance",
        "action and danger",
    ]

    for query in movie_queries:
        print(f"\n🔍 Query: '{query}'")
        print("-" * 70)
        display_results(query, top_k=3)

    print("\n" + "=" * 70)
    print("Demo completed!")
    print("=" * 70)


def _check_database_exists():
    """Check if database file exists.

    Raises:
        FileNotFoundError: If database file is not found
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}\n" "Please run: uv run python insert_data.py"
        )


def _check_movies_table_exists():
    """Check if movies table exists in database.

    Raises:
        RuntimeError: If movies table is not found
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='movies'")
    table_exists = cursor.fetchone() is not None
    conn.close()

    if not table_exists:
        raise RuntimeError(
            "No movies table found in database!\n" "Please run: uv run python insert_data.py"
        )


def main():
    """Main entry point with CLI support."""
    # No arguments - show usage
    if len(sys.argv) == 1:
        _show_usage()
        return

    command = sys.argv[1].lower()

    # Help command
    if command in ["-h", "--help", "help"]:
        _show_usage()
        return

    # Demo command
    if command == "demo":
        demo()
        return

    # Search query mode
    # Rejoin all arguments as the query
    query = " ".join(sys.argv[1:])

    try:
        _check_database_exists()
        _check_movies_table_exists()
    except (FileNotFoundError, RuntimeError) as e:
        print(f"Error: {e}")
        sys.exit(1)

    # Get total movies count
    total_movies = get_movie_count()
    print(f'🎬 Searching {total_movies:,} movies for: "{query}"\n')

    # Perform search and display results
    display_results(query, top_k=10)


if __name__ == "__main__":
    main()
