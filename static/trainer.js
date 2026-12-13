/**
 * Стихотека — интерактивный тренажёр заучивания стихотворений наизусть.
 * Монтируется в [data-trainer-root] по данным из <script type="application/json" id="poem-data">.
 */
(function () {
  "use strict";

  const PROGRESS_KEY = "stihoteka:progress";
  const WORD_TOKEN_RE = /([А-Яа-яЁёA-Za-z0-9]+(?:-[А-Яа-яЁёA-Za-z0-9]+)*)/g;
  const MODES = [
    { id: "words25", label: "25% слов", hint: "Скрыта четверть слов — мягкое начало" },
    { id: "words50", label: "50% слов", hint: "Скрыта половина слов — основной режим" },
    { id: "lineEnds", label: "Концы строк", hint: "Скрыты рифмы и окончания строк" },
    { id: "all", label: "Весь текст", hint: "Проверка памяти целиком с подсказками по строкам" },
  ];

  // Безопасные локальные фолбэки на случай автономного подключения trainer.js
  const fallbackMemory = new Map();

  function getApi() {
    if (window.Stihoteka) {
      return window.Stihoteka;
    }
    const storage = {
      getJson(key, fallback) {
        try {
          const raw = window.localStorage.getItem(key);
          return raw ? JSON.parse(raw) : fallback;
        } catch (_err) {
          return fallbackMemory.has(key) ? fallbackMemory.get(key) : fallback;
        }
      },
      setJson(key, value) {
        fallbackMemory.set(key, value);
        try {
          window.localStorage.setItem(key, JSON.stringify(value));
          return true;
        } catch (_err) {
          return false;
        }
      },
    };
    return {
      storage,
      escapeHtml(val) {
        return String(val == null ? "" : val)
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      },
      pluralizeRu(n, one, few, many) {
        const absN = Math.abs(Number(n) || 0);
        const mod100 = absN % 100;
        const mod10 = absN % 10;
        if (mod100 >= 11 && mod100 <= 14) {
          return many;
        }
        if (mod10 === 1) {
          return one;
        }
        if (mod10 >= 2 && mod10 <= 4) {
          return few;
        }
        return many;
      },
      isPoemLearned(id) {
        const progress = storage.getJson(PROGRESS_KEY, {});
        const entry = progress && typeof progress === "object" ? progress[id] : null;
        return Boolean(entry && (entry === true || entry.learned === true));
      },
      setPoemLearned(id, learned) {
        const raw = storage.getJson(PROGRESS_KEY, {});
        const progress = raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {};
        if (learned) {
          progress[id] = { learned: true, updatedAt: new Date().toISOString() };
        } else {
          delete progress[id];
        }
        storage.setJson(PROGRESS_KEY, progress);
        return Boolean(learned);
      },
      showToast() {},
    };
  }

  // Детерминированный ГПСЧ (Mulberry32) для воспроизводимого перемешивания
  function createRng(seed) {
    let state = (seed >>> 0) || 1;
    return function nextRandom() {
      state = (state + 0x6d2b79f5) >>> 0;
      let t = Math.imul(state ^ (state >>> 15), 1 | state);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function hashString(str) {
    let hash = 2166136261;
    for (let i = 0; i < str.length; i += 1) {
      hash ^= str.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return hash >>> 0;
  }

  function shuffleInPlace(array, rng) {
    for (let i = array.length - 1; i > 0; i -= 1) {
      const j = Math.floor(rng() * (i + 1));
      const tmp = array[i];
      array[i] = array[j];
      array[j] = tmp;
    }
    return array;
  }

  function tokenizeLine(line) {
    const tokens = [];
    let lastIndex = 0;
    WORD_TOKEN_RE.lastIndex = 0;
    let match = WORD_TOKEN_RE.exec(line);
    while (match !== null) {
      if (match.index > lastIndex) {
        tokens.push({ isWord: false, text: line.slice(lastIndex, match.index) });
      }
      tokens.push({ isWord: true, text: match[0] });
      lastIndex = match.index + match[0].length;
      match = WORD_TOKEN_RE.exec(line);
    }
    if (lastIndex < line.length) {
      tokens.push({ isWord: false, text: line.slice(lastIndex) });
    }
    return tokens;
  }

  function parsePoemPayload() {
    const script = document.getElementById("poem-data");
    if (!script) {
      return null;
    }
    let raw = null;
    try {
      raw = JSON.parse(script.textContent || "{}");
    } catch (_err) {
      return null;
    }
    if (!raw || typeof raw !== "object") {
      return null;
    }

    let stanzas = [];
    if (Array.isArray(raw.stanzas) && raw.stanzas.length > 0) {
      stanzas = raw.stanzas
        .map((stanza) =>
          Array.isArray(stanza)
            ? stanza.map((line) => String(line || "").trim()).filter(Boolean)
            : []
        )
        .filter((stanza) => stanza.length > 0);
    } else if (typeof raw.text === "string" && raw.text.trim()) {
      stanzas = raw.text
        .replace(/\r\n/g, "\n")
        .replace(/\r/g, "\n")
        .trim()
        .split(/\n[ \t]*\n+/)
        .map((block) =>
          block
            .split("\n")
            .map((line) => line.trim())
            .filter(Boolean)
        )
        .filter((stanza) => stanza.length > 0);
    }

    if (stanzas.length === 0) {
      return null;
    }

    const rootEl = document.querySelector("[data-poem-root]");
    const id = String(raw.id || (rootEl ? rootEl.getAttribute("data-poem-id") : "") || "");
    const title = String(raw.title || (rootEl ? rootEl.getAttribute("data-poem-title") : "") || "");
    const poet = String(raw.poet || (rootEl ? rootEl.getAttribute("data-poem-poet") : "") || "");

    return { id, title, poet, stanzas };
  }

  function buildPreparedStanzas(stanzas) {
    return stanzas.map((lines, stanzaIdx) => ({
      index: stanzaIdx,
      lines: lines.map((lineText, lineIdx) => {
        const tokens = tokenizeLine(lineText).map((tok, tokIdx) => ({
          id: stanzaIdx + ":" + lineIdx + ":" + tokIdx,
          isWord: tok.isWord,
          text: tok.text,
          length: tok.text.length,
        }));
        return {
          id: stanzaIdx + ":" + lineIdx,
          stanzaIdx,
          lineIdx,
          tokens,
        };
      }),
    }));
  }

  function computeHiddenTokenIds(activeStanzas, mode, seed) {
    const hidden = new Set();
    const rng = createRng(seed);

    if (mode === "all") {
      for (const stanza of activeStanzas) {
        for (const line of stanza.lines) {
          for (const tok of line.tokens) {
            if (tok.isWord) {
              hidden.add(tok.id);
            }
          }
        }
      }
      return hidden;
    }

    if (mode === "lineEnds") {
      for (const stanza of activeStanzas) {
        for (const line of stanza.lines) {
          const words = line.tokens.filter((tok) => tok.isWord);
          if (words.length === 0) {
            continue;
          }
          // Скрываем последнее слово (или два последних, если строка длинная >= 5 слов)
          const hideCount = words.length >= 5 ? 2 : 1;
          for (let i = words.length - hideCount; i < words.length; i += 1) {
            hidden.add(words[i].id);
          }
        }
      }
      return hidden;
    }

    const ratio = mode === "words50" ? 0.5 : 0.25;
    const allWords = [];
    const contentWords = [];
    const shortWords = [];

    for (const stanza of activeStanzas) {
      for (const line of stanza.lines) {
        for (const tok of line.tokens) {
          if (!tok.isWord) {
            continue;
          }
          allWords.push(tok);
          if (tok.length >= 3) {
            contentWords.push(tok);
          } else {
            shortWords.push(tok);
          }
        }
      }
    }

    if (allWords.length === 0) {
      return hidden;
    }

    const targetCount = Math.max(1, Math.round(allWords.length * ratio));
    const preferredPool = shuffleInPlace(contentWords.slice(), rng);
    const fallbackPool = shuffleInPlace(shortWords.slice(), rng);
    const combined = preferredPool.concat(fallbackPool);

    for (let i = 0; i < Math.min(targetCount, combined.length); i += 1) {
      hidden.add(combined[i].id);
    }
    return hidden;
  }

  function buildMaskDots(wordText) {
    const count = Math.max(3, Math.min(8, wordText.length));
    return "·".repeat(count);
  }

  function initTrainer() {
    const root = document.querySelector("[data-trainer-root]");
    if (!root) {
      return;
    }

    const api = getApi();
    const payload = parsePoemPayload();
    if (!payload) {
      root.innerHTML =
        '<div class="trainer-panel">' +
        "  <h2>Тренажёр заучивания</h2>" +
        '  <p class="muted">Не удалось загрузить текст стихотворения для тренажёра.</p>' +
        "</div>";
      return;
    }

    const preparedStanzas = buildPreparedStanzas(payload.stanzas);
    const baseSeed = hashString(payload.id || payload.title || "stihoteka");

    const state = {
      mode: "words25",
      selectedStanza: "all", // "all" или числовой индекс строфы
      seed: baseSeed,
      hiddenIds: new Set(),
      revealedIds: new Set(),
      countedHintIds: new Set(),
      hintsUsed: 0,
      learned: api.isPoemLearned(payload.id),
    };

    function getActiveStanzas() {
      if (state.selectedStanza === "all") {
        return preparedStanzas;
      }
      const idx = Number(state.selectedStanza);
      if (Number.isInteger(idx) && preparedStanzas[idx]) {
        return [preparedStanzas[idx]];
      }
      return preparedStanzas;
    }

    function recomputeMask() {
      const active = getActiveStanzas();
      const modeSalt = hashString(state.mode + ":" + String(state.selectedStanza));
      state.hiddenIds = computeHiddenTokenIds(active, state.mode, (state.seed ^ modeSalt) >>> 0);
      state.revealedIds = new Set();
      state.countedHintIds = new Set();
      state.hintsUsed = 0;
    }

    function areAllRevealed() {
      return state.hiddenIds.size > 0 && state.revealedIds.size >= state.hiddenIds.size;
    }

    function countLineStats(activeStanzas) {
      let totalLines = 0;
      let linesWithHidden = 0;
      let fullyOpenLines = 0;

      for (const stanza of activeStanzas) {
        for (const line of stanza.lines) {
          totalLines += 1;
          const lineHidden = line.tokens.filter((tok) => state.hiddenIds.has(tok.id));
          if (lineHidden.length === 0) {
            fullyOpenLines += 1;
            continue;
          }
          linesWithHidden += 1;
          const allOpen = lineHidden.every((tok) => state.revealedIds.has(tok.id));
          if (allOpen) {
            fullyOpenLines += 1;
          }
        }
      }
      return { totalLines, linesWithHidden, fullyOpenLines };
    }

    function revealNextLine(focusSelector) {
      const activeStanzas = getActiveStanzas();
      for (const stanza of activeStanzas) {
        for (const line of stanza.lines) {
          const stillHidden = line.tokens.filter(
            (tok) => state.hiddenIds.has(tok.id) && !state.revealedIds.has(tok.id)
          );
          if (stillHidden.length > 0) {
            stillHidden.forEach((tok) => {
              state.revealedIds.add(tok.id);
              if (!state.countedHintIds.has(tok.id)) {
                state.countedHintIds.add(tok.id);
                state.hintsUsed += 1;
              }
            });
            render(focusSelector);
            return;
          }
        }
      }
    }

    function toggleWord(tokenId) {
      if (!state.hiddenIds.has(tokenId)) {
        return;
      }
      if (state.revealedIds.has(tokenId)) {
        state.revealedIds.delete(tokenId);
      } else {
        state.revealedIds.add(tokenId);
        if (!state.countedHintIds.has(tokenId)) {
          state.countedHintIds.add(tokenId);
          state.hintsUsed += 1;
        }
      }
      render('[data-trainer-word="' + tokenId + '"]');
    }

    function toggleAllWords() {
      if (areAllRevealed()) {
        state.revealedIds.clear();
      } else {
        state.hiddenIds.forEach((id) => state.revealedIds.add(id));
      }
      render('[data-trainer-action="toggle-all"]');
    }

    function render(focusSelector) {
      const activeStanzas = getActiveStanzas();
      const totalHidden = state.hiddenIds.size;
      const revealedCount = state.revealedIds.size;
      const remainingHidden = Math.max(0, totalHidden - revealedCount);
      const allOpen = areAllRevealed();
      const lineStats = countLineStats(activeStanzas);
      const progressPct = totalHidden > 0 ? Math.round((revealedCount / totalHidden) * 100) : 100;
      const currentModeObj = MODES.find((m) => m.id === state.mode) || MODES[0];

      const modesHtml = MODES.map((modeObj) => {
        const active = modeObj.id === state.mode;
        return (
          '<button type="button" class="btn btn--sm' + (active ? " is-active" : "") + '"' +
          ' data-trainer-mode="' + api.escapeHtml(modeObj.id) + '"' +
          ' aria-pressed="' + (active ? "true" : "false") + '">' +
          api.escapeHtml(modeObj.label) +
          "</button>"
        );
      }).join("");

      let stanzasHtml = "";
      if (preparedStanzas.length > 1) {
        const allStanzasActive = state.selectedStanza === "all";
        const stanzaButtons = [
          '<button type="button" class="btn btn--sm' + (allStanzasActive ? " is-active" : "") + '"' +
            ' data-trainer-stanza="all"' +
            ' aria-pressed="' + (allStanzasActive ? "true" : "false") + '">Весь стих</button>',
        ];
        for (let i = 0; i < preparedStanzas.length; i += 1) {
          const active = state.selectedStanza === i;
          stanzaButtons.push(
            '<button type="button" class="btn btn--sm' + (active ? " is-active" : "") + '"' +
              ' data-trainer-stanza="' + i + '"' +
              ' aria-pressed="' + (active ? "true" : "false") + '">Строфа ' + (i + 1) + "</button>"
          );
        }
        stanzasHtml =
          '<div class="trainer-stanzas" role="group" aria-label="Выбор строфы">' +
          '  <span class="trainer-section-label">Строфы</span>' +
          stanzaButtons.join("") +
          "</div>";
      }

      const stageHtml = activeStanzas
        .map((stanza) => {
          const stanzaHeader =
            preparedStanzas.length > 1
              ? '<span class="trainer-stanza-label">Строфа ' + (stanza.index + 1) + "</span>"
              : "";
          const linesHtml = stanza.lines
            .map((line) => {
              const tokensHtml = line.tokens
                .map((tok) => {
                  if (!tok.isWord || !state.hiddenIds.has(tok.id)) {
                    return api.escapeHtml(tok.text);
                  }
                  const revealed = state.revealedIds.has(tok.id);
                  if (revealed) {
                    return (
                      '<button type="button" class="trainer-blank is-revealed"' +
                      ' data-trainer-word="' + api.escapeHtml(tok.id) + '"' +
                      ' aria-pressed="true"' +
                      ' aria-label="Скрыть слово ' + api.escapeHtml(tok.text) + '">' +
                      api.escapeHtml(tok.text) +
                      "</button>"
                    );
                  }
                  const minCh = Math.max(4, Math.min(11, tok.length));
                  return (
                    '<button type="button" class="trainer-blank"' +
                    ' data-trainer-word="' + api.escapeHtml(tok.id) + '"' +
                    ' style="min-width:max(44px,' + minCh + 'ch)"' +
                    ' aria-pressed="false"' +
                    ' aria-label="Показать скрытое слово">' +
                    '<span class="trainer-blank-mask" aria-hidden="true">' + buildMaskDots(tok.text) + "</span>" +
                    "</button>"
                  );
                })
                .join("");
              return '<span class="trainer-line">' + tokensHtml + "</span>";
            })
            .join("");

          return '<div class="trainer-stanza">' + stanzaHeader + linesHtml + "</div>";
        })
        .join("");

      const shuffleVisible = state.mode === "words25" || state.mode === "words50";
      const wordsLabel = api.pluralizeRu(remainingHidden, "слово", "слова", "слов");
      const hintsLabel = api.pluralizeRu(state.hintsUsed, "подсказка", "подсказки", "подсказок");

      root.innerHTML =
        '<section class="trainer-panel" aria-labelledby="trainer-heading">' +
        '  <div class="trainer-header">' +
        "    <div>" +
        '      <h2 id="trainer-heading">Тренажёр заучивания наизусть</h2>' +
        '      <p class="trainer-subtitle">' + api.escapeHtml(currentModeObj.hint) + ". Нажмите на скрытое слово, чтобы подсмотреть.</p>" +
        "    </div>" +
        '    <button type="button" class="btn btn--sm' + (state.learned ? " is-learned" : "") + '"' +
        '      data-trainer-action="toggle-learned"' +
        '      aria-pressed="' + (state.learned ? "true" : "false") + '">' +
        (state.learned ? "✓ Выучено" : "Отметить как выучено") +
        "    </button>" +
        "  </div>" +
        '  <div class="trainer-modes" role="group" aria-label="Режим скрытия слов">' +
        '    <span class="trainer-section-label">Режим скрытия</span>' +
        modesHtml +
        "  </div>" +
        stanzasHtml +
        '  <div class="trainer-actions">' +
        '    <button type="button" class="btn btn--primary btn--sm" data-trainer-action="next-line"' + (allOpen ? " disabled" : "") + ">Показать следующую строку</button>" +
        '    <button type="button" class="btn btn--sm" data-trainer-action="toggle-all">' + (allOpen ? "Скрыть снова" : "Показать всё") + "</button>" +
        (shuffleVisible
          ? '    <button type="button" class="btn btn--sm" data-trainer-action="shuffle">Перемешать</button>'
          : "") +
        '    <button type="button" class="btn btn--ghost btn--sm" data-trainer-action="reset">Сбросить</button>' +
        "  </div>" +
        '  <div class="trainer-status-bar trainer-stats" aria-live="polite">' +
        "    <span>Осталось скрыто: <strong>" + remainingHidden + "</strong> " + wordsLabel + " из " + totalHidden + "</span>" +
        "    <span>Открыто строк: <strong>" + lineStats.fullyOpenLines + "</strong> / " + lineStats.totalLines + " · Использовано: <strong>" + state.hintsUsed + "</strong> " + hintsLabel + "</span>" +
        '    <div class="trainer-progress-track" aria-hidden="true">' +
        '      <div class="trainer-progress-fill" style="width:' + progressPct + '%"></div>' +
        "    </div>" +
        "  </div>" +
        '  <div class="trainer-stage" data-trainer-stage>' +
        stageHtml +
        "  </div>" +
        "</section>";

      if (focusSelector) {
        const focusTarget = root.querySelector(focusSelector);
        if (focusTarget && !focusTarget.disabled) {
          focusTarget.focus({ preventScroll: true });
        }
      }
    }

    root.addEventListener("click", (event) => {
      const modeBtn = event.target.closest("[data-trainer-mode]");
      if (modeBtn) {
        const nextMode = modeBtn.getAttribute("data-trainer-mode");
        if (nextMode && MODES.some((m) => m.id === nextMode)) {
          state.mode = nextMode;
          recomputeMask();
          render('[data-trainer-mode="' + nextMode + '"]');
        }
        return;
      }

      const stanzaBtn = event.target.closest("[data-trainer-stanza]");
      if (stanzaBtn) {
        const rawVal = stanzaBtn.getAttribute("data-trainer-stanza");
        state.selectedStanza = rawVal === "all" ? "all" : Number(rawVal);
        recomputeMask();
        render('[data-trainer-stanza="' + rawVal + '"]');
        return;
      }

      const wordBtn = event.target.closest("[data-trainer-word]");
      if (wordBtn) {
        const tokenId = wordBtn.getAttribute("data-trainer-word");
        if (tokenId) {
          toggleWord(tokenId);
        }
        return;
      }

      const actionBtn = event.target.closest("[data-trainer-action]");
      if (actionBtn) {
        const action = actionBtn.getAttribute("data-trainer-action");
        if (action === "next-line") {
          revealNextLine('[data-trainer-action="next-line"]');
        } else if (action === "toggle-all") {
          toggleAllWords();
        } else if (action === "shuffle") {
          state.seed = (state.seed + 0x9e3779b9) >>> 0;
          recomputeMask();
          render('[data-trainer-action="shuffle"]');
        } else if (action === "reset") {
          state.revealedIds.clear();
          state.countedHintIds.clear();
          state.hintsUsed = 0;
          render('[data-trainer-action="reset"]');
        } else if (action === "toggle-learned") {
          state.learned = api.setPoemLearned(payload.id, !state.learned);
          render('[data-trainer-action="toggle-learned"]');
          api.showToast(
            state.learned
              ? "Отличная работа! Стих отмечен как выученный"
              : "Отметка «Выучено» снята"
          );
        }
      }
    });

    recomputeMask();
    render();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initTrainer);
  } else {
    initTrainer();
  }
})();
