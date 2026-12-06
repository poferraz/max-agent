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
    scrollToTarget(dest.offsetTop);
  };
  document.addEventListener('click', onDocClick);

  const loop = (now) => {
    const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
    lastNow = now;
    subscribers.forEach((fn) => fn(now, dt));
    rafId = requestAnimationFrame(loop);
  };
  rafId = requestAnimationFrame(loop);

  return () => {
    cancelAnimationFrame(rafId);
    rafId = 0;
    document.removeEventListener('click', onDocClick);
  };
}

export function drive(section, render, { smooth = true } = {}) {
  if (!section) return () => {};
  let current = -1;
  let lastRendered = -1;

  const tick = (_now, dt) => {
    const { p: target, rect, vh } = pinProgress(section);
    const active = rect.bottom >= -vh * 0.2 && rect.top <= vh * 1.2;

    if (current < 0) {
      current = target;
    } else if (!smooth || isReducedMotion() || Math.abs(target - current) > 0.22) {
      current = target;
    } else {
      const alpha = 1 - Math.exp(-12 * dt);
      current += (target - current) * alpha;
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
  const targets = () => Array.from(root.querySelectorAll('[data-reveal]:not(.is-in)'));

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
    { rootMargin: '0px 0px -8% 0px', threshold: 0.01 }
  );

  const observeNew = () => targets().forEach((el) => io.observe(el));
  observeNew();

  const mo = new MutationObserver(observeNew);
  mo.observe(root === document ? document.body : root, { childList: true, subtree: true });

  // Safety sweep so scrolled/above-fold elements never stay invisible under fast jumps
  const onScrollSweep = () => {
    const vh = window.innerHeight || 900;
    targets().forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.top < vh * 0.96) {
        el.classList.add('is-in');
        io.unobserve(el);
      }
    });
  };
  window.addEventListener('scroll', onScrollSweep, { passive: true });
  const safetyTimer = setTimeout(onScrollSweep, 450);

  return () => {
    clearTimeout(safetyTimer);
    window.removeEventListener('scroll', onScrollSweep);
    mo.disconnect();
    io.disconnect();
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
  const ro = new ResizeObserver(fit);
  ro.observe(parent);
  return () => ro.disconnect();
}
