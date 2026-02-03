"""Generate sample movie data for semantic search demo."""

import csv
import random
from pathlib import Path

# Sample movie data constants
GENRES = [
    "Action",
    "Comedy",
    "Drama",
    "Horror",
    "Sci-Fi",
    "Romance",
    "Thriller",
    "Animation",
    "Fantasy",
    "Adventure",
]

DIRECTORS = [
    "Christopher Nolan",
    "Quentin Tarantino",
    "Steven Spielberg",
    "Martin Scorsese",
    "Francis Ford Coppola",
    "Alfred Hitchcock",
    "David Fincher",
    "Pedro Almodóvar",
    "Spike Lee",
    "Denis Villeneuve",
    "Bong Joon-ho",
    "Wes Anderson",
    "Joel Coen",
    "Paul Thomas Anderson",
    "Wong Kar-wai",
    "Akira Kurosawa",
    "Stanley Kubrick",
    "Orson Welles",
    "Ingmar Bergman",
    "Luis Buñuel",
    "Ridley Scott",
    "James Cameron",
    "Peter Jackson",
    "Tim Burton",
    "Hayao Miyazaki",
]

ACTORS = [
    "Tom Hanks",
    "Leonardo DiCaprio",
    "Brad Pitt",
    "Johnny Depp",
    "Christian Bale",
    "Al Pacino",
    "Robert De Niro",
    "Anthony Hopkins",
    "Morgan Freeman",
    "Jack Nicholson",
    "Meryl Streep",
    "Cate Blanchett",
    "Katharine Hepburn",
    "Audrey Hepburn",
    "Grace Kelly",
    "Marilyn Monroe",
    "Elizabeth Taylor",
    "Ingrid Bergman",
    "Humphrey Bogart",
    "James Stewart",
    "Denzel Washington",
    "Will Smith",
    "Tom Cruise",
    "Arnold Schwarzenegger",
    "Jackie Chan",
]

MOVIE_WORDS = [
    "The",
    "A",
    "Return",
    "Revenge",
    "Rise",
    "Fall",
    "Last",
    "First",
    "Dark",
    "Light",
    "Silent",
    "Secret",
    "Hidden",
    "Lost",
    "Found",
    "Eternal",
    "Infinite",
    "Timeless",
    "Forever",
    "Never",
]

PLOT_KEYWORDS = [
    "adventure",
    "mystery",
    "love",
    "danger",
    "discovery",
    "betrayal",
    "redemption",
    "survival",
]


def _generate_movie_title(index):
    """Generate a movie title.

    Args:
        index: Movie index for IMDB-like ID generation

    Returns:
        Tuple of (title, imdb_id)
    """
    title = " ".join(random.choices(MOVIE_WORDS, k=random.randint(2, 4)))
    if index % 3 == 0:
        title += f" {random.randint(1, 5)}"

    imdb_id = f"tt{index:07d}"
    return title, imdb_id


def _generate_movie_data(index):
    """Generate a single movie record.

    Args:
        index: Movie index (1-based)

    Returns:
        Dictionary with movie data
    """
    title, imdb_id = _generate_movie_title(index)
    year = random.randint(1950, 2024)
    runtime = random.randint(80, 180)
    num_genres = random.randint(1, 3)
    genres = ",".join(random.sample(GENRES, num_genres))
    rating = round(random.uniform(4.0, 9.5), 1)
    votes = random.randint(1000, 500000)
    director = random.choice(DIRECTORS)
    main_cast = ",".join(random.sample(ACTORS, k=3))
    plot = f"A {genres.split(',')[0].lower()} film about {random.choice(PLOT_KEYWORDS)}."

    return {
        "imdb_id": imdb_id,
        "title": title,
        "year": year,
        "runtime_minutes": runtime,
        "genres": genres,
        "rating": rating,
        "votes": votes,
        "director": director,
        "main_cast": main_cast,
        "plot": plot,
    }


def generate_movies_csv(filename="movies.csv", num_movies=2000):
    """Generate a CSV file with movie data.

    Args:
        filename: Output CSV filename
        num_movies: Number of movies to generate

    Returns:
        Path to generated file
    """
    random.seed(42)  # For reproducibility

    movies = []
    for i in range(1, num_movies + 1):
        movies.append(_generate_movie_data(i))

    # Write to CSV
    output_path = Path(filename)
    fieldnames = [
        "imdb_id",
        "title",
        "year",
        "runtime_minutes",
        "genres",
        "rating",
        "votes",
        "director",
        "main_cast",
        "plot",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(movies)

    print(f"Generated {num_movies} movies and saved to {filename}")
    return str(output_path)


if __name__ == "__main__":
    generate_movies_csv("movies.csv", num_movies=2000)
