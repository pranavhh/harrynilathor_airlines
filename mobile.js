/* Mobile-first interaction fixes: reliable pass display and compact navigation. */
let skywardQrLoader;
function ensureSkywardQr() {
  if (window.QRCode) return Promise.resolve(true);
  if (!skywardQrLoader) skywardQrLoader = new Promise(resolve => {
    const script = document.createElement('script');
    script.src = 'https://cdn.jsdelivr.net/npm/qrcodejs@1.0.0/qrcode.min.js';
    script.onload = () => resolve(Boolean(window.QRCode));
    script.onerror = () => resolve(false);
    document.head.append(script);
  });
  return skywardQrLoader;
}
function showBoardingPass(ref) {
  const booking = db.bookings.find(b => b.ref === ref);
  const flight = booking && db.flights.find(f => f.id === booking.flightId);
  if (!booking || !flight) { toast('Boarding pass unavailable. Check your booking and try again.', true); return; }
  document.querySelectorAll('.boarding-pass-overlay').forEach(node => node.remove());
  const dep = dateParts(flight.depart), arr = dateParts(flight.arrive);
  const overlay = document.createElement('div');
  overlay.className = 'modal-backdrop boarding-pass-overlay';
  overlay.innerHTML = `<section class="boarding-modal mobile-boarding-pass" role="dialog" aria-modal="true" aria-label="Mobile boarding pass">
    <header class="mobile-pass-header"><div class="pass-brand"><span class="brand-mark">✦</span><span>skyward<small>AIR</small></span></div><div class="pass-heading"><b>BOARDING PASS</b><span>${escapeHtml(booking.ref)}</span></div><button class="modal-close" aria-label="Close boarding pass">×</button></header>
    <div class="pass-status-row"><span class="status-pill ${booking.boarded?'departed':'boarding'}">${booking.boarded?'BOARDED':booking.checkedIn?'CHECKED IN':'BOOKING CONFIRMED'}</span><span>${escapeHtml(flight.id)} · ${escapeHtml(flight.status)}</span></div>
    <div class="mobile-pass-route"><div class="mobile-airport"><span>FROM</span><b>${escapeHtml(flight.from)}</b><small>${escapeHtml(flight.fromCity)}</small><strong>${escapeHtml(dep.time)}</strong></div><div class="mobile-route-middle"><span>✈</span><i></i><small>${escapeHtml(flight.duration)}</small></div><div class="mobile-airport destination"><span>TO</span><b>${escapeHtml(flight.to)}</b><small>${escapeHtml(flight.toCity)}</small><strong>${escapeHtml(arr.time)}</strong></div></div>
    <div class="mobile-pass-details"><div><span>PASSENGER</span><b>${escapeHtml(booking.name)}</b></div><div><span>DATE</span><b>${escapeHtml(dep.day)}, ${escapeHtml(dep.date)}</b></div><div><span>SEAT</span><b>${escapeHtml(booking.seat||'—')}</b></div><div><span>GATE</span><b>${escapeHtml(flight.gate||'TBD')}</b></div><div><span>BOARDING</span><b>${escapeHtml(dateParts(new Date(new Date(flight.depart).getTime()-40*60000)).time)}</b></div><div><span>BOOKING REF</span><b>${escapeHtml(booking.ref)}</b></div></div>
    <div class="mobile-pass-qr-wrap"><div id="mobile-pass-qr" class="mobile-pass-qr" aria-label="Boarding pass QR code"></div><b id="mobile-qr-status">Preparing your pass code…</b><small>Show this code to an employee at the gate</small></div>
    <div class="mobile-pass-note">Please arrive at the gate before boarding closes. Keep a photo ID and any required travel documents with you.</div>
    <button class="button button-primary pass-print" id="mobile-pass-print">Save / print boarding pass <span>↗</span></button>
  </section>`;
  document.body.append(overlay);
  const close = () => overlay.remove();
  overlay.querySelector('.modal-close').addEventListener('click', close);
  overlay.addEventListener('click', e => { if (e.target === overlay) close(); });
  document.addEventListener('keydown', function escapePass(e) { if (e.key === 'Escape' && document.body.contains(overlay)) { close(); document.removeEventListener('keydown', escapePass); } });
  overlay.querySelector('#mobile-pass-print').addEventListener('click', () => window.print());
  ensureSkywardQr().then(ready => {
    if (!document.body.contains(overlay)) return;
    const target = overlay.querySelector('#mobile-pass-qr'), status = overlay.querySelector('#mobile-qr-status');
    if (ready && target) {
      target.replaceChildren();
      try {
        new QRCode(target, { text: booking.ref, width: 184, height: 184, colorDark: '#102b46', colorLight: '#ffffff', correctLevel: QRCode.CorrectLevel.H });
        status.textContent = 'Scan at the gate';
      } catch (_) { status.textContent = `Booking reference: ${booking.ref}`; target.textContent = booking.ref; }
    } else {
      target.classList.add('qr-unavailable'); target.textContent = booking.ref;
      status.textContent = 'QR image could not load — show this booking reference to staff';
    }
  });
}
