"""Tīmekļa saskarne administratoram. Katra funkcija atbilst vienai lapai."""
from flask import Flask
from flask import render_template
from sludinajumi.storage import db
from sludinajumi.analysis import chains, prices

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
    return render_template("vaksana.html", reizes=reizes, virsraksts="Vākšanas pārskats")

@app.route("/kedes")
def kedes():
    """Pārpublicēšanas ķēdes ar cenas maiņu, kuras vēl pārdodās, sakārtotas no lielākās atlaides."""
    conn = db.connect(DB_PATH)
    saraksts = chains.repost_chains(conn, only_changed=True, only_active=True)
    conn.close()
    return render_template("kedes.html", kedes=saraksts, virsraksts="Pārpublicētie sludinājumi / Cenu izmaiņas")

@app.route("/segmenti")
def segmenti():
    """Katra tirgus segmenta cenas jaunākajā dienā."""
    conn = db.connect(DB_PATH)
    auto, iphone = prices.segment_prices(conn)
    conn.close()
    return render_template("segmenti.html", auto=auto, iphone=iphone, virsraksts="Segmentu cenas")