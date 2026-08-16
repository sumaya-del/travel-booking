/* ==========================================================================
   Travel Booking Management System — application JavaScript
   ========================================================================== */
(function () {
  'use strict';

  const currencySymbol = document.body.dataset.currency || '$';

  /* ------------------------------------------------------------------ */
  /* Helpers                                                             */
  /* ------------------------------------------------------------------ */
  function formatMoney(value) {
    const num = Number(value);
    if (Number.isNaN(num)) return currencySymbol + '0.00';
    return (
      currencySymbol +
      num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    );
  }

  function getTravelerRows() {
    return Array.from(document.querySelectorAll('#travelersContainer .traveler-row'));
  }

  /* ------------------------------------------------------------------ */
  /* Traveler rows (add / remove / reindex)                              */
  /* ------------------------------------------------------------------ */
  const FIELD_ORDER = ['full_name', 'phone', 'passport_number', 'date_of_birth'];

  function travelerRowHtml(index) {
    return `
      <div class="traveler-row card border mb-3">
        <div class="card-body py-3">
          <div class="d-flex justify-content-between align-items-center mb-3">
            <h6 class="mb-0 fw-bold text-primary">
              <i class="bi bi-person me-1"></i>Traveler <span class="traveler-number">${index + 1}</span>
            </h6>
            <button type="button" class="btn btn-sm btn-outline-danger btn-remove-traveler" title="Remove traveler">
              <i class="bi bi-trash3 me-1"></i> Remove Traveler
            </button>
          </div>
          <div class="row g-3">
            <div class="col-md-12">
              <label class="form-label" for="traveler_${index}_full_name">Full Name <span class="text-danger">*</span></label>
              <input type="text" class="form-control" id="traveler_${index}_full_name"
                     name="travelers[${index}][full_name]" maxlength="120"
                     placeholder="Full traveler name" required>
            </div>
            <div class="col-md-6">
              <label class="form-label" for="traveler_${index}_phone">Phone Number</label>
              <input type="tel" class="form-control" id="traveler_${index}_phone"
                     name="travelers[${index}][phone]" maxlength="30" placeholder="Phone number">
            </div>
            <div class="col-md-6">
              <label class="form-label" for="traveler_${index}_passport_number">Passport / ID Number</label>
              <input type="text" class="form-control" id="traveler_${index}_passport_number"
                     name="travelers[${index}][passport_number]" maxlength="60"
                     placeholder="Passport or national ID">
            </div>
            <div class="col-md-6">
              <label class="form-label" for="traveler_${index}_date_of_birth">Date of Birth</label>
              <input type="date" class="form-control" id="traveler_${index}_date_of_birth"
                     name="travelers[${index}][date_of_birth]">
            </div>
          </div>
        </div>
      </div>`;
  }

  function reindexTravelers() {
    const rows = getTravelerRows();
    rows.forEach(function (row, i) {
      const inputs = row.querySelectorAll('input');
      inputs.forEach(function (input, fi) {
        const field = FIELD_ORDER[fi] || ('field_' + fi);
        input.id = 'traveler_' + i + '_' + field;
        input.name = 'travelers[' + i + '][' + field + ']';
        const label = row.querySelector('label[for="traveler_' + i + '_' + field + '"]');
        if (label) label.htmlFor = input.id;
      });
      const number = row.querySelector('.traveler-number');
      if (number) number.textContent = i + 1;
    });
    updateSummary();
  }

  function showInlineWarning(message) {
    const existing = document.querySelector('#travelersContainer .traveler-warning');
    if (existing) existing.remove();
    const alert = document.createElement('div');
    alert.className = 'alert alert-warning py-2 small traveler-warning';
    alert.innerHTML = '<i class="bi bi-exclamation-triangle me-1"></i>' + message;
    const container = document.getElementById('travelersContainer');
    container.insertBefore(alert, container.firstChild);
    window.setTimeout(function () { alert.remove(); }, 3200);
  }

  function addTraveler() {
    const container = document.getElementById('travelersContainer');
    if (!container) return;
    const index = getTravelerRows().length;
    const wrapper = document.createElement('div');
    wrapper.innerHTML = travelerRowHtml(index);
    container.appendChild(wrapper.firstElementChild);
    reindexTravelers();
  }

  function removeTraveler(row) {
    if (!row) return;
    if (getTravelerRows().length <= 1) {
      showInlineWarning('A booking must have at least one traveler.');
      return;
    }
    row.remove();
    reindexTravelers();
  }

  /* ------------------------------------------------------------------ */
  /* Summary (traveler count + total price)                              */
  /* ------------------------------------------------------------------ */
  function updateSummary() {
    const count = getTravelerRows().length;
    const badge = document.querySelector('.traveler-count-badge');
    const countEl = document.getElementById('travelerCount');
    const displayPrice = document.getElementById('displayPrice');
    const totalEl = document.getElementById('totalPrice');
    const priceInput = document.getElementById('price_per_traveler');

    const label = count + (count === 1 ? ' Traveler' : ' Travelers');
    if (badge) badge.textContent = label;
    if (countEl) countEl.textContent = count;

    const price = Number(priceInput ? priceInput.value : 0);
    const safePrice = Number.isNaN(price) ? 0 : price;
    if (displayPrice) displayPrice.textContent = formatMoney(safePrice);
    if (totalEl) totalEl.textContent = formatMoney(safePrice * count);
  }

  /* ------------------------------------------------------------------ */
  /* Trip type / date validation                                         */
  /* ------------------------------------------------------------------ */
  function validateReturnDate() {
    const tripType = document.getElementById('trip_type');
    const departure = document.getElementById('departure_date');
    const ret = document.getElementById('return_date');
    const star = document.querySelector('.return-required');

    if (!tripType || !ret) return;

    const isRoundTrip = tripType.value === 'round-trip';
    ret.required = isRoundTrip;
    if (star) star.classList.toggle('d-none', !isRoundTrip);

    if (ret.value && departure && departure.value && ret.value < departure.value) {
      ret.setCustomValidity('Return date cannot be before the departure date.');
    } else {
      ret.setCustomValidity('');
    }
  }

  /* ------------------------------------------------------------------ */
  /* Booking form initialisation                                         */
  /* ------------------------------------------------------------------ */
  function initBookingForm() {
    const form = document.getElementById('bookingForm');
    if (!form) return;

    // Ensure at least one traveler row exists.
    if (getTravelerRows().length === 0) addTraveler();
    reindexTravelers();
    validateReturnDate();
    updateSummary();

    const container = document.getElementById('travelersContainer');

    document.getElementById('btnAddTraveler').addEventListener('click', addTraveler);

    container.addEventListener('click', function (event) {
      const button = event.target.closest('.btn-remove-traveler');
      if (button) removeTraveler(button.closest('.traveler-row'));
    });

    const priceInput = document.getElementById('price_per_traveler');
    if (priceInput) {
      priceInput.addEventListener('input', updateSummary);
      priceInput.addEventListener('change', updateSummary);
    }

    const tripType = document.getElementById('trip_type');
    if (tripType) {
      tripType.addEventListener('change', function () {
        validateReturnDate();
        if (form.classList.contains('was-validated')) {
          form.classList.remove('was-validated');
        }
      });
    }

    const departureInput = document.getElementById('departure_date');
    if (departureInput) {
      departureInput.addEventListener('change', validateReturnDate);
      departureInput.addEventListener('input', validateReturnDate);
    }

    const returnInput = document.getElementById('return_date');
    if (returnInput) {
      returnInput.addEventListener('change', validateReturnDate);
      returnInput.addEventListener('input', validateReturnDate);
    }

    // Client-side validation with Bootstrap styling.
    form.addEventListener('submit', function (event) {
      validateReturnDate();

      if (!form.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      form.classList.add('was-validated');
    }, false);
  }

  /* ------------------------------------------------------------------ */
  /* Delete confirmation modal                                           */
  /* ------------------------------------------------------------------ */
  function initDeleteModals() {
    const buttons = document.querySelectorAll('button[data-booking-id]');
    buttons.forEach(function (button) {
      button.addEventListener('click', function () {
        const id = button.dataset.bookingId;
        const ref = button.dataset.bookingRef;
        if (ref) {
          const label = document.querySelector('.booking-ref-label');
          if (label) label.textContent = ref;
        }
        const form = document.querySelector('.delete-booking-form');
        if (form && id) form.setAttribute('action', '/bookings/' + id + '/delete');
      });
    });
  }

  /* ------------------------------------------------------------------ */
  /* Mobile sidebar toggle                                               */
  /* ------------------------------------------------------------------ */
  function initSidebarToggle() {
    const shell = document.body;
    const toggle = document.getElementById('sidebarToggle');
    const overlay = document.getElementById('sidebarOverlay');
    const open = function () {
      shell.classList.add('sidebar-open');
      if (toggle) toggle.setAttribute('aria-expanded', 'true');
    };
    const close = function () {
      shell.classList.remove('sidebar-open');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    };

    if (toggle) toggle.addEventListener('click', function () {
      shell.classList.contains('sidebar-open') ? close() : open();
    });
    if (overlay) overlay.addEventListener('click', close);

    // Close the drawer after navigating.
    document.querySelectorAll('.app-sidebar a').forEach(function (link) {
      link.addEventListener('click', close);
    });
  }

  /* ------------------------------------------------------------------ */
  /* Installable app (service worker registration)                      */
  /* ------------------------------------------------------------------ */
  function initPwa() {
    if (!('serviceWorker' in navigator)) return;
    const host = window.location.hostname;
    const secure = window.location.protocol === 'https:'
      || host === 'localhost' || host === '127.0.0.1';
    if (!secure) return; // service workers need HTTPS (or localhost)
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('/sw.js').catch(function () {
        // Non-fatal: the app still works as a normal website.
      });
    });
  }

  /* ------------------------------------------------------------------ */
  /* Bootstrap widgets                                                   */
  /* ------------------------------------------------------------------ */
  function initTooltips() {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (element) {
      new bootstrap.Tooltip(element);
    });
  }

  /* ------------------------------------------------------------------ */
  /* Startup                                                             */
  /* ------------------------------------------------------------------ */
  document.addEventListener('DOMContentLoaded', function () {
    initTooltips();
    initDeleteModals();
    initBookingForm();
    initSidebarToggle();
    initPwa();
  });
})();