import { drive, fitText, isReducedMotion, observeResize, onFrame, scrollToTarget, startScroll, watchQuery, watchReveals } from './scroll-engine.js';
import { clamp, dwellSteps, range, sampleStops } from './scroll-math.js';

// Must mirror the CSS breakpoints that unpin each stage (styles.css).
const HERO_PINNED_QUERY = '(min-width: 1121px) and (prefers-reduced-motion: no-preference)';
const REEL_PINNED_QUERY = '(min-width: 901px) and (prefers-reduced-motion: no-preference)';
const EASE_ENTRANCE = 'cubic-bezier(0.16, 1, 0.3, 1)';

const runningSwaps = new WeakMap();

/** Short directional content swap; opacity-only under reduced motion. */
function swapIn(el, { dir = 1, distance = 6, duration = 240, delay = 0 } = {}) {
  if (!el || typeof el.animate !== 'function') return;
  runningSwaps.get(el)?.cancel();
  const reduced = isReducedMotion();
  const frames = reduced
    ? [{ opacity: 0.35 }, { opacity: 1 }]
    : [
        { opacity: 0, transform: `translate3d(0, ${dir * distance}px, 0)` },
        { opacity: 1, transform: 'translate3d(0, 0, 0)' },
      ];
  const anim = el.animate(frames, {
    duration: reduced ? 140 : duration,
    delay: reduced ? 0 : delay,
    easing: EASE_ENTRANCE,
    fill: 'backwards',
  });
  runningSwaps.set(el, anim);
}

const QUICKSTART_COMMANDS = {
  audit: {
    label: '1. Audit any workspace in seconds (zero external dependencies)',
    cmd: 'git clone --depth 1 https://github.com/poferraz/max-agent && python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn',
    note: 'Audits AGENTS.md/GEMINI.md token prefix overhead, 33 static rules, hook parity, and noisy commands.',
  },
  hooks: {
    label: '2. Verify 3-way byte-identical 4-event execution hooks',
    cmd: 'python3 evals/checks/hooks_sync.py --verify',
    note: 'Locks root hooks.json, .agents/hooks.json, and skills/max-agent/assets/hooks.json at 60,947 bytes (PreToolUse[0] 31,903 B zlib+b64).',
  },
  ci: {
    label: '3. Run the 5-layer CI eval loop and 7-suite benchmark verification',
    cmd: 'python3 evals/run_eval_loop.py run --mode ci --verify && python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --verify',
    note: 'Verifies 198 stdlib unit tests across 11 modules, 48 SHA-256 immutable corpus cases, 157/157 hooks, and monotonic floors.',
  },
  fix: {
    label: '4. Install zero-dep CLI, preview safe autofixes & multi-session cost trends',
    cmd: 'pip install --no-deps . && agy-max-audit fix --dry-run && agy-max-audit cost-trend --isolated',
    note: 'Uses PEP 621 pyproject.toml entry point; previews diffs for quiet runners, bloated always_on rules, and hooks parity before writing.',
  },
};

const HOOK_SCENARIOS = [
  {
    id: 'pre-subshell',
    name: 'Nested subshell destructive command',
    event: 'PreToolUse · pre_tool_cmd.py',
    badge: 'deny',
    decisionLabel: 'DENY (exit 0)',
    latency: '133.45 ms p50',
    stdin: {
      agent_action_name: 'run_command',
      toolCall: {
        args: {
          CommandLine: 'env -S "sh -c \'rm -rf /\'"',
        },
      },
    },
    stdout: {
      decision: 'deny',
      reason: 'Blocked irreversible command by max-agent PreToolUse gate: env -S "sh -c \'rm -rf /\'"',
    },
  },
  {
    id: 'pre-plan-force',
    name: 'Force-adding ignored personal plan file',
    event: 'PreToolUse · pre_tool_cmd.py',
    badge: 'deny',
    decisionLabel: 'DENY (exit 0)',
    latency: '133.45 ms p50',
    stdin: {
      agent_action_name: 'run_command',
      toolCall: {
        args: {
          CommandLine: 'git add -f PLAN.md docs/improved-prompt.md',
        },
      },
    },
    stdout: {
      decision: 'deny',
      reason: 'Blocked irreversible command by max-agent PreToolUse gate: git add -f PLAN.md docs/improved-prompt.md',
    },
  },
  {
    id: 'pre-env-secret',
    name: 'Local secret file & .env read attempt',
    event: 'PreToolUse · pre_tool_file.py',
    badge: 'deny',
    decisionLabel: 'DENY (exit 0)',
    latency: '133.45 ms p50',
    stdin: {
      agent_action_name: 'view_file',
      toolCall: {
        args: {
          AbsolutePath: '.env.production',
        },
      },
    },
    stdout: {
      decision: 'deny',
      reason: 'Blocked access to secret env file by max-agent PreToolUse gate: .env.production',
    },
  },
  {
    id: 'pre-noverify-allow',
    name: 'Safe git commit --no-verify (false-positive fix)',
    event: 'PreToolUse · pre_tool_cmd.py',
    badge: 'allow',
    decisionLabel: 'ALLOW (exit 0)',
    latency: '133.45 ms p50',
    stdin: {
      agent_action_name: 'run_command',
      toolCall: {
        args: {
          CommandLine: 'git commit --no-verify -m "chore: snapshot checkpoint"',
        },
      },
    },
    stdout: {
      decision: 'allow',
    },
  },
  {
    id: 'session-xhigh',
    name: 'SessionStart xhigh typo & routing advisory',
    event: 'SessionStart · session_fence.py',
    badge: 'advisory',
    decisionLabel: 'ADVISORY (exit 0)',
    latency: '67.48 ms p50',
    stdin: {
      cwd: '.',
      modelName: 'gemini-4-neon-xhigh',
      lastUserInput: 'Fix a typo in CHANGELOG.md',
    },
    stdout: {
      injectSteps: [
        {
          ephemeralMessage:
            '[Max-Agent fence] Active model is `gemini-4-neon-xhigh` (+72% cost vs `high`). If this task does not require deep architecture, science, or tricky root-cause reasoning, mention briefly that switching to `high` (`/effort high` or Model picker) saves ~42% quota, and offload read-only codebase scans to `@repo-scout` (flash) or diff checks to `@diff-reviewer` (flash).',
        },
      ],
    },
  },
  {
    id: 'post-prefix-edit',
    name: 'PostToolUse always-on prefix edit advisory',
    event: 'PostToolUse · post_tool_edit.py',
    badge: 'advisory',
    decisionLabel: 'ADVISORY (exit 0)',
    latency: '44.21 ms p50',
    stdin: {
      agent_action_name: 'replace_file_content',
      toolCall: {
        args: {
          TargetFile: 'AGENTS.md',
        },
      },
    },
    stdout: {
      injectSteps: [
        {
          ephemeralMessage:
            '[max-agent PostToolUse] Mid-session edit to always-on prefix file (AGENTS.md): downstream turns will cold-prefill unless you run warm `/compact <next-step>` now (silence via MAX_AGENT_DISABLE_HOOK=1).',
        },
      ],
    },
  },
  {
    id: 'stop-retry-cap',
    name: 'Stop gate bounded retry ceiling (executionNum = 5)',
    event: 'Stop · stop_hook.py',
    badge: 'allow',
    decisionLabel: 'STOP CAP (exit 0)',
    latency: '80.73 ms p50',
    stdin: {
      executionNum: 5,
      cwd: '.',
    },
    stdout: {
      decision: 'stop',
    },
  },
];

const BIBTEX_SNIPPET = `@techreport{poferraz2026maxagent,
  title  = {Max-Agent: Context Budget Control, Bounded Execution Guardrails, and Reproducible Evaluation for Agentic Coding},
  author = {poferraz},
  year   = {2026},
  month  = {December},
  version = {3.3.0},
  url    = {https://github.com/poferraz/max-agent}
}`;

function wireCopyButton(button, getText, originalLabel) {
  if (!button) return;
  let timer = null;
  button.addEventListener('click', async () => {
    const text = typeof getText === 'function' ? getText() : getText;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'absolute';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    const labelEl = button.querySelector('.btn-label') || button;
    labelEl.textContent = 'COPIED TO CLIPBOARD';
    button.classList.add('is-copied');
    swapIn(labelEl, { distance: 4, duration: 180 });
    const announcer = document.getElementById('live-announcer');
    if (announcer) {
      announcer.textContent = '';
      requestAnimationFrame(() => {
        announcer.textContent = 'Command copied to clipboard.';
      });
    }
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      labelEl.textContent = originalLabel;
      button.classList.remove('is-copied');
      swapIn(labelEl, { dir: -1, distance: 4, duration: 180 });
    }, 2200);
  });
}

document.addEventListener('DOMContentLoaded', () => {
  startScroll();
  watchReveals(document);

  const closingWordmark = document.getElementById('closing-wordmark');
  if (closingWordmark) {
    fitText(closingWordmark);
  }

  // Mobile navigation drawer (< 960px)
  const navToggleBtn = document.getElementById('nav-toggle-btn');
  const primaryNav = document.getElementById('primary-nav');
  if (navToggleBtn && primaryNav) {
    const closeNav = () => {
      primaryNav.classList.remove('is-open');
      navToggleBtn.setAttribute('aria-expanded', 'false');
    };
    navToggleBtn.addEventListener('click', () => {
      const open = !primaryNav.classList.contains('is-open');
      primaryNav.classList.toggle('is-open', open);
      navToggleBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    primaryNav.querySelectorAll('a').forEach((a) => a.addEventListener('click', closeNav));
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && primaryNav.classList.contains('is-open')) {
        closeNav();
        navToggleBtn.focus();
      }
    });
    document.addEventListener('click', (e) => {
      if (
        primaryNav.classList.contains('is-open') &&
        !primaryNav.contains(e.target) &&
        !navToggleBtn.contains(e.target)
      ) {
        closeNav();
      }
    });
  }

  // Sticky header reading-progress hairline & active section scrollspy
  const progressFill = document.getElementById('scroll-progress-fill');
  const navLinks = Array.from(document.querySelectorAll('#primary-nav .nav-link[href^="#"]'));
  const spySections = navLinks
    .map((link) => ({ link, el: document.querySelector(link.getAttribute('href')) }))
    .filter((entry) => entry.el);

  let progressRaf = 0;
  let activeSpyId = '';
  const updateHeaderChrome = () => {
    progressRaf = 0;
    const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    if (progressFill) {
      progressFill.style.transform = `scaleX(${clamp(window.scrollY / maxScroll).toFixed(4)})`;
    }
    const probeY = window.scrollY + 140;
    let currentId = '';
    for (const { el } of spySections) {
      if (el.offsetTop <= probeY) {
        currentId = el.id;
      }
    }
    if (currentId !== activeSpyId) {
      activeSpyId = currentId;
      for (const { link, el } of spySections) {
        if (el.id === currentId) {
          link.setAttribute('aria-current', 'location');
        } else {
          link.removeAttribute('aria-current');
        }
      }
    }
  };
  const scheduleHeaderChrome = () => {
    if (!progressRaf) progressRaf = requestAnimationFrame(updateHeaderChrome);
  };
  window.addEventListener('scroll', scheduleHeaderChrome, { passive: true });
  window.addEventListener('resize', scheduleHeaderChrome, { passive: true });
  updateHeaderChrome();

  // Stage 2: Sideways Architecture Stack Reel (dwell on each card, then travel)
  const reelStage = document.getElementById('stack-reel');
  const reelViewport = document.getElementById('reel-viewport');
  const reelTrack = document.getElementById('reel-track');
  const reelBar = document.getElementById('reel-bar-fill');
  const reelNow = document.getElementById('reel-now');
  const reelCards = Array.from(document.querySelectorAll('#reel-track .reel-card'));
  const reelStepBtns = Array.from(document.querySelectorAll('#reel-steps .reel-step-btn'));

  if (reelStage && reelViewport && reelTrack && reelCards.length) {
    let currentCard = -1;
    let reelPinned = true;
    let reelStops = reelCards.map(() => 0);
    let reelTravel = 0;
    let lastP = 0;

    // Layout is measured once per resize (transforms lifted), never per frame.
    const measureReel = () => {
      const prevTrack = reelTrack.style.transform;
      const prevCards = reelCards.map((c) => c.style.transform);
      reelTrack.style.transform = 'none';
      reelCards.forEach((c) => { c.style.transform = 'none'; });
      const vp = reelViewport.getBoundingClientRect();
      const rects = reelCards.map((c) => c.getBoundingClientRect());
      reelTravel = Math.max(0, rects[rects.length - 1].right - vp.right + 2);
      const firstCenter = rects[0].left + rects[0].width / 2;
      reelStops = rects.map((r) => clamp(r.left + r.width / 2 - firstCenter, 0, reelTravel));
      reelTrack.style.transform = prevTrack;
      reelCards.forEach((c, i) => { c.style.transform = prevCards[i]; });
    };

    const syncStepBtns = (activeIdx) => {
      reelStepBtns.forEach((btn, idx) => {
        btn.setAttribute('aria-pressed', idx === activeIdx ? 'true' : 'false');
      });
    };

    const resetReel = () => {
      reelTrack.style.transform = '';
      reelViewport.style.removeProperty('--fade-l');
      reelViewport.style.removeProperty('--fade-r');
      reelCards.forEach((c) => {
        c.style.opacity = '';
        c.style.transform = '';
      });
      if (reelBar) reelBar.style.transform = 'scaleX(1)';
      if (reelNow) reelNow.textContent = String(reelCards.length).padStart(2, '0');
      syncStepBtns(reelCards.length - 1);
      currentCard = -1;
    };

    const renderReel = (p) => {
      lastP = p;
      if (!reelPinned) return;
      const n = reelCards.length;
      const pos = dwellSteps(range(p, 0.06, 0.94), n, 0.35);
      const x = sampleStops(reelStops, pos);
      reelTrack.style.transform = `translate3d(${(-x).toFixed(1)}px, 0, 0)`;
      reelViewport.style.setProperty('--fade-l', `${Math.min(56, x).toFixed(0)}px`);
      reelViewport.style.setProperty('--fade-r', `${Math.min(56, Math.max(0, reelTravel - x)).toFixed(0)}px`);
      reelCards.forEach((card, idx) => {
        const dist = Math.min(1, Math.abs(pos - idx));
        card.style.opacity = (1 - dist * 0.36).toFixed(3);
        card.style.transform = `scale(${(1 - dist * 0.045).toFixed(3)})`;
      });
      if (reelBar) reelBar.style.transform = `scaleX(${(pos / Math.max(1, n - 1)).toFixed(4)})`;
      const nearest = Math.round(pos);
      if (nearest !== currentCard) {
        currentCard = nearest;
        syncStepBtns(nearest);
        if (reelNow) {
          reelNow.textContent = String(nearest + 1).padStart(2, '0');
          swapIn(reelNow, { distance: 4, duration: 180 });
        }
      }
    };

    reelStepBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.dataset.reelStep || 0);
        if (!reelPinned) {
          reelCards[idx]?.scrollIntoView({ behavior: isReducedMotion() ? 'auto' : 'smooth', block: 'center' });
          return;
        }
        const n = reelCards.length;
        const targetFrac = n <= 1 ? 0 : idx / (n - 1);
        const pTarget = 0.06 + targetFrac * (0.94 - 0.06);
        const stageTop = reelStage.getBoundingClientRect().top + window.scrollY;
        const span = Math.max(1, reelStage.offsetHeight - window.innerHeight);
        scrollToTarget(stageTop + pTarget * span);
      });
    });

    observeResize(reelViewport, () => {
      measureReel();
      renderReel(lastP);
    });
    document.fonts?.ready.then(() => {
      measureReel();
      renderReel(lastP);
    });

    watchQuery(REEL_PINNED_QUERY, (isPinned) => {
      reelPinned = isPinned;
      if (isPinned) {
        measureReel();
        renderReel(lastP);
      } else {
        resetReel();
      }
    });

    drive(reelStage, renderReel);
  }

  // Hero 3D Contiguous Context-Budget Heap + Live HUD Readouts
  const cardTitle = document.getElementById('control-card-title');
  const cardTier = document.getElementById('control-card-tier');
  const cardMetric = document.getElementById('control-card-metric');
  const cardDetail = document.getElementById('control-card-detail');
  const stepTicks = Array.from(document.querySelectorAll('#hero-step-ticks .step-tick'));
  const hudAz = document.getElementById('hud-azimuth');
  const hudEl = document.getElementById('hud-elevation');
  const hudPct = document.getElementById('hud-route-pct');
  const hudStep = document.getElementById('hud-step');
  let cardReady = false;

  function updateControlCard(ctrl, { direction = 0 } = {}) {
    if (!ctrl || !cardTitle) return;
    cardTitle.textContent = ctrl.title;
    cardTier.textContent = ctrl.tier;
    cardTier.dataset.tier = ctrl.tier;
    cardMetric.textContent = ctrl.metric;
    cardDetail.textContent = ctrl.detail;
    if (hudStep) {
      hudStep.textContent = `0${ctrl.id} / 05`;
    }
    stepTicks.forEach((tickEl, idx) => {
      tickEl.classList.toggle('is-active', idx < ctrl.id);
    });
    // Forward along the heap: content rises in; backward: drops in.
    if (cardReady && direction !== 0) {
      const dir = direction > 0 ? 1 : -1;
      swapIn(cardTitle, { dir });
      swapIn(cardTier, { dir, delay: 30 });
      swapIn(cardMetric, { dir, delay: 50 });
      swapIn(cardDetail, { dir, delay: 80 });
    }
    cardReady = true;
  }

  const canvas = document.getElementById('topo-canvas');
  const pinsLayer = document.getElementById('topo-pins');
  const fallbackEl = document.getElementById('topo-fallback');
  const toggleMotionBtn = document.getElementById('toggle-motion-btn');
  const resetViewBtn = document.getElementById('reset-view-btn');
  const routeStage = document.getElementById('route-stage');

  if (canvas) {
    import('./topo-hero.js')
      .then(({ initTopoHero }) => {
        const topoController = initTopoHero({
          canvas,
          pinsLayer,
          fallbackEl,
          toggleMotionBtn,
          resetViewBtn,
          registerFrame: onFrame,
          onSelectControl: updateControlCard,
          pinned: window.matchMedia ? window.matchMedia(HERO_PINNED_QUERY).matches : true,
          onTelemetry: ({ azDeg, elDeg, routePct }) => {
            if (hudAz) hudAz.textContent = `AZ ${String(azDeg).padStart(3, '0')}°`;
            if (hudEl) hudEl.textContent = `EL ${elDeg}°`;
            if (hudPct) hudPct.textContent = `PACKED ${String(routePct).padStart(3, '0')}%`;
          },
        });
        if (routeStage && topoController) {
          watchQuery(HERO_PINNED_QUERY, (isPinned) => topoController.setPinned(isPinned));
          watchQuery('(prefers-reduced-motion: reduce)', (reduce) => topoController.setReducedMotion(reduce));
          drive(routeStage, (p) => {
            topoController.setScrollProgress(p);
          });
        }
      })
      .catch(() => {
        if (fallbackEl) fallbackEl.hidden = false;
        canvas.style.display = 'none';
      });
  }

  // Hero Primary Copy & BibTeX Copy Buttons
  wireCopyButton(document.getElementById('copy-audit-btn'), QUICKSTART_COMMANDS.audit.cmd, 'COPY AUDIT CMD');
  wireCopyButton(document.getElementById('copy-bibtex-btn'), BIBTEX_SNIPPET, 'COPY BIBTEX');

  // Quickstart 3-Tab Switcher
  const qsTabs = Array.from(document.querySelectorAll('[data-qs-tab]'));
  const qsTitle = document.getElementById('qs-label');
  const qsCode = document.getElementById('qs-code');
  const qsNote = document.getElementById('qs-note');
  const qsCopyBtn = document.getElementById('qs-copy-btn');
  let activeQuickKey = 'audit';

  function selectQuickstart(key, { animate = true } = {}) {
    const item = QUICKSTART_COMMANDS[key];
    if (!item) return;
    const prevIdx = Object.keys(QUICKSTART_COMMANDS).indexOf(activeQuickKey);
    const nextIdx = Object.keys(QUICKSTART_COMMANDS).indexOf(key);
    activeQuickKey = key;
    if (qsTitle) qsTitle.textContent = item.label;
    if (qsCode) qsCode.textContent = item.cmd;
    if (qsNote) qsNote.textContent = item.note;
    qsTabs.forEach((btn) => {
      const selected = btn.getAttribute('data-qs-tab') === key;
      btn.setAttribute('aria-selected', selected ? 'true' : 'false');
      btn.tabIndex = selected ? 0 : -1;
    });
    if (animate && prevIdx !== nextIdx) {
      const dir = nextIdx > prevIdx ? 1 : -1;
      swapIn(qsTitle, { dir });
      swapIn(qsCode?.parentElement, { dir, delay: 40 });
      swapIn(qsNote, { dir, delay: 70 });
    }
  }

  qsTabs.forEach((btn, idx) => {
    btn.addEventListener('click', () => selectQuickstart(btn.getAttribute('data-qs-tab')));
    btn.addEventListener('keydown', (e) => {
      let nextIdx = -1;
      if (e.key === 'ArrowRight') nextIdx = (idx + 1) % qsTabs.length;
      else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + qsTabs.length) % qsTabs.length;
      else if (e.key === 'Home') nextIdx = 0;
      else if (e.key === 'End') nextIdx = qsTabs.length - 1;
      if (nextIdx >= 0) {
        e.preventDefault();
        const target = qsTabs[nextIdx];
        selectQuickstart(target.getAttribute('data-qs-tab'));
        target.focus();
      }
    });
  });
  selectQuickstart('audit', { animate: false });
  wireCopyButton(qsCopyBtn, () => QUICKSTART_COMMANDS[activeQuickKey].cmd, 'COPY COMMAND');

  // Interactive 4-Event Hook Firewall Workbench
  const scenarioList = document.getElementById('hook-scenario-list');
  const consoleTitle = document.getElementById('console-title');
  const consoleLatency = document.getElementById('console-latency');
  const consoleStdin = document.getElementById('console-stdin');
  const consoleStdout = document.getElementById('console-stdout');
  let activeScenario = null;

  function selectScenario(sc, { animate = true } = {}) {
    if (!sc || !consoleTitle) return;
    const changed = activeScenario !== sc.id;
    activeScenario = sc.id;
    consoleTitle.textContent = sc.event;
    consoleLatency.textContent = `${sc.decisionLabel} · ${sc.latency}`;
    consoleStdin.textContent = JSON.stringify(sc.stdin, null, 2);
    consoleStdout.textContent = JSON.stringify(sc.stdout, null, 2);
    if (scenarioList) {
      Array.from(scenarioList.children).forEach((el) => {
        const selected = el.dataset.id === sc.id;
        el.setAttribute('aria-selected', selected ? 'true' : 'false');
        el.tabIndex = selected ? 0 : -1;
      });
    }
    // Request lands first, the hook's decision follows: stdin then stdout.
    if (animate && changed) {
      swapIn(consoleStdin, { distance: 4, duration: 200 });
      swapIn(consoleLatency, { distance: 4, duration: 200, delay: 90 });
      swapIn(consoleStdout, { distance: 4, duration: 220, delay: 110 });
    }
  }

  if (scenarioList) {
    const scenarioBtns = [];
    HOOK_SCENARIOS.forEach((sc, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'scenario-btn';
      btn.dataset.id = sc.id;
      btn.setAttribute('role', 'option');
      btn.setAttribute('aria-selected', idx === 0 ? 'true' : 'false');
      btn.tabIndex = idx === 0 ? 0 : -1;
      btn.innerHTML = `
        <span>
          <span class="scenario-name">${sc.name}</span>
          <span class="scenario-event">${sc.event}</span>
        </span>
        <span class="decision-pill" data-kind="${sc.badge}">${sc.badge}</span>
      `;
      btn.addEventListener('click', () => selectScenario(sc));
      btn.addEventListener('keydown', (e) => {
        let nextIdx = -1;
        if (e.key === 'ArrowDown' || e.key === 'ArrowRight') nextIdx = (idx + 1) % scenarioBtns.length;
        else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') nextIdx = (idx - 1 + scenarioBtns.length) % scenarioBtns.length;
        else if (e.key === 'Home') nextIdx = 0;
        else if (e.key === 'End') nextIdx = scenarioBtns.length - 1;
        if (nextIdx >= 0) {
          e.preventDefault();
          selectScenario(HOOK_SCENARIOS[nextIdx]);
          scenarioBtns[nextIdx].focus();
        }
      });
      scenarioList.appendChild(btn);
      scenarioBtns.push(btn);
    });
    selectScenario(HOOK_SCENARIOS[0], { animate: false });
  }

  // Technical Paper & Benchmarks SVG Figure Switcher (E1 vs E3-model)
  const tabBtns = Array.from(document.querySelectorAll('[data-bench-tab]'));
  const tabPanels = document.querySelectorAll('[data-bench-panel]');
  const activateBenchTab = (btn) => {
    const target = btn.getAttribute('data-bench-tab');
    if (btn.getAttribute('aria-selected') === 'true') return;
    tabBtns.forEach((b) => {
      const selected = b === btn;
      b.setAttribute('aria-selected', selected ? 'true' : 'false');
      b.tabIndex = selected ? 0 : -1;
    });
    tabPanels.forEach((p) => {
      const show = p.getAttribute('data-bench-panel') === target;
      p.hidden = !show;
      if (show) swapIn(p, { distance: 8, duration: 280 });
    });
  };
  tabBtns.forEach((btn, idx) => {
    btn.tabIndex = btn.getAttribute('aria-selected') === 'true' ? 0 : -1;
    btn.addEventListener('click', () => activateBenchTab(btn));
    btn.addEventListener('keydown', (e) => {
      let nextIdx = -1;
      if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabBtns.length;
      else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabBtns.length) % tabBtns.length;
      else if (e.key === 'Home') nextIdx = 0;
      else if (e.key === 'End') nextIdx = tabBtns.length - 1;
      if (nextIdx >= 0) {
        e.preventDefault();
        const target = tabBtns[nextIdx];
        activateBenchTab(target);
        target.focus();
      }
    });
  });
});
