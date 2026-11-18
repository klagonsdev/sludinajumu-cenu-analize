"""Tīmekļa saskarne administratoram. Katra funkcija atbilst vienai lapai."""
from flask import Flask
from flask import render_template
from sludinajumi.storage import db

DB_PATH = "data/sludinajumi.db"

app = Flask(__name__)

@app.route("/")
def index():
    """Sākumlapa."""
    return render_template("index.html", virsraksts="Sludinājumu cenu analīzes sistēma")

@app.route("/vaksana")
def vaksana():
    """Katras sadaļas pēdējā vākšanas reize."""
    conn = db.connect(DB_PATH)
    reizes = db.latest_runs(conn)
    conn.close()
    return render_template("vaksana.html", reizes=reizes, virsraksts="Sludinājumu cenu analīzes sistēma")