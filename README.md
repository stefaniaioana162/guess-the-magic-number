# Guess the Magic Number

A small Flask web game based on the classic number guessing game.

I started from a simple Python idea and turned it into a web app with user accounts, difficulty levels, saved scores, recent game history and a leaderboard.

## Main Features

- User registration
- User login and logout
- Password hashing
- Difficulty levels
- Random secret number generation
- Feedback after each guess
- Score calculation
- Saved total score
- Saved games played
- Saved games won
- Win rate calculation
- Recent game history
- Leaderboard
- Responsive interface

## Difficulty Levels

| Difficulty | Number Range | Attempts |
| ---------- | -----------: | -------: |
| Easy       |       1 - 10 |        5 |
| Medium     |       1 - 50 |        8 |
| Hard       |      1 - 100 |       10 |

The score depends on the difficulty level and how many attempts the user has left.

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- Jinja templates
- Werkzeug password hashing
- Flask sessions

## Project Structure

```text
guess_magic_number/
│
├── app.py
├── config.py
├── game.db
├── README.md
├── requirements.txt
│
├── templates/
│   ├── index.html
│   ├── login.html
│   └── register.html
│
└── static/
    └── style.css
```

## How to Run the Project

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install the requirements:

```bash
pip install -r requirements.txt
```

Run the app:

```bash
python app.py
```

Open it in the browser:

```text
http://127.0.0.1:5000/
```

## How the Game Works

The user creates an account, logs in and chooses a difficulty level.

The app generates a random number. After each guess, the user receives feedback such as too low, too high or close. When the game ends, the result is saved in the database and appears in the user statistics.

## What I Practiced

With this project, I practiced:

- Flask routes
- user authentication
- password hashing
- sessions
- random number logic
- form validation
- SQLite database storage
- leaderboard logic
- Jinja templates
- responsive CSS

## Possible Future Improvements

Some features I could add later:

- achievement badges
- more game modes
- timer challenge
- password reset
- admin dashboard
- online deployment

## Author

Created as a Python and Flask portfolio project.
