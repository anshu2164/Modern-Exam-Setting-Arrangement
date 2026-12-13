from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "exam_seating_secret"

DATABASE = "database.db"


# Database connection
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Create database tables automatically
def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_name TEXT UNIQUE NOT NULL,
            capacity INTEGER NOT NULL CHECK(capacity > 0)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER UNIQUE,
            room_id INTEGER,
            seat_no INTEGER,
            FOREIGN KEY(student_id) REFERENCES students(id),
            FOREIGN KEY(room_id) REFERENCES rooms(id),
            UNIQUE(room_id, seat_no)
        )
    """)

    conn.commit()
    conn.close()


# Dashboard
@app.route("/")
def index():
    conn = get_db()

    students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    rooms = conn.execute(
        "SELECT COUNT(*) FROM rooms"
    ).fetchone()[0]

    allocations = conn.execute(
        "SELECT COUNT(*) FROM allocations"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "index.html",
        students=students,
        rooms=rooms,
        allocations=allocations
    )


# Student management
@app.route("/students", methods=["GET", "POST"])
def students_page():
    conn = get_db()

    if request.method == "POST":
        roll = request.form.get("roll", "").strip()
        name = request.form.get("name", "").strip()

        if not roll or not name:
            flash("Please enter student details.")
        else:
            try:
                conn.execute(
                    "INSERT INTO students (roll, name) VALUES (?, ?)",
                    (roll, name)
                )
                conn.commit()
                flash("Student added successfully!")
            except sqlite3.IntegrityError:
                flash("Roll number already exists.")

        conn.close()
        return redirect(url_for("students_page"))

    students = conn.execute(
        "SELECT * FROM students ORDER BY roll"
    ).fetchall()

    conn.close()
    return render_template("student.html", students=students)


# Room management
@app.route("/rooms", methods=["GET", "POST"])
def rooms_page():
    conn = get_db()

    if request.method == "POST":
        room_name = request.form.get("room_name", "").strip()

        try:
            capacity = int(request.form.get("capacity", "0"))

            if not room_name or capacity <= 0:
                raise ValueError

            conn.execute(
                "INSERT INTO rooms (room_name, capacity) VALUES (?, ?)",
                (room_name, capacity)
            )
            conn.commit()
            flash("Room added successfully!")

        except ValueError:
            flash("Enter a valid room name and capacity.")
        except sqlite3.IntegrityError:
            flash("Room already exists.")

        conn.close()
        return redirect(url_for("rooms_page"))

    rooms = conn.execute(
        "SELECT * FROM rooms"
    ).fetchall()

    conn.close()
    return render_template("room.html", rooms=rooms)


# Automatic seat allocation
@app.route("/allocate")
def allocate():
    conn = get_db()

    students = conn.execute(
        "SELECT * FROM students ORDER BY roll"
    ).fetchall()

    rooms = conn.execute(
        "SELECT * FROM rooms ORDER BY id"
    ).fetchall()

    total_capacity = sum(room["capacity"] for room in rooms)

    if not students:
        flash("Add students first.")

    elif not rooms:
        flash("Add examination rooms first.")

    elif len(students) > total_capacity:
        flash("Not enough room capacity.")

    else:
        conn.execute("DELETE FROM allocations")

        student_index = 0

        for room in rooms:
            for seat in range(1, room["capacity"] + 1):

                if student_index >= len(students):
                    break

                student = students[student_index]

                conn.execute("""
                    INSERT INTO allocations
                    (student_id, room_id, seat_no)
                    VALUES (?, ?, ?)
                """, (
                    student["id"],
                    room["id"],
                    seat
                ))

                student_index += 1

        conn.commit()
        flash("Seats allocated successfully!")

    conn.close()
    return redirect(url_for("seating_page"))


# Seating arrangement
@app.route("/seating")
def seating_page():
    conn = get_db()

    allocations = conn.execute("""
        SELECT students.roll,
               students.name,
               rooms.room_name,
               allocations.seat_no

        FROM allocations

        JOIN students
        ON students.id = allocations.student_id

        JOIN rooms
        ON rooms.id = allocations.room_id

        ORDER BY rooms.id, allocations.seat_no
    """).fetchall()

    conn.close()

    return render_template(
        "seating.html",
        allocations=allocations
    )


# Start application
if __name__ == "__main__":
    init_db()
    app.run(debug=True)