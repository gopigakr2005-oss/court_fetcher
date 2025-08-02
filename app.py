# app.py
from flask import Flask, render_template, request, redirect, url_for, send_file
import sqlite3, requests
from bs4 import BeautifulSoup
import os
from datetime import datetime

app = Flask(__name__)
DB = "caselog.sqlite"

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute('''CREATE TABLE IF NOT EXISTS queries (
            id INTEGER PRIMARY KEY, court TEXT, case_type TEXT,
            case_number TEXT, case_year TEXT, timestamp TEXT, 
            raw_response TEXT, parsed_json TEXT)''')

@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    message = ""
    if request.method == "POST":
        court = request.form.get("court")
        case_type = request.form.get("case_type")
        case_number = request.form.get("case_number")
        case_year = request.form.get("case_year")
        # For illustration: construct mock search URL.
        url = "https://delhihighcourt.nic.in/case_status_search"  # Substitute with real
        payload = {
            "case_type": case_type,
            "case_number": case_number,
            "case_year": case_year,
        }
        try:
            r = requests.post(url, data=payload, timeout=15)
            r.raise_for_status()
            # Parse with BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            parties = soup.find("span", id="parties").text  # Example only
            filing = soup.find("span", id="filing_date").text
            hearing = soup.find("span", id="next_hearing").text
            pdf_link = soup.find("a", class_="order-pdf")["href"]
            items = {
                "parties": parties,
                "filing": filing,
                "hearing": hearing,
                "pdf_link": pdf_link,
            }
            with sqlite3.connect(DB) as con:
                con.execute("INSERT INTO queries (court, case_type, case_number, case_year, timestamp, raw_response, parsed_json) VALUES (?, ?, ?, ?, ?, ?, ?)", (
                    court, case_type, case_number, case_year, datetime.now(), r.text, str(items)
                ))
            result = items
        except Exception as ex:
            message = "Could not fetch case info. Please verify inputs or try later. Error: " + str(ex)
    # Fetch recent history for display
    with sqlite3.connect(DB) as con:
        log = con.execute("SELECT court, case_type, case_number, case_year, timestamp FROM queries ORDER BY id DESC LIMIT 5").fetchall()
    return render_template("form.html", result=result, message=message, log=log)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
