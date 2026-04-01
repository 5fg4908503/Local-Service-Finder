from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "service_finder.db"
DEFAULT_CATEGORIES = [
    "Plumber",
    "Electrician",
    "Tutor",
    "AC Repair",
    "Mechanic",
    "Cleaner",
]


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret")
    app.config["ADMIN_KEY"] = os.getenv("ADMIN_KEY", "admin123")

    @app.before_request
    def before_request() -> None:
        g.db = get_db_connection()

    @app.teardown_request
    def teardown_request(_: Any) -> None:
        db = getattr(g, "db", None)
        if db is not None:
            db.close()

    @app.route("/")
    def home() -> str:
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        providers = search_providers(g.db, query=query, category=category, approved_only=True)
        return render_template(
            "home.html",
            categories=DEFAULT_CATEGORIES,
            providers=providers,
            selected_category=category,
            query=query,
        )

    @app.route("/provider/<int:provider_id>")
    def provider_profile(provider_id: int) -> str:
        provider = g.db.execute(
            "SELECT * FROM providers WHERE id = ? AND is_approved = 1", (provider_id,)
        ).fetchone()
        if provider is None:
            abort(404)
        return render_template("provider.html", provider=provider)

    @app.route("/add-service", methods=["GET", "POST"])
    def add_service() -> str:
        if request.method == "POST":
            form = {key: request.form.get(key, "").strip() for key in [
                "name",
                "service_type",
                "location",
                "phone",
                "whatsapp",
                "description",
                "photo_url",
            ]}

            if not form["name"] or not form["service_type"] or not form["location"] or not form["phone"]:
                flash("Name, service type, location, and phone are required.", "error")
                return render_template("add_service.html", categories=DEFAULT_CATEGORIES, form=form)

            g.db.execute(
                """
                INSERT INTO providers (name, service_type, location, phone, whatsapp, description, photo_url)
                VALUES (:name, :service_type, :location, :phone, :whatsapp, :description, :photo_url)
                """,
                form,
            )
            g.db.commit()
            flash("Your service has been submitted for approval.", "success")
            return redirect(url_for("home"))

        return render_template("add_service.html", categories=DEFAULT_CATEGORIES, form={})

    @app.route("/admin", methods=["GET", "POST"])
    def admin() -> str:
        key = request.args.get("key") or request.form.get("key")
        if key != app.config["ADMIN_KEY"]:
            abort(403)

        if request.method == "POST":
            action = request.form.get("action")
            provider_id = request.form.get("provider_id", type=int)
            if provider_id is not None:
                if action == "approve":
                    g.db.execute("UPDATE providers SET is_approved = 1 WHERE id = ?", (provider_id,))
                elif action == "delete":
                    g.db.execute("DELETE FROM providers WHERE id = ?", (provider_id,))
                g.db.commit()

        providers = g.db.execute("SELECT * FROM providers ORDER BY created_at DESC").fetchall()
        return render_template("admin.html", providers=providers, key=key)

    return app


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def search_providers(db: sqlite3.Connection, query: str = "", category: str = "", approved_only: bool = True) -> list[sqlite3.Row]:
    where = []
    params: list[str] = []

    if approved_only:
        where.append("is_approved = 1")
    if query:
        where.append("(name LIKE ? OR service_type LIKE ? OR location LIKE ?)")
        like = f"%{query}%"
        params.extend([like, like, like])
    if category:
        where.append("service_type = ?")
        params.append(category)

    sql = "SELECT * FROM providers"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY is_featured DESC, rating DESC, created_at DESC"

    return db.execute(sql, params).fetchall()


def init_db() -> None:
    conn = get_db_connection()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS providers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            service_type TEXT NOT NULL,
            location TEXT NOT NULL,
            phone TEXT NOT NULL,
            whatsapp TEXT,
            description TEXT,
            photo_url TEXT,
            rating REAL DEFAULT 0,
            is_featured INTEGER DEFAULT 0,
            is_approved INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()

    existing_count = conn.execute("SELECT COUNT(*) AS count FROM providers").fetchone()["count"]
    if existing_count == 0:
        conn.executemany(
            """
            INSERT INTO providers (name, service_type, location, phone, whatsapp, description, rating, is_featured, is_approved)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("Rafi Electric Works", "Electrician", "Kaliganj", "+8801700000001", "+8801700000001", "Home wiring and emergency fixes.", 4.8, 1, 1),
                ("Nila Plumbing Service", "Plumber", "Kaliganj", "+8801700000002", "+8801700000002", "Leak fixes and pipe setup.", 4.6, 0, 1),
                ("Arif Math Tutor", "Tutor", "Kaliganj", "+8801700000003", "", "Class 8-12 mathematics coaching.", 4.9, 0, 1),
            ],
        )
        conn.commit()
    conn.close()


app = create_app()


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
