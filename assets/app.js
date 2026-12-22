/*
  BlinkNeuron landing — progressive-enhancement controller.

  Runs cleanly on both the main landing page and the minimal privacy policy pages
  (/ulam/privacy/, /dock/privacy/). Zero dependencies, zero network calls.

  Responsibilities:
    1. Theme manager (bn.theme, <meta name="color-scheme">, cross-tab sync, artwork swap)
    2. Bilingual EN/PL switch (data-pl, data-pl-label, dynamic widget copy)
    3. Anti-harvest email copy
    4. Interactive Ulam prime spiral canvas (hover prime inspector, diagonal filter, pause)
    5. Accessible scroll-snap showcase carousel (scrollend + debounced fallback, live markers)
    6. Interactive 5-stage AI pipeline explorer (View Transitions progressive enhancement)
    7. Filterable workshop directory (View Transitions progressive enhancement)
    8. Gallup CliftonStrengths 4-domain interactive filter
*/
(() => {
  'use strict';

  const THEME_KEY = 'bn.theme';
  const LANG_KEY = 'bn.lang';

  function readStored(key, allowed) {
    try {
      const value = localStorage.getItem(key);
      return allowed.includes(value) ? value : null;
    } catch (err) { return null; }
  }

  function writeStored(key, value) {
    try { localStorage.setItem(key, value); } catch (err) { /* private mode */ }
  }

  function removeStored(key) {
    try { localStorage.removeItem(key); } catch (err) { /* private mode */ }
  }

  function withTransition(fn) {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reduced && typeof document.startViewTransition === 'function') {
      document.startViewTransition(fn);
    } else {
      fn();
    }
  }

  const controls = document.querySelector('.controls');
  if (controls) controls.removeAttribute('hidden');

  /* ── 1. theme + theme-aware artwork ──────────────────────────────────── */

  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)');
  const themeButton = document.getElementById('theme');
  const colorSchemeMeta = document.querySelector('meta[name="color-scheme"]');
  const themeColorMeta = document.querySelector('meta[name="theme-color"]');
  const themeArtNodes = Array.from(document.querySelectorAll('img[data-art-light][data-art-dark]'));

  const THEME_LABEL = {
    en: { light: 'Switch to dark mode', dark: 'Switch to light mode' },
    pl: { light: 'Przełącz na tryb ciemny', dark: 'Przełącz na tryb jasny' }
  };

  let activeLanguage = 'en';

  function systemTheme() {
    return prefersDark.matches ? 'dark' : 'light';
  }

  let themeOverride = readStored(THEME_KEY, ['light', 'dark']);

  function activeTheme() {
    return themeOverride || systemTheme();
  }

  function syncThemeArt(theme) {
    themeArtNodes.forEach((img) => {
      const target = theme === 'dark' ? img.dataset.artDark : img.dataset.artLight;
      if (target && img.getAttribute('src') !== target) {
        // Swap srcset first, or the browser fetches the old picture again.
        if (img.srcset) img.srcset = img.srcset.replaceAll(theme === 'dark' ? '-light' : '-dark', `-${theme}`);
        img.setAttribute('src', target);
      }
    });
  }

  function paintTheme() {
    const stored = themeOverride;
    const effective = stored || systemTheme();

    if (stored) {
      document.documentElement.dataset.theme = stored;
      if (colorSchemeMeta) colorSchemeMeta.content = stored;
    } else {
      delete document.documentElement.dataset.theme;
      if (colorSchemeMeta) colorSchemeMeta.content = 'light dark';
    }

    if (themeButton) {
      themeButton.dataset.effective = effective;
      themeButton.setAttribute('aria-label', THEME_LABEL[activeLanguage][effective]);
      themeButton.title = THEME_LABEL[activeLanguage][effective];
    }
    if (themeColorMeta) themeColorMeta.content = effective === 'dark' ? '#0b0e14' : '#fbfbfd';

    syncThemeArt(effective);
    redrawSpiral();
  }

  if (themeButton) {
    themeButton.addEventListener('click', () => {
      const target = activeTheme() === 'dark' ? 'light' : 'dark';
      // Two-state toggle rule: revert to system default when target matches OS,
      // otherwise persist the explicit override.
      themeOverride = target === systemTheme() ? null : target;
      if (!themeOverride) {
        removeStored(THEME_KEY);
      } else {
        writeStored(THEME_KEY, target);
      }
      paintTheme();
    });
  }

  prefersDark.addEventListener('change', paintTheme);
  window.addEventListener('storage', (ev) => {
    if (ev.key === THEME_KEY || ev.key === null) {
      themeOverride = readStored(THEME_KEY, ['light', 'dark']);
      paintTheme();
    }
  });

  /* ── 0. sticky header height sync for accurate anchor landing ─────────── */

  const siteHead = document.querySelector('.site-head');
  function syncHeaderHeight() {
    if (!siteHead) return;
    const h = Math.ceil(siteHead.getBoundingClientRect().height);
    if (h > 0) document.documentElement.style.setProperty('--head-h', `${h}px`);
  }
  syncHeaderHeight();
  if (siteHead && 'ResizeObserver' in window) {
    new ResizeObserver(syncHeaderHeight).observe(siteHead);
  } else {
    window.addEventListener('resize', syncHeaderHeight);
  }

  /* ── 2. bilingual EN / PL engine ─────────────────────────────────────── */

  // Each page keeps its own Polish description beside the English one.
  const descriptionMeta = document.querySelector('meta[name="description"][data-pl-content]');
  const descriptionEn = descriptionMeta ? descriptionMeta.content : '';

  const texts = Array.from(document.querySelectorAll('[data-pl]'));
  texts.forEach((el) => { el.dataset.en = el.innerHTML; });

  const labels = Array.from(document.querySelectorAll('[data-pl-label]'));
  labels.forEach((el) => {
    if (el.tagName === 'IMG') {
      el.dataset.enAlt = el.getAttribute('alt') || '';
    } else {
      el.dataset.enLabel = el.getAttribute('aria-label') || '';
    }
  });

  const languageButtons = Array.from(document.querySelectorAll('.lang-btn'));

  function applyLanguage(lang) {
    // The page arrives in English. A rewrite of the same text would only delay the first paint.
    const changed = document.documentElement.lang !== lang;
    activeLanguage = lang;
    document.documentElement.lang = lang;

    if (changed) texts.forEach((el) => {
      const value = el.dataset[lang];
      if (value !== undefined) el.innerHTML = value;
    });

    if (changed) labels.forEach((el) => {
      if (el.tagName === 'IMG') {
        const value = lang === 'pl' ? el.dataset.plLabel : el.dataset.enAlt;
        if (value !== undefined) el.setAttribute('alt', value);
        el.removeAttribute('aria-label');
      } else {
        const value = lang === 'pl' ? el.dataset.plLabel : el.dataset.enLabel;
        if (value) el.setAttribute('aria-label', value);
        else el.removeAttribute('aria-label');
      }
    });

    if (descriptionMeta) descriptionMeta.content = lang === 'pl' ? descriptionMeta.dataset.plContent : descriptionEn;

    languageButtons.forEach((btn) => {
      btn.setAttribute('aria-pressed', String(btn.dataset.lang === lang));
    });

    updateCarouselLabels();
    renderPipelineStage(currentStage, false);
    syncPipelineMinHeight();
    updateSpiralControlsCopy();
    paintTheme();
    syncHeaderHeight();
  }

  languageButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      applyLanguage(btn.dataset.lang);
      writeStored(LANG_KEY, btn.dataset.lang);
    });
  });

  /* ── 3. anti-harvest address copy (supports multiple team addresses) ─── */

  const copyButtons = Array.from(document.querySelectorAll('.copy'));
  const DONE = { en: 'Copied ✓', pl: 'Skopiowano ✓' };
  const COPY_FALLBACK = { en: 'Copy manually', pl: 'Skopiuj ręcznie' };

  function legacyCopy(text) {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      ta.style.pointerEvents = 'none';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand && document.execCommand('copy');
      ta.remove();
      return Boolean(ok);
    } catch {
      return false;
    }
  }

  if (copyButtons.length) {
    copyButtons.forEach((copyButton) => {
      copyButton.removeAttribute('hidden');
      copyButton.addEventListener('click', () => {
        const user = copyButton.dataset.copyUser || 'krzysztof';
        const address = user + String.fromCharCode(64) + 'blinkneuron.eu';

        const showResult = (ok) => {
          copyButton.textContent = ok ? DONE[activeLanguage] : COPY_FALLBACK[activeLanguage];
          copyButton.classList.toggle('done', ok);
          setTimeout(() => {
            copyButton.innerHTML = copyButton.dataset[activeLanguage] || 'Copy';
            copyButton.classList.remove('done');
          }, 1800);
        };

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(address).then(
            () => showResult(true),
            () => showResult(legacyCopy(address))
          );
        } else {
          showResult(legacyCopy(address));
        }
      });
    });
  }

  /* ── 4. interactive Ulam prime spiral canvas ─────────────────────────── */

  const canvas = document.getElementById('spiral');
  const ctx = canvas && canvas.getContext ? canvas.getContext('2d') : null;
  const readoutEl = document.getElementById('spiral-readout');
  const labActions = document.querySelector('.lab-actions');
  const diagBtn = document.getElementById('spiral-diagonals');
  const motionBtn = document.getElementById('spiral-motion');

  const SIZE = 41;
  const HALF = (SIZE - 1) / 2;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  function isPrime(n) {
    if (n < 2) return false;
    if (n % 2 === 0) return n === 2;
    for (let i = 3; i * i <= n; i += 2) {
      if (n % i === 0) return false;
    }
    return true;
  }

  function smallestFactor(n) {
    if (n < 2) return n;
    if (n % 2 === 0) return 2;
    for (let i = 3; i * i <= n; i += 2) {
      if (n % i === 0) return i;
    }
    return n;
  }

  function buildSpiral(size) {
    const out = [];
    const lookup = new Map();
    const directions = [[1, 0], [0, -1], [-1, 0], [0, 1]];
    const last = size * size;
    let x = 0, y = 0, n = 1, leg = 1, dir = 0;

    function pushCell(num, cx, cy) {
      const prime = isPrime(num);
      const cell = { n: num, x: cx, y: cy, prime, diag: Math.abs(cx) === Math.abs(cy) };
      out.push(cell);
      lookup.set(cx + ',' + cy, cell);
    }

    pushCell(1, 0, 0);
    while (n < last) {
      for (let turn = 0; turn < 2 && n < last; turn += 1) {
        for (let step = 0; step < leg && n < last; step += 1) {
          x += directions[dir][0];
          y += directions[dir][1];
          n += 1;
          if (Math.abs(x) <= HALF && Math.abs(y) <= HALF) pushCell(n, x, y);
        }
        dir = (dir + 1) % 4;
      }
      leg += 1;
    }
    return { cells: out, lookup };
  }

  const SPIRAL = ctx ? buildSpiral(SIZE) : { cells: [], lookup: new Map() };
  let showDiagonals = true;
  let motionRunning = !reducedMotion.matches;
  let spiralVisible = true;
  let hoveredCell = null;
  let pulsePhase = 0;
  let rafId = 0;
  let spiralQueued = false;

  const SPIRAL_COPY = {
    en: {
      idle: 'Hover or tap any point to inspect a prime · f(n) = 4n² − 2n + 41',
      pause: 'Pause',
      play: 'Play',
      prime: (n, x, y) => `n = ${n} · PRIME · grid (${x}, ${y})`,
      unit: () => 'n = 1 · spiral origin · grid (0, 0)',
      comp: (n, f) => `n = ${n} · composite (${f} × ${n / f})`
    },
    pl: {
      idle: 'Najedź lub kliknij punkt, aby zbadać liczbę pierwszą · f(n) = 4n² − 2n + 41',
      pause: 'Pauza',
      play: 'Ruch',
      prime: (n, x, y) => `n = ${n} · LICZBA PIERWSZA · siatka (${x}, ${y})`,
      unit: () => 'n = 1 · środek spirali · siatka (0, 0)',
      comp: (n, f) => `n = ${n} · złożona (${f} × ${n / f})`
    }
  };

  function updateSpiralControlsCopy() {
    if (motionBtn) {
      const c = SPIRAL_COPY[activeLanguage];
      motionBtn.textContent = motionRunning ? c.pause : c.play;
      motionBtn.setAttribute('aria-pressed', String(motionRunning));
    }
    if (readoutEl && !hoveredCell) {
      readoutEl.textContent = SPIRAL_COPY[activeLanguage].idle;
    }
  }

  function drawSpiral() {
    if (!ctx || !canvas) return;
    const rect = canvas.getBoundingClientRect();
    const width = Math.round(rect.width);
    if (!width) return;

    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(width * ratio)) {
      canvas.width = Math.round(width * ratio);
      canvas.height = canvas.width;
    }
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, width, width);

    const style = getComputedStyle(document.documentElement);
    const cyan = style.getPropertyValue('--cyan').trim() || '#12b394';
    const sky = style.getPropertyValue('--sky').trim() || '#2563d6';
    const violet = style.getPropertyValue('--violet').trim() || '#6b48f5';
    const rest = style.getPropertyValue('--edge-2').trim() || '#cfd6e2';

    const step = width / SIZE;
    const centre = width / 2;

    if (showDiagonals) {
      ctx.save();
      ctx.strokeStyle = sky;
      ctx.globalAlpha = 0.16;
      ctx.lineWidth = 1;
      for (let d = -18; d <= 18; d += 6) {
        ctx.beginPath();
        ctx.moveTo(centre + (d - HALF) * step, centre - HALF * step);
        ctx.lineTo(centre + (d + HALF) * step, centre + HALF * step);
        ctx.stroke();
      }
      ctx.restore();
    }

    for (const cell of SPIRAL.cells) {
      const reach = Math.max(Math.abs(cell.x), Math.abs(cell.y)) / HALF;
      const edgeFade = reach < 0.65 ? 1 : Math.max(0.24, 1 - (reach - 0.65) / 0.35);
      const px = centre + cell.x * step;
      const py = centre + cell.y * step;

      let alpha = cell.prime ? edgeFade : edgeFade * 0.42;
      let radius = step * (cell.prime ? 0.28 : 0.11);
      let color = cell.prime ? cyan : rest;

      if (cell.prime && motionRunning) {
        const wave = Math.sin(pulsePhase - reach * 6.5);
        if (wave > 0.55) {
          radius *= 1 + (wave - 0.55) * 0.45;
          if (showDiagonals && cell.diag) color = sky;
        }
      } else if (cell.prime && showDiagonals && cell.diag) {
        color = sky;
      }

      if (hoveredCell && hoveredCell.n === cell.n) {
        color = violet;
        radius = step * 0.46;
        alpha = 1;
      }

      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(px, py, radius, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.globalAlpha = 1;
  }

  function redrawSpiral() {
    if (!ctx || spiralQueued) return;
    spiralQueued = true;
    requestAnimationFrame(() => {
      spiralQueued = false;
      drawSpiral();
    });
  }

  function tickSpiral() {
    rafId = 0;
    if (!ctx || !motionRunning || !spiralVisible || document.hidden) return;
    pulsePhase += 0.032;
    drawSpiral();
    rafId = requestAnimationFrame(tickSpiral);
  }

  function syncSpiralLoop() {
    if (!ctx) return;
    if (motionRunning && spiralVisible && !document.hidden) {
      if (!rafId) rafId = requestAnimationFrame(tickSpiral);
    } else {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
      redrawSpiral();
    }
  }

  if (ctx && canvas) {
    if (labActions) labActions.removeAttribute('hidden');
    let pinnedCell = null;

    const updateSpiralReadout = (cell) => {
      if (!readoutEl) return;
      const c = SPIRAL_COPY[activeLanguage];
      if (!cell) readoutEl.textContent = c.idle;
      else if (cell.n === 1) readoutEl.textContent = c.unit();
      else if (cell.prime) readoutEl.textContent = c.prime(cell.n, cell.x, cell.y);
      else readoutEl.textContent = c.comp(cell.n, smallestFactor(cell.n));
    };

    const hitTestSpiral = (clientX, clientY) => {
      const rect = canvas.getBoundingClientRect();
      const step = rect.width / SIZE;
      const gx = Math.round((clientX - rect.left - rect.width / 2) / step);
      const gy = Math.round((clientY - rect.top - rect.height / 2) / step);
      return SPIRAL.lookup.get(gx + ',' + gy) || null;
    };

    canvas.addEventListener('pointermove', (ev) => {
      if (ev.pointerType === 'touch') return;
      const found = hitTestSpiral(ev.clientX, ev.clientY);
      if (found === hoveredCell) return;
      hoveredCell = found;
      updateSpiralReadout(found || pinnedCell);
      redrawSpiral();
    });

    canvas.addEventListener('pointerdown', (ev) => {
      const found = hitTestSpiral(ev.clientX, ev.clientY);
      pinnedCell = found;
      hoveredCell = found;
      updateSpiralReadout(found);
      redrawSpiral();
    });

    canvas.addEventListener('pointerleave', (ev) => {
      if (ev.pointerType === 'touch') return;
      if (hoveredCell === pinnedCell) return;
      hoveredCell = pinnedCell;
      updateSpiralReadout(pinnedCell);
      redrawSpiral();
    });

    if (diagBtn) {
      diagBtn.addEventListener('click', () => {
        showDiagonals = !showDiagonals;
        diagBtn.setAttribute('aria-pressed', String(showDiagonals));
        redrawSpiral();
      });
    }

    if (motionBtn) {
      motionBtn.addEventListener('click', () => {
        motionRunning = !motionRunning;
        updateSpiralControlsCopy();
        syncSpiralLoop();
      });
    }

    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver((entries) => {
        spiralVisible = entries.some((e) => e.isIntersecting);
        syncSpiralLoop();
      }, { threshold: 0.05 });
      io.observe(canvas);
    }

    if ('ResizeObserver' in window) {
      new ResizeObserver(redrawSpiral).observe(canvas);
    } else {
      window.addEventListener('resize', redrawSpiral);
    }

    document.addEventListener('visibilitychange', syncSpiralLoop);
    reducedMotion.addEventListener('change', () => {
      if (reducedMotion.matches) {
        motionRunning = false;
        updateSpiralControlsCopy();
        syncSpiralLoop();
      }
    });
  }

  /* ── 5. accessible scroll-snap carousel (modern-web-guidance: carousel) ── */

  const carousel = document.getElementById('pillars-carousel');
  const carouselControls = document.querySelector('.carousel-head-controls');
  const track = carousel ? carousel.querySelector('.carousel-track') : null;
  const slides = track ? Array.from(track.children) : [];
  const markersNav = document.getElementById('carousel-markers');
  const statusRegion = document.getElementById('carousel-status');
  const markerButtons = [];
  let currentSlide = 0;
  let lastSettledSlide = 0;
  let pendingSlide = null;
  let scrollRaf = 0;
  let settleTimer = 0;

  function nearestSlideIndex() {
    if (!track || !slides.length) return 0;
    const center = track.scrollLeft + track.clientWidth / 2;
    let best = 0;
    let bestDist = Infinity;
    slides.forEach((slide, idx) => {
      const slideCenter = slide.offsetLeft + slide.offsetWidth / 2;
      const dist = Math.abs(slideCenter - center);
      if (dist < bestDist) {
        bestDist = dist;
        best = idx;
      }
    });
    return best;
  }

  function paintMarkers(index) {
    if (index === currentSlide && markerButtons.length && markerButtons[index].getAttribute('aria-current') === 'true') {
      return;
    }
    currentSlide = index;
    markerButtons.forEach((btn, idx) => {
      if (idx === index) btn.setAttribute('aria-current', 'true');
      else btn.removeAttribute('aria-current');
    });
  }

  function updateCarouselLabels() {
    markerButtons.forEach((btn, idx) => {
      const slide = slides[idx];
      if (!slide) return;
      const text = activeLanguage === 'pl' ? slide.dataset.markerPl : slide.dataset.markerEn;
      if (text) btn.textContent = text;
    });
  }

  function goToSlide(targetIdx) {
    if (!track || !slides.length) return;
    const wrapped = (targetIdx + slides.length) % slides.length;
    pendingSlide = wrapped;
    paintMarkers(wrapped);
    const target = slides[wrapped];
    const delta = (target.offsetLeft + target.offsetWidth / 2) - (track.scrollLeft + track.clientWidth / 2);
    const behavior = reducedMotion.matches ? 'auto' : 'smooth';
    track.scrollBy({ left: delta, behavior });
    if (behavior === 'auto') {
      handleSettle(true);
    }
  }

  function handleSettle(announce) {
    const settled = pendingSlide !== null ? pendingSlide : nearestSlideIndex();
    pendingSlide = null;
    paintMarkers(settled);
    if (announce && settled !== lastSettledSlide && statusRegion) {
      statusRegion.textContent = activeLanguage === 'pl'
        ? `Slajd ${settled + 1} z ${slides.length}`
        : `Slide ${settled + 1} of ${slides.length}`;
    }
    lastSettledSlide = settled;
  }

  if (carousel && track && slides.length && markersNav) {
    if (carouselControls) carouselControls.removeAttribute('hidden');

    slides.forEach((slide, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = slide.dataset.markerEn || String(idx + 1);
      if (idx === 0) btn.setAttribute('aria-current', 'true');
      btn.addEventListener('click', () => goToSlide(idx));
      markersNav.appendChild(btn);
      markerButtons.push(btn);
    });

    document.querySelectorAll('[data-carousel-dir]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const base = pendingSlide !== null ? pendingSlide : nearestSlideIndex();
        const step = btn.dataset.carouselDir === 'next' ? 1 : -1;
        goToSlide(base + step);
      });
    });

    track.addEventListener('scroll', () => {
      if (pendingSlide !== null) return;
      if (!scrollRaf) {
        scrollRaf = requestAnimationFrame(() => {
          scrollRaf = 0;
          paintMarkers(nearestSlideIndex());
        });
      }
      if (!('onscrollend' in window)) {
        clearTimeout(settleTimer);
        settleTimer = setTimeout(() => handleSettle(true), 140);
      }
    }, { passive: true });

    if ('onscrollend' in window) {
      track.addEventListener('scrollend', () => handleSettle(true));
    }
  }

  /* ── 6. interactive 5-stage AI pipeline explorer ─────────────────────── */

  const PIPELINE_STAGES = [
    {
      en: {
        title: 'Huginn turns spoken ADHD stream-of-thought into a crisp brief',
        body: 'I think out loud and non-linearly. Local faster-whisper large-v3 transcribes Polish speech over a live WebSocket (/v1/listen), and Huginn links it with SQLite FTS5 memory and 40 longitudinal Regions before any coding agent starts work.',
        invariant: 'Voice audio stays on the home server (CUDA float16 on Node304), while voice-intake rules preserve tangents and treat Polish trailing particles as confirmation rather than negation.',
        proof: 'Huginn v2.2.0 · 2,792+ notes · 1,362+ pytest checks · 11 MCP tools'
      },
      pl: {
        title: 'Huginn zamienia mówiony chaos z ADHD w precyzyjny brief',
        body: 'Myślę głośno i nieliniowo. Lokalny faster-whisper large-v3 transkrybuje polską mowę strumieniowo przez WebSocket (/v1/listen), a silnik Huginna łączy ją z pamięcią FTS5 i 40 długofalowymi Regionami, zanim cokolwiek trafi do agenta kodującego.',
        invariant: 'Własny głos zostaje w sieci domowej (CUDA float16 na Node304), a reguły voice-intake pilnują, żeby dygresje nie ginęły i żeby „no nie?” było potwierdzeniem, nie negacją.',
        proof: 'Huginn v2.2.0 · 2792+ notatek · 1362+ testów pytest · 11 narzędzi MCP'
      }
    },
    {
      en: {
        title: 'Paseo orchestrates coding agents under one shared Constitution',
        body: 'From my phone over Tailscale, Paseo drives Claude Code, Codex, OpenCode, and Antigravity inside isolated non-root lab containers. Every session loads xreal/CONSTITUTION.md so architecture, language, auth, and deploy rules never drift.',
        invariant: 'Main session stays responsive as conductor; heavy tasks run in parallel subagents and every change respects provider ToS boundaries tracked in Bifrost.',
        proof: 'paseo-huginn (:8449 tailnet) · 1 shared Constitution · 4 harnesses wired'
      },
      pl: {
        title: 'Paseo orkiestruje agentów kodujących pod jedną wspólną Konstytucją',
        body: 'Z telefonu przez Tailscale steruję w Paseo sesjami Claude Code, Codex, OpenCode i Antigravity w izolowanych kontenerach labu. Każda sesja startuje z xreal/CONSTITUTION.md, więc architektura, język, autoryzacja i wdrożenia nie rozjeżdżają się.',
        invariant: 'Główna sesja pozostaje responsywnym dyrygentem; ciężkie zadania idą do podagentów w tle, a każda delegacja szanuje granice regulaminów dostawców z Bifrosta.',
        proof: 'paseo-huginn (:8449 tailnet) · 1 wspólna Konstytucja · 4 narzędzia agentowe'
      }
    },
    {
      en: {
        title: 'Brokkr mints visual assets while Andvari audits every micro-dollar',
        body: 'When a project needs custom editorial visuals or app badges, Brokkr generates Nano Banana assets on Google Vertex AI into a shared ecosystem library. In parallel, Andvari reads agent stores read-only to track real token burn and quota windows.',
        invariant: 'Brokkr refuses any model call without an atomic BEGIN IMMEDIATE spend-cap reservation in integer grosze; Andvari stores zero prompt text.',
        proof: 'Brokkr (tests/test_caps.py) · Andvari (integer micro-USD *_uusd, zero prompts)'
      },
      pl: {
        title: 'Brokkr kuje grafiki, a Andvari pilnuje każdego mikrodolara',
        body: 'Gdy projekt potrzebuje spójnych grafik lub odznak, Brokkr generuje zasoby Nano Banana na Google Vertex AI do wspólnej biblioteki. Równolegle Andvari czyta logi agentów wyłącznie do odczytu i liczy realne zużycie tokenów i okien limitów.',
        invariant: 'Brokkr blokuje każde wywołanie modelu bez atomowej rezerwacji limitu w groszach (BEGIN IMMEDIATE); Andvari nie zapisuje ani znaku z treści promptów.',
        proof: 'Brokkr (tests/test_caps.py) · Andvari (mikrodolary *_uusd, zero promptów)'
      }
    },
    {
      en: {
        title: 'X1-255 runs tests, builds, and real Chromium screen checks locally',
        body: 'Heavy work leaves the lab container via tools/x1-run and self-hosted GitHub Actions runners on a Ryzen 7 255 mini PC (16 threads, 32 GB RAM). Unpushed working trees run full Playwright visual suites across phone, tablet, dark, and light modes.',
        invariant: 'No production secret or signing key ever enters X1-255, and external PRs on public repos automatically fall back to ubuntu-latest.',
        proof: 'Ulam CI: 12m 6s → 3m 26s · Screen check: 10m 38s → 2m 56s on X1-255'
      },
      pl: {
        title: 'X1-255 uruchamia lokalnie testy, buildy i zrzuty ekranów w Chromium',
        body: 'Ciężkie zadania wychodzą z kontenera labu przez tools/x1-run i lokalne runnery GitHub Actions na mini PC Ryzen 7 255 (16 wątków, 32 GB RAM). Jeszcze niewypchnięty kod przechodzi pełne testy Playwrighta na telefonie, tablecie, w jasnym i ciemnym motywie.',
        invariant: 'Żaden sekret produkcyjny ani klucz podpisu nie trafia na X1-255, a zewnętrzne PR-y w publicznych repozytoriach wracają automatycznie na ubuntu-latest.',
        proof: 'CI Ulama: 12m 6s → 3m 26s · Test ekranów: 10m 38s → 2m 56s na X1-255'
      }
    },
    {
      en: {
        title: 'Lab signs locally and uploads a SHA-256 verified AAB to Google Play',
        body: 'Once all five gates pass, release.sh signs the Android bundle inside the lab using keys kept outside git (~/.android-keys/), writes a release record, and publish.mjs uploads directly to Google Play Internal Testing via Developer API v3.',
        invariant: 'publish.mjs verifies the AAB SHA-256 against data/release/<code >.json and refuses any dirty tree, corpus build, or failed gate.',
        proof: 'Ulam 4.4.1 (build 56) & BlinkNeuron Varde (build 2) · automated Play upload'
      },
      pl: {
        title: 'Lab podpisuje paczkę lokalnie i wysyła zweryfikowany SHA-256 AAB do Google Play',
        body: 'Po przejściu wszystkich pięciu bramek release.sh podpisuje paczkę Androida w labie kluczami spoza gita (~/.android-keys/), zapisuje rekord wydania, a publish.mjs wysyła ją prosto na ścieżkę testów wewnętrznych Google Play przez API v3.',
        invariant: 'publish.mjs sprawdza sumę SHA-256 pliku AAB z data/release/<kod>.json i odrzuca brudne drzewo, build z korpusem albo niezaliczony test.',
        proof: 'Ulam 4.4.1 (build 56) i BlinkNeuron Varde (build 2) · automatyczny upload Play'
      }
    }
  ];

  const pipeTabs = Array.from(document.querySelectorAll('.pipe-node'));
  const pipeDetail = document.getElementById('pipe-detail');
  const pipeTitle = document.getElementById('pipe-title');
  const pipeBody = document.getElementById('pipe-body');
  const pipeInvariant = document.getElementById('pipe-invariant');
  const pipeProof = document.getElementById('pipe-proof');
  let currentStage = 0;

  let lastPipeWidth = 0;

  function syncPipelineMinHeight() {
    if (!pipeDetail || !pipeTitle) return;
    const saved = PIPELINE_STAGES[currentStage][activeLanguage];
    pipeDetail.style.minHeight = '';
    let maxH = 0;
    for (let i = 0; i < PIPELINE_STAGES.length; i += 1) {
      const d = PIPELINE_STAGES[i][activeLanguage];
      pipeTitle.textContent = d.title;
      pipeBody.textContent = d.body;
      pipeInvariant.textContent = d.invariant;
      pipeProof.textContent = d.proof;
      const h = Math.ceil(pipeDetail.getBoundingClientRect().height);
      if (h > maxH) maxH = h;
    }
    pipeTitle.textContent = saved.title;
    pipeBody.textContent = saved.body;
    pipeInvariant.textContent = saved.invariant;
    pipeProof.textContent = saved.proof;
    if (maxH > 0) pipeDetail.style.minHeight = `${maxH}px`;
  }

  if (pipeDetail && 'ResizeObserver' in window) {
    new ResizeObserver(() => {
      const w = Math.round(pipeDetail.getBoundingClientRect().width);
      if (w > 0 && w !== lastPipeWidth) {
        lastPipeWidth = w;
        syncPipelineMinHeight();
      }
    }).observe(pipeDetail);
  }

  function renderPipelineStage(idx, animate) {
    if (!pipeTabs.length || !pipeTitle) return;
    currentStage = idx;
    const data = PIPELINE_STAGES[idx][activeLanguage];

    const apply = () => {
      pipeTabs.forEach((tab, i) => {
        tab.setAttribute('aria-selected', String(i === idx));
      });
      if (pipeDetail) pipeDetail.setAttribute('aria-labelledby', `pipe-tab-${idx}`);
      pipeTitle.textContent = data.title;
      pipeBody.textContent = data.body;
      pipeInvariant.textContent = data.invariant;
      pipeProof.textContent = data.proof;
    };

    if (animate) withTransition(apply);
    else apply();
  }

  pipeTabs.forEach((tab, idx) => {
    tab.addEventListener('click', () => renderPipelineStage(idx, true));
    tab.addEventListener('keydown', (ev) => {
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') {
        ev.preventDefault();
        const next = (idx + 1) % pipeTabs.length;
        pipeTabs[next].focus();
        renderPipelineStage(next, true);
      } else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') {
        ev.preventDefault();
        const prev = (idx - 1 + pipeTabs.length) % pipeTabs.length;
        pipeTabs[prev].focus();
        renderPipelineStage(prev, true);
      }
    });
  });

  /* ── 7. workshop project filter ──────────────────────────────────────── */

  const filterButtons = Array.from(document.querySelectorAll('.filter-btn'));
  const projectCards = Array.from(document.querySelectorAll('#project-grid .card'));

  filterButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const chosen = btn.dataset.filter;
      withTransition(() => {
        filterButtons.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        projectCards.forEach((card) => {
          const tags = (card.dataset.tags || '').split(/\s+/);
          const show = chosen === 'all' || tags.includes(chosen);
          if (show) card.removeAttribute('hidden');
          else card.setAttribute('hidden', '');
        });
      });
    });
  });

  /* ── 8. Gallup CliftonStrengths person + 4-domain interactive filter ─── */

  const personButtons = Array.from(document.querySelectorAll('.person-btn'));
  const domainButtons = Array.from(document.querySelectorAll('.dom-btn'));
  const talentCards = Array.from(document.querySelectorAll('#talent-grid .talent-card'));
  let activePerson = personButtons.length ? (personButtons.find((b) => b.getAttribute('aria-pressed') === 'true')?.dataset.person || 'krzysztof') : 'all';
  let activeDomain = 'all';

  function applyTalentFilters(animate) {
    if (!talentCards.length) return;
    const run = () => {
      personButtons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.person === activePerson)));
      domainButtons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.domain === activeDomain)));
      talentCards.forEach((card) => {
        const personMatch = activePerson === 'all' || !card.dataset.person || card.dataset.person === activePerson;
        if (personMatch) card.removeAttribute('hidden');
        else card.setAttribute('hidden', '');

        if (activeDomain === 'all') {
          card.classList.remove('is-dimmed', 'is-focused');
        } else if (card.dataset.domain === activeDomain) {
          card.classList.remove('is-dimmed');
          card.classList.add('is-focused');
        } else {
          card.classList.add('is-dimmed');
          card.classList.remove('is-focused');
        }
      });
    };
    if (animate) withTransition(run);
    else run();
  }

  personButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      activePerson = btn.dataset.person || 'all';
      applyTalentFilters(true);
    });
  });

  domainButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeDomain = btn.dataset.domain || 'all';
      applyTalentFilters(false);
    });
  });

  applyTalentFilters(false);

  /* ── bootstrap ───────────────────────────────────────────────────────── */

  if (languageButtons.length) {
    applyLanguage(readStored(LANG_KEY, ['en', 'pl']) || 'en');
  } else {
    paintTheme();
  }
  syncSpiralLoop();
  drawSpiral();
})();
