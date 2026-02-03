"""Tests for generate_movies module."""

import csv
import tempfile
from pathlib import Path

from generate_movies import DIRECTORS, GENRES, generate_movies_csv


class TestGenerateMoviesCSV:
    """Test movie generation functionality."""

    def test_generate_movies_csv_creates_file(self):
        """Test that CSV file is created."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = Path(tmpdir) / "test_movies.csv"
            generate_movies_csv(str(output_file), num_movies=10)
            assert output_file.exists()

    def test_generate_movies_csv_correct_count(self):
        """Test that correct number of movies are generated."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = Path(tmpdir) / "test_movies.csv"
            generate_movies_csv(str(output_file), num_movies=50)

            with open(output_file) as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                assert len(rows) == 50

    def test_generate_movies_csv_has_headers(self):
        """Test that CSV has correct headers."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = Path(tmpdir) / "test_movies.csv"
            generate_movies_csv(str(output_file), num_movies=5)

            with open(output_file) as f:
                reader = csv.DictReader(f)
                expected_fields = [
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
                assert reader.fieldnames == expected_fields

    def test_generate_movies_csv_data_validity(self):
        """Test that generated movie data is valid."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = Path(tmpdir) / "test_movies.csv"
            generate_movies_csv(str(output_file), num_movies=10)

            with open(output_file) as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader, 1):
                    # Check IMDB ID format
                    assert row["imdb_id"] == f"tt{i:07d}"

                    # Check year is in valid range
                    year = int(row["year"])
                    assert 1950 <= year <= 2024

                    # Check runtime is valid
                    runtime = int(row["runtime_minutes"])
                    assert 80 <= runtime <= 180

                    # Check genres are valid
                    genres = row["genres"].split(",")
                    for genre in genres:
                        assert genre in GENRES

                    # Check rating is in valid range
                    rating = float(row["rating"])
                    assert 4.0 <= rating <= 9.5

                    # Check votes are positive
                    votes = int(row["votes"])
                    assert votes > 0

                    # Check director is valid
                    assert row["director"] in DIRECTORS

                    # Check title and plot are non-empty
                    assert row["title"]
                    assert row["plot"]

    def test_generate_movies_reproducible(self):
        """Test that generation is reproducible with same seed."""
        with tempfile.TemporaryDirectory() as tmpdir:
            file1 = Path(tmpdir) / "movies1.csv"
            file2 = Path(tmpdir) / "movies2.csv"

            generate_movies_csv(str(file1), num_movies=10)
            generate_movies_csv(str(file2), num_movies=10)

            with open(file1) as f1, open(file2) as f2:
                content1 = f1.read()
                content2 = f2.read()
                assert content1 == content2
