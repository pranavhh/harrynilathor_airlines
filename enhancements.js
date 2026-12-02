/* Passenger booking, travel details, and employee boarding scanner enhancements. */
const enhancementDbKey = 'skyward-airlines-demo-v1';
function enhancementSave() { localStorage.setItem(enhancementDbKey, JSON.stringify(db)); }
function enhancementModal(content, className = '') {
  const overlay = document.createElement('div'); overlay.className = 'modal-backdrop';
  overlay.innerHTML = `<section class="simple-modal enhanced-modal ${className}" role="dialog" aria-modal="true">${content}</section>`;
  document.body.append(overlay);
  const close = () => overlay.remove();
  overlay.querySelector('.modal-close')?.addEventListener('click', close);
  overlay.addEventListener('click', e => { if (e.target === overlay) close(); });
  return overlay;
}
function seatChoices(booking) {
  const taken = new Set(db.bookings.filter(b => b.flightId === booking.flightId && b.ref !== booking.ref && !b.cancelled).map(b => b.seat));
  const seats = [];
  for (let row = 1; row <= 8; row++) for (const letter of ['A','B','C','D','E','F']) {
    const seat = `${row}${letter}`; if (!taken.has(seat)) seats.push(seat);
  }
  return seats;
}
function isInternational(flight) { return ['LHR','CDG'].includes(flight.from) || ['LHR','CDG'].includes(flight.to); }
function createBooking(flightId) {
  const flight = db.flights.find(f => f.id === flightId);
  if (!flight) return;
  if (flight.seats < 1) { toast('Sorry, this fare has sold out.', true); return; }
  const overlay = enhancementModal(`<button class="modal-close" aria-label="Close">×</button><span class="eyebrow accent">FLIGHT ${escapeHtml(flight.id)} · ${escapeHtml(flight.from)} TO ${escapeHtml(flight.to)}</span><h2>Passenger details</h2><p class="muted">Enter the traveler’s details exactly as shown on their travel ID.</p><form id="traveler-form" class="detail-form"><div class="modal-grid"><label>Legal first name<input name="firstName" autocomplete="given-name" placeholder="First name" required maxlength="60"></label><label>Legal last name<input name="lastName" autocomplete="family-name" placeholder="Last name" required maxlength="60"></label></div><div class="modal-grid"><label>Email address<input name="email" type="email" autocomplete="email" value="${escapeHtml(session.email)}" required></label><label>Phone number<input name="phone" type="tel" autocomplete="tel" placeholder="+1 555 0100" required></label></div><div class="modal-grid"><label>Date of birth<input name="dob" type="date" required max="${new Date().toISOString().slice(0,10)}"></label><label>Travel document<input name="document" placeholder="Passport / ID number" ${isInternational(flight)?'required':''} maxlength="30"></label></div><div class="modal-grid"><label>Seat preference<select name="seat"><option value="">Auto-assign best available</option><option value="window">Window</option><option value="aisle">Aisle</option><option value="middle">Middle</option></select></label><label>Checked baggage<select name="bags"><option value="0">No checked bag · included</option><option value="1">1 bag · +$35</option><option value="2">2 bags · +$65</option></select></label></div><label class="check-label"><input type="checkbox" name="confirm" required> I confirm these details match the traveler's ID and accept the fare rules.</label><div class="booking-total"><span>Flight fare <b>${money(flight.price)}</b></span><span>Estimated total <b id="booking-total">${money(flight.price)}</b></span></div><button class="button button-primary modal-submit" type="submit">Continue and confirm booking <span>→</span></button></form>`);
  const form = overlay.querySelector('#traveler-form');
  form.elements.bags.addEventListener('change', () => { const add = {'0':0,'1':35,'2':65}[form.elements.bags.value]; overlay.querySelector('#booking-total').textContent = money(flight.price + add); });
  form.addEventListener('submit', e => {
    e.preventDefault(); const fd = new FormData(form);
    if (new Date(fd.get('dob')) >= new Date()) { toast('Enter a valid date of birth.', true); return; }
    const occupied = new Set(db.bookings.filter(b => b.flightId === flight.id && !b.cancelled).map(b => b.seat));
    const preference = fd.get('seat'); const candidates = seatChoices({flightId:flight.id});
    const preferred = candidates.filter(s => preference === 'window' ? ['A','F'].includes(s.slice(-1)) : preference === 'aisle' ? ['C','D'].includes(s.slice(-1)) : preference === 'middle' ? ['B','E'].includes(s.slice(-1)) : true);
    const seat = (preferred.find(s => !occupied.has(s)) || candidates.find(s => !occupied.has(s)));
    if (!seat) { toast('No seats remain on this flight.', true); return; }
    const ref = `SW${db.sequence++}`;
    const booking = {ref,flightId:flight.id,name:`${String(fd.get('firstName')).trim()} ${String(fd.get('lastName')).trim()}`,email:String(fd.get('email')).trim().toLowerCase(),phone:String(fd.get('phone')).trim(),dob:fd.get('dob'),document:String(fd.get('document')).trim(),seat,bags:Number(fd.get('bags')),checkedIn:false,boarded:false,cancelled:false,createdAt:new Date().toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'})};
    db.bookings.push(booking); flight.seats--; enhancementSave(); overlay.remove();
    if (session.role === 'passenger' && booking.email !== session.email) { toast('Booking recorded. It is associated with the email entered.'); }
    else toast(`Booking confirmed! Reference: ${ref}. Seat ${seat}.`);
    activeTab = 'trips'; renderDashboard();
  });
}
function checkIn(ref) {
  const booking = db.bookings.find(b => b.ref === ref && b.email === session.email);
  const flight = booking && db.flights.find(f => f.id === booking.flightId);
  if (!booking || !flight) { toast('We could not find this booking.', true); return; }
  if (booking.checkedIn) { showBoardingPass(ref); return; }
  if (booking.cancelled || flight.status === 'Cancelled') { toast('This booking cannot be checked in. Please contact support.', true); return; }
  const overlay = enhancementModal(`<button class="modal-close" aria-label="Close">×</button><span class="eyebrow accent">ONLINE CHECK-IN · ${escapeHtml(booking.ref)}</span><h2>Let's get you ready.</h2><p class="muted">Verify your booking details and confirm your travel document to issue your boarding pass.</p><form id="checkin-form" class="detail-form"><div class="readonly-details"><span>PASSENGER<b>${escapeHtml(booking.name)}</b></span><span>FLIGHT<b>${escapeHtml(flight.id)} · ${flight.from} → ${flight.to}</b></span><span>ASSIGNED SEAT<b>${escapeHtml(booking.seat || 'Seat pending')}</b></span></div><label>Date of birth<input type="date" name="dob" required></label><label>${isInternational(flight)?'Passport / travel document number':'Travel ID / document number'}<input name="document" value="${escapeHtml(booking.document||'')}" maxlength="30" ${isInternational(flight)?'required':''} placeholder="Enter the document used for booking"></label><label>Emergency contact name<input name="emergencyName" required maxlength="80" placeholder="Contact name"></label><label>Emergency contact phone<input name="emergencyPhone" type="tel" required placeholder="+1 555 0100"></label><label class="check-label"><input type="checkbox" name="verify" required> I have the required travel documents and confirm this information is accurate.</label><button class="button button-primary modal-submit" type="submit">Complete check-in <span>→</span></button></form>`);
  overlay.querySelector('#checkin-form').addEventListener('submit', e => {
    e.preventDefault(); const fd=new FormData(e.currentTarget);
    if (fd.get('dob') !== booking.dob) { toast('The date of birth does not match this booking.', true); return; }
    if (booking.document && String(fd.get('document')).trim().toLowerCase() !== booking.document.toLowerCase()) { toast('The travel document does not match this booking.', true); return; }
    if (isInternational(flight) && !String(fd.get('document')).trim()) { toast('Enter your travel document number to check in for this international flight.', true); return; }
    booking.emergencyContact={name:String(fd.get('emergencyName')).trim(),phone:String(fd.get('emergencyPhone')).trim()};
    booking.document=String(fd.get('document')).trim(); booking.checkedIn=true; enhancementSave(); overlay.remove(); renderDashboard(); toast('Check-in complete. Your boarding pass is ready.'); showBoardingPass(ref);
  });
}
const originalShowBoardingPass = showBoardingPass;
showBoardingPass = function(ref) {
  originalShowBoardingPass(ref);
  const modal=document.querySelector('.boarding-modal'); if(!modal)return;
  const booking=db.bookings.find(b=>b.ref===ref); if(!booking)return;
  const barcode=modal.querySelector('.barcode');
  barcode.classList.add('boarding-qr'); barcode.setAttribute('aria-label','Scannable boarding pass QR code'); barcode.innerHTML='<div id="boarding-qr-code"></div><small>Scan at the gate · reference '+escapeHtml(ref)+'</small>';
  if (window.QRCode) new QRCode(barcode.querySelector('#boarding-qr-code'), {text:ref,width:112,height:112,colorDark:'#173b57',colorLight:'#ffffff',correctLevel:QRCode.CorrectLevel.M});
  else barcode.innerHTML=`<strong>${escapeHtml(ref)}</strong><small>QR library unavailable · employee may enter reference manually</small>`;
};
function scannerPage() {
  return `<div class="page-title"><span class="eyebrow accent">GATE OPERATIONS</span><h1>Boarding <em>scanner.</em></h1><p>Scan a passenger's QR boarding pass or enter the booking reference to verify and record boarding.</p></div><div class="scanner-layout"><section class="scanner-card"><div class="scanner-heading"><span class="scanner-symbol">▦</span><div><h2>Scan boarding pass</h2><p>Allow camera access to scan a QR code or supported barcode.</p></div></div><video id="scanner-video" playsinline muted></video><div class="scanner-actions"><button class="button button-primary" id="start-scan">Start camera scanner <span>⌖</span></button><button class="button button-outline" id="stop-scan" disabled>Stop</button></div><p class="scanner-message" id="scanner-message">Camera scanning requires a secure context (HTTPS or localhost) and browser camera permission.</p></section><section class="scanner-card manual-scan"><span class="eyebrow">MANUAL LOOKUP</span><h2>Enter booking reference</h2><form id="manual-scan-form"><label for="scan-ref">Booking reference</label><div class="scan-input-row"><input id="scan-ref" name="ref" placeholder="e.g. SW1001" autocomplete="off" required><button class="button button-primary" type="submit">Verify</button></div></form><div class="scan-rules"><b>Boarding validation</b><p>Only checked-in passengers on a flight with status <strong>Boarding</strong> can be marked boarded. Each boarding pass can be accepted once.</p></div></section></div><div id="scan-result"></div><div class="notice-box"><span>ⓘ</span><p>This is a demo scanner, not a certified airport boarding system. Camera scans stay in your browser and must be validated against this local demo's booking data.</p></div>`;
}
function stopBoardingScanner() {
  if (window.boardingScanTimer) clearInterval(window.boardingScanTimer);
  window.boardingScanTimer=null;
  if (window.boardingScanStream) { window.boardingScanStream.getTracks().forEach(t=>t.stop()); window.boardingScanStream=null; }
  const video=document.getElementById('scanner-video'); if(video){video.pause();video.srcObject=null;}
  const stop=document.getElementById('stop-scan'); if(stop)stop.disabled=true;
}
function verifyBoardingCode(raw) {
  const code=String(raw||'').trim().toUpperCase().match(/SW\d{3,}/)?.[0];
  if(!code){toast('No booking reference found in that scan.',true);return;}
  const booking=db.bookings.find(b=>b.ref.toUpperCase()===code);
  const result=document.getElementById('scan-result');
  if(!booking){if(result)result.innerHTML='<div class="scan-result invalid"><b>Boarding pass not found</b><span>Check the reference and try again.</span></div>';toast('Booking reference not found.',true);return;}
  const flight=db.flights.find(f=>f.id===booking.flightId);
  let reason='';
  if(booking.cancelled)reason='Booking has been cancelled.';
  else if(!booking.checkedIn)reason='Passenger has not checked in.';
  else if(booking.boarded)reason='Passenger is already marked as boarded.';
  else if(!flight)reason='Flight is unavailable.';
  else if(flight.status!=='Boarding')reason=`Flight status is “${flight.status}”; set it to Boarding before accepting passengers.`;
  if(reason){if(result)result.innerHTML=`<div class="scan-result invalid"><b>Not cleared to board · ${escapeHtml(booking.name)}</b><span>${escapeHtml(reason)} · ${escapeHtml(booking.ref)}</span></div>`;toast(reason,true);return;}
  if(result)result.innerHTML=`<div class="scan-result valid"><div><b>Boarding pass verified</b><span>${escapeHtml(booking.name)} · ${escapeHtml(booking.ref)} · Seat ${escapeHtml(booking.seat||'—')}</span><span>${escapeHtml(flight.id)} · ${flight.from} → ${flight.to} · Gate ${escapeHtml(flight.gate)}</span></div><button class="button button-primary" id="confirm-board">Confirm boarded</button></div>`;
  result?.querySelector('#confirm-board').addEventListener('click',()=>{booking.boarded=true;booking.boardedAt=new Date().toISOString();booking.boardedBy=session.name;enhancementSave();stopBoardingScanner();renderDashboard();toast(`${booking.name} boarded on ${flight.id}.`);});
}
function attachScannerEvents() {
  const start=document.getElementById('start-scan'),stop=document.getElementById('stop-scan'),form=document.getElementById('manual-scan-form');
  if(form)form.addEventListener('submit',e=>{e.preventDefault();verifyBoardingCode(new FormData(form).get('ref'));});
  if(stop)stop.addEventListener('click',stopBoardingScanner);
  if(start)start.addEventListener('click',async()=>{
    const message=document.getElementById('scanner-message');
    if(!navigator.mediaDevices?.getUserMedia){message.textContent='Camera access is not available in this browser. Use manual lookup instead.';return;}
    if(!('BarcodeDetector' in window)){message.textContent='This browser does not support native barcode scanning. Use manual lookup or try a current Chrome-based browser.';return;}
    try {
      const detector=new BarcodeDetector({formats:['qr_code','code_128','code_39','ean_13','codabar']});
      window.boardingScanStream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});
      const video=document.getElementById('scanner-video');video.srcObject=window.boardingScanStream;await video.play();stop.disabled=false;message.textContent='Camera is on. Hold the boarding pass QR code steady inside the frame.';
      window.boardingScanTimer=setInterval(async()=>{if(!video.videoWidth)return;try{const codes=await detector.detect(video);if(codes.length){verifyBoardingCode(codes[0].rawValue);stopBoardingScanner();}}catch(_){}},500);
    } catch(err) { message.textContent=err.name==='NotAllowedError'?'Camera permission was denied. Allow camera access or use manual lookup.':'Could not start camera. Check your camera connection and use manual lookup if needed.';stopBoardingScanner(); }
  });
}
const baseRenderPage=renderPage;
renderPage=function(employee){if(employee&&activeTab==='scanner')return scannerPage();return baseRenderPage(employee);};
const baseRenderDashboard=renderDashboard;
renderDashboard=function(){baseRenderDashboard();if(session?.role!=='employee')return;const nav=document.querySelector('.sidebar nav');if(!nav)return;const item=document.createElement('button');item.className=`nav-item ${activeTab==='scanner'?'active':''}`;item.dataset.enhancementTab='scanner';item.innerHTML='<span class="nav-icon">▦</span>Boarding scanner';item.addEventListener('click',()=>{activeTab='scanner';renderDashboard();});nav.append(item);if(activeTab==='scanner'){const crumb=document.querySelector('.breadcrumb');if(crumb)crumb.innerHTML='Crew portal <span>/</span> Boarding scanner';attachScannerEvents();}};
