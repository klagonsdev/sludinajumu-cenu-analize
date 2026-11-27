"""Tīmekļa saskarne administratoram. Katra funkcija atbilst vienai lapai."""
from flask import Flask
from flask import render_template
from sludinajumi.storage import db
from sludinajumi.analysis import chains, prices, deals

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

@app.route("/parpublicetie")
def parpublicetie():
    """Pārpublicēšanas ķēdes ar cenas maiņu, kuras vēl pārdodas, sakārtotas no lielākās atlaides."""
    conn = db.connect(DB_PATH)
    saraksts = chains.repost_chains(conn, only_changed=True, only_active=True)
    diena = prices.latest_day(conn)
    conn.close()
    return render_template("parpublicetie.html", kedes=saraksts, diena=diena, virsraksts="Pārpublicētie sludinājumi / Cenu izmaiņas")

@app.route("/segmenti")
def segmenti():
    """Katra tirgus segmenta cenas jaunākajā dienā."""
    conn = db.connect(DB_PATH)
    auto, iphone = prices.segment_prices(conn)
    diena = prices.latest_day(conn)
    conn.close()
    return render_template("segmenti.html", auto=auto, iphone=iphone, diena=diena, virsraksts="Segmentu cenas")

@app.route("/izdevigie")
def izdevigie():
    """Sludinājumu cenu novērtējums pret segmentu cenām, sakārtots no izdevīgākā."""
    conn = db.connect(DB_PATH)
    diena = prices.latest_day(conn)
    auto = deals.car_deals(conn)
    iphone = deals.phone_deals(conn)
    conn.close()
    auto_skaits = deals.count_labels(auto)
    iphone_skaits = deals.count_labels(iphone)
    return render_template("izdevigie.html", auto=auto, iphone=iphone, auto_skaits=auto_skaits, iphone_skaits=iphone_skaits, diena=diena, virsraksts="Sludinājumu izdevīgums")