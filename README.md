# Skyward Airlines

A responsive airline booking and operations prototype built with plain HTML, CSS, and JavaScript. It demonstrates separate passenger and employee sign-in, a passenger booking/check-in journey with traveler details, QR boarding passes, and an employee flight and gate-operations portal.

## Run locally

Open `index.html` in a modern browser. No build step or installation is required. The demo uses browser `localStorage` for bookings, flights, and passenger accounts, and `sessionStorage` for the current sign-in session. For camera scanning, serve the folder from `localhost` or HTTPS (browsers require a secure context for camera access).

## Demo sign-in

- **Passenger:** `passenger@skyward.demo` / `flyskyward`
- **Employee:** `employee@skyward.demo` / `crew2026`

Passengers can search flights, enter traveler legal name, email, phone, date of birth and travel-document details, select a seat preference and baggage, then confirm a booking. Check-in verifies the passenger's date of birth and booking document, collects emergency-contact details, and generates a QR boarding-pass preview. Employees can update flight statuses, add flights, review the passenger manifest, and use **Boarding scanner** to scan a QR pass with a supported browser camera or manually enter its booking reference. Boarding is recorded only for a valid checked-in booking when the flight is set to **Boarding**, and repeat scans are rejected.

## Important limitations

This is a front-end demonstration, not a production airline reservation, identity-verification, payment, or airport boarding system. Authentication and passenger account data are client-side only; demo credentials and browser storage are not secure. Do not enter real passenger data or passwords. The QR code is a demo reference, not a cryptographically signed travel credential. Camera scanning uses the browser's Barcode Detection API where supported; browser compatibility varies. QR display uses QRCode.js from cdnjs, so the QR image requires internet access; the manual reference lookup remains available without it. There is no backend, real payment processing, ticket issuance, live flight/airport data, seat-inventory locking, regulatory integration, or real barcode/QR validation. A production system needs a secure server, database, authorization and audit controls, payment provider, privacy/security review, and integrations appropriate to the airline and jurisdictions involved.

The sample flight dates and operational data are illustrative. Destination photography and web fonts load from external providers when internet access is available.
