"""Insert movie data from CSV into SQLite database with embeddings."""

import csv
import json
import sqlite3
from pathlib import Path

from sentence_transformers import SentenceTransformer

DB_PATH = Path("sentences.db")
CSV_PATH = Path("movies.csv")

# Initialize the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")


def create_movies_table():
    """Create the movies table in the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movies (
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
    """)

    conn.commit()
    conn.close()
    print("Created movies table")


def _parse_movie_row(row):
    """Parse and validate a movie row from CSV.

    Args:
        row: Dictionary with movie data

    Returns:
        Tuple with parsed movie data for insertion
    """
    return (
        row["imdb_id"],
        row["title"],
        int(row["year"]),
        int(row["runtime_minutes"]),
        row["genres"],
        float(row["rating"]),
        int(row["votes"]),
        row["director"],
        row["main_cast"],
        row["plot"],
    )


def _generate_plot_embedding(plot_text):
    """Generate embedding for a plot text.

    Args:
        plot_text: Movie plot description

    Returns:
        JSON string representation of embedding
    """
    plot_embedding = model.encode(plot_text, convert_to_numpy=True)
    return json.dumps(plot_embedding.tolist())


def insert_movies_from_csv(csv_path=CSV_PATH, batch_size=100):
    """Read movies from CSV and insert them into the database with embeddings.

    Args:
        csv_path: Path to the CSV file
        batch_size: Number of rows to commit at once
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if not csv_path.exists():
        print(f"Error: {csv_path} not found")
        return

    inserted = 0
    skipped = 0

    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for i, row in enumerate(reader):
            try:
                # Generate embedding for the plot
                plot_embedding_json = _generate_plot_embedding(row["plot"])
                movie_data = _parse_movie_row(row)

                cursor.execute(
                    """
                    INSERT INTO movies (
                        imdb_id, title, year, runtime_minutes, genres,
                        rating, votes, director, main_cast, plot, plot_embedding
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    movie_data + (plot_embedding_json,),
                )

                inserted += 1

                # Commit in batches
                if (i + 1) % batch_size == 0:
                    conn.commit()
                    print(f"Inserted {inserted} movies...")

            except sqlite3.IntegrityError:
                # Movie already exists
                skipped += 1
            except Exception as e:
                print(f"Error inserting movie {row.get('imdb_id', 'unknown')}: {e}")
                skipped += 1

    # Final commit
    conn.commit()
    conn.close()

    print(f"\n✓ Successfully inserted {inserted} movies")
    print(f"⊘ Skipped {skipped} movies (duplicates or errors)")
    print(f"Total: {inserted + skipped} rows processed")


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


def list_sample_movies(limit=10):
    """List sample movies from the database.

    Args:
        limit: Maximum number of movies to return

    Returns:
        List of movie tuples
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT imdb_id, title, year, rating, director
        FROM movies
        LIMIT ?
    """,
        (limit,),
    )

    results = cursor.fetchall()
    conn.close()

    return results


def main():
    """Main entry point for database setup."""
    print("=== Movie Database Setup ===\n")

    # Create table
    create_movies_table()

    # Insert movies from CSV
    print("\nInserting movies from CSV...")
    insert_movies_from_csv()

    # Show statistics
    print("\n=== Database Statistics ===")
    total_movies = get_movie_count()
    print(f"Total movies in database: {total_movies}")

    # Show sample
    print("\n=== Sample Movies ===")
    samples = list_sample_movies(5)
    for imdb_id, title, year, rating, director in samples:
        print(f"{imdb_id} | {title} ({year}) | Rating: {rating} | Director: {director}")


if __name__ == "__main__":
    main()
