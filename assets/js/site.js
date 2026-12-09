/* SavingsRE â shared site script
   Defensive: every element is feature-detected before binding. */
(function () {
  'use strict';

  // Tracking helpers â exposed globally so inline onclicks keep working
  window.trackMLS = function (seg) { window.dataLayer = window.dataLayer || []; window.dataLayer.push({ event: 'mls_link_click', segment: seg }); };
  window.trackInsurance = function () { window.dataLayer = window.dataLayer || []; window.dataLayer.push({ event: 'insurance_cta_click', destination: 'alphageninsurance.com' }); };
  window.trackSchedule = function () { window.dataLayer = window.dataLayer || []; window.dataLayer.push({ event: 'schedule_click', destination: 'calendar.app.google' }); };
  window.trackPhone = function () { window.dataLayer = window.dataLayer || []; window.dataLayer.push({ event: 'phone_click', phone_number: '+15612200402', link_label: 'header_cta' }); };

  // ââ DOM ready âââââââââââââââââââââââââââââââââââââââââ
  function ready(fn) {
    if (document.readyState !== 'loading') fn();
    else document.addEventListener('DOMContentLoaded', fn);
  }

  ready(function () {
    // Header scroll shadow
    var header = document.getElementById('site-header') || document.querySelector('header');
    if (header) {
      window.addEventListener('scroll', function () {
        if (window.scrollY > 80) header.classList.add('scrolled');
        else header.classList.remove('scrolled');
      }, { passive: true });
    }

    // Mobile menu â modern pattern: .mobile-toggle button + #nav-links list
    var modernToggle = document.getElementById('mobile-toggle');
    var modernNav = document.getElementById('nav-links');
    if (modernToggle && modernNav) {
      var openIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>';
      var closeIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';

      modernToggle.addEventListener('click', function () {
        var isOpen = modernNav.classList.toggle('open');
        modernToggle.setAttribute('aria-expanded', isOpen);
        modernToggle.innerHTML = isOpen ? closeIcon : openIcon;
      });

      modernNav.querySelectorAll('a').forEach(function (link) {
        link.addEventListener('click', function () {
          modernNav.classList.remove('open');
          modernToggle.setAttribute('aria-expanded', 'false');
          modernToggle.innerHTML = openIcon;
        });
      });
    }

    // Mobile menu â also bind the standard slide-down panel pattern
    // (.mobile-toggle / .hamburger) â (#mobile-nav / #mobileNav / .mobile-nav)
    // Dropdown groups (Buy · Sell · Rent / Investors): hover opens on desktop,
    // click/tap toggles everywhere, Escape and outside clicks close.
    var groups = Array.prototype.slice.call(document.querySelectorAll('.nav-group'));
    function setOpen(g, open) {
      g.classList.toggle('open', open);
      var b = g.querySelector('.nav-group-btn');
      if (b) b.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    var canHover = window.matchMedia && window.matchMedia('(hover: hover) and (min-width: 901px)');
    groups.forEach(function (g) {
      var btn = g.querySelector('.nav-group-btn');
      if (!btn) return;
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        var desktop = canHover && canHover.matches;
        var next = desktop ? true : !g.classList.contains('open');
        groups.forEach(function (o) { if (o !== g) setOpen(o, false); });
        setOpen(g, next);
      });
      g.addEventListener('mouseenter', function () { if (canHover && canHover.matches) { groups.forEach(function (o) { if (o !== g) setOpen(o, false); }); setOpen(g, true); } });
      g.addEventListener('mouseleave', function () { if (canHover && canHover.matches) setOpen(g, false); });
      // mark the group holding the current page
      var here = location.pathname.replace(/index\.html$/, '');
      g.querySelectorAll('a').forEach(function (a) {
        var path = a.pathname ? a.pathname.replace(/index\.html$/, '') : '';
        if (a.host === location.host && path === here && !a.search) { a.classList.add('active'); g.classList.add('active'); }
      });
    });
    document.addEventListener('click', function (e) {
      if (!e.target.closest || !e.target.closest('.nav-group')) groups.forEach(function (o) { setOpen(o, false); });
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') groups.forEach(function (o) { setOpen(o, false); });
    });

    var altToggle = document.querySelector('.mobile-toggle, .hamburger');
    var altPanel = document.getElementById('mobile-nav') || document.getElementById('mobileNav') || document.querySelector('.mobile-nav');
    if (altToggle && altPanel && altPanel !== modernNav) {
      altToggle.addEventListener('click', function () {
        altPanel.classList.toggle('open');
      });
      altPanel.querySelectorAll('a').forEach(function (link) {
        link.addEventListener('click', function () { altPanel.classList.remove('open'); });
      });
    }
  });
})();

/* Weekly listing-alerts sign-up + mobile Call/Text bar (2026-12-09).
   - Every form.alerts-form on the site (listing pages, hub, home, investor hub, and
     blog posts, where it is added below) posts to Agile in the background and pushes
     the same GTM event as before: sign_up / method listing_alerts / segment.
   - Phones (<768px) get a fixed Call / Text bar on the home page, /listings/ pages and
     blog posts. Clicks push click_call / click_text to the dataLayer (GTM -> GA4). */
(function () {
  'use strict';
  var PHONE = '+15612200402';
  var AGILE = { action: 'https://savingsre.agilecrm.com/formsubmit', form: 'Website Listings Inquiry',
    domain: 'savingsre', api: 'o8d0am3m1ras18l8f0r0qai4hq', id: '6520129726382080' };
  var path = location.pathname;
  var isHome = path === '/' || path === '/index.html';
  var isListing = path.indexOf('/listings/') === 0;
  var isPost = /^\/blog\/[^\/]+\.html$/.test(path) && !/\/index\.html$/.test(path);

  function push(o) { window.dataLayer = window.dataLayer || []; window.dataLayer.push(o); }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'); }

  function blogSignup() {
    var page = location.origin + path;
    var div = document.createElement('section');
    div.className = 'alerts alerts-compact';
    div.id = 'alerts';
    div.setAttribute('aria-labelledby', 'alerts-h');
    div.innerHTML =
      '<div class="alerts-inner"><h2 id="alerts-h">Get new South Florida listings weekly</h2>' +
      '<form class="alerts-form" id="alerts-form" action="' + AGILE.action + '" method="GET" data-segment="blog">' +
      '<input type="hidden" name="_agile_form_name" value="' + esc(AGILE.form) + '">' +
      '<input type="hidden" name="_agile_domain" value="' + AGILE.domain + '">' +
      '<input type="hidden" name="_agile_api" value="' + AGILE.api + '">' +
      '<input type="hidden" name="_agile_form_id" value="' + AGILE.id + '">' +
      '<input type="hidden" name="_agile_redirect_url" value="' + esc(page) + '?alerts=on#alerts">' +
      '<input type="hidden" name="_agile_document_url" value="' + esc(page) + '">' +
      '<input type="hidden" name="_agile_confirmation_msg" value="You\'re signed up for weekly listings.">' +
      '<input type="hidden" name="tags" value="listing-alerts,listing-alerts-blog">' +
      '<div class="alerts-row"><div class="form-group"><label for="a-email">Email</label>' +
      '<input id="a-email" type="email" name="email" autocomplete="email" required></div>' +
      '<button type="submit" class="form-submit alerts-submit">Send Me Weekly Listings</button></div>' +
      '<p class="form-consent">Weekly email from Bill Seery, Savings RE / United Realty Group. Unsubscribe anytime. <a href="/privacy/">Privacy Policy</a>.</p>' +
      '<div class="form-success" id="alerts-on" hidden>You\'re signed up. New listings will come to your inbox weekly.</div>' +
      '</form></div>';
    return div;
  }

  function bindAlerts(af) {
    if (location.search.indexOf('alerts=on') > -1) {
      var on = af.querySelector('.form-success'); if (on) on.hidden = false;
    }
    af.addEventListener('submit', function (ev) {
      push({ event: 'sign_up', method: 'listing_alerts', segment: af.getAttribute('data-segment') });
      if (!window.fetch || !window.URLSearchParams || !window.FormData) return;
      ev.preventDefault();
      var b = af.querySelector('[type=submit]');
      if (b) { b.disabled = true; b.textContent = 'Signing up…'; }
      var u = af.action + '?' + new URLSearchParams(new FormData(af)).toString();
      var shown = false;
      function done() {
        if (shown) return; shown = true;
        var ok = af.querySelector('.form-success');
        Array.prototype.forEach.call(af.children, function (c) { if (c !== ok) c.hidden = true; });
        if (ok) { ok.hidden = false; ok.setAttribute('tabindex', '-1'); ok.focus(); }
      }
      var t = setTimeout(done, 2500);
      fetch(u, { method: 'GET', mode: 'no-cors', credentials: 'omit', keepalive: true })
        .then(done)
        .catch(function () { clearTimeout(t); if (!shown) af.submit(); });
    });
  }

  function stickyBar() {
    var bar = document.createElement('div');
    bar.className = 'sr-sticky';
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Call or text Bill Seery');
    bar.innerHTML =
      '<a class="sr-sticky-call" href="tel:' + PHONE + '"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>Call</a>' +
      '<a class="sr-sticky-text" href="sms:' + PHONE + '"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>Text</a>';
    bar.querySelector('.sr-sticky-call').addEventListener('click', function () {
      push({ event: 'click_call', phone_number: PHONE, link_label: 'mobile_sticky_bar', page_path: path });
    });
    bar.querySelector('.sr-sticky-text').addEventListener('click', function () {
      push({ event: 'click_text', phone_number: PHONE, link_label: 'mobile_sticky_bar', page_path: path });
    });
    document.body.appendChild(bar);
    document.body.classList.add('has-sr-sticky');
    // Get out of the way of the on-screen keyboard and the open menu.
    document.addEventListener('focusin', function (e) {
      if (e.target.matches && e.target.matches('input, textarea, select')) document.body.classList.add('sr-typing');
    });
    document.addEventListener('focusout', function () { document.body.classList.remove('sr-typing'); });
    var toggle = document.getElementById('mobile-toggle'), nav = document.getElementById('nav-links');
    if (toggle && nav) toggle.addEventListener('click', function () {
      setTimeout(function () { document.body.classList.toggle('sr-menu-open', nav.classList.contains('open')); }, 0);
    });
  }

  function init() {
    if (isPost && !document.getElementById('alerts-form')) {
      var h1 = document.querySelector('main.blog-wrap h1');
      if (h1) {
        var after = h1.nextElementSibling;
        while (after && after.tagName !== 'P') after = after.nextElementSibling;
        var box = blogSignup();
        (after || h1).insertAdjacentElement('afterend', box);
      }
    }
    Array.prototype.forEach.call(document.querySelectorAll('form.alerts-form'), bindAlerts);
    if (isHome || isListing || isPost) stickyBar();
  }
  if (document.readyState !== 'loading') init();
  else document.addEventListener('DOMContentLoaded', init);
})();
