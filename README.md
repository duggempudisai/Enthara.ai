# HRMS Lite

A lightweight full-stack Human Resource Management System for managing employees and tracking daily attendance.

## Project Overview

HRMS Lite provides a single-admin interface to:
- Add, list, and delete employees
- Mark employee attendance as Present/Absent by date
- View attendance history
- Filter attendance records by date (bonus)

The app includes server-side validations, proper HTTP status codes, and user-friendly frontend error/loading/empty states.

## Tech Stack

- **Frontend:** HTML, CSS, Vanilla JavaScript
- **Backend:** FastAPI (Python)
- **Database:** SQLite (persistent file-based DB)
- **Deployment-ready runtime:** Uvicorn

## Project Structure

```text
backend/
  main.py
frontend/
  index.html
  assets/
    app.js
    styles.css
requirements.txt
hrms.db (created at runtime)
```

## API Endpoints

- `GET /api/health`
- `GET /api/employees`
- `POST /api/employees`
- `DELETE /api/employees/{employee_id}`
- `GET /api/attendance?employee_id=<id>&attendance_date=<YYYY-MM-DD>`
- `POST /api/attendance`

## Run Locally

1. Install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Start the app:
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```

3. Open:
   - Frontend: `http://localhost:8000/`
   - API docs: `http://localhost:8000/docs`

## Deployment Notes

- Deploy backend using a Python host (Render/Railway/Fly/etc.) with start command:
  ```bash
  uvicorn backend.main:app --host 0.0.0.0 --port $PORT
  ```
- Serve frontend from the same FastAPI service (already integrated in `backend/main.py`).
- Ensure persistent disk if attendance/employee data should survive restarts.

## Assumptions / Limitations

- Single admin user, no authentication (as per assignment scope)
- SQLite is used for simplicity; production scaling may require PostgreSQL/MySQL
- No edit/update employee or attendance records (only required CRUD subset implemented)
