# Skyward Airlines

A responsive airline booking and operations prototype built with plain HTML, CSS, and JavaScript. It demonstrates separate passenger and employee sign-in, a passenger flight-booking/check-in journey, digital boarding passes, and a lightweight employee operations portal.

## Run locally

Open `index.html` in a modern browser. No build step or dependencies are required. The demo uses browser `localStorage` for bookings, flights, and passenger accounts, and `sessionStorage` for the current sign-in session.

## Demo sign-in

- **Passenger:** `passenger@skyward.demo` / `flyskyward`
- **Employee:** `employee@skyward.demo` / `crew2026`

Passengers can also create a local demo account. Book a flight, find it under **My trips**, check in, and view or print a boarding-pass preview. Employees can update flight statuses, add scheduled flights, review the passenger manifest, and mark checked-in passengers as boarded.

## Important limitations

This is a front-end demonstration, not a production airline reservation or operations system. Authentication and passenger account data are client-side only; demo credentials and browser storage are not secure. There is no backend, real payment processing, ticket issuance, live flight/airport data, seat-inventory locking, regulatory integration, or real barcode/QR validation. Do not use real passenger information or passwords. A production system needs a secure server, database, authorization and audit controls, payment provider, privacy/security review, and integrations appropriate to the airline and jurisdictions involved.

The sample flight dates and operational data are illustrative. Destination photography and web fonts load from external providers when internet access is available.
