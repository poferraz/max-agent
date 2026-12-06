import { pinProgress } from './scroll-math.js';

const subscribers = new Set();
let rafId = 0;
let lastNow = 0;

export function isReducedMotion() {
  return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
}

export function onFrame(fn) {
  subscribers.add(fn);
  return () => subscribers.delete(fn);
}

/** Calls fn(matches) now and whenever the media query flips. */
export function watchQuery(query, fn) {
  if (!window.matchMedia) {
    fn(false);
    return () => {};
  }
  const mq = window.matchMedia(query);
  const handler = () => fn(mq.matches);
  mq.addEventListener?.('change', handler);
  handler();
  return () => mq.removeEventListener?.('change', handler);
}

export function scrollToTarget(hashOrY) {
  const reduced = isReducedMotion();
  if (typeof hashOrY === 'number') {
    window.scrollTo({ top: hashOrY, behavior: reduced ? 'auto' : 'smooth' });
    return;
  }
  const target = typeof hashOrY === 'string' && hashOrY.startsWith('#') ? document.querySelector(hashOrY) : null;
  if (!target) return;
  target.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
}

export function startScroll() {
  if (rafId) return () => {};
  let running = true;
  lastNow = performance.now();

  const onDocClick = (e) => {
    const link = e.target.closest?.('a[href^="#"]');
    if (!link) return;
    const hash = link.getAttribute('href');
    if (!hash || hash === '#') return;
    const dest = document.querySelector(hash);
    if (!dest) return;
    e.preventDefault();
    history.pushState(null, '', hash);
    const header = document.querySelector('.site-header');
    const offset = header ? header.getBoundingClientRect().height : 0;
    scrollToTarget(Math.max(0, dest.getBoundingClientRect().top + window.scrollY - offset));
    if (link.classList.contains('skip-link')) {
      if (!dest.hasAttribute('tabindex')) dest.setAttribute('tabindex', '-1');
      dest.focus({ preventScroll: true });
    }
  };
  document.addEventListener('click', onDocClick);

  const loop = (now) => {
    if (!running || document.hidden) {
      rafId = 0;
      return;
    }
    const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
    lastNow = now;
    subscribers.forEach((fn) => fn(now, dt));
    rafId = requestAnimationFrame(loop);
  };

  const onVisibility = () => {
    if (document.hidden) {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
    } else if (running && !rafId) {
      lastNow = performance.now();
      rafId = requestAnimationFrame(loop);
    }
  };
  document.addEventListener('visibilitychange', onVisibility);

  if (!document.hidden) {
    rafId = requestAnimationFrame(loop);
  }

  return () => {
    running = false;
    cancelAnimationFrame(rafId);
    rafId = 0;
    document.removeEventListener('click', onDocClick);
    document.removeEventListener('visibilitychange', onVisibility);
  };
}

export function drive(section, render, { smooth = true } = {}) {
  if (!section) return () => {};
  let current = -1;
  let lastRendered = -1;

  const tick = (_now, dt) => {
    const { p: target, rect, vh } = pinProgress(section);
    const active = rect.bottom >= -vh * 0.2 && rect.top <= vh * 1.2;

    if (current < 0 || !smooth || isReducedMotion()) {
      current = target;
    } else {
      // Adaptive exponential follow: small wheel ticks glide, large jumps
      // (PageDown, anchor links) catch up fast without a visible snap.
      const gap = Math.abs(target - current);
      const rate = 11 + 34 * Math.min(1, gap / 0.2);
      current += (target - current) * (1 - Math.exp(-rate * dt));
      if (Math.abs(target - current) < 0.0004) current = target;
    }

    if (!active && lastRendered >= 0 && Math.abs(current - lastRendered) < 0.0001) return;
    if (lastRendered >= 0 && Math.abs(current - lastRendered) < 0.00005) return;

    lastRendered = current;
    render(current, rect, vh);
  };

  tick(performance.now(), 0.016);
  return onFrame(tick);
}

export function watchReveals(root = document) {
  const SELECTOR = '[data-reveal]:not(.is-in), .section-rule:not(.is-in)';
  const targets = () => Array.from(root.querySelectorAll(SELECTOR));

  if (isReducedMotion() || !('IntersectionObserver' in window)) {
    targets().forEach((el) => el.classList.add('is-in'));
    return () => {};
  }

  const io = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        e.target.classList.add('is-in');
        io.unobserve(e.target);
      }
    },
    { rootMargin: '0px 0px 4% 0px', threshold: 0.01 }
  );

  targets().forEach((el) => io.observe(el));

  // Safety sweep so scrolled/above-fold elements never stay invisible under fast jumps
  const onScrollSweep = () => {
    const vh = window.innerHeight || 900;
    targets().forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.top < vh * 1.02) {
        el.classList.add('is-in');
        io.unobserve(el);
      }
    });
  };
  window.addEventListener('scroll', onScrollSweep, { passive: true });
  const safetyTimer = setTimeout(onScrollSweep, 320);

  return () => {
    clearTimeout(safetyTimer);
    window.removeEventListener('scroll', onScrollSweep);
    io.disconnect();
  };
}

/** ResizeObserver whose callback runs once on the next frame (no RO loop, coalesced bursts). */
export function observeResize(target, fn) {
  let raf = 0;
  const ro = new ResizeObserver(() => {
    if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      fn();
    });
  });
  ro.observe(target);
  return () => {
    cancelAnimationFrame(raf);
    ro.disconnect();
  };
}

export function fitText(el) {
  if (!el || !el.parentElement) return () => {};
  const parent = el.parentElement;
  const PROBE = 100;
  const fit = () => {
    el.style.fontSize = `${PROBE}px`;
    const cs = getComputedStyle(parent);
    const available = parent.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const natural = el.offsetWidth;
    if (natural > 0 && available > 0) {
      el.style.fontSize = `${Math.max(36, (PROBE * available) / natural).toFixed(2)}px`;
    }
  };
  fit();
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(fit);
  }
  return observeResize(parent, fit);
}
