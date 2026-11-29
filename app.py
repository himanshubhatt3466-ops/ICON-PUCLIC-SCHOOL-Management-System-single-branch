import html
import os
import sqlite3
import datetime
from flask import Flask, request, redirect, abort

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "school.db")


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def e(x):
    return html.escape("" if x is None else str(x))


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_name TEXT,
            roll_no TEXT,
            father_name TEXT,
            phone TEXT
        );
        CREATE TABLE IF NOT EXISTS fee_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            amount REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT UNIQUE,
            student_id INTEGER NOT NULL,
            created_at TEXT,
            total REAL,
            payment_mode TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id)
        );
        CREATE TABLE IF NOT EXISTS receipt_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_id INTEGER NOT NULL,
            fee_name TEXT,
            amount REAL,
            FOREIGN KEY (receipt_id) REFERENCES receipts(id)
        );
        """)
        if not c.execute("SELECT 1 FROM fee_types").fetchone():
            c.executemany(
                "INSERT INTO fee_types(name, amount) VALUES(?, ?)",
                [("School Fee", 1000), ("Bus Fee", 500),
                 ("Exam Fee", 200), ("Library Fee", 100)],
            )


def layout(title, body):
    return f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<style>
body{{font-family:Arial,sans-serif;margin:0;background:#f4f6f9}}
header{{background:#1e3a8a;color:#fff;padding:12px 20px}}
header a{{color:#fff;margin-right:18px;text-decoration:none;font-weight:bold}}
main{{padding:20px;max-width:900px;margin:20px auto;background:#fff;border-radius:6px}}
table{{width:100%;border-collapse:collapse;margin-top:10px}}
td,th{{border:1px solid #ddd;padding:7px;text-align:left}}
input,select{{padding:6px;margin:4px 0}}
button{{padding:8px 16px;background:#1e3a8a;color:#fff;border:0;border-radius:4px;cursor:pointer}}
.card{{border:2px solid #333;padding:20px}}
@media print{{header,.noprint{{display:none}} main{{box-shadow:none}}}}
</style></head><body>
<header><a href="/">Dashboard</a><a href="/students/new">Naya Student</a></header>
<main>{body}</main></body></html>"""


@app.route("/")
def index():
    with db() as c:
        students = c.execute("SELECT * FROM students ORDER BY name").fetchall()
    rows = "".join(
        f'<tr><td>{e(s["name"])}</td><td>{e(s["class_name"])}</td>'
        f'<td>{e(s["roll_no"])}</td>'
        f'<td><a href="/receipts/new/{s["id"]}">Receipt banao</a></td></tr>'
        for s in students
    )
    return layout("Dashboard",
        f"<h2>Students</h2><table><tr><th>Naam</th><th>Class</th>"
        f"<th>Roll No</th><th>Action</th></tr>{rows}</table>")


@app.route("/students/new", methods=["GET", "POST"])
def new_student():
    if request.method == "POST":
        f = request.form
        with db() as c:
            c.execute(
                "INSERT INTO students(name, class_name, roll_no, father_name, phone) "
                "VALUES(?, ?, ?, ?, ?)",
                (f["name"], f.get("class_name"), f.get("roll_no"),
                 f.get("father_name"), f.get("phone")))
        return redirect("/")
    return layout("Naya Student", """
<h2>Naya Student</h2>
<form method="post">
Naam<br><input name="name" required><br>
Class<br><input name="class_name"><br>
Roll No<br><input name="roll_no"><br>
Father ka naam<br><input name="father_name"><br>
Phone<br><input name="phone"><br>
<button>Save</button>
</form>""")


@app.route("/receipts/new/<int:sid>", methods=["GET", "POST"])
def new_receipt(sid):
    with db() as c:
        s = c.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
        if not s:
            abort(404)
        fees = c.execute("SELECT * FROM fee_types ORDER BY name").fetchall()

        if request.method == "POST":
            items = []
            for fee in fees:
                if request.form.get(f"chk_{fee['id']}"):
                    amt = float(request.form.get(f"amt_{fee['id']}") or 0)
                    if amt > 0:
                        items.append((fee["name"], amt))
            if not items:
                return layout("Error", "<h3>Koi fee select nahi ki gayi.</h3>")

            total = sum(a for _, a in items)
            now = datetime.datetime.now().isoformat(timespec="seconds")
            cur = c.execute(
                "INSERT INTO receipts(student_id, created_at, total, payment_mode) "
                "VALUES(?, ?, ?, ?)",
                (sid, now, total, request.form.get("mode", "Cash")))
            rid = cur.lastrowid
            rno = f"R{datetime.date.today():%Y%m%d}-{rid:04d}"
            c.execute("UPDATE receipts SET receipt_no=? WHERE id=?", (rno, rid))
            c.executemany(
                "INSERT INTO receipt_items(receipt_id, fee_name, amount) VALUES(?, ?, ?)",
                [(rid, n, a) for n, a in items])
            return redirect(f"/receipts/{rid}")

    rows = "".join(
        f'<tr><td><input type="checkbox" name="chk_{f["id"]}" checked></td>'
        f'<td>{e(f["name"])}</td>'
        f'<td><input type="number" name="amt_{f["id"]}" value="{f["amount"]:.0f}"></td></tr>'
        for f in fees
    )
    body = f"""<h2>Receipt - {e(s['name'])} (Class {e(s['class_name'])})</h2>
<form method="post">
<table><tr><th>Select</th><th>Fee</th><th>Amount (Rs.)</th></tr>{rows}</table>
<br>Payment mode
<select name="mode"><option>Cash</option><option>UPI</option>
<option>Card</option><option>Bank Transfer</option></select><br><br>
<button>Receipt banao</button>
</form>"""
    return layout("Receipt", body)


@app.route("/receipts/<int:rid>")
def view_receipt(rid):
    with db() as c:
        r = c.execute(
            "SELECT r.*, s.name, s.class_name, s.roll_no, s.father_name "
            "FROM receipts r JOIN students s ON s.id = r.student_id WHERE r.id=?",
            (rid,)).fetchone()
        if not r:
            abort(404)
        items = c.execute(
            "SELECT * FROM receipt_items WHERE receipt_id=?", (rid,)).fetchall()

    rows = "".join(
        f'<tr><td>{e(i["fee_name"])}</td>'
        f'<td style="text-align:right">{i["amount"]:.2f}</td></tr>'
        for i in items)
    body = f"""<div class="card">
<h2 style="text-align:center">FEE RECEIPT</h2>
<p>Receipt No: <b>{e(r['receipt_no'])}</b> &nbsp;&nbsp; Date: {e(r['created_at'][:10])}</p>
<p>Student: <b>{e(r['name'])}</b> | Class: {e(r['class_name'])} | Roll: {e(r['roll_no'])}<br>
Father: {e(r['father_name'])}</p>
<table><tr><th>Fee</th><th style="text-align:right">Amount (Rs.)</th></tr>{rows}
<tr><th>Total</th><th style="text-align:right">{r['total']:.2f}</th></tr></table>
<p>Payment mode: {e(r['payment_mode'])}</p>
</div>
<p class="noprint"><button onclick="window.print()">Print / PDF</button></p>"""
    return layout("Receipt", body)


init_db()

if __name__ == "__main__":
    app.run(debug=True)
