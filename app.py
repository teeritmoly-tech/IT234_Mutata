import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for

app = Flask(__name__)
DATABASE = Path(__file__).with_name("Smart_Office.db")

PAGES = {
    "teams": (
        "Teams", ("ID", "Team name"),
        "SELECT team_id, name FROM teams ORDER BY team_id",
    ),
    "players": (
        "Players", ("Player", "Role", "Team"),
        """SELECT p.nickname, p.role, t.name
           FROM players p JOIN teams t ON p.team_id = t.team_id
           ORDER BY t.name, p.nickname""",
    ),
    "equipment": (
        "Equipment", ("ID", "Equipment", "Player"),
        """SELECT e.asset_id, e.item_type, p.nickname
           FROM equipment e JOIN players p ON e.player_id = p.player_id
           ORDER BY e.asset_id""",
    ),
    "tournaments": (
        "Tournaments", ("Tournament", "Date"),
        "SELECT name, event_date FROM tournaments ORDER BY event_date",
    ),
    "results": (
        "Results", ("Tournament", "Team", "Placement"),
        """SELECT tr.name, t.name, r.placement
           FROM results r
           JOIN tournaments tr ON r.tournament_id = tr.tournament_id
           JOIN teams t ON r.team_id = t.team_id
           ORDER BY tr.event_date, r.placement""",
    ),
}


def connect():
    db = sqlite3.connect(DATABASE.as_uri() + "?mode=rw", uri=True)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def show_page(page, error=None):
    if page not in PAGES:
        abort(404)

    title, headers, query = PAGES[page]
    with closing(connect()) as db:
        rows = db.execute(query).fetchall()

    return render_template(
        "index.html", pages=PAGES, page=page, title=title,
        headers=headers, rows=rows, error=error,
    )


@app.get("/")
def index():
    return show_page("teams")


@app.get("/view/<page>")
def view(page):
    return show_page(page)


@app.post("/teams/<action>")
def change_team(action):
    if action not in {"add", "edit", "delete"}:
        abort(404)

    name = request.form.get("name", "").strip()
    team_id = request.form.get("team_id", type=int)

    if action in {"add", "edit"} and not 1 <= len(name) <= 80:
        return show_page("teams", "กรอกชื่อทีม 1–80 ตัวอักษร"), 400

    if action != "add" and team_id is None:
        abort(400)

    try:
        with closing(connect()) as db, db:
            if action == "add":
                db.execute("INSERT INTO teams (name) VALUES (?)", (name,))
            elif action == "edit":
                result = db.execute(
                    "UPDATE teams SET name = ? WHERE team_id = ?",
                    (name, team_id),
                )
                if result.rowcount == 0:
                    abort(404)
            else:
                result = db.execute(
                    "DELETE FROM teams WHERE team_id = ?", (team_id,)
                )
                if result.rowcount == 0:
                    abort(404)
    except sqlite3.IntegrityError:
        if action == "delete":
            return show_page("teams", "ทีมนี้ยังมีผู้เล่นหรือผลแข่งที่อ้างถึง"), 409
        return show_page("teams", "ชื่อทีมนี้มีอยู่แล้ว"), 409

    return redirect(url_for("index"), code=303)