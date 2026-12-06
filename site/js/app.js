import { drive, fitText, isReducedMotion, onFrame, startScroll, watchReveals } from './scroll-engine.js';
import { clamp, range } from './scroll-math.js';
import { CONTROLS, initTopoHero } from './topo-hero.js';

const QUICKSTART_COMMANDS = {
  audit: {
    label: '1. Audit any workspace in seconds (zero external dependencies)',
    cmd: 'git clone --depth 1 https://github.com/poferraz/max-agent && python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn',
    note: 'Audits AGENTS.md/GEMINI.md token prefix overhead, 33 static rules, hook parity, and noisy commands.',
  },
  hooks: {
    label: '2. Compile and verify 3-way byte-identical 4-event execution hooks',
    cmd: 'python3 evals/checks/hooks_sync.py --verify && python3 evals/checks/hooks_sync.py --strict',
    note: 'Locks root hooks.json, .agents/hooks.json, and skills/max-agent/assets/hooks.json at 33,149 bytes.',
  },
  ci: {
    label: '3. Run the 5-layer CI eval loop and 7-suite benchmark verification',
    cmd: 'python3 evals/run_eval_loop.py run --mode ci --verify && python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --verify',
    note: 'Verifies 115 stdlib unit tests, 33 SHA-256 immutable corpus cases, 157/157 hooks, and monotonic floors.',
  },
};

const HOOK_SCENARIOS = [
  {
    id: 'pre-subshell',
    name: 'Nested subshell destructive command',
    event: 'PreToolUse · pre_tool_cmd.py',
    badge: 'deny',
    decisionLabel: 'DENY (exit 0)',
    latency: '53.42 ms p50',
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
    latency: '53.42 ms p50',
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
    latency: '53.42 ms p50',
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
    latency: '53.42 ms p50',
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
    latency: '59.20 ms p50',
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
    id: 'stop-retry-cap',
    name: 'Stop gate bounded retry ceiling (executionNum = 5)',
    event: 'Stop · stop_hook.py',
    badge: 'allow',
    decisionLabel: 'STOP CAP (exit 0)',
    latency: '57.30 ms p50',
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
  version = {3.1.0},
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
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      labelEl.textContent = originalLabel;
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

  // Hero 3D Orienteering Map + Live HUD Readouts
  const cardTitle = document.getElementById('control-card-title');
  const cardTier = document.getElementById('control-card-tier');
  const cardMetric = document.getElementById('control-card-metric');
  const cardDetail = document.getElementById('control-card-detail');
  const stepTicks = Array.from(document.querySelectorAll('#hero-step-ticks .step-tick'));
  const hudAz = document.getElementById('hud-azimuth');
  const hudEl = document.getElementById('hud-elevation');
  const hudPct = document.getElementById('hud-route-pct');
  const hudStep = document.getElementById('hud-step');

  function updateControlCard(ctrl) {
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
  }

  const canvas = document.getElementById('topo-canvas');
  const pinsLayer = document.getElementById('topo-pins');
  const fallbackEl = document.getElementById('topo-fallback');
  const toggleMotionBtn = document.getElementById('toggle-motion-btn');
  const resetViewBtn = document.getElementById('reset-view-btn');

  let topoController = null;
  if (canvas) {
    topoController = initTopoHero({
      canvas,
      pinsLayer,
      fallbackEl,
      toggleMotionBtn,
      resetViewBtn,
      registerFrame: onFrame,
      onSelectControl: updateControlCard,
      onTelemetry: ({ azDeg, elDeg, routePct }) => {
        if (hudAz) hudAz.textContent = `AZ ${String(azDeg).padStart(3, '0')}°`;
        if (hudEl) hudEl.textContent = `EL ${elDeg}°`;
        if (hudPct) hudPct.textContent = `ROUTE ${String(routePct).padStart(3, '0')}%`;
      },
    });
  }

  // Stage 1: Scroll-driven 3D Map Crane + Drawn Route
  const routeStage = document.getElementById('route-stage');
  if (routeStage && topoController) {
    drive(routeStage, (p) => {
      topoController.setScrollProgress(p);
    });
  }

  // Stage 2: Sideways Architecture Stack Reel
  const reelStage = document.getElementById('stack-reel');
  const reelViewport = document.getElementById('reel-viewport');
  const reelTrack = document.getElementById('reel-track');
  const reelBar = document.getElementById('reel-bar-fill');
  const reelNow = document.getElementById('reel-now');
  const reelCards = Array.from(document.querySelectorAll('#reel-track .reel-card'));

  if (reelStage && reelViewport && reelTrack && reelCards.length) {
    let currentCard = -1;
    drive(reelStage, (p) => {
      const vw = window.innerWidth || 1200;
      if (vw <= 900 || isReducedMotion()) {
        reelTrack.style.transform = '';
        reelCards.forEach((c) => {
          c.style.opacity = '';
          c.style.transform = '';
        });
        if (reelBar) reelBar.style.transform = 'scaleX(1)';
        if (reelNow) reelNow.textContent = '04';
        return;
      }

      const k = range(p, 0.04, 0.96);
      const viewRect = reelViewport.getBoundingClientRect();
      const travel = Math.max(0, reelTrack.scrollWidth - reelViewport.clientWidth + 8);
      reelTrack.style.transform = `translate3d(${(-k * travel).toFixed(1)}px, 0, 0)`;

      const focusX = viewRect.left + viewRect.width * 0.30;
      const rects = reelCards.map((c) => c.getBoundingClientRect());
      let nearest = 0;
      let best = Infinity;

      rects.forEach((r, idx) => {
        const off = (r.left + r.width / 2 - focusX) / Math.max(1, viewRect.width);
        const dist = clamp(Math.abs(off) * 1.15);
        reelCards[idx].style.opacity = String((1 - dist * 0.36).toFixed(3));
        reelCards[idx].style.transform = `scale(${(1 - dist * 0.045).toFixed(3)})`;
        if (Math.abs(off) < best) {
          best = Math.abs(off);
          nearest = idx;
        }
      });

      if (p <= 0.03) nearest = 0;
      if (reelBar) reelBar.style.transform = `scaleX(${k.toFixed(4)})`;
      if (nearest !== currentCard) {
        currentCard = nearest;
        if (reelNow) reelNow.textContent = String(nearest + 1).padStart(2, '0');
      }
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

  function selectQuickstart(key) {
    const item = QUICKSTART_COMMANDS[key];
    if (!item) return;
    activeQuickKey = key;
    if (qsTitle) qsTitle.textContent = item.label;
    if (qsCode) qsCode.textContent = item.cmd;
    if (qsNote) qsNote.textContent = item.note;
    qsTabs.forEach((btn) => {
      btn.setAttribute('aria-selected', btn.getAttribute('data-qs-tab') === key ? 'true' : 'false');
    });
  }

  qsTabs.forEach((btn) => {
    btn.addEventListener('click', () => selectQuickstart(btn.getAttribute('data-qs-tab')));
  });
  selectQuickstart('audit');
  wireCopyButton(qsCopyBtn, () => QUICKSTART_COMMANDS[activeQuickKey].cmd, 'COPY COMMAND');

  // Interactive 4-Event Hook Firewall Workbench
  const scenarioList = document.getElementById('hook-scenario-list');
  const consoleTitle = document.getElementById('console-title');
  const consoleLatency = document.getElementById('console-latency');
  const consoleStdin = document.getElementById('console-stdin');
  const consoleStdout = document.getElementById('console-stdout');

  function selectScenario(sc) {
    if (!sc || !consoleTitle) return;
    consoleTitle.textContent = sc.event;
    consoleLatency.textContent = `${sc.decisionLabel} · ${sc.latency}`;
    consoleStdin.textContent = JSON.stringify(sc.stdin, null, 2);
    consoleStdout.textContent = JSON.stringify(sc.stdout, null, 2);
    if (scenarioList) {
      Array.from(scenarioList.children).forEach((el) => {
        el.setAttribute('aria-selected', el.dataset.id === sc.id ? 'true' : 'false');
      });
    }
  }

  if (scenarioList) {
    HOOK_SCENARIOS.forEach((sc, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'scenario-btn';
      btn.dataset.id = sc.id;
      btn.setAttribute('role', 'option');
      btn.setAttribute('aria-selected', idx === 0 ? 'true' : 'false');
      btn.innerHTML = `
        <span>
          <span class="scenario-name">${sc.name}</span>
          <span class="scenario-event">${sc.event}</span>
        </span>
        <span class="decision-pill" data-kind="${sc.badge}">${sc.badge}</span>
      `;
      btn.addEventListener('click', () => selectScenario(sc));
      scenarioList.appendChild(btn);
    });
    selectScenario(HOOK_SCENARIOS[0]);
  }

  // Technical Paper & Benchmarks SVG Figure Switcher (E1 vs E3-model)
  const tabBtns = document.querySelectorAll('[data-bench-tab]');
  const tabPanels = document.querySelectorAll('[data-bench-panel]');
  tabBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-bench-tab');
      tabBtns.forEach((b) => b.setAttribute('aria-selected', b === btn ? 'true' : 'false'));
      tabPanels.forEach((p) => {
        p.hidden = p.getAttribute('data-bench-panel') !== target;
      });
    });
  });

  // Expose light inspection helper on window? No unused globals needed.
  void CONTROLS;
});
