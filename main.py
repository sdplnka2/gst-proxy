from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import time

app = Flask(__name__)
CORS(app)

CACHE = {}
TTL = 60 * 60  # 1 hour cache
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

def parse_status_from_html(html):
    text = BeautifulSoup(html, "lxml").get_text(separator=" ").strip().lower()
    if "active" in text and "inactive" not in text:
        return "Active"
    if "cancelled" in text or "cancelled / inactive" in text or "cancelled/inactive" in text:
        return "Cancelled"
    if "inactive" in text and "active" not in text:
        return "Inactive"
    if "suspended" in text:
        return "Suspended"
    if "not found" in text or "no record" in text or "invalid" in text:
        return "Not found"
    return "Unknown"

@app.route("/gststatus")
def gststatus():
    gst = request.args.get("gst", "").strip()
    if not gst:
        return jsonify({"error": "missing gst"}), 400
    now = time.time()
    cached = CACHE.get(gst)
    if cached and now - cached["ts"] < TTL:
        return jsonify({"gst": gst, "status": cached["status"], "source": "cache"})
    url = f"https://razorpay.com/gst-number-search/{gst}"
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        resp.raise_for_status()
        status = parse_status_from_html(resp.text)
        CACHE[gst] = {"status": status, "ts": now}
        return jsonify({"gst": gst, "status": status, "source": "razorpay"})
    except requests.RequestException as ex:
        return jsonify({"gst": gst, "status": "Error", "error": str(ex)}), 502

@app.route("/")
def index():
    return "GST proxy running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
