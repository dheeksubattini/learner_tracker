# 🎓 Learner Tracker

A simple web app to plan learning tasks and track progress.

## Features
- Sign Up, Login and Logout
- Dashboard with total, completed and pending tasks
- Add, edit and delete tasks
- Due date and priority (High / Medium / Low)
- Mark tasks as Completed or Pending
- Progress chart
- Profile page with name editing

## Technologies Used
| Part     | Technology           |
|----------|----------------------|
| Frontend | HTML, CSS, JavaScript |
| Backend  | Python (Flask)       |
| Database | SQLite               |

## Project Structure
```
learner-tracker/
├── index.html      # Page structure
├── style.css       # Design
├── script.js       # Frontend logic
├── app.py          # Flask backend and API
├── database.sql    # Table definitions
└── README.md
```
`tracker.db` is created automatically on the first run.

## How to Run
1. Install Python 3.
2. Open a terminal in the project folder.
3. Install Flask:
   ```bash
   pip install flask
   ```
4. Start the server:
   ```bash
   python app.py
   ```
5. Open `http://127.0.0.1:5000` in your browser.

## Database
- **users**: id, name, email, password (hashed), joined
- **tasks**: id, user_id, title, due, priority, done

## API Endpoints
| Method | URL               | Purpose              |
|--------|-------------------|----------------------|
| POST   | `/api/signup`     | Create account       |
| POST   | `/api/login`      | Login                |
| POST   | `/api/logout`     | Logout               |
| GET    | `/api/me`         | Get profile          |
| PUT    | `/api/me`         | Update name          |
| GET    | `/api/tasks`      | List tasks           |
| POST   | `/api/tasks`      | Add task             |
| PUT    | `/api/tasks/<id>` | Edit task            |
| PATCH  | `/api/tasks/<id>` | Change status        |
| DELETE | `/api/tasks/<id>` | Delete task          |

## Note
Restarting the server logs users out. Saved data remains in `tracker.db`.

## Author
Dheekshitha Battini
