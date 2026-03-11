from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Generator, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "hrms.db"
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="HRMS Lite API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@contextmanager
def get_conn() -> Generator[sqlite3.Connection, None, None]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                department TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(employee_id, attendance_date),
                FOREIGN KEY(employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE
            )
            """
        )


class EmployeeCreate(BaseModel):
    employee_id: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    department: str = Field(min_length=2, max_length=100)


class EmployeeOut(BaseModel):
    employee_id: str
    full_name: str
    email: EmailStr
    department: str


class AttendanceCreate(BaseModel):
    employee_id: str = Field(min_length=1)
    attendance_date: date
    status: Literal["Present", "Absent"]


class AttendanceOut(BaseModel):
    id: int
    employee_id: str
    attendance_date: str
    status: Literal["Present", "Absent"]


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/employees", response_model=list[EmployeeOut])
def list_employees() -> list[EmployeeOut]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT employee_id, full_name, email, department FROM employees ORDER BY created_at DESC"
        ).fetchall()
    return [EmployeeOut(**dict(row)) for row in rows]


@app.post("/api/employees", response_model=EmployeeOut, status_code=201)
def create_employee(payload: EmployeeCreate) -> EmployeeOut:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT 1 FROM employees WHERE employee_id = ? OR email = ?",
            (payload.employee_id.strip(), payload.email.lower()),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Employee ID or email already exists")

        conn.execute(
            """
            INSERT INTO employees (employee_id, full_name, email, department)
            VALUES (?, ?, ?, ?)
            """,
            (
                payload.employee_id.strip(),
                payload.full_name.strip(),
                payload.email.lower(),
                payload.department.strip(),
            ),
        )

        row = conn.execute(
            "SELECT employee_id, full_name, email, department FROM employees WHERE employee_id = ?",
            (payload.employee_id.strip(),),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=500, detail="Failed to create employee")

    return EmployeeOut(**dict(row))


@app.delete("/api/employees/{employee_id}")
def delete_employee(employee_id: str) -> dict[str, str]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM employees WHERE employee_id = ?", (employee_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Employee not found")

        conn.execute("DELETE FROM attendance WHERE employee_id = ?", (employee_id,))
        conn.execute("DELETE FROM employees WHERE employee_id = ?", (employee_id,))

    return {"message": "Employee deleted"}


@app.get("/api/attendance", response_model=list[AttendanceOut])
def list_attendance(employee_id: str | None = None, attendance_date: date | None = None) -> list[AttendanceOut]:
    base_query = "SELECT id, employee_id, attendance_date, status FROM attendance"
    filters: list[str] = []
    values: list[str] = []

    if employee_id:
        filters.append("employee_id = ?")
        values.append(employee_id)
    if attendance_date:
        filters.append("attendance_date = ?")
        values.append(str(attendance_date))

    if filters:
        base_query += " WHERE " + " AND ".join(filters)
    base_query += " ORDER BY attendance_date DESC, created_at DESC"

    with get_conn() as conn:
        rows = conn.execute(base_query, values).fetchall()

    return [AttendanceOut(**dict(row)) for row in rows]


@app.post("/api/attendance", response_model=AttendanceOut, status_code=201)
def mark_attendance(payload: AttendanceCreate) -> AttendanceOut:
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT 1 FROM employees WHERE employee_id = ?", (payload.employee_id,)
        ).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="Employee not found")

        duplicate = conn.execute(
            "SELECT 1 FROM attendance WHERE employee_id = ? AND attendance_date = ?",
            (payload.employee_id, str(payload.attendance_date)),
        ).fetchone()
        if duplicate:
            raise HTTPException(status_code=409, detail="Attendance already marked for this date")

        cursor = conn.execute(
            """
            INSERT INTO attendance (employee_id, attendance_date, status)
            VALUES (?, ?, ?)
            """,
            (payload.employee_id, str(payload.attendance_date), payload.status),
        )

        row = conn.execute(
            "SELECT id, employee_id, attendance_date, status FROM attendance WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=500, detail="Failed to mark attendance")

    return AttendanceOut(**dict(row))


@app.get("/")
def serve_frontend() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")
