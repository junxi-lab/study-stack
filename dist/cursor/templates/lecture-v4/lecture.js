/* StudyStack Lecture Engine v4 — Theme, Stepper & Step-0 Predict-Before-Reveal Gate
 * Automatically detects <html lang="zh..."> vs English for bilingual UI chrome.
 * Zero external dependencies; designed to be inlined into standalone offline HTML files.
 */
(() => {
  const root = document.documentElement;
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  const isZh = (root.lang || '').toLowerCase().startsWith('zh');

  const T = isZh
    ? {
        pickFirstBadge: '先做一步预测',
        pickFirstBody: '请先点选上方一个选项，或点「直接看推导」跳过。',
        lockedNext: '先点选上方预测再看推导',
        unlockedNext: '看第 1 步验证 →',
        atEnd: '已到最后一步',
        lockedStatus: (n) => `先选一个预测（选后解锁共 ${n} 步推导）`,
        stepZeroStatus: (n) => `先看原图（共 ${n} 步推导）`,
        stepOf: (i, n) => `第 ${i} 步 / 共 ${n} 步`,
        rightBadge: '判断准确 ✓',
        missBadge: '常见直觉误区',
      }
    : {
        pickFirstBadge: 'Predict First',
        pickFirstBody: 'Choose one intuition option above, or click "Skip to derivation" for quick review.',
        lockedNext: 'Make a prediction to unlock',
        unlockedNext: 'Verify in Step 1 →',
        atEnd: 'Final step reached',
        lockedStatus: (n) => `Predict first to unlock ${n} derivation steps`,
        stepZeroStatus: (n) => `Clean figure (${n} derivation steps)`,
        stepOf: (i, n) => `Step ${i} of ${n}`,
        rightBadge: 'Spot on ✓',
        missBadge: 'Common trap',
      };

  // 1. Light / dark theme switcher (follows OS preference by default)
  const themeBtns = Array.from(document.querySelectorAll('[data-theme-set]'));
  const currentEffectiveTheme = () =>
    root.dataset.theme || (media.matches ? 'dark' : 'light');

  const syncThemeUI = () => {
    const cur = currentEffectiveTheme();
    themeBtns.forEach((btn) => {
      btn.setAttribute('aria-pressed', String(btn.dataset.themeSet === cur));
    });
  };

  themeBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      root.dataset.theme = btn.dataset.themeSet;
      syncThemeUI();
    });
  });

  media.addEventListener('change', () => {
    if (!root.dataset.theme) syncThemeUI();
  });
  syncThemeUI();

  // 2. Step-by-step SVG reveal + Step-0 Predict-Before-Reveal Gate
  const hasStep = (csv, step) =>
    String(csv || '').split(',').map((s) => s.trim()).includes(String(step));

  document.querySelectorAll('.stepper').forEach((box) => {
    const buttons = Array.from(box.querySelectorAll('.stepnav [data-step]'));
    const panels = Array.from(box.querySelectorAll('[data-panel]'));
    const svg = box.querySelector('figure.stage svg');
    const prevBtn = box.querySelector('[data-step-prev]');
    const nextBtn = box.querySelector('[data-step-next]');
    const counter = box.querySelector('[data-step-status]');
    const gate = box.dataset.gate === 'predict' ? box.querySelector('.predict-gate') : null;
    if (!buttons.length) return;

    if (gate && box.dataset.unlocked !== 'true') {
      box.dataset.unlocked = 'false';
    }
    const isUnlocked = () => !gate || box.dataset.unlocked === 'true';

    let idx = Math.max(0, buttons.findIndex((b) => b.getAttribute('aria-current') === 'true'));
    if (!isUnlocked()) idx = 0;

    const showGateReminder = () => {
      if (!gate) return;
      const fb = gate.querySelector('.predict-fb');
      if (fb) {
        fb.hidden = false;
        fb.dataset.kind = 'info';
        fb.textContent = '';
        const badge = document.createElement('span');
        badge.className = 'fb-badge';
        badge.textContent = T.pickFirstBadge;
        fb.append(badge, T.pickFirstBody);
      }
      const firstOpt = gate.querySelector('.predict-opt');
      if (firstOpt) firstOpt.focus();
    };

    const activate = (nextIdx, moveFocus = false) => {
      const targetIdx = Math.max(0, Math.min(buttons.length - 1, nextIdx));
      if (targetIdx > 0 && !isUnlocked()) {
        showGateReminder();
        return;
      }
      idx = targetIdx;
      const step = buttons[idx].dataset.step;

      buttons.forEach((b, i) => {
        if (i === idx) b.setAttribute('aria-current', 'true');
        else b.removeAttribute('aria-current');
      });

      panels.forEach((p) => {
        p.hidden = String(p.dataset.panel) !== String(step);
      });

      if (svg) {
        svg.querySelectorAll('[data-steps]').forEach((el) => {
          el.classList.toggle('show', hasStep(el.dataset.steps, step));
        });
        svg.querySelectorAll('[data-dim]').forEach((el) => {
          el.classList.toggle('dim', hasStep(el.dataset.dim, step));
        });
      }

      const hasZeroLead = buttons[0].dataset.step === '0';
      if (prevBtn) prevBtn.disabled = idx === 0;
      if (nextBtn) {
        if (nextBtn.dataset.defaultLabel === undefined) {
          nextBtn.dataset.defaultLabel = nextBtn.textContent;
        }
        const atEnd = idx === buttons.length - 1;
        if (idx === 0 && !isUnlocked()) {
          nextBtn.disabled = true;
          nextBtn.textContent = T.lockedNext;
        } else if (idx === 0 && gate) {
          nextBtn.disabled = false;
          nextBtn.textContent = T.unlockedNext;
        } else {
          nextBtn.disabled = atEnd;
          nextBtn.textContent = atEnd ? T.atEnd : nextBtn.dataset.defaultLabel;
        }
      }
      if (counter) {
        if (idx === 0 && !isUnlocked()) {
          counter.textContent = T.lockedStatus(buttons.length - 1);
        } else {
          counter.textContent = hasZeroLead
            ? (idx === 0 ? T.stepZeroStatus(buttons.length - 1) : T.stepOf(idx, buttons.length - 1))
            : T.stepOf(idx + 1, buttons.length);
        }
      }
      if (moveFocus) buttons[idx].focus();
    };

    if (gate) {
      const opts = Array.from(gate.querySelectorAll('.predict-opt'));
      const fb = gate.querySelector('.predict-fb');
      const skipBtn = gate.querySelector('.predict-skip');
      opts.forEach((opt) => {
        opt.addEventListener('click', () => {
          const isRight = opt.dataset.correct === 'true';
          opts.forEach((o) => {
            o.setAttribute('aria-pressed', String(o === opt));
            if (o === opt) o.dataset.state = isRight ? 'right' : 'miss';
            else o.removeAttribute('data-state');
          });
          if (fb) {
            fb.hidden = false;
            fb.dataset.kind = isRight ? 'right' : 'miss';
            fb.textContent = '';
            const badge = document.createElement('span');
            badge.className = 'fb-badge';
            badge.textContent = isRight ? T.rightBadge : T.missBadge;
            fb.append(badge, opt.dataset.fb || '');
          }
          box.dataset.unlocked = 'true';
          activate(0);
        });
      });
      if (skipBtn) {
        skipBtn.addEventListener('click', () => {
          box.dataset.unlocked = 'true';
          activate(1);
        });
      }
    }

    buttons.forEach((btn, i) => {
      btn.addEventListener('click', () => activate(i));
      btn.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight') { e.preventDefault(); activate(i + 1, true); }
        if (e.key === 'ArrowLeft') { e.preventDefault(); activate(i - 1, true); }
      });
    });

    if (prevBtn) prevBtn.addEventListener('click', () => activate(idx - 1));
    if (nextBtn) nextBtn.addEventListener('click', () => activate(idx + 1));
    activate(idx);
  });
})();
