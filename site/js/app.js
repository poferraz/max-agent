import { CONTROLS, initTopoHero } from './topo-hero.js';

const AUDIT_CMD =
  'git clone --depth 1 https://github.com/poferraz/max-agent && python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn';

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

function wireCopyButton(button, text, originalLabel) {
  if (!button) return;
  let timer = null;
  button.addEventListener('click', async () => {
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
  const cardTitle = document.getElementById('control-card-title');
  const cardTier = document.getElementById('control-card-tier');
  const cardMetric = document.getElementById('control-card-metric');
  const cardDetail = document.getElementById('control-card-detail');

  function updateControlCard(ctrl) {
    if (!ctrl || !cardTitle) return;
    cardTitle.textContent = ctrl.title;
    cardTier.textContent = ctrl.tier;
    cardTier.dataset.tier = ctrl.tier;
    cardMetric.textContent = ctrl.metric;
    cardDetail.textContent = ctrl.detail;
  }

  updateControlCard(CONTROLS[1]); // Default to Control 2 matching Comp 2

  const canvas = document.getElementById('topo-canvas');
  const pinsLayer = document.getElementById('topo-pins');
  const fallbackEl = document.getElementById('topo-fallback');
  const toggleMotionBtn = document.getElementById('toggle-motion-btn');
  const resetViewBtn = document.getElementById('reset-view-btn');

  if (canvas) {
    initTopoHero({
      canvas,
      pinsLayer,
      fallbackEl,
      toggleMotionBtn,
      resetViewBtn,
      onSelectControl: updateControlCard,
    });
  }

  wireCopyButton(document.getElementById('copy-audit-btn'), AUDIT_CMD, 'COPY AUDIT CMD');
  wireCopyButton(document.getElementById('copy-bibtex-btn'), BIBTEX_SNIPPET, 'COPY BIBTEX');

  // Interactive Hook Scenario Inspector
  const scenarioList = document.getElementById('hook-scenario-list');
  const consoleTitle = document.getElementById('console-title');
  const consoleLatency = document.getElementById('console-latency');
  const consoleStdin = document.getElementById('console-stdin');
  const consoleStdout = document.getElementById('console-stdout');

  function selectScenario(sc) {
    if (!sc) return;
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

  // Benchmark Evidence Tabs (E1 vs E3-model)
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
});
