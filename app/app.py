import os
import time
from pathlib import Path
from flask import Flask, redirect, render_template_string, request, send_from_directory, url_for
import pymysql
from werkzeug.utils import secure_filename

app = Flask(__name__)

RDS_HOST = os.environ.get("RDS_HOST", "")
RDS_USER = os.environ.get("RDS_USER", "admin")
RDS_PASSWORD = os.environ.get("RDS_PASSWORD", "")
RDS_DB = os.environ.get("RDS_DB", "studentdb")
EFS_MOUNT = os.environ.get("EFS_MOUNT", "/mnt/efs")
UPLOAD_DIR = Path(EFS_MOUNT) / "uploads"
STUDENT_NAME = os.environ.get("STUDENT_NAME", "Sumit Yadav")
ROLLNO = os.environ.get("ROLLNO", "2402901520310")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def get_db_connection():
    """Create a short-timeout MySQL connection to RDS."""
    return pymysql.connect(
        host=RDS_HOST,
        user=RDS_USER,
        password=RDS_PASSWORD,
        database=RDS_DB,
        connect_timeout=5,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def init_db():
    """Ensure the students table and dms_user exist in RDS."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    roll_no VARCHAR(32) NOT NULL,
                    name VARCHAR(100) NOT NULL,
                    branch VARCHAR(50) NOT NULL,
                    email VARCHAR(120) NOT NULL,
                    photo_filename VARCHAR(255) DEFAULT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cur.execute(
                "CREATE USER IF NOT EXISTS 'dms_user'@'%%' IDENTIFIED BY %s",
                (RDS_PASSWORD,),
            )
            cur.execute(
                "GRANT ALL PRIVILEGES ON studentdb.* TO 'dms_user'@'%'"
            )
            cur.execute("FLUSH PRIVILEGES")
    finally:
        conn.close()


def is_efs_mounted():
    """Return True if EFS_MOUNT is an active mount point and writable."""
    if not os.path.ismount(EFS_MOUNT):
        return False
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_DIR.exists()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


HOME_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CampusConnect – Student Directory ({{ rollno }})</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: system-ui, -apple-system, sans-serif; background: #f3f6fb; color: #1e293b; }
    header { background: #1e3a5f; color: #fff; padding: 1.25rem 2rem; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem; }
    header h1 { font-size: 1.4rem; }
    header .meta { font-size: 0.9rem; opacity: 0.9; }
    main { max-width: 1020px; margin: 2rem auto; padding: 0 1.25rem; }
    .panel { background: #fff; border-radius: 12px; padding: 1.5rem; box-shadow: 0 2px 10px rgba(15,23,42,0.06); margin-bottom: 1.75rem; }
    h2 { font-size: 1.15rem; margin-bottom: 1rem; color: #1e3a5f; }
    form { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.85rem; align-items: end; }
    label { display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 0.25rem; color: #475569; }
    input { width: 100%; padding: 0.55rem 0.7rem; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 0.9rem; }
    button { background: #2563eb; color: #fff; border: none; padding: 0.65rem 1.25rem; border-radius: 8px; font-weight: 600; cursor: pointer; }
    button:hover { background: #1d4ed8; }
    .alert { background: #fee2e2; color: #991b1b; padding: 0.85rem 1rem; border-radius: 8px; margin-bottom: 1rem; }
    .count { font-size: 0.9rem; color: #475569; margin-bottom: 1rem; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 1rem; }
    .card { border: 1px solid #e2e8f0; border-radius: 10px; padding: 1rem; background: #fafcff; display: flex; gap: 0.85rem; align-items: center; }
    .avatar { width: 56px; height: 56px; border-radius: 50%; object-fit: cover; background: #dbeafe; display: flex; align-items: center; justify-content: center; font-weight: 700; color: #1e40af; flex-shrink: 0; }
    .info h3 { font-size: 0.98rem; margin-bottom: 0.15rem; }
    .info p { font-size: 0.8rem; color: #475569; word-break: break-word; }
    footer { text-align: center; padding: 1.5rem; font-size: 0.85rem; color: #64748b; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>CampusConnect – Student Directory</h1>
      <div class="meta">EC2 + RDS MySQL + Amazon EFS · Owner: {{ student_name }} ({{ rollno }})</div>
    </div>
    <a href="/health" style="color:#93c5fd;text-decoration:none;font-weight:600;">Health Check →</a>
  </header>

  <main>
    {% if error %}
      <div class="alert">{{ error }}</div>
    {% endif %}

    <section class="panel">
      <h2>Add Student (Photo Stored on EFS)</h2>
      <form action="/add" method="post" enctype="multipart/form-data">
        <div>
          <label for="roll_no">Roll No</label>
          <input id="roll_no" name="roll_no" required placeholder="2402901520310" />
        </div>
        <div>
          <label for="name">Full Name</label>
          <input id="name" name="name" required placeholder="Sumit Yadav" />
        </div>
        <div>
          <label for="branch">Branch</label>
          <input id="branch" name="branch" required placeholder="CSE" />
        </div>
        <div>
          <label for="email">Email</label>
          <input id="email" name="email" type="email" required placeholder="sumit@example.com" />
        </div>
        <div>
          <label for="photo">Photo (optional)</label>
          <input id="photo" name="photo" type="file" accept="image/*" />
        </div>
        <div>
          <button type="submit">Add Student</button>
        </div>
      </form>
    </section>

    <section class="panel">
      <h2>Registered Students</h2>
      <p class="count">Total students in RDS: <strong>{{ students|length }}</strong></p>
      <div class="grid">
        {% for s in students %}
          <div class="card">
            {% if s.photo_filename %}
              <img class="avatar" src="{{ url_for('uploaded_file', filename=s.photo_filename) }}" alt="{{ s.name }}" />
            {% else %}
              <div class="avatar">{{ s.name[:1]|upper }}</div>
            {% endif %}
            <div class="info">
              <h3>{{ s.name }}</h3>
              <p>{{ s.roll_no }} · {{ s.branch }}</p>
              <p>{{ s.email }}</p>
            </div>
          </div>
        {% else %}
          <p style="color:#64748b;">No students found yet. Add yourself above or migrate 20 records with DMS.</p>
        {% endfor %}
      </div>
    </section>
  </main>

  <footer>CampusConnect · {{ student_name }} · {{ rollno }}</footer>
</body>
</html>
"""

HEALTH_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>CampusConnect Health Check</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #f8fafc; padding: 3rem; color: #0f172a; }
    .box { max-width: 540px; margin: 0 auto; background: #fff; padding: 2rem; border-radius: 12px; box-shadow: 0 2px 12px rgba(0,0,0,0.08); }
    h1 { margin-bottom: 1rem; color: #1e3a5f; }
    .item { padding: 0.75rem 1rem; border-radius: 8px; margin-bottom: 0.75rem; font-weight: 600; }
    .ok { background: #dcfce7; color: #166534; }
    .fail { background: #fee2e2; color: #991b1b; }
    a { display: inline-block; margin-top: 1rem; color: #2563eb; text-decoration: none; }
  </style>
</head>
<body>
  <div class="box">
    <h1>CampusConnect Health</h1>
    <div class="item {{ 'ok' if db_ok else 'fail' }}">Database: {{ 'connected' if db_ok else 'NOT connected' }}</div>
    <div class="item {{ 'ok' if efs_ok else 'fail' }}">EFS: {{ 'mounted' if efs_ok else 'NOT mounted' }}</div>
    <p><strong>Owner:</strong> {{ student_name }} ({{ rollno }})</p>
    {% if db_error %}<p style="color:#991b1b;font-size:0.85rem;margin-top:0.5rem;">DB detail: {{ db_error }}</p>{% endif %}
    <a href="/">← Back to Directory</a>
  </div>
</body>
</html>
"""


@app.route("/")
def index():
    students = []
    error = None
    try:
        init_db()
        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, roll_no, name, branch, email, photo_filename FROM students ORDER BY id DESC"
                )
                students = cur.fetchall()
        finally:
            conn.close()
    except Exception as exc:
        error = f"Database error: {exc}"
    return render_template_string(
        HOME_TEMPLATE,
        students=students,
        error=error,
        student_name=STUDENT_NAME,
        rollno=ROLLNO,
    )


@app.route("/add", methods=["POST"])
def add_student():
    roll_no = request.form.get("roll_no", "").strip()
    name = request.form.get("name", "").strip()
    branch = request.form.get("branch", "").strip()
    email = request.form.get("email", "").strip()
    photo = request.files.get("photo")

    photo_filename = None
    if photo and photo.filename and allowed_file(photo.filename):
        if is_efs_mounted():
            safe_name = f"{int(time.time())}_{secure_filename(photo.filename)}"
            photo.save(str(UPLOAD_DIR / safe_name))
            photo_filename = safe_name

    init_db()
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO students (roll_no, name, branch, email, photo_filename) VALUES (%s, %s, %s, %s, %s)",
                (roll_no, name, branch, email, photo_filename),
            )
    finally:
        conn.close()
    return redirect(url_for("index"))


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(str(UPLOAD_DIR), filename)


@app.route("/health")
def health():
    db_ok = False
    db_error = None
    try:
        init_db()
        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                db_ok = True
        finally:
            conn.close()
    except Exception as exc:
        db_error = str(exc)

    efs_ok = is_efs_mounted()
    status_code = 200 if (db_ok and efs_ok) else 500
    return (
        render_template_string(
            HEALTH_TEMPLATE,
            db_ok=db_ok,
            efs_ok=efs_ok,
            db_error=db_error,
            student_name=STUDENT_NAME,
            rollno=ROLLNO,
        ),
        status_code,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
