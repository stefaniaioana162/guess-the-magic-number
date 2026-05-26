"""Guess the Magic Number - Flask web game.

This application allows users to create an account, log in, play a number
guessing game, save results, and compare scores on a leaderboard.
"""

import random
import sqlite3
from datetime import datetime
from typing import Optional

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config

app = Flask(__name__)
app.config.from_object(Config)

DATABASE_NAME = app.config["DATABASE_NAME"]

DIFFICULTIES = {
    "easy": {
        "label": "Easy",
        "max_number": 10,
        "max_attempts": 5,
        "base_points": 5,
    },
    "medium": {
        "label": "Medium",
        "max_number": 50,
        "max_attempts": 8,
        "base_points": 10,
    },
    "hard": {
        "label": "Hard",
        "max_number": 100,
        "max_attempts": 10,
        "base_points": 20,
    },
}


# ---------- Database helpers ----------


def get_connection() -> sqlite3.Connection:
    """Create and return a connection to the SQLite database."""
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def column_exists(cursor: sqlite3.Cursor, table_name: str, column_name: str) -> bool:
    """Return True if a column exists in a SQLite table."""
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()
    return any(column["name"] == column_name for column in columns)


def create_tables() -> None:
    """Create and update the required database tables."""
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            total_score INTEGER DEFAULT 0,
            games_played INTEGER DEFAULT 0,
            games_won INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS game_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            difficulty TEXT NOT NULL,
            secret_number INTEGER NOT NULL,
            attempts_used INTEGER NOT NULL,
            won INTEGER NOT NULL,
            played_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )

    if not column_exists(cursor, "game_history", "score_earned"):
        cursor.execute("ALTER TABLE game_history ADD COLUMN score_earned INTEGER DEFAULT 0")

    connection.commit()
    connection.close()


# ---------- User helpers ----------


def get_current_user() -> Optional[sqlite3.Row]:
    """Return the currently logged-in user, or None if nobody is logged in."""
    user_id = session.get("user_id")

    if not user_id:
        return None

    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    connection.close()

    return user


def validate_registration(username: str, password: str, confirm_password: str) -> Optional[str]:
    """Validate registration data and return an error message if invalid."""
    if not username or not password or not confirm_password:
        return "Please complete all fields."

    if len(username) < 3:
        return "Username must have at least 3 characters."

    if len(username) > 20:
        return "Username must have maximum 20 characters."

    if not username.replace("_", "").isalnum():
        return "Username can only contain letters, numbers, and underscores."

    if len(password) < 6:
        return "Password must have at least 6 characters."

    if password != confirm_password:
        return "Passwords do not match."

    return None


# ---------- Game helpers ----------


def start_new_game(difficulty: str) -> None:
    """Start a new game round and store the round data in the session."""
    settings = DIFFICULTIES[difficulty]

    session["difficulty"] = difficulty
    session["max_number"] = settings["max_number"]
    session["max_attempts"] = settings["max_attempts"]
    session["secret_number"] = random.randint(1, settings["max_number"])
    session["attempts"] = 0
    session["message"] = "New round started. Make your first guess."
    session["hint"] = ""
    session["game_over"] = False
    session["won"] = False
    session["score_earned"] = 0


def get_hint(guess: int, secret_number: int) -> str:
    """Return a useful hint based on the distance from the secret number."""
    difference = abs(guess - secret_number)

    if difference == 0:
        return ""
    if difference <= 2:
        return "Very close. You are almost there."
    if difference <= 5:
        return "Close. Adjust your next guess carefully."

    return "Far away. Try a bigger change."


def calculate_score(difficulty: str, attempts_used: int) -> int:
    """Calculate score using difficulty and number of attempts used."""
    settings = DIFFICULTIES[difficulty]
    base_points = settings["base_points"]
    max_attempts = settings["max_attempts"]
    bonus_points = max_attempts - attempts_used

    return max(base_points + bonus_points, base_points)


def save_game_result(
    user_id: int,
    difficulty: str,
    secret_number: int,
    attempts_used: int,
    won: bool,
    score_earned: int,
) -> None:
    """Save one finished game round and update the user's statistics."""
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO game_history
        (user_id, difficulty, secret_number, attempts_used, won, played_at, score_earned)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            difficulty,
            secret_number,
            attempts_used,
            1 if won else 0,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            score_earned,
        ),
    )

    if won:
        cursor.execute(
            """
            UPDATE users
            SET total_score = total_score + ?,
                games_played = games_played + 1,
                games_won = games_won + 1
            WHERE id = ?
            """,
            (score_earned, user_id),
        )
    else:
        cursor.execute(
            """
            UPDATE users
            SET games_played = games_played + 1
            WHERE id = ?
            """,
            (user_id,),
        )

    connection.commit()
    connection.close()


def get_user_history(user_id: int) -> list[sqlite3.Row]:
    """Return the 10 most recent game rounds for a user."""
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM game_history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 10
        """,
        (user_id,),
    )

    history = cursor.fetchall()
    connection.close()

    return history


def get_best_result(user_id: int) -> Optional[sqlite3.Row]:
    """Return the user's best won round."""
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT difficulty, attempts_used, score_earned, played_at
        FROM game_history
        WHERE user_id = ? AND won = 1
        ORDER BY score_earned DESC, attempts_used ASC
        LIMIT 1
        """,
        (user_id,),
    )

    best_result = cursor.fetchone()
    connection.close()

    return best_result


def get_leaderboard() -> list[sqlite3.Row]:
    """Return the top 10 users ordered by score and wins."""
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT username, total_score, games_played, games_won
        FROM users
        ORDER BY total_score DESC, games_won DESC, games_played ASC
        LIMIT 10
        """
    )

    leaderboard = cursor.fetchall()
    connection.close()

    return leaderboard


def get_win_rate(user: sqlite3.Row) -> int:
    """Calculate the user's win rate as a rounded percentage."""
    if user["games_played"] == 0:
        return 0

    return round((user["games_won"] / user["games_played"]) * 100)


# ---------- Routes ----------


@app.before_request
def prepare_database() -> None:
    """Ensure the database exists before each request."""
    create_tables()


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register a new user account."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = validate_registration(username, password, confirm_password)
        if error:
            return render_template("register.html", error=error, username=username)

        password_hash = generate_password_hash(password)

        try:
            connection = get_connection()
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO users (username, password_hash, created_at)
                VALUES (?, ?, ?)
                """,
                (username, password_hash, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            connection.commit()
            connection.close()
        except sqlite3.IntegrityError:
            return render_template(
                "register.html",
                error="This username already exists.",
                username=username,
            )

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log in an existing user."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        connection.close()

        if user is None or not check_password_hash(user["password_hash"], password):
            return render_template(
                "login.html",
                error="Invalid username or password.",
                username=username,
            )

        session.clear()
        session["user_id"] = user["id"]

        return redirect(url_for("index"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Log out the current user."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
def index():
    """Display the game dashboard and handle game actions."""
    user = get_current_user()

    if user is None:
        return redirect(url_for("login"))

    if request.method == "POST":
        action = request.form.get("action")

        if action == "start":
            difficulty = request.form.get("difficulty", "")

            if difficulty not in DIFFICULTIES:
                session["message"] = "Please choose a valid difficulty."
                return redirect(url_for("index"))

            start_new_game(difficulty)
            return redirect(url_for("index"))

        if action == "guess":
            if "secret_number" not in session:
                session["message"] = "Please start a game first."
                return redirect(url_for("index"))

            if session.get("game_over"):
                session["message"] = "This round is over. Start a new round."
                return redirect(url_for("index"))

            try:
                guess = int(request.form.get("guess", ""))
            except ValueError:
                session["message"] = "Please enter a valid number."
                return redirect(url_for("index"))

            max_number = session["max_number"]
            if guess < 1 or guess > max_number:
                session["message"] = f"Please enter a number between 1 and {max_number}."
                return redirect(url_for("index"))

            session["attempts"] += 1

            secret_number = session["secret_number"]
            max_attempts = session["max_attempts"]
            difficulty = session["difficulty"]

            if guess < secret_number:
                session["message"] = "Too low. Try a higher number."
                session["hint"] = get_hint(guess, secret_number)

            elif guess > secret_number:
                session["message"] = "Too high. Try a lower number."
                session["hint"] = get_hint(guess, secret_number)

            else:
                score_earned = calculate_score(difficulty, session["attempts"])
                session["message"] = (
                    f"Correct! You guessed it in {session['attempts']} attempts "
                    f"and earned {score_earned} points."
                )
                session["hint"] = ""
                session["game_over"] = True
                session["won"] = True
                session["score_earned"] = score_earned

                save_game_result(
                    user["id"],
                    difficulty,
                    secret_number,
                    session["attempts"],
                    True,
                    score_earned,
                )

            if session["attempts"] >= max_attempts and guess != secret_number:
                session["message"] = f"You lost. The secret number was {secret_number}."
                session["hint"] = ""
                session["game_over"] = True
                session["won"] = False
                session["score_earned"] = 0

                save_game_result(
                    user["id"],
                    difficulty,
                    secret_number,
                    session["attempts"],
                    False,
                    0,
                )

            return redirect(url_for("index"))

        if action == "new_round":
            difficulty = session.get("difficulty", "easy")
            start_new_game(difficulty)
            return redirect(url_for("index"))

    refreshed_user = get_current_user()
    difficulty = session.get("difficulty")
    difficulty_label = DIFFICULTIES[difficulty]["label"] if difficulty in DIFFICULTIES else None

    return render_template(
        "index.html",
        user=refreshed_user,
        difficulties=DIFFICULTIES,
        difficulty=difficulty,
        difficulty_label=difficulty_label,
        max_number=session.get("max_number"),
        max_attempts=session.get("max_attempts"),
        attempts=session.get("attempts", 0),
        message=session.get("message"),
        hint=session.get("hint"),
        game_over=session.get("game_over", False),
        won=session.get("won", False),
        score_earned=session.get("score_earned", 0),
        history=get_user_history(user["id"]),
        leaderboard=get_leaderboard(),
        win_rate=get_win_rate(refreshed_user),
        best_result=get_best_result(user["id"]),
    )


if __name__ == "__main__":
    print("\nOpen the game here:")
    print("http://127.0.0.1:5000/\n")
    app.run(debug=app.config["DEBUG"])
