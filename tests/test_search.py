"""Tests for search module."""

import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from search import (
    format_markdown_table,
    get_movie_count,
    list_sample_movies,
    search_movies_by_plot,
)


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Create movies table
        cursor.execute("""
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
        """)

        # Insert test movies
        test_movies = [
            (
                "tt0000001",
                "Sci-Fi Adventure",
                2020,
                120,
                "Sci-Fi,Adventure",
                8.5,
                50000,
                "Director A",
                "Actor 1,Actor 2",
                "A thrilling sci-fi adventure in space",
                json.dumps(np.random.rand(384).tolist()),
            ),
            (
                "tt0000002",
                "Romance Drama",
                2019,
                110,
                "Romance,Drama",
                7.2,
                40000,
                "Director B",
                "Actor 3,Actor 4",
                "A beautiful love story",
                json.dumps(np.random.rand(384).tolist()),
            ),
            (
                "tt0000003",
                "Action Thriller",
                2021,
                130,
                "Action,Thriller",
                8.0,
                60000,
                "Director C",
                "Actor 5,Actor 6",
                "An intense action-packed thriller",
                json.dumps(np.random.rand(384).tolist()),
            ),
        ]

        cursor.executemany(
            """
            INSERT INTO movies (imdb_id, title, year, runtime_minutes, genres, rating,
                               votes, director, main_cast, plot, plot_embedding)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            test_movies,
        )

        conn.commit()
        conn.close()

        yield db_path


class TestFormatMarkdownTable:
    """Test markdown table formatting."""

    def test_format_markdown_table_empty_results(self):
        """Test formatting with no results."""
        result = format_markdown_table([], "test query")
        assert "No results found" in result

    def test_format_markdown_table_single_result(self):
        """Test formatting with one result."""
        result = (
            1,
            "tt001",
            "Test Movie",
            2020,
            8.5,
            50000,
            "Director",
            "Drama",
            "A drama film",
            0.95,
        )
        table = format_markdown_table([result], "drama")
        assert "Test Movie" in table
        assert "2020" in table
        assert "drama" in table
        assert "95%" in table

    def test_format_markdown_table_multiple_results(self):
        """Test formatting with multiple results."""
        results = [
            (1, "tt001", "Movie A", 2020, 8.5, 50000, "Director A", "Drama", "Plot A", 0.95),
            (2, "tt002", "Movie B", 2019, 7.2, 40000, "Director B", "Comedy", "Plot B", 0.85),
            (3, "tt003", "Movie C", 2021, 8.0, 60000, "Director C", "Action", "Plot C", 0.75),
        ]
        table = format_markdown_table(results, "movies")
        assert "Movie A" in table
        assert "Movie B" in table
        assert "Movie C" in table
        assert "1" in table
        assert "2" in table
        assert "3" in table

    def test_format_markdown_table_has_query(self):
        """Test that query appears in table."""
        result = (1, "tt001", "Test", 2020, 8.5, 50000, "Dir", "Drama", "Plot", 0.9)
        table = format_markdown_table([result], "test query")
        assert "test query" in table

    def test_format_markdown_table_columns_present(self):
        """Test that all expected columns are in table."""
        result = (1, "tt001", "Test", 2020, 8.5, 50000, "Dir", "Drama", "Plot", 0.9)
        table = format_markdown_table([result], "test")
        headers = ["Rank", "Title", "IMDb ID", "Rating", "Match %", "Director", "Genres"]
        for header in headers:
            assert header in table

    def test_format_markdown_table_long_strings_truncated(self):
        """Test that long director names and genres are truncated."""
        long_director = "A" * 50
        long_genres = "Genre1,Genre2,Genre3,Genre4,Genre5"
        result = (1, "tt001", "Test", 2020, 8.5, 50000, long_director, long_genres, "Plot", 0.9)
        table = format_markdown_table([result], "test")
        # Should have ellipsis for truncated content
        assert "..." in table


class TestGetMovieCount:
    """Test movie count retrieval."""

    def test_get_movie_count_correct(self, temp_db):
        """Test that movie count is correct."""
        with patch("search.DB_PATH", temp_db):
            count = get_movie_count()
            assert count == 3

    def test_get_movie_count_empty_database(self):
        """Test movie count with empty database."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "empty.db"
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE movies (
                    id INTEGER PRIMARY KEY,
                    imdb_id TEXT,
                    title TEXT,
                    year INTEGER,
                    runtime_minutes INTEGER,
                    genres TEXT,
                    rating REAL,
                    votes INTEGER,
                    director TEXT,
                    main_cast TEXT,
                    plot TEXT,
                    plot_embedding TEXT
                )
            """)
            conn.commit()
            conn.close()

            with patch("search.DB_PATH", db_path):
                count = get_movie_count()
                assert count == 0


class TestListSampleMovies:
    """Test sample movie listing."""

    def test_list_sample_movies_returns_correct_limit(self, temp_db):
        """Test that correct number of samples are returned."""
        with patch("search.DB_PATH", temp_db):
            samples = list_sample_movies(2)
            assert len(samples) == 2

    def test_list_sample_movies_all_fields(self, temp_db):
        """Test that all required fields are returned."""
        with patch("search.DB_PATH", temp_db):
            samples = list_sample_movies(1)
            assert len(samples) == 1
            # Each sample should have 6 fields: id, imdb_id, title, year, rating, director
            assert len(samples[0]) == 6

    def test_list_sample_movies_correct_data(self, temp_db):
        """Test that returned data is correct."""
        with patch("search.DB_PATH", temp_db):
            samples = list_sample_movies(3)
            assert len(samples) == 3
            # Check first movie data
            movie_id, imdb_id, title, year, rating, director = samples[0]
            assert movie_id == 1
            assert imdb_id == "tt0000001"
            assert title == "Sci-Fi Adventure"
            assert year == 2020


class TestSearchMoviesByPlot:
    """Test movie search functionality."""

    @patch("search.model.encode")
    def test_search_movies_by_plot_returns_results(self, mock_encode, temp_db):
        """Test that search returns results."""
        # Mock the embedding model
        mock_embedding = np.random.rand(384)
        mock_encode.return_value = mock_embedding

        with patch("search.DB_PATH", temp_db):
            results = search_movies_by_plot("sci-fi", top_k=2)
            assert len(results) > 0

    @patch("search.model.encode")
    def test_search_movies_by_plot_respects_top_k(self, mock_encode, temp_db):
        """Test that top_k limit is respected."""
        mock_embedding = np.random.rand(384)
        mock_encode.return_value = mock_embedding

        with patch("search.DB_PATH", temp_db):
            results = search_movies_by_plot("movie", top_k=2)
            assert len(results) <= 2

    @patch("search.model.encode")
    def test_search_movies_by_plot_empty_database(self, mock_encode):
        """Test search with empty database."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "empty.db"
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE movies (
                    id INTEGER PRIMARY KEY,
                    imdb_id TEXT,
                    title TEXT,
                    year INTEGER,
                    runtime_minutes INTEGER,
                    genres TEXT,
                    rating REAL,
                    votes INTEGER,
                    director TEXT,
                    main_cast TEXT,
                    plot TEXT,
                    plot_embedding TEXT
                )
            """)
            conn.commit()
            conn.close()

            mock_embedding = np.random.rand(384)
            mock_encode.return_value = mock_embedding

            with patch("search.DB_PATH", db_path):
                results = search_movies_by_plot("test", top_k=10)
                assert results == []

    @patch("search.model.encode")
    def test_search_movies_by_plot_returns_sorted_results(self, mock_encode, temp_db):
        """Test that results are sorted by similarity."""
        mock_embedding = np.random.rand(384)
        mock_encode.return_value = mock_embedding

        with patch("search.DB_PATH", temp_db):
            results = search_movies_by_plot("movie", top_k=3)
            if len(results) > 1:
                # Check that results are sorted by similarity (9th element) in descending order
                similarities = [r[9] for r in results]
                assert similarities == sorted(similarities, reverse=True)
