# Skyward Airlines

A responsive, server-rendered airline booking demo with a Python entry point. The visual direction takes inspiration from the calm, premium feel of international airline sites, while using original Skyward branding and layouts.

## Run locally

Requires Python 3.9 or later. No third-party packages or build step are needed.

```bash
python3 main.py
```

Open <http://127.0.0.1:8000>. Set `HOST` or `PORT` to change the bind address or port:

```bash
PORT=8080 python3 main.py
```

## What works

- Search sample direct flights by airport and travel date.
- Create a passenger booking and get a unique booking reference.
- View trips, look up a booking by reference and email, check in, and cancel a demo booking.
- Keep bookings between restarts using SQLite (`skyward.db`, configurable with `SKYWARD_DB`).
- Responsive desktop and mobile layouts; server-side form validation and HTML escaping.

Airport codes and fares are illustrative. This is a portfolio/demo application, not an actual carrier: there is no live airline inventory, real ticket issuance, identity verification, customer authentication, or payment processing. Do not enter sensitive personal or payment information. For a public deployment, configure a strong random `SKYWARD_SECRET`, use HTTPS, add proper customer authentication and CSRF protections, and connect only to authorized inventory and payment services.
