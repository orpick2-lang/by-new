const L = (he, en) => (document.documentElement.lang === 'en' ? en : he);
const menu = document.querySelector('[data-menu]');
const drawer = document.querySelector('#navigation');
const lead = document.querySelector('#lead-dialog');
const contactFrame = lead?.querySelector('[data-contact-frame]');

function contactEvent(name, source, placement) {
  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push({
    event: name,
    contact_channel: source,
    contact_placement: placement,
    page_path: location.pathname
  });
}

menu?.addEventListener('click', (event) => {
  if (!drawer?.showModal) return;
  event.preventDefault();
  if (!drawer.open) drawer.showModal();
  menu.setAttribute('aria-expanded', 'true');
});
drawer?.addEventListener('close', () => menu.setAttribute('aria-expanded', 'false'));

for (const dialog of document.querySelectorAll('dialog')) {
  dialog.addEventListener('click', (event) => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (
      event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom
    ) dialog.close();
  });
}

let leadTrigger;
document.addEventListener('click', (event) => {
  const action = event.target.closest('a[data-channel]');
  if (!action) return;
  contactEvent('by_contact_intent', action.dataset.channel, action.dataset.placement);
  if (!action.hasAttribute('data-lead') || !lead?.showModal) return;
  event.preventDefault();
  leadTrigger = drawer?.contains(action) ? menu : action;
  if (drawer?.open) drawer.close();
  if (contactFrame && !contactFrame.hasAttribute('src')) {
    contactFrame.addEventListener('load', () => contactFrame.parentElement.removeAttribute('data-loading'), { once: true });
    contactFrame.src = contactFrame.dataset.src;
  }
  if (!lead.open) lead.showModal();
});
lead?.addEventListener('close', () => leadTrigger?.focus({ preventScroll: true }));

for (const form of document.querySelectorAll('[data-live-form]')) {
  const submit = form.querySelector('button[type=submit]');
  const status = form.querySelector('[data-form-status]');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (submit.disabled) return;
    if (!form.checkValidity()) { form.reportValidity(); return; }
    submit.disabled = true;
    status.textContent = L('שולחים את הפרטים…', 'Sending…');
    const picked = [...form.querySelectorAll('.chip[aria-pressed="true"]')].map((chip) => chip.dataset.topic);
    const note = form.querySelector('textarea');
    const original = note ? note.value : '';
    const extras = [...form.querySelectorAll('[data-extra]')].filter((f) => f.value.trim()).map((f) => f.dataset.extra + ': ' + f.value.trim());
    const header = [...(picked.length ? [L('נושא: ', 'Topic: ') + picked.join(', ')] : []), ...extras];
    if (header.length && note) note.value = header.join('\n') + (original ? '\n' + original : '');
    try {
      if (form.hasAttribute('data-preview')) {
        // Preview host: the form posts to the live B.Y form endpoint; the browser cannot read the reply cross-origin.
        await fetch(form.action, { method: 'POST', body: new FormData(form), mode: 'no-cors' });
      } else {
        const response = await fetch(form.action, { method: 'POST', body: new FormData(form) });
        const result = await response.json();
        if (!response.ok || !result.success) throw new Error('Form rejected');
      }
      status.textContent = L('הפרטים התקבלו. צוות BY יחזור אליכם.', 'Thank you! The B.Y team will be in touch.');
      form.reset();
      for (const chip of form.querySelectorAll('.chip')) chip.setAttribute('aria-pressed', 'false');
      const done = form.parentElement.querySelector('.lead2-done');
      if (done) { form.hidden = true; form.parentElement.querySelectorAll('h2, .lead-subtitle').forEach((n) => { n.hidden = true; }); done.hidden = false; }
      contactEvent('by_lead_submitted', 'form', form.dataset.placement);
    } catch {
      status.textContent = L('לא ניתן היה לאשר את השליחה. אפשר לנסות שוב או לחייג ל-03-9242682.', 'We could not confirm your submission. Please try again or call +972-3-9242682.');
      if (note) note.value = original;
    } finally {
      submit.disabled = false;
    }
  });
}

const background = document.querySelector('[data-video-background]');
const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');

function setupHeroVideo() {
  if (!background || background.dataset.requested || motionPreference.matches || navigator.connection?.saveData) return;
  background.dataset.requested = 'true';
  // No YouTube iframe_api: players driven through it are throttled (they stall after ~3s).
  // We talk to the embed directly with YouTube's postMessage widget protocol instead.
  const videoId = background.dataset.videoBackground;
  const parameters = new URLSearchParams({
    autoplay: '1', loop: '1', playlist: videoId, controls: '0',
    playsinline: '1', enablejsapi: '1', rel: '0', mute: '1',
    modestbranding: '1', iv_load_policy: '3', disablekb: '1', fs: '0', cc_load_policy: '0',
    origin: location.origin
  });
  const frame = document.createElement('iframe');
  frame.src = 'https://www.youtube.com/embed/' + videoId + '?' + parameters;
  frame.allow = 'autoplay; encrypted-media';
  frame.tabIndex = -1;
  frame.title = 'שואוריל ברקע';
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  background.append(frame);

  const send = (func, args = []) => frame.contentWindow?.postMessage(JSON.stringify({ event: 'command', func, args, id: 1, channel: 'widget' }), '*');
  const show = () => { background.classList.add('is-playing'); background._shownOnce = true; };
  const hide = () => background.classList.remove('is-playing');
  const sharp = ['hd720', 'hd1080', 'hd1440', 'hd2160', 'highres'];
  let quality = '', currentTime = 0, state = -1;

  const onState = (next) => {
    state = next;
    clearTimeout(background._stall); clearTimeout(background._kick);
    if (next === 1) {                                   // PLAYING
      clearTimeout(background._reveal);
      if (background._shownOnce) return show();         // back from a stall: show straight away
      // wait out YouTube's start-up title/controls, and prefer an HD stream before revealing (max 2.5s)
      const wait = window.matchMedia('(pointer: coarse), (max-width: 900px)').matches ? 1800 : 700;
      const started = performance.now();
      const reveal = () => {
        if (state !== 1) return;
        if (sharp.includes(quality) || performance.now() - started > 2500) show();
        else background._reveal = setTimeout(reveal, 250);
      };
      background._reveal = setTimeout(reveal, wait);
    } else if (next === 3) {                            // BUFFERING
      // a short re-buffer keeps the frame; a real stall fades to the backdrop; a long one re-requests the stream
      background._stall = setTimeout(hide, 1200);
      background._kick = setTimeout(() => { send('seekTo', [currentTime + 0.05, true]); send('playVideo'); }, 6000);
    } else {
      clearTimeout(background._reveal);
      hide();
      if ((next === 0 || next === 2) && !motionPreference.matches && !document.hidden) send('playVideo');   // ENDED / PAUSED
    }
  };

  window.addEventListener('message', (event) => {
    if (event.source !== frame.contentWindow || typeof event.data !== 'string') return;
    let data; try { data = JSON.parse(event.data); } catch (_) { return; }
    if (data.event === 'onReady') { send('mute'); send('playVideo'); }
    else if (data.event === 'onStateChange') onState(Number(data.info));
    else if (data.event === 'onError' || data.event === 'onAutoplayBlocked') hide();
    else if (data.event === 'infoDelivery' && data.info) {
      if (data.info.playbackQuality) quality = data.info.playbackQuality;
      if (typeof data.info.currentTime === 'number') currentTime = data.info.currentTime;
      if (typeof data.info.playerState === 'number' && data.info.playerState !== state) onState(data.info.playerState);
    }
  });
  // subscribe to the player's events (repeat until it answers)
  const listen = () => frame.contentWindow?.postMessage(JSON.stringify({ event: 'listening', id: 1, channel: 'widget' }), '*');
  frame.addEventListener('load', () => { listen(); let n = 0; const t = setInterval(() => { listen(); if (++n > 6 || state !== -1) clearInterval(t); }, 400); });

  document.addEventListener('visibilitychange', () => { if (!document.hidden && !motionPreference.matches) send('playVideo'); });
  motionPreference.addEventListener('change', (event) => { if (!event.matches) return; send('pauseVideo'); hide(); });
}

if (background) {
  // Start right after the first paint: the headline (LCP) is already on screen, and the
  // cross-origin player runs in its own process, so the page itself is not slowed down.
  const afterPoster = () => {
    const start = () => setTimeout(setupHeroVideo, 0);          // guarded: runs only once
    if (performance.getEntriesByName?.('first-contentful-paint').length) return start();
    try {
      new PerformanceObserver((list, observer) => {
        if (list.getEntriesByName('first-contentful-paint').length) { observer.disconnect(); start(); }
      }).observe({ type: 'paint', buffered: true });
    } catch (error) { /* older browsers: fall back to the timer below */ }
    setTimeout(start, 1200);
  };
  const poster = background.parentElement.querySelector('img');
  if (poster && !poster.complete) {
    poster.addEventListener('load', afterPoster, { once: true });
    poster.addEventListener('error', afterPoster, { once: true });
  } else {
    afterPoster();
  }
}

for (const rail of document.querySelectorAll('[data-rail]')) {
  const scroller = rail.querySelector('[data-rail-scroll]');
  const controls = rail.querySelector('[data-rail-controls]');
  controls.hidden = false;
  // delegate on the rail itself: the buttons may be moved onto the track (see "Carousel arrows" below)
  rail.addEventListener('click', (event) => {
    const button = event.target.closest('[data-scroll]');
    if (!button || !rail.contains(button)) return;
    const rtl = getComputedStyle(scroller).direction === 'rtl';
    const direction = (button.dataset.scroll === 'forward' ? 1 : -1) * (rtl ? -1 : 1);
    scroller.scrollBy({ left: direction * scroller.clientWidth * .8, behavior: motionPreference.matches ? 'instant' : 'smooth' });
  });
}

for (const container of document.querySelectorAll('[data-filter-group]')) {
  const buttons = [...container.querySelectorAll('[data-filter]')];
  const records = [...container.querySelectorAll('[data-topic]')];
  const search = container.querySelector('input[type=search]');
  const status = container.querySelector('[data-status]');
  let active = 'all';
  const update = () => {
    const phrase = (search?.value || '').trim().toLocaleLowerCase('he');
    let matches = 0;
    for (const record of records) {
      const visible = (active === 'all' || record.dataset.topic === active)
        && (record.dataset.search || record.textContent).toLocaleLowerCase('he').includes(phrase);
      record.hidden = !visible;
      if (visible) matches++;
    }
    if (status) status.textContent = matches ? '' : (container.dataset.empty || 'לא נמצאו תוצאות. אפשר לבחור נושא אחר או לשנות את החיפוש.');
  };
  for (const button of buttons) {
    button.addEventListener('click', () => {
      active = button.dataset.filter;
      for (const option of buttons) option.setAttribute('aria-pressed', String(option === button));
      update();
    });
  }
  search?.addEventListener('input', update);
}

for (const gallery of document.querySelectorAll('[data-case-gallery]')) {
  const photos = [...gallery.querySelectorAll('[data-case-image]')];
  const dialog = gallery.querySelector('[data-case-dialog]');
  const viewer = dialog.querySelector('img');
  const status = dialog.querySelector('[data-case-status]');
  let active = 0;
  let origin;
  const show = (index) => {
    active = (index + photos.length) % photos.length;
    viewer.src = photos[active].href;
    viewer.alt = photos[active].querySelector('img').alt;
    status.textContent = (active + 1) + ' ' + status.dataset.separator + ' ' + photos.length;
  };
  for (const [index, photo] of photos.entries()) {
    photo.addEventListener('click', (event) => {
      if (!dialog.showModal || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      origin = photo;
      show(index);
      dialog.showModal();
    });
  }
  for (const button of dialog.querySelectorAll('[data-case-step]')) {
    button.addEventListener('click', () => show(active + Number(button.dataset.caseStep)));
  }
  if (photos.length === 1) dialog.querySelector('.case-controls').hidden = true;
  dialog.addEventListener('close', () => origin?.focus({ preventScroll: true }));
}

// Premium layer: header state over the hero, and gentle reveal on scroll
const topBar = document.querySelector('[data-top]');
if (topBar) {
  // Header v3: condensed state + reading-progress hairline, on every page (rAF-throttled, passive)
  let raf = 0;
  const setTop = () => {
    raf = 0;
    const y = window.scrollY, max = document.documentElement.scrollHeight - window.innerHeight;
    topBar.classList.toggle('is-scrolled', y > 24);
    topBar.style.setProperty('--sp', max > 0 ? Math.min(1, y / max).toFixed(4) : 0);
    // Smart header: slide away while reading down, return on any scroll up (never near the top,
    // never while a menu is open, never for keyboard users inside the header)
    const dy = y - (setTop.lastY ?? y);
    setTop.lastY = y;
    const busy = topBar.matches(':focus-within, :hover') || topBar.querySelector('.dnav-item.is-open, .menu[aria-expanded="true"]') || document.body.classList.contains('menu-open');
    // header stays visible while scrolling down too (hide-on-scroll turned off by request)
    document.documentElement.classList.remove('hdr-away');
  };
  window.addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(setTop); }, { passive: true });
  window.addEventListener('resize', () => { if (!raf) raf = requestAnimationFrame(setTop); }, { passive: true });
  setTop();
  requestAnimationFrame(() => topBar.classList.add('hdr-ready'));
}
// Reveal on scroll v2 — progressive enhancement, SEO-safe:
// content is fully visible without JS; above-the-fold content is never hidden (no LCP delay);
// only opacity/transform animate (no layout shift); disabled for reduced motion and in print.
if ('IntersectionObserver' in window && !motionPreference.matches) {
  const HEADS = '.sectionhead, .pband-head, .rel-head, .team-head, .faq-head, .ig2-head, .press-head, .ba-head, .subcats-head, .ab-motto, .blog-cta, .post-service, .post-author, .ct-map-card, .work-band > .wrap > header';
  const CARDS = '.pc, .tile, .rel-tile, .svc-card, .bcard, .review, .team-grid > li, .stats li, .faq-list > *, .ct-steps > *, .press-row > *, .post-project, .post-video, .bf-grid > *, .home-about .wrap > *, .answer-grid > *, .detail-card, .hc-info, .hc-form, .job, .ab-story-text, .story-film';
  const skip = (node) => node.closest('.hero, .cat-hero, .post-hero, .blog-hero, .about-hero, .case-hero, .ct-hero, .legal-hero, [data-top], .drawer, .mq-wrap, form');
  const scroller = (node) => { const parent = node.parentElement; if (!parent) return null; const ox = getComputedStyle(parent).overflowX; return ox === 'auto' || ox === 'scroll' ? parent : null; };
  const targets = new Map();
  for (const node of document.querySelectorAll(HEADS)) if (!skip(node)) targets.set(node, 'head');
  for (const node of document.querySelectorAll(CARDS)) {
    if (skip(node)) continue;
    const rail = scroller(node);                     // items inside a horizontal rail reveal as one block
    targets.set(rail || node, node.matches('.story-film, .home-about .wrap > figure, .post-video') ? 'media' : 'card');
  }
  const fold = window.innerHeight;
  const pending = [];
  for (const [node, kind] of targets) {
    const top = node.getBoundingClientRect().top;
    if (top < fold * 0.92) continue;                 // already on screen at load: leave untouched
    node.setAttribute('data-reveal', kind);
    pending.push(node);
  }
  document.documentElement.classList.add('reveal-ready');
  const settle = (node) => { node.removeAttribute('data-reveal'); node.style.removeProperty('--rd'); };
  const reveal = (nodes) => {
    nodes.sort((a, b) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
    nodes.forEach((node, index) => {
      if (node.classList.contains('is-in')) return;
      seen.unobserve(node);
      node.style.setProperty('--rd', `${Math.min(index, 6) * 80}ms`);
      requestAnimationFrame(() => node.classList.add('is-in'));
      // hand the element back to its own styles (hover effects etc.) once the entrance is done
      const done = () => settle(node);
      node.addEventListener('transitionend', (event) => { if (event.target === node && event.propertyName === 'opacity') done(); }, { once: false });
      setTimeout(done, 1800 + Math.min(index, 6) * 80);
    });
  };
  const seen = new IntersectionObserver((entries) => {
    reveal(entries.filter((entry) => entry.isIntersecting).map((entry) => entry.target));
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
  for (const node of pending) seen.observe(node);
  // Safety net: on scroll, reveal anything that is on screen or already scrolled past,
  // so no content can stay hidden even where the observer does not report (grids, rails, late layout).
  let ticking = false;
  const sweep = () => {
    ticking = false;
    const atBottom = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 4;
    const limit = window.innerHeight * (atBottom ? 1 : 0.94);
    const due = pending.filter((node) => node.hasAttribute('data-reveal') && !node.classList.contains('is-in') && node.getClientRects().length && node.getBoundingClientRect().top < limit);
    if (due.length) reveal(due);
  };
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(sweep); } }, { passive: true });
  window.addEventListener('load', sweep);
  document.addEventListener('click', () => setTimeout(sweep, 60));   // content shown by "load more", tabs, filters
  window.addEventListener('beforeprint', () => pending.forEach(settle));
}

// Counter: count up the numeric stats once they enter the viewport
if ('IntersectionObserver' in window && !motionPreference.matches) {
  const counters = document.querySelectorAll('[data-count]');
  const run = (node) => {
    const target = Number(node.dataset.count);
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min(1, (now - start) / 1400);
      node.textContent = String(Math.max(1, Math.round(target * (1 - Math.pow(1 - t, 3)))));
      if (t < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };
  const countWatch = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      run(entry.target);
      countWatch.unobserve(entry.target);
    }
  }, { threshold: 0.6 });
  for (const node of counters) countWatch.observe(node);
}

// Lead popup: topic chips, and a fresh form each time it opens
document.addEventListener('click', (event) => {
  const chip = event.target.closest('.chip');
  if (!chip) return;
  chip.setAttribute('aria-pressed', String(chip.getAttribute('aria-pressed') !== 'true'));
});
lead?.addEventListener('close', () => {
  const form = lead.querySelector('form[data-live-form]');
  const done = lead.querySelector('.lead2-done');
  if (form && done && !done.hidden) {
    form.hidden = false; done.hidden = true;
    lead.querySelectorAll('.lead2-main > h2, .lead-subtitle').forEach((n) => { n.hidden = false; });
    form.querySelector('[data-form-status]').textContent = '';
  }
});

// 'About the service': highlight the section being read in the table of contents
const tocBody = document.querySelector('[data-toc-body]');
if (tocBody && 'IntersectionObserver' in window) {
  const links = new Map([...document.querySelectorAll('.svc-toc a')].map((a) => [decodeURIComponent(a.hash.slice(1)), a]));
  const heads = [...tocBody.querySelectorAll('h2[id], h3[id]')];
  const tocWatch = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      for (const a of links.values()) a.removeAttribute('aria-current');
      links.get(entry.target.id)?.setAttribute('aria-current', 'true');
    }
  }, { rootMargin: '-20% 0px -70% 0px' });
  for (const h of heads) tocWatch.observe(h);
}

// ---------- Blog articles ----------
// Video players load YouTube only when the reader presses play
for (const button of document.querySelectorAll('.yt-lite[data-yt]')) {
  button.addEventListener('click', () => {
    const frame = document.createElement('iframe');
    frame.src = `https://www.youtube-nocookie.com/embed/${button.dataset.yt}?autoplay=1&rel=0&modestbranding=1&playsinline=1`;
    frame.title = button.getAttribute('aria-label') || 'Video';
    frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    frame.allowFullscreen = true;
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    button.replaceWith(frame);
    frame.focus();
  }, { once: true });
}
// Table of contents: open on desktop, collapse on small screens and after choosing a section there
const postToc = document.querySelector('[data-post-toc]');
if (postToc) {
  const wide = window.matchMedia('(min-width: 1101px)');
  const sync = () => { postToc.open = wide.matches; };
  sync();
  wide.addEventListener?.('change', sync);
  postToc.addEventListener('click', (event) => {
    if (event.target.closest('a') && !wide.matches) postToc.open = false;
  });
  postToc.querySelector('summary').addEventListener('click', (event) => { if (wide.matches) event.preventDefault(); });
  const tocLinks = new Map([...postToc.querySelectorAll('a')].map((a) => [decodeURIComponent(a.hash.slice(1)), a]));
  const body = document.querySelector('.post-body');
  const progress = document.querySelector('[data-read-progress]');
  const bar = document.createElement('div');
  bar.className = 'read-bar'; bar.innerHTML = '<span></span>';
  document.body.append(bar);
  const heads = [...body.querySelectorAll('h2[id], h3[id], summary[id]')].filter((h) => tocLinks.has(h.id));
  let ticking = false;
  const update = () => {
    ticking = false;
    const rect = body.getBoundingClientRect();
    const done = Math.min(1, Math.max(0, (window.innerHeight * .35 - rect.top) / rect.height));
    progress && (progress.style.width = `${done * 100}%`);
    bar.firstChild.style.width = `${done * 100}%`;
    let current = null;
    for (const h of heads) { if (h.getBoundingClientRect().top < window.innerHeight * .3) current = h; else break; }
    for (const a of tocLinks.values()) a.removeAttribute('aria-current');
    if (current) tocLinks.get(current.id)?.setAttribute('aria-current', 'true');
  };
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  update();
}
// Share: copy link
for (const button of document.querySelectorAll('[data-copy-link]')) {
  button.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(button.dataset.copyLink); const label = button.textContent; button.textContent = document.documentElement.lang === 'he' ? 'הקישור הועתק ✓' : 'Copied ✓'; setTimeout(() => { button.textContent = label; }, 2000); } catch (error) { /* clipboard not available */ }
  });
}
// FAQ question linked from the table of contents opens its answer
window.addEventListener('hashchange', () => { const t = document.getElementById(decodeURIComponent(location.hash.slice(1))); if (t?.tagName === 'SUMMARY') t.parentElement.open = true; });
document.querySelectorAll('.post-toc a').forEach((a) => a.addEventListener('click', () => { const t = document.getElementById(decodeURIComponent(a.hash.slice(1))); if (t?.tagName === 'SUMMARY') t.parentElement.open = true; }));

// ---------- Full-screen menu ----------
const dwGroups = [...document.querySelectorAll('[data-dw-group]')];
if (dwGroups.length) {
  const wideMenu = window.matchMedia('(min-width: 861px)');
  const visual = document.querySelector('[data-dw-image]');
  const show = (group) => {
    for (const g of dwGroups) {
      const on = g === group;
      g.classList.toggle('is-active', on);
      g.querySelector('.dw-dept').setAttribute('aria-expanded', on ? 'true' : 'false');
    }
    const src = group?.dataset.image;
    if (visual && src && visual.getAttribute('src') !== src) {
      visual.classList.remove('is-in');
      const next = new Image();
      next.onload = () => { visual.src = src; requestAnimationFrame(() => visual.classList.add('is-in')); };
      next.src = src;
    }
  };
  const ensureDesktop = () => { if (wideMenu.matches && !dwGroups.some((g) => g.classList.contains('is-active'))) show(dwGroups[0]); };
  for (const g of dwGroups) {
    const button = g.querySelector('.dw-dept');
    button.addEventListener('mouseenter', () => { if (wideMenu.matches) show(g); });
    button.addEventListener('focus', () => { if (wideMenu.matches) show(g); });
    button.addEventListener('click', () => {
      if (wideMenu.matches) { show(g); return; }
      if (g.classList.contains('is-active')) { g.classList.remove('is-active'); button.setAttribute('aria-expanded', 'false'); }
      else show(g);
    });
  }
  menu?.addEventListener('click', () => { ensureDesktop(); const active = dwGroups.find((g) => g.classList.contains('is-active')); if (active && wideMenu.matches) show(active); });
  wideMenu.addEventListener?.('change', ensureDesktop);
}

// Jobs: show the chosen CV file name
for (const input of document.querySelectorAll('[data-cv]')) {
  input.addEventListener('change', () => {
    const name = input.closest('.cv-drop').querySelector('[data-cv-name]');
    name.textContent = input.files[0] ? input.files[0].name : L('צירוף קורות חיים', 'Attach your CV');
    input.closest('.cv-drop').classList.toggle('has-file', !!input.files[0]);
  });
}

// Header: hide when scrolling down, show when scrolling up
(() => {
  const top = document.querySelector('[data-top]');
  if (!top) return;
  let last = window.scrollY, ticking = false;
  window.addEventListener('scroll', () => {
    if (ticking) return; ticking = true;
    requestAnimationFrame(() => {
      const y = window.scrollY;
      const open = document.querySelector('dialog[open]');
      // header stays visible in both directions
      last = y; ticking = false;
    });
  }, { passive: true });
  top.addEventListener('focusin', () => top.classList.remove('is-hidden'));
})();

// Blog index: topic filter, search and "load more"
(() => {
  const box = document.querySelector('[data-blog]');
  if (!box) return;
  const cards = [...box.querySelectorAll('.bcard')];
  const chips = [...box.querySelectorAll('[data-bfilter]')];
  const search = document.querySelector('[data-bsearch]');
  const more = box.querySelector('[data-bmore]');
  const status = box.querySelector('[data-bstatus]');
  const step = 12; let limit = step, topic = 'all';
  const apply = () => {
    const q = (search?.value || '').trim().toLowerCase();
    const matches = cards.filter((c) => (topic === 'all' || c.dataset.topic === topic) && (!q || c.dataset.search.includes(q)));
    cards.forEach((c) => { c.hidden = true; });
    matches.forEach((c, i) => { c.hidden = i >= limit; });
    more.parentElement.hidden = matches.length <= limit;
    status.textContent = q || topic !== 'all' ? (matches.length ? `נמצאו ${matches.length} מאמרים` : 'לא נמצאו מאמרים. נסו מילה אחרת או נושא אחר.') : '';
  };
  chips.forEach((chip) => chip.addEventListener('click', () => {
    chips.forEach((c) => c.setAttribute('aria-pressed', String(c === chip)));
    topic = chip.dataset.bfilter; limit = step; apply();
  }));
  search?.addEventListener('input', () => {
    limit = step; apply();
    if (search.value.trim() && window.scrollY < box.offsetTop - 300) box.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
  more.addEventListener('click', () => { limit += step; apply(); });
  apply();
})();

// Desktop header navigation: hover opens via CSS; the caret button opens/closes for keyboard and touch,
// Escape and outside clicks close, and a link click closes its panel.
(() => {
  const items = [...document.querySelectorAll('.dnav-item.has-sub')];
  if (!items.length) return;
  const close = (item, focusCaret) => {
    item.classList.remove('is-open');
    const caret = item.querySelector('.dnav-caret');
    caret?.setAttribute('aria-expanded', 'false');
    if (focusCaret) caret?.focus();
  };
  for (const item of items) {
    const caret = item.querySelector('.dnav-caret');
    caret.addEventListener('click', (event) => {
      event.preventDefault();
      const open = !item.classList.contains('is-open');
      items.forEach((other) => other !== item && close(other));
      item.classList.toggle('is-open', open);
      item.classList.remove('is-closed');
      caret.setAttribute('aria-expanded', String(open));
    });
    // keep the mega panel inside the viewport
    const panel = item.querySelector('.dnav-panel');
    const fit = () => {
      if (!panel) return;
      panel.style.setProperty('--dx', '0px');
      // measure the untransformed box (the panel scales in from its top corner)
      const r = panel.getBoundingClientRect(), w = panel.offsetWidth, pad = 20, rtl = document.dir === 'rtl';
      const left = rtl ? r.right - w : r.left, right = rtl ? r.right : r.left + w;
      let dx = 0;
      if (left < pad) dx = pad - left; else if (right > window.innerWidth - pad) dx = window.innerWidth - pad - right;
      panel.style.setProperty('--dx', Math.round(dx) + 'px');
    };
    item.addEventListener('mouseenter', () => { fit(); requestAnimationFrame(fit); });
    item.addEventListener('focusin', fit);
    caret.addEventListener('click', fit);
    item.addEventListener('mouseenter', () => { item.classList.remove('is-closed'); caret.setAttribute('aria-expanded', 'true'); });
    item.addEventListener('mouseleave', () => { if (!item.classList.contains('is-open')) caret.setAttribute('aria-expanded', 'false'); });
    item.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') { item.classList.add('is-closed'); close(item, true); }
    });
    item.querySelectorAll('.dnav-panel a').forEach((link) => link.addEventListener('click', () => { item.classList.add('is-closed'); close(item); }));
  }
  document.addEventListener('click', (event) => { if (!event.target.closest('.dnav-item')) items.forEach((item) => close(item)); });
})();

// Reviews v2: "read more" toggles, scroll progress line and counter
(() => {
  const band = document.querySelector('.rv2');
  if (!band) return;
  const track = band.querySelector('.rv-track');
  const cards = [...track.querySelectorAll('.rv-card')];
  const bar = band.querySelector('.rv-progress');
  const count = band.querySelector('.rv-count b');
  track.addEventListener('click', (event) => {
    const more = event.target.closest('.rv-more');
    if (!more) return;
    const card = more.closest('.rv-card');
    const open = card.classList.toggle('is-open');
    more.setAttribute('aria-expanded', String(open));
    more.textContent = open ? 'הצגת פחות' : 'להמשך קריאה';
  });
  // show "read more" only where the text is actually clamped
  const clampCheck = () => cards.forEach((card) => {
    if (card.classList.contains('is-open')) return;
    const p = card.querySelector('.rv-quote p'), more = card.querySelector('.rv-more');
    if (p && more) more.hidden = p.scrollHeight <= p.clientHeight + 2;
  });
  clampCheck();
  window.addEventListener('resize', clampCheck, { passive: true });
  document.fonts?.ready.then(clampCheck);
  let raf = 0;
  const update = () => {
    raf = 0;
    const max = track.scrollWidth - track.clientWidth;
    const pos = Math.abs(track.scrollLeft);
    const visible = Math.max(1, track.clientWidth / (cards[0]?.offsetWidth || 1));
    const ratio = max > 0 ? pos / max : 1;
    bar?.style.setProperty('--rvp', Math.max(visible / cards.length, ratio).toFixed(4));
    const index = Math.min(cards.length, Math.round(ratio * (cards.length - Math.floor(visible))) + 1);
    if (count) count.textContent = String(index).padStart(2, '0');
  };
  track.addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
  window.addEventListener('resize', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
  update();
})();

// Mobile rails: progress line + "01 / 06" counter under swipeable card rows
(() => {
  const rails = [...document.querySelectorAll('.pband .pgrid, .svc2-grid')];
  for (const rail of rails) {
    const items = [...rail.children].filter((el) => el.offsetParent !== null || el.getClientRects().length);
    if (items.length < 2) continue;
    const foot = document.createElement('div');
    foot.className = 'mrail-foot';
    foot.setAttribute('aria-hidden', 'true');
    foot.innerHTML = `<div class="mrail-bar"><span></span></div><span class="mrail-count"><b>01</b> / ${String(items.length).padStart(2, '0')}</span>`;
    rail.after(foot);
    const bar = foot.querySelector('.mrail-bar'), num = foot.querySelector('b');
    let raf = 0;
    const update = () => {
      raf = 0;
      const max = rail.scrollWidth - rail.clientWidth;
      if (max <= 0) return;
      const ratio = Math.min(1, Math.abs(rail.scrollLeft) / max);
      const shown = Math.max(1, rail.clientWidth / (items[0].offsetWidth || 1));
      bar.style.setProperty('--p', Math.max(shown / items.length, ratio).toFixed(4));
      const stride = items.length > 1 ? Math.abs(items[1].getBoundingClientRect().left - items[0].getBoundingClientRect().left) : 1;
      const idx = ratio > .985 ? items.length : Math.min(items.length, Math.round(Math.abs(rail.scrollLeft) / (stride || 1)) + 1);
      num.textContent = String(idx).padStart(2, '0');
    };
    rail.addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
    window.addEventListener('resize', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
    update();
  }
})();
// Desktop dropdowns: fit every panel into the viewport up front (not only on hover)
(() => {
  const fitAll = () => document.querySelectorAll('.dnav-item.has-sub').forEach((item) => item.dispatchEvent(new Event('focusin')));
  if (document.querySelector('.dnav-panel')) { window.addEventListener('load', fitAll); window.addEventListener('resize', () => requestAnimationFrame(fitAll), { passive: true }); }
})();

// In-page section bar: stuck state + scroll-spy (active link follows the section in view)
(() => {
  const bar = document.querySelector('.pl2-bar');
  if (!bar) return;
  const links = [...bar.querySelectorAll('.pl2-links a[href^="#"]')];
  const targets = links.map((a) => document.getElementById(decodeURIComponent(a.hash.slice(1)))).filter(Boolean);
  const row = bar.querySelector('.pl2-links');
  let current = null, raf = 0;
  const setActive = (link) => {
    if (link === current) return;
    current?.classList.remove('is-active'); current?.removeAttribute('aria-current');
    current = link;
    if (!link) return;
    link.classList.add('is-active'); link.setAttribute('aria-current', 'true');
    if (row.scrollWidth > row.clientWidth) {
      const r = link.getBoundingClientRect(), rr = row.getBoundingClientRect();
      if (r.left < rr.left + 16 || r.right > rr.right - 16) row.scrollBy({ left: (r.left + r.width / 2) - (rr.left + rr.width / 2), behavior: 'smooth' });
    }
  };
  const update = () => {
    raf = 0;
    const top = parseFloat(getComputedStyle(bar).top) || 0;
    bar.classList.toggle('is-stuck', bar.getBoundingClientRect().top <= top + 0.5 && window.scrollY > 10);
    const line = top + bar.offsetHeight + window.innerHeight * 0.25;
    let active = null;
    targets.forEach((t, i) => { if (t.getBoundingClientRect().top <= line) active = links[links.findIndex((a) => decodeURIComponent(a.hash.slice(1)) === t.id)] || links[i]; });
    if (targets.length && targets[targets.length - 1].getBoundingClientRect().bottom < line) active = null;
    setActive(active);
  };
  window.addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
  window.addEventListener('resize', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
  update();
})();

// Carousel arrows on the carousel itself: move each rail's prev/next buttons onto the track (desktop/tablet)
(() => {
  for (const rail of document.querySelectorAll('[data-rail]')) {
    const track = rail.querySelector('[data-rail-scroll]');
    const controls = rail.querySelector('[data-rail-controls]');
    if (!track || !controls) continue;
    const back = controls.querySelector('[data-scroll="back"]');
    const forward = controls.querySelector('[data-scroll="forward"]');
    if (!back || !forward) continue;
    const stage = document.createElement('div');
    stage.className = 'rail-stage';
    track.before(stage);
    stage.append(track);
    back.classList.add('rail-arrow', 'rail-arrow-back');
    forward.classList.add('rail-arrow', 'rail-arrow-forward');
    stage.append(back, forward);
    controls.classList.add('is-moved');
    let raf = 0;
    const update = () => {
      raf = 0;
      const max = track.scrollWidth - track.clientWidth;
      const pos = Math.abs(track.scrollLeft);
      stage.classList.toggle('no-overflow', max <= 4);
      back.toggleAttribute('data-off', pos <= 4);
      forward.toggleAttribute('data-off', pos >= max - 4);
    };
    track.addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
    window.addEventListener('resize', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
    window.addEventListener('load', update);
    update();
  }
})();


// Header v5 details: a pill that glides between desktop menu items, and a cursor spotlight on the island frame
(() => {
  const top = document.querySelector('.top');
  const list = top?.querySelector('.dnav-list');
  if (list && window.matchMedia('(hover: hover)').matches) {
    const pill = document.createElement('span');
    pill.className = 'dnav-pill';
    pill.setAttribute('aria-hidden', 'true');
    list.append(pill);
    const move = (link) => {
      const a = (link.closest('.dnav-item') || link).getBoundingClientRect(), b = list.getBoundingClientRect();
      list.style.setProperty('--px', `${a.left - b.left}px`);
      list.style.setProperty('--pw', `${a.width}px`);
      list.classList.add('has-pill');
    };
    list.querySelectorAll('.dnav-item').forEach((item) => {
      item.addEventListener('pointerenter', () => move(item));
    });
    list.querySelectorAll('.dnav-link').forEach((link) => {
      link.addEventListener('focus', () => move(link));
    });
    list.addEventListener('pointerleave', () => list.classList.remove('has-pill'));
    list.addEventListener('focusout', (event) => { if (!list.contains(event.relatedTarget)) list.classList.remove('has-pill'); });
  }
  if (top && window.matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)').matches) {
    let raf = 0, ev = null;
    top.addEventListener('pointermove', (event) => {
      ev = event;
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        const r = top.getBoundingClientRect();
        top.style.setProperty('--mx', `${ev.clientX - r.left}px`);
        top.style.setProperty('--my', `${ev.clientY - r.top}px`);
      });
    }, { passive: true });
  }
})();

// Homepage v6: pointer-driven details (hero light, magnetic CTA, 3D cards) — rAF-throttled, hover devices only
(() => {
  if (!document.body.classList.contains('is-home')) return;
  if (!window.matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)').matches) return;
  const onMove = (el, fn) => { let raf = 0, ev = null; el.addEventListener('pointermove', (e) => { ev = e; if (!raf) raf = requestAnimationFrame(() => { raf = 0; fn(ev); }); }, { passive: true }); };
  const hero = document.querySelector('.hero');
  const cta = hero?.querySelector('.actions .button');
  if (hero) {
    onMove(hero, (e) => {
      const r = hero.getBoundingClientRect();
      hero.style.setProperty('--hx', `${e.clientX - r.left}px`);
      hero.style.setProperty('--hy', `${e.clientY - r.top}px`);
      hero.classList.add('is-lit');
      if (cta) {
        const b = cta.getBoundingClientRect(), cx = b.left + b.width / 2, cy = b.top + b.height / 2;
        const dx = e.clientX - cx, dy = e.clientY - cy, d = Math.hypot(dx, dy);
        const pull = d < 160 ? (1 - d / 160) : 0;
        cta.style.setProperty('--mgx', `${(dx * .22 * pull).toFixed(1)}px`);
        cta.style.setProperty('--mgy', `${(dy * .3 * pull).toFixed(1)}px`);
      }
    });
    hero.addEventListener('pointerleave', () => { hero.classList.remove('is-lit'); cta?.style.setProperty('--mgx', '0px'); cta?.style.setProperty('--mgy', '0px'); });
  }
  if (window.matchMedia('(min-width: 701px)').matches) {
    document.querySelectorAll('.pband .pc').forEach((card) => {
      onMove(card, (e) => {
        const r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        card.style.setProperty('--ry', `${((x - .5) * 7).toFixed(2)}deg`);
        card.style.setProperty('--rx', `${((.5 - y) * 6).toFixed(2)}deg`);
        card.style.setProperty('--gx', `${(x * 100).toFixed(1)}%`);
        card.style.setProperty('--gy', `${(y * 100).toFixed(1)}%`);
      });
      card.addEventListener('pointerleave', () => { card.style.setProperty('--rx', '0deg'); card.style.setProperty('--ry', '0deg'); });
    });
  }
})();

// Site v7: scroll & hover
(() => {
  const motionOK = matchMedia('(prefers-reduced-motion: no-preference)').matches;
  const desk = matchMedia('(min-width: 1024px) and (hover: hover) and (pointer: fine)').matches && motionOK;
  const root = document.documentElement;

  // 1) Morph: name the clicked card photo just before the page swaps
  let lastImg = null;
  document.addEventListener('click', (e) => {
    const a = e.target.closest?.('a.tile, a.pc');
    lastImg = a ? a.querySelector('img') : null;
  }, true);
  window.addEventListener('pageswap', (e) => {
    if (!e.viewTransition || !lastImg || !motionOK) return;
    const r = lastImg.getBoundingClientRect();
    if (r.bottom < 0 || r.top > innerHeight) return;
    document.querySelectorAll('.case-hero .banner, .cat-hero .cat-hero-bg').forEach((h) => { if (h !== lastImg) h.style.viewTransitionName = 'none'; });
    lastImg.style.viewTransitionName = 'hero-img';
    e.viewTransition.finished.finally(() => { if (lastImg) lastImg.style.viewTransitionName = ''; });
  });
  window.addEventListener('pageshow', () => document.querySelectorAll('img[style*="view-transition-name"]').forEach((i) => { i.style.viewTransitionName = ''; }));

  // 5) Marquee follows scroll speed
  const track = document.querySelector('.clients-band .mq-track');
  if (track && motionOK) {
    let lastY = scrollY, v = 0, raf = 0;
    const anim = () => track.getAnimations?.()[0];
    const tick = () => {
      v *= 0.9;
      const a = anim(); if (a) a.playbackRate = 1 + Math.min(Math.abs(v) * 0.12, 7);
      track.style.setProperty('--mqk', `${Math.max(-6, Math.min(6, v * -0.12)).toFixed(2)}deg`);
      raf = Math.abs(v) > 0.05 ? requestAnimationFrame(tick) : 0;
      if (!raf) { if (a) a.playbackRate = 1; track.style.setProperty('--mqk', '0deg'); }
    };
    addEventListener('scroll', () => { const y = scrollY; v = v * 0.6 + (y - lastY) * 0.4; lastY = y; if (!raf) raf = requestAnimationFrame(tick); }, { passive: true });
  }

  if (!desk) return;

  // 2) Stacking homepage bands
  if (document.body.classList.contains('is-home')) {
    const bands = [...document.querySelectorAll('main > .pband')];
    if (bands.length > 1) {
      root.classList.add('stack-on');
      const measure = () => bands.forEach((b, i) => { b.style.setProperty('--z', i + 1); b.style.setProperty('--stick', `${Math.min(0, innerHeight - b.offsetHeight)}px`); });
      const cover = () => bands.forEach((b) => {
        const next = b.nextElementSibling; if (!next) return;
        const t = next.getBoundingClientRect().top;
        const p = Math.max(0, Math.min(1, 1 - t / innerHeight));
        b.style.setProperty('--cover', p.toFixed(3));
      });
      let q = 0; const onScroll = () => { if (!q) q = requestAnimationFrame(() => { q = 0; cover(); }); };
      measure(); cover();
      addEventListener('scroll', onScroll, { passive: true });
      addEventListener('resize', () => { measure(); cover(); });
      addEventListener('load', () => { measure(); cover(); });
      new ResizeObserver(measure).observe(document.querySelector('main'));
    }
  }

  // 3) Mask-line headings
  const heads = document.querySelectorAll('main :is(.pband-head h2, .ig3-title h2, .rv2 h2, .home-faq h2, .home-about h2, .sectionhead h2, .cat-band h2, .project-story h2)');
  if (heads.length && 'IntersectionObserver' in window) {
    root.classList.add('mh-on');
    const io = new IntersectionObserver((es) => es.forEach((en) => { if (en.isIntersecting) { en.target.classList.add('is-shown'); io.unobserve(en.target); } }), { rootMargin: '0px 0px -12% 0px' });
    heads.forEach((h) => {
      if (h.querySelector(':scope > .mh-in')) return;
      const s = document.createElement('span'); s.className = 'mh-in';
      while (h.firstChild) s.appendChild(h.firstChild);
      h.appendChild(s); h.classList.add('mh');
      const r = h.getBoundingClientRect(); if (r.top < innerHeight * 0.88 && r.bottom > 0) h.classList.add('is-shown');
      io.observe(h);
    });
  }

  // 6) Custom cursor
  const dot = document.createElement('div'); dot.className = 'cur-dot'; dot.setAttribute('aria-hidden', 'true');
  const ring = document.createElement('div'); ring.className = 'cur-ring'; ring.setAttribute('aria-hidden', 'true');
  ring.innerHTML = `<b>${root.lang?.startsWith('en') ? 'View' : 'צפו'}</b>`;
  document.body.append(dot, ring);
  let mx = -100, my = -100, rx = -100, ry = -100, run = 0, seen = false;
  const loop = () => {
    rx += (mx - rx) * 0.2; ry += (my - ry) * 0.2;
    ring.style.setProperty('--cx', `${rx.toFixed(1)}px`); ring.style.setProperty('--cy', `${ry.toFixed(1)}px`);
    run = (Math.abs(mx - rx) + Math.abs(my - ry) > 0.2) ? requestAnimationFrame(loop) : 0;
  };
  document.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    if (!seen) { seen = true; root.classList.add('cur-on'); rx = mx = e.clientX; ry = my = e.clientY; }
    mx = e.clientX; my = e.clientY;
    dot.style.setProperty('--cx', `${mx}px`); dot.style.setProperty('--cy', `${my}px`);
    const t = e.target;
    const view = t.closest?.('a.tile, a.pc, .ig-card, .rv-track a');
    const link = !view && t.closest?.('a, button, summary, [role="button"], label');
    root.classList.toggle('cur-view', !!view); root.classList.toggle('cur-link', !!link);
    root.classList.remove('cur-out');
    if (!run) run = requestAnimationFrame(loop);
  }, { passive: true });
  document.addEventListener('pointerdown', () => root.classList.add('cur-down'));
  document.addEventListener('pointerup', () => root.classList.remove('cur-down'));
  document.addEventListener('mouseout', (e) => { if (!e.relatedTarget) root.classList.add('cur-out'); });
  addEventListener('blur', () => root.classList.add('cur-out'));

  // 7) Fill from the entry side
  document.addEventListener('pointerover', (e) => {
    const b = e.target.closest?.('.button, .pc-cta, .faq-cta'); if (!b || b.contains(e.relatedTarget)) return;
    const r = b.getBoundingClientRect();
    b.style.setProperty('--fx', `${e.clientX - r.left}px`); b.style.setProperty('--fy', `${e.clientY - r.top}px`);
  });
  document.addEventListener('pointerout', (e) => {
    const b = e.target.closest?.('.button, .pc-cta, .faq-cta'); if (!b || b.contains(e.relatedTarget)) return;
    const r = b.getBoundingClientRect();
    b.style.setProperty('--fx', `${e.clientX - r.left}px`); b.style.setProperty('--fy', `${e.clientY - r.top}px`);
  });
})();
