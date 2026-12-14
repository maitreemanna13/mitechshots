/* MiTechShots sign-in: optional Clerk session in the header. If C.free is set, reading needs an account after that many guides. */
(function () {
  var C = window.MT_AUTH || {};
  if (!C.key || window.__mtAuth) return;
  window.__mtAuth = true;
  var FREE = C.free || 0, LS = 'mt_guides_read';

  // 1. count distinct guides read on this device; the first FREE stay free forever
  var seen = [];
  try { seen = JSON.parse(localStorage.getItem(LS)) || []; } catch (e) {}
  var over = false;
  if (C.guide) {
    if (seen.indexOf(C.guide) < 0) {
      seen.push(C.guide);
      try { localStorage.setItem(LS, JSON.stringify(seen)); } catch (e) {}
    }
    over = FREE > 0 && seen.indexOf(C.guide) >= FREE;
  }

  // 2. styles
  var css = document.createElement('style');
  css.textContent = [
    '#mt-user { display: flex; align-items: center; flex-shrink: 0; min-height: 36px; }',
    '.mt-signin { font: 700 12px/1 "DM Sans", system-ui, sans-serif; letter-spacing: .12em; text-transform: uppercase; padding: 10px 16px; border-radius: 999px; border: 1.5px solid var(--rust, #a9471f); background: transparent; color: var(--rust, #a9471f); cursor: pointer; white-space: nowrap; }',
    '.mt-signin:hover, .mt-signin:focus-visible { background: var(--rust, #a9471f); color: var(--on-accent, #fff); outline: none; }',
    '.mt-wall { position: fixed; inset: 0; z-index: 2500; display: flex; align-items: center; justify-content: center; padding: 16px; background: rgba(43,33,23,.72); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); font-family: "DM Sans", system-ui, sans-serif; }',
    '.mt-wall-card { background: var(--paper, #fcf8f2); color: var(--ink, #2f2619); border-radius: 26px; max-width: 440px; width: 100%; padding: 34px 32px 26px; box-shadow: 0 24px 60px rgba(43,33,23,.35); text-align: center; border: 1px solid var(--line, #e3d3bd); }',
    '.mt-wall-badge { display: inline-block; background: var(--lav, #dccfe8); color: var(--plum, #5e4580); font-weight: 700; font-size: 11px; letter-spacing: .14em; text-transform: uppercase; padding: 6px 12px; border-radius: 999px; }',
    '.mt-wall h2 { font-family: "Fraunces", Georgia, serif; font-weight: 800; font-size: 30px; line-height: 1.1; margin: 16px 0 10px; color: var(--ink, #2f2619); }',
    '.mt-wall p { font-size: 16px; line-height: 1.6; color: var(--muted, #66594a); margin: 0 0 22px; }',
    '.mt-wall-actions { display: grid; gap: 10px; }',
    '.mt-wall-actions button { font: 700 15px/1 "DM Sans", system-ui, sans-serif; padding: 15px 18px; border-radius: 999px; cursor: pointer; }',
    '.mt-wall-primary { background: var(--rust, #a9471f); color: var(--on-accent, #fff); border: 1.5px solid var(--rust, #a9471f); }',
    '.mt-wall-primary:hover, .mt-wall-primary:focus-visible { background: var(--rust-dark, #8a3716); outline: none; }',
    '.mt-wall-secondary { background: transparent; color: var(--ink, #2f2619); border: 1.5px solid var(--line, #e3d3bd); }',
    '.mt-wall-secondary:hover, .mt-wall-secondary:focus-visible { border-color: var(--rust, #a9471f); outline: none; }',
    '.mt-wall-actions button[disabled] { opacity: .55; cursor: wait; }'
  ].join('\n');
  document.head.appendChild(css);

  // 3. load Clerk from its Frontend API host, which is encoded in the publishable key
  var fapi;
  try { fapi = atob(C.key.split('_')[2]).replace(/\$$/, ''); } catch (e) { return; }
  function load(src, attrs) {
    return new Promise(function (ok, fail) {
      var el = document.createElement('script');
      el.src = src; el.async = true; el.crossOrigin = 'anonymous';
      for (var k in attrs || {}) el.setAttribute(k, attrs[k]);
      el.onload = ok; el.onerror = fail;
      document.head.appendChild(el);
    });
  }
  function slot() { return document.getElementById('mt-user'); }
  var here = function () { return location.href; };

  function renderUser() {
    var el = slot(); if (!el) return;
    if (el.__mounted) { try { window.Clerk.unmountUserButton(el); } catch (e) {} el.__mounted = false; }
    el.innerHTML = '';
    if (window.Clerk.user) {
      window.Clerk.mountUserButton(el, { afterSignOutUrl: here() });
      el.__mounted = true;
    } else {
      var b = document.createElement('button');
      b.className = 'mt-signin'; b.type = 'button'; b.textContent = 'Sign in';
      b.onclick = function () { window.Clerk.openSignIn({ fallbackRedirectUrl: here(), signUpFallbackRedirectUrl: here() }); };
      el.appendChild(b);
    }
  }

  // The wall cannot be dismissed: after the free guides, reading needs an account.
  var HINT = 'mt_signed_in', wall = null, clerkReady = false, clerkFailed = false;
  function setHint(v) { try { v ? localStorage.setItem(HINT, '1') : localStorage.removeItem(HINT); } catch (e) {} }
  function hint() { try { return localStorage.getItem(HINT) === '1'; } catch (e) { return false; } }
  function trapKeys(e) {
    if (!wall) return;
    if (e.key === 'Escape') { e.preventDefault(); return; }
    if (e.key === 'Tab') {
      var b = wall.querySelectorAll('button'); if (!b.length) return;
      var first = b[0], last = b[b.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      else if (!wall.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
    }
  }
  function closeWall() {
    if (!wall) return;
    wall.remove(); wall = null;
    document.documentElement.style.overflow = '';
    document.removeEventListener('keydown', trapKeys, true);
  }
  function renderWall() {
    if (!wall) return;
    var msg = clerkFailed
      ? '<p>Sign-in could not load. Please check your connection or turn off any blocker for this site, then reload the page.</p>' +
        '<div class="mt-wall-actions"><button type="button" class="mt-wall-primary" data-act="reload">Reload page</button></div>'
      : '<p>You have read your ' + FREE + ' free guides. Sign in or create a free account to keep reading every guide, with tested code and interview questions.</p>' +
        '<div class="mt-wall-actions">' +
        '<button type="button" class="mt-wall-primary" data-act="up"' + (clerkReady ? '' : ' disabled') + '>Create free account</button>' +
        '<button type="button" class="mt-wall-secondary" data-act="in"' + (clerkReady ? '' : ' disabled') + '>I already have an account</button>' +
        '</div>';
    wall.innerHTML =
      '<div class="mt-wall-card" role="dialog" aria-modal="true" aria-labelledby="mt-wall-title">' +
      '<span class="mt-wall-badge">Free account</span>' +
      '<h2 id="mt-wall-title">Sign in to keep learning</h2>' + msg + '</div>';
    var f = wall.querySelector('button:not([disabled])'); if (f) f.focus();
  }
  function showWall() {
    if (!wall) {
      wall = document.createElement('div');
      wall.className = 'mt-wall';
      wall.addEventListener('click', function (e) {
        var act = e.target.getAttribute && e.target.getAttribute('data-act');
        if (act === 'reload') return location.reload();
        if (!clerkReady) return;
        var opts = { fallbackRedirectUrl: here(), signUpFallbackRedirectUrl: here(), signInFallbackRedirectUrl: here() };
        if (act === 'up') window.Clerk.openSignUp(opts);
        if (act === 'in') window.Clerk.openSignIn(opts);
      });
      document.body.appendChild(wall);
      document.documentElement.style.overflow = 'hidden';
      document.addEventListener('keydown', trapKeys, true);
    }
    renderWall();
  }
  // show at once for likely signed-out visitors, so the guide is never readable while Clerk loads
  if (over && !hint()) {
    if (document.body) showWall(); else document.addEventListener('DOMContentLoaded', showWall);
  }

  function start() {
    clerkReady = true;
    renderUser();
    var signedIn = !!window.Clerk.user;
    setHint(signedIn);
    if (over && !signedIn) showWall(); else closeWall();
    window.Clerk.addListener(function (r) {
      var isIn = !!(r && r.user);
      if (isIn === signedIn) return;
      signedIn = isIn; setHint(isIn); renderUser();
      if (isIn) closeWall(); else if (over) showWall();
    });
  }

  // Clerk draws its own dialogs, so it gets the colours of the current theme
  function look() {
    var d = document.documentElement.getAttribute('data-theme') === 'dark';
    return {
      variables: {
        colorPrimary: d ? '#f0a37c' : '#a9471f', colorText: d ? '#f2e8da' : '#2f2619', colorTextSecondary: d ? '#c2b19c' : '#66594a',
        colorBackground: d ? '#251d16' : '#fcf8f2', colorInputBackground: d ? '#1f1812' : '#ffffff', colorInputText: d ? '#f2e8da' : '#2f2619',
        colorNeutral: d ? '#f2e8da' : '#000000', colorTextOnPrimaryBackground: d ? '#2b1408' : '#ffffff',
        fontFamily: '"DM Sans", system-ui, sans-serif', borderRadius: '12px' },
      elements: { modalBackdrop: { zIndex: 3000 } }      // above the wall
    };
  }
  document.addEventListener('mt:theme', function () {
    try { if (window.Clerk && window.Clerk.loaded && window.Clerk.__unstable__updateProps) window.Clerk.__unstable__updateProps({ appearance: look() }); } catch (e) {}
  });

  var base = 'https://' + fapi + '/npm/';
  load(base + '@clerk/ui@1/dist/ui.browser.js')
    .then(function () { return load(base + '@clerk/clerk-js@6/dist/clerk.browser.js', { 'data-clerk-publishable-key': C.key }); })
    .then(function () { return window.Clerk.load({
        ui: { ClerkUI: window.__internal_ClerkUICtor },
        appearance: look()
      }); })
    .then(start)
    .catch(function () { clerkFailed = true; if (over) showWall(); });
})();
