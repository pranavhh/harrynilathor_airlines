#!/usr/bin/env python3
"""Skytrax — a dependency-free, server-rendered airline booking demo.

Run with: python3 main.py
The app stores demo bookings in SQLite. It is not a real airline reservation system.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import os
import secrets
import sqlite3
from datetime import date, datetime, timedelta
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("SKYTRAX_DB", ROOT / "skyward.db"))
SECRET = os.environ.get("SKYTRAX_SECRET", "local-demo-only-change-this-secret")
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))

AIRPORTS = {
    "SIN": "Singapore", "LHR": "London", "NRT": "Tokyo", "SYD": "Sydney",
    "BKK": "Bangkok", "DPS": "Bali (Denpasar)", "HKG": "Hong Kong", "SFO": "San Francisco",
}
# Illustrative schedules and fares. These are demo data, not live inventory.
ROUTES = [
    ("SIN", "LHR", "SQ 308", "09:00", "13h 55m", 1088),
    ("SIN", "NRT", "SQ 638", "23:55", "6h 45m", 548),
    ("SIN", "SYD", "SQ 231", "00:45", "7h 50m", 628),
    ("SIN", "BKK", "SQ 706", "07:10", "2h 25m", 218),
    ("SIN", "DPS", "SQ 944", "10:15", "2h 45m", 198),
    ("SIN", "HKG", "SQ 876", "08:20", "3h 55m", 328),
    ("SIN", "SFO", "SQ 32", "09:25", "15h 00m", 1288),
    ("LHR", "SIN", "SQ 317", "11:25", "13h 10m", 1098),
    ("NRT", "SIN", "SQ 637", "11:10", "7h 10m", 558),
    ("SYD", "SIN", "SQ 222", "16:00", "8h 25m", 638),
    ("BKK", "SIN", "SQ 711", "18:30", "2h 25m", 228),
    ("DPS", "SIN", "SQ 947", "21:45", "2h 40m", 208),
    ("HKG", "SIN", "SQ 895", "18:50", "4h 00m", 338),
    ("SFO", "SIN", "SQ 31", "10:15", "17h 25m", 1298),
]


def db_connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db_connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS bookings (
            reference TEXT PRIMARY KEY, flight TEXT NOT NULL, origin TEXT NOT NULL,
            destination TEXT NOT NULL, travel_date TEXT NOT NULL, departure TEXT NOT NULL,
            duration TEXT NOT NULL, passenger TEXT NOT NULL, email TEXT NOT NULL,
            price INTEGER NOT NULL, checked_in INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )""")


def esc(value) -> str:
    return html.escape(str(value or ""), quote=True)


def money(amount: int) -> str:
    return f"SGD {amount:,.0f}"


def get_cookie_email(handler) -> str:
    raw = handler.headers.get("Cookie", "")
    jar = cookies.SimpleCookie()
    try:
        jar.load(raw)
        token = jar.get("skyward_session")
        if not token:
            return ""
        payload, signature = token.value.split(".", 1)
        expected = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return ""
        return str(json.loads(__import__("base64").urlsafe_b64decode(payload + "=" * (-len(payload) % 4))).get("email", ""))
    except (ValueError, TypeError, json.JSONDecodeError):
        return ""


def session_cookie(email: str) -> str:
    import base64
    payload = base64.urlsafe_b64encode(json.dumps({"email": email}, separators=(",", ":")).encode()).decode().rstrip("=")
    signature = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"skyward_session={payload}.{signature}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"


def find_flight(flight_code: str, origin: str, destination: str, travel_date: str):
    for route in ROUTES:
        if route[2] == flight_code and route[0] == origin and route[1] == destination:
            try:
                parsed = date.fromisoformat(travel_date)
            except ValueError:
                return None
            if parsed < date.today() or parsed > date.today() + timedelta(days=365):
                return None
            return route
    return None


def shell(title: str, content: str, email: str = "", message: str = "") -> bytes:
    template = (ROOT / "index.html").read_text(encoding="utf-8")
    nav = '<a href="/">Book flights</a><a href="/trips">My trips</a><a href="/manage">Manage booking</a><a href="/terms">Our terms</a>'
    account = f'<span class="account">{esc(email)}</span>' if email else '<span class="account">Your next journey starts here</span>'
    notice = f'<div class="notice" role="status">{esc(message)}</div>' if message else ""
    page = (template.replace("{{TITLE}}", esc(title + " | Skytrax"))
            .replace("{{NAV}}", nav).replace("{{ACCOUNT}}", account)
            .replace("{{NOTICE}}", notice).replace("{{CONTENT}}", content))
    return page.encode("utf-8")


def airport_options(selected: str = "") -> str:
    return "".join(f'<option value="{code}"{" selected" if code == selected else ""}>{code} — {esc(city)}</option>' for code, city in AIRPORTS.items())


def search_form(origin="SIN", destination="", travel_date="") -> str:
    minimum = date.today().isoformat()
    chosen_date = travel_date if travel_date else minimum
    return f'''<form class="search-panel" action="/search" method="get">
      <div class="field"><label for="origin">From</label><select id="origin" name="from" required>{airport_options(origin)}</select></div>
      <button class="swap" type="button" aria-label="Swap airports" onclick="const a=document.querySelector('#origin'),b=document.querySelector('#destination');[a.value,b.value]=[b.value,a.value]">⇄</button>
      <div class="field"><label for="destination">To</label><select id="destination" name="to" required>{airport_options(destination)}</select></div>
      <div class="field"><label for="travel-date">Departure</label><input id="travel-date" name="date" type="date" min="{minimum}" value="{esc(chosen_date)}" required></div>
      <button class="button button-gold search-button" type="submit">Search flights <span>→</span></button>
    </form>'''


def home_page(email: str, message: str = "") -> bytes:
    today = date.today()
    quick = [("NRT", "Tokyo", "from SGD 548"), ("SYD", "Sydney", "from SGD 628"), ("LHR", "London", "from SGD 1,088")]
    cards = "".join(f'''<article class="destination"><div class="destination-photo photo-{code.lower()}"><span class="destination-tag">CURATED FOR YOU</span></div><div class="destination-copy"><div><span class="eyebrow">{code} · {esc(city)}</span><h3>{esc(city)}</h3></div><a href="/search?{urlencode({'from':'SIN','to':code,'date':today.isoformat()})}" aria-label="Explore {esc(city)}">{price} <span>→</span></a></div></article>''' for code, city, price in quick)
    content = f'''<section class="hero"><div class="hero-image"></div><div class="hero-copy"><span class="eyebrow hero-eyebrow">THE WORLD, BEAUTIFULLY CONNECTED</span><h1>Make the journey<br><em>part of the story.</em></h1><p>Thoughtful service, considered comfort, and a little more wonder at every altitude.</p><a class="hero-link" href="#book">Discover your next journey <span>↓</span></a></div><div class="hero-caption"><span>01 / 03</span><span>THE SKYTRAX EXPERIENCE</span></div></section>
    <section class="booking-wrap" id="book"><div class="booking-heading"><div><span class="eyebrow">PLAN YOUR JOURNEY</span><h2>Where would you like to go?</h2></div><span class="step-label">FLIGHTS <i>—</i> YOUR DETAILS <i>—</i> CONFIRMATION</span></div>{search_form()}</section>
    <section class="benefits"><div><span class="benefit-icon">✳</span><b>Thoughtful comfort</b><span>Small details, considered for you.</span></div><div><span class="benefit-icon">◉</span><b>More ways to explore</b><span>Connect to destinations you love.</span></div><div><span class="benefit-icon">✧</span><b>Here when you need us</b><span>Support at every step of your journey.</span></div></section>
    <section class="destinations"><div class="section-heading"><div><span class="eyebrow">A WORLD OF POSSIBILITIES</span><h2>Somewhere wonderful.</h2></div><a class="under-link" href="#book">Explore all destinations <span>→</span></a></div><div class="destination-grid">{cards}</div></section>
    <section class="journey-note"><div class="note-mark">S</div><div><span class="eyebrow">A MORE PERSONAL WAY TO FLY</span><h2>Every journey deserves<br>a thoughtful beginning.</h2></div><a class="button button-outline" href="/trips">View my trips <span>→</span></a></section>'''
    return shell("Book flights", content, email, message)


def results_page(email: str, origin: str, destination: str, travel_date: str, message: str = "") -> bytes:
    try:
        day = date.fromisoformat(travel_date)
    except ValueError:
        return home_page(email, "Choose a valid departure date.")
    if origin == destination or origin not in AIRPORTS or destination not in AIRPORTS:
        return shell("Flight search", f'<main class="results-page"><h1>Choose two different destinations.</h1><a href="/">Back to search</a></main>', email, message)
    if day < date.today() or day > date.today() + timedelta(days=365):
        return home_page(email, "Choose a date within the next 12 months.")
    matches = [r for r in ROUTES if r[0] == origin and r[1] == destination]
    if not matches:
        list_items = "".join(f'<li><b>{esc(code)}</b><span>{esc(city)}</span></li>' for code, city in AIRPORTS.items() if code != origin)
        content = f'''<main class="results-page"><a class="back-link" href="/">← Change search</a><span class="eyebrow">FLIGHT SEARCH</span><h1>We don't fly that route <em>just yet.</em></h1><p>Try one of our currently available direct routes from {esc(AIRPORTS[origin])}.</p><ul class="airport-list">{list_items}</ul></main>'''
        return shell("No direct flights", content, email, message)
    cards = []
    with db_connect() as conn:
        for route in matches:
            code, dep, duration, price = route[2], route[3], route[4], route[5]
            booked = conn.execute("SELECT COUNT(*) FROM bookings WHERE flight=? AND travel_date=?", (code, travel_date)).fetchone()[0]
            remaining = max(0, 24 - booked)
            cards.append(f'''<article class="flight-result"><div class="result-top"><span class="flight-number">SKYTRAX · {esc(code)}</span><span class="availability">{'Limited seats' if remaining < 6 and remaining else f'{remaining} seats available' if remaining else 'Sold out'}</span></div><div class="flight-route"><div><time>{esc(dep)}</time><b>{origin}</b><span>{esc(AIRPORTS[origin])}</span></div><div class="route-line"><span>{esc(duration)}</span><i></i><small>NONSTOP</small></div><div class="arrival"><time>{esc((datetime.strptime(dep, '%H:%M') + timedelta(hours=int(duration.split('h')[0]), minutes=int(duration.split('h')[1].split('m')[0].strip()) if 'h' in duration and 'm' in duration else 0)).strftime('%H:%M'))}</time><b>{destination}</b><span>{esc(AIRPORTS[destination])}</span></div></div><div class="result-bottom"><div><span>ECONOMY · ONE WAY</span><strong>{money(price)}</strong><small>per passenger · taxes included</small></div>{f'''<form action="/book" method="get"><input type="hidden" name="flight" value="{esc(code)}"><input type="hidden" name="from" value="{origin}"><input type="hidden" name="to" value="{destination}"><input type="hidden" name="date" value="{esc(travel_date)}"><button class="button button-gold" type="submit">Select flight <span>→</span></button></form>''' if remaining else '<button class="button button-disabled" disabled>Sold out</button>'}</div></article>''')
    content = f'''<main class="results-page"><a class="back-link" href="/">← Change search</a><div class="results-title"><div><span class="eyebrow">YOUR JOURNEY STARTS HERE</span><h1>{esc(AIRPORTS[origin])} <em>to</em> {esc(AIRPORTS[destination])}</h1><p>{day.strftime('%A, %d %B %Y')} · {len(cards)} nonstop flight{'s' if len(cards) != 1 else ''}</p></div><div class="route-badge">{origin} <span>✈</span> {destination}</div></div><div class="results-layout"><section class="flight-list">{''.join(cards)}</section><aside class="fare-aside"><span class="eyebrow">YOUR FARE INCLUDES</span><h3>A little more, built in.</h3><ul><li>✓ Checked baggage</li><li>✓ Complimentary meals</li><li>✓ Earn rewards on every flight</li><li>✓ 24-hour cancellation window</li></ul><p>All fares shown in Singapore dollars. Demo availability and fares are illustrative.</p></aside></div></main>'''
    return shell("Choose your flight", content, email, message)


def booking_form_page(email: str, query: dict, message: str = "") -> bytes:
    code, origin, destination, travel_date = (query.get(k, [""])[0] for k in ("flight", "from", "to", "date"))
    route = find_flight(code, origin, destination, travel_date)
    if not route:
        return home_page(email, "That flight is no longer available. Please search again.")
    _, _, _, departure, duration, price = route
    content = f'''<main class="checkout-page"><a class="back-link" href="/search?{urlencode({'from': origin, 'to': destination, 'date': travel_date})}">← Back to flights</a><div class="checkout-heading"><span class="eyebrow">JUST ONE MORE STEP</span><h1>Your journey, <em>your way.</em></h1><p>Enter the lead passenger's details to reserve your seat.</p></div><div class="checkout-grid"><form class="passenger-form" action="/book" method="post"><input type="hidden" name="flight" value="{esc(code)}"><input type="hidden" name="from" value="{origin}"><input type="hidden" name="to" value="{destination}"><input type="hidden" name="date" value="{esc(travel_date)}"><h2>Passenger details</h2><p class="form-hint">Please use the name shown on your travel document.</p><label for="passenger">Full name</label><input id="passenger" name="passenger" autocomplete="name" placeholder="As shown on travel document" required maxlength="80"><label for="email">Email address</label><input id="email" name="email" type="email" value="{esc(email)}" autocomplete="email" placeholder="you@example.com" required maxlength="160"><label class="check-row"><input type="checkbox" required><span>I have reviewed the passenger details and agree to the <a href="/terms">booking terms</a>.</span></label><button class="button button-gold button-full" type="submit">Confirm demo booking <span>→</span></button><p class="secure-note">No payment is collected. This is a booking demonstration.</p></form><aside class="booking-summary"><span class="eyebrow">YOUR FLIGHT</span><h3>{esc(AIRPORTS[origin])} <span>→</span> {esc(AIRPORTS[destination])}</h3><div class="summary-line"><span>Flight</span><b>{esc(code)}</b></div><div class="summary-line"><span>Date</span><b>{esc(date.fromisoformat(travel_date).strftime('%d %b %Y'))}</b></div><div class="summary-line"><span>Departure</span><b>{esc(departure)} · {esc(AIRPORTS[origin])}</b></div><div class="summary-line"><span>Duration</span><b>{esc(duration)} · nonstop</b></div><div class="summary-total"><span>Total · 1 passenger</span><b>{money(price)}</b></div><p>Taxes and carrier-imposed charges included.</p></aside></div></main>'''
    return shell("Passenger details", content, email, message)


def trips_page(email: str, message: str = "") -> bytes:
    if not email:
        content = '''<main class="results-page"><span class="eyebrow">YOUR JOURNEYS</span><h1>Trips, all <em>together.</em></h1><p>Enter the email address used when booking to find your trips.</p><form class="manage-form" action="/trips" method="get"><label for="trip-email">Booking email</label><input type="email" name="email" id="trip-email" required placeholder="you@example.com"><button class="button button-gold" type="submit">Find my trips →</button></form></main>'''
        return shell("My trips", content, message=message)
    with db_connect() as conn:
        bookings = conn.execute("SELECT * FROM bookings WHERE email=? ORDER BY created_at DESC", (email,)).fetchall()
    if not bookings:
        body = '<div class="empty-state"><span>✈</span><h2>No trips just yet.</h2><p>When you book a flight, it will appear here.</p><a class="button button-gold" href="/">Find a flight →</a></div>'
    else:
        cards = []
        for b in bookings:
            status = "Checked in" if b["checked_in"] else "Confirmed"
            card_actions = '' if b["checked_in"] else f'<form action="/checkin" method="post"><input type="hidden" name="reference" value="{esc(b["reference"])}"><button class="button button-gold" type="submit">Check in →</button></form>'
            cards.append(f'''<article class="trip-card"><div class="trip-card-top"><span class="flight-number">BOOKING REFERENCE · {esc(b['reference'])}</span><span class="trip-status">{status}</span></div><div class="trip-route"><div><b>{esc(b['origin'])}</b><span>{esc(AIRPORTS.get(b['origin'], b['origin']))}</span></div><span class="trip-arrow">━━━━━━━━ ✈ ━━━━━━━━</span><div><b>{esc(b['destination'])}</b><span>{esc(AIRPORTS.get(b['destination'], b['destination']))}</span></div></div><div class="trip-details"><span>{esc(date.fromisoformat(b['travel_date']).strftime('%A, %d %B %Y'))} · {esc(b['departure'])}</span><span>{esc(b['flight'])} · {esc(b['passenger'])}</span><b>{money(b['price'])}</b></div><div class="trip-actions">{card_actions}<form action="/cancel" method="post" onsubmit="return confirm('Cancel this demo booking?')"><input type="hidden" name="reference" value="{esc(b['reference'])}"><button class="text-button" type="submit">Cancel booking</button></form></div></article>''')
        body = ''.join(cards)
    content = f'''<main class="results-page"><span class="eyebrow">YOUR JOURNEYS</span><h1>Trips, all <em>together.</em></h1><p>Bookings associated with <b>{esc(email)}</b>.</p><div class="trip-list">{body}</div><a class="under-link" href="/">Plan another journey →</a></main>'''
    return shell("My trips", content, email, message)


def manage_page(email: str, message: str = "") -> bytes:
    content = f'''<main class="results-page manage-page"><span class="eyebrow">MANAGE YOUR BOOKING</span><h1>It's all in the <em>details.</em></h1><p>Look up your trip with the booking reference and email address used to book.</p><form class="manage-form" action="/manage" method="get"><label for="reference">Booking reference</label><input id="reference" name="reference" placeholder="e.g. ST-AB12CD" required><label for="lookup-email">Email address</label><input id="lookup-email" name="email" type="email" value="{esc(email)}" required><button class="button button-gold" type="submit">Find booking →</button></form></main>'''
    return shell("Manage booking", content, email, message)


class AirlineHandler(BaseHTTPRequestHandler):
    server_version = "SkytraxDemo/1.0"

    def send_page(self, body: bytes, status=200, cookie: str = ""):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' https://images.unsplash.com data:; script-src 'self' 'unsafe-inline'; form-action 'self'; base-uri 'self'; frame-ancestors 'none'")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, location: str, cookie: str = ""):
        self.send_response(303)
        self.send_header("Location", location)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def form(self):
        length = min(int(self.headers.get("Content-Length", "0")), 10000)
        data = parse_qs(self.rfile.read(length).decode("utf-8", "replace"), keep_blank_values=True)
        return {key: values[0].strip() for key, values in data.items()}

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        email = get_cookie_email(self)
        message = query.get("message", [""])[0]
        if parsed.path == "/styles.css":
            try:
                data = (ROOT / "styles.css").read_bytes()
            except OSError:
                data = b""
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif parsed.path == "/":
            self.send_page(home_page(email, message))
        elif parsed.path == "/search":
            self.send_page(results_page(email, query.get("from", ["SIN"])[0].upper(), query.get("to", [""])[0].upper(), query.get("date", [date.today().isoformat()])[0], message))
        elif parsed.path == "/book":
            self.send_page(booking_form_page(email, query, message))
        elif parsed.path == "/trips":
            lookup = query.get("email", [email])[0].strip().lower()
            self.send_page(trips_page(lookup, message), cookie=session_cookie(lookup) if lookup and lookup != email else "")
        elif parsed.path == "/manage":
            reference = query.get("reference", [""])[0].strip().upper()
            lookup = query.get("email", [email])[0].strip().lower()
            if reference and lookup:
                with db_connect() as conn:
                    booking = conn.execute("SELECT * FROM bookings WHERE reference=? AND email=?", (reference, lookup)).fetchone()
                if booking:
                    self.redirect("/trips?" + urlencode({"email": lookup}), session_cookie(lookup) if lookup != email else "")
                else:
                    self.send_page(manage_page(email, "We couldn't find a booking with those details."))
            else:
                self.send_page(manage_page(email, message))
        elif parsed.path == "/terms":
            content = '<main class="results-page"><span class="eyebrow">BOOKING TERMS</span><h1>Clear skies, <em>clear terms.</em></h1><p>This demonstration does not collect payment or create a real airline reservation. Fares, schedules, availability, and booking references are illustrative only.</p><a class="under-link" href="/">Return to Skytrax →</a></main>'
            self.send_page(shell("Booking terms", content, email))
        elif parsed.path == "/favicon.ico":
            self.send_response(204); self.send_header("Content-Length", "0"); self.end_headers()
        else:
            self.send_page(shell("Page not found", '<main class="results-page"><h1>That page has <em>taken off.</em></h1><a href="/">Return home →</a></main>', email), 404)

    def do_POST(self):
        path = urlparse(self.path).path
        data = self.form()
        if path == "/book":
            code, origin, destination, travel_date = (data.get(k, "") for k in ("flight", "from", "to", "date"))
            route = find_flight(code, origin, destination, travel_date)
            passenger = data.get("passenger", "").strip()
            email = data.get("email", "").strip().lower()
            if not route or not passenger or len(passenger) > 80 or len(email) > 160 or "@" not in email:
                self.send_page(home_page(get_cookie_email(self), "Please check the flight and passenger details, then try again."), 400)
                return
            with db_connect() as conn:
                booked = conn.execute("SELECT COUNT(*) FROM bookings WHERE flight=? AND travel_date=?", (code, travel_date)).fetchone()[0]
                if booked >= 24:
                    self.redirect("/search?" + urlencode({"from": origin, "to": destination, "date": travel_date, "message": "Sorry, this flight has sold out."}))
                    return
                reference = "ST-" + secrets.token_hex(3).upper()
                conn.execute("INSERT INTO bookings(reference,flight,origin,destination,travel_date,departure,duration,passenger,email,price,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)", (reference, code, origin, destination, travel_date, route[3], route[4], passenger, email, route[5], datetime.utcnow().isoformat(timespec="seconds")))
            self.redirect("/trips?" + urlencode({"email": email, "message": "Your demo booking is confirmed. No payment was taken."}), session_cookie(email))
        elif path == "/checkin":
            reference = data.get("reference", "").strip().upper()
            email = get_cookie_email(self)
            with db_connect() as conn:
                result = conn.execute("UPDATE bookings SET checked_in=1 WHERE reference=? AND email=?", (reference, email))
            message = "You're checked in. Have a wonderful journey." if result.rowcount else "We couldn't check in that booking. Please look it up with the booking email."
            self.redirect("/trips?" + urlencode({"email": email, "message": message}))
        elif path == "/cancel":
            reference = data.get("reference", "").strip().upper()
            email = get_cookie_email(self)
            with db_connect() as conn:
                result = conn.execute("DELETE FROM bookings WHERE reference=? AND email=?", (reference, email))
            message = "Your demo booking has been cancelled." if result.rowcount else "We couldn't cancel that booking."
            self.redirect("/trips?" + urlencode({"email": email, "message": message}))
        else:
            self.send_page(shell("Page not found", '<main class="results-page"><h1>That page has <em>taken off.</em></h1><a href="/">Return home →</a></main>'), 404)

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")


if __name__ == "__main__":
    init_db()
    print(f"Skytrax demo running at http://{HOST}:{PORT}")
    print("Demo bookings are stored locally in SQLite; no payment is collected.")
    try:
        ThreadingHTTPServer((HOST, PORT), AirlineHandler).serve_forever()
    except KeyboardInterrupt:
        print("\nSkytrax server stopped.")








