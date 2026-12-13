/**
 * Стихотека — клиентский поиск по каталогу (search-index.json).
 * Поддерживает полноценную страницу /search/ ([data-search-app]) с фильтрами
 * и синхронизацией URL, а также живой быстрый поиск на главной ([data-quick-search]).
 */
(function () {
  "use strict";

  const LENGTH_LABELS = Object.freeze({
    short: "Короткие (до 12 строк)",
    medium: "Средние (13–28 строк)",
    long: "Длинные (от 29 строк)",
  });

  const LENGTH_SHORT_LABELS = Object.freeze({
    short: "Короткий",
    medium: "Средний",
    long: "Длинный",
  });

  const THEME_LABELS = Object.freeze({
    "o-prirode": "О природе",
    "pro-osen": "Про осень",
    "pro-zimu": "Про зиму",
    "pro-vesnu": "Про весну",
    "pro-leto": "Про лето",
    "o-lyubvi": "О любви",
    "o-rodine": "О Родине",
    "o-druzhbe": "О дружбе",
    "o-zhizni": "О жизни",
    "o-mame": "О маме",
    "o-poete-i-poezii": "О поэте и поэзии",
    "o-svobode": "О свободе",
    "pro-voinu-i-podvig": "Про войну и подвиг",
    basni: "Басни",
    "dlya-detey": "Для детей",
    "na-noviy-god": "На Новый год",
    "filosofskaya-lirika": "Философская лирика",
    "peyzazhnaya-lirika": "Пейзажная лирика",
  });

  function getApi() {
    if (window.Stihoteka) {
      return window.Stihoteka;
    }
    function getBasePath() {
      const meta = document.querySelector('meta[name="stihoteka-base-path"]');
      const raw = meta ? (meta.getAttribute("content") || "").trim() : "";
      if (!raw || raw === "/") {
        return "";
      }
      return "/" + raw.replace(/^\/+|\/+$/g, "");
    }
    function resolveUrl(relPath) {
      if (!relPath) {
        return getBasePath() + "/";
      }
      if (/^(?:https?:)?\/\//i.test(relPath) || relPath.startsWith("#")) {
        return relPath;
      }
      const basePath = getBasePath();
      const cleanRel = relPath.startsWith("/") ? relPath : "/" + relPath;
      if (basePath && (cleanRel === basePath || cleanRel.startsWith(basePath + "/"))) {
        return cleanRel;
      }
      return basePath + cleanRel;
    }
    return {
      getBasePath,
      resolveUrl,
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
      loadSearchIndex() {
        return fetch(resolveUrl("/search-index.json"), { credentials: "same-origin" })
          .then((r) => {
            if (!r.ok) {
              throw new Error("HTTP " + r.status);
            }
            return r.json();
          })
          .then((data) => (Array.isArray(data) ? data : []));
      },
      isPoemLearned() {
        return false;
      },
    };
  }

  // Нормализация текста: нижний регистр, ё -> е, очистка пунктуации
  function normalizeText(value) {
    return String(value == null ? "" : value)
      .toLowerCase()
      .replace(/ё/g, "е")
      .replace(/[^a-z0-9а-я]+/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function escapeRegExp(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function buildYoTolerantPattern(token) {
    return escapeRegExp(token).replace(/[её]/gi, "[её]");
  }

  function highlightText(rawText, queryTokens, escapeHtml) {
    const text = String(rawText == null ? "" : rawText);
    if (!text) {
      return "";
    }
    const validTokens = queryTokens.filter((t) => t.length >= 2);
    if (validTokens.length === 0) {
      return escapeHtml(text);
    }

    const sorted = Array.from(new Set(validTokens)).sort((a, b) => b.length - a.length);
    const pattern = sorted.map(buildYoTolerantPattern).join("|");
    if (!pattern) {
      return escapeHtml(text);
    }

    const regex = new RegExp(pattern, "gi");
    let result = "";
    let lastIndex = 0;
    let match = regex.exec(text);
    while (match !== null) {
      if (match.index > lastIndex) {
        result += escapeHtml(text.slice(lastIndex, match.index));
      }
      result += '<mark class="search-mark">' + escapeHtml(match[0]) + "</mark>";
      lastIndex = match.index + match[0].length;
      if (match[0].length === 0) {
        regex.lastIndex += 1;
      }
      match = regex.exec(text);
    }
    if (lastIndex < text.length) {
      result += escapeHtml(text.slice(lastIndex));
    }
    return result;
  }

  // Подготовка индекса для быстрого поиска
  let preparedIndexPromise = null;

  function loadPreparedIndex(api) {
    if (!preparedIndexPromise) {
      preparedIndexPromise = api
        .loadSearchIndex()
        .then((rawItems) =>
          rawItems.map((item) => {
            const title = String(item.title || "");
            const poetName = String(item.poet_name || "");
            const poetShort = String(item.poet_short || "");
            const firstLine = String(item.first_line || "");
            const snippet = String(item.snippet || firstLine || "");
            const rawBlob = String(
              item.normalized_text ||
                [title, poetName, poetShort, snippet].filter(Boolean).join(" ")
            );
            return {
              raw: item,
              id: String(item.id || ""),
              title,
              url: api.resolveUrl(item.url || "/poems/" + item.id + "/"),
              poetId: String(item.poet_id || ""),
              poetName,
              poetShort: poetShort || poetName,
              year: item.year != null ? String(item.year) : "",
              grades: Array.isArray(item.grades) ? item.grades.map(Number) : [],
              themes: Array.isArray(item.themes) ? item.themes.map(String) : [],
              lengthCategory: String(item.length_category || "short"),
              lineCount: Number(item.line_count) || 0,
              firstLine,
              snippet,
              normalizedRaw: rawBlob,
              titleClean: normalizeText(title),
              poetClean: normalizeText(poetName + " " + poetShort),
              firstLineClean: normalizeText(firstLine),
              snippetClean: normalizeText(snippet),
              fullClean: normalizeText([title, poetName, poetShort, rawBlob].join(" ")),
              featured: Boolean(item.featured),
            };
          })
        )
        .catch((err) => {
          preparedIndexPromise = null;
          throw err;
        });
    }
    return preparedIndexPromise;
  }

  function scoreItem(entry, normQuery, tokens) {
    if (!normQuery) {
      return entry.featured ? 10 : 1;
    }

    let score = 0;
    if (entry.titleClean === normQuery) {
      score += 180;
    } else if (entry.titleClean.includes(normQuery)) {
      score += 120;
    }

    if (entry.firstLineClean.includes(normQuery)) {
      score += 110;
    }

    if (entry.poetClean.includes(normQuery)) {
      score += 95;
    }

    if (entry.fullClean.includes(normQuery)) {
      score += 75;
    }

    if (tokens.length > 0) {
      let matchedTokens = 0;
      for (const token of tokens) {
        const inTitle = entry.titleClean.includes(token);
        const inFirst = entry.firstLineClean.includes(token);
        const inPoet = entry.poetClean.includes(token);
        const inFull = entry.fullClean.includes(token);
        if (inTitle || inFirst || inPoet || inFull) {
          matchedTokens += 1;
          if (inTitle) {
            score += 24;
          }
          if (inFirst) {
            score += 20;
          }
          if (inPoet) {
            score += 18;
          }
          if (inFull) {
            score += 10;
          }
        }
      }
      if (matchedTokens < tokens.length) {
        return 0;
      }
    }

    if (score > 0 && entry.featured) {
      score += 5;
    }
    return score;
  }

  function filterAndSearch(entries, filters) {
    const normQuery = normalizeText(filters.q || "");
    const tokens = normQuery ? normQuery.split(" ").filter(Boolean) : [];
    const theme = String(filters.theme || "").trim();
    const gradeNum = filters.grade ? Number(filters.grade) : 0;
    const length = String(filters.length || "").trim();
    const poet = String(filters.poet || "").trim();

    const matched = [];
    for (const entry of entries) {
      if (theme && !entry.themes.includes(theme)) {
        continue;
      }
      if (gradeNum > 0 && !entry.grades.includes(gradeNum)) {
        continue;
      }
      if (length && entry.lengthCategory !== length) {
        continue;
      }
      if (poet && entry.poetId !== poet) {
        continue;
      }

      const score = scoreItem(entry, normQuery, tokens);
      if (normQuery && score <= 0) {
        continue;
      }
      matched.push({ entry, score });
    }

    matched.sort((a, b) => {
      if (b.score !== a.score) {
        return b.score - a.score;
      }
      return a.entry.title.localeCompare(b.entry.title, "ru");
    });

    return {
      results: matched.map((m) => m.entry),
      normQuery,
      tokens,
    };
  }

  function extractDisplaySnippet(entry, normQuery, tokens) {
    if (!normQuery) {
      return entry.snippet || entry.firstLine;
    }
    const inSnippet =
      entry.snippetClean.includes(normQuery) ||
      (tokens.length > 0 && tokens.some((t) => t.length >= 2 && entry.snippetClean.includes(t)));
    if (inSnippet || !entry.normalizedRaw) {
      return entry.snippet || entry.firstLine;
    }

    // Если совпадение глубже в тексте — показываем окно вокруг найденного фрагмента
    const probe =
      tokens.find(
        (t) => t.length >= 2 && !entry.titleClean.includes(t) && !entry.poetClean.includes(t)
      ) ||
      tokens.find((t) => t.length >= 2) ||
      normQuery;
    const pos = entry.normalizedRaw.indexOf(probe);
    if (pos < 0) {
      return entry.snippet || entry.firstLine;
    }
    const start = Math.max(0, pos - 45);
    const end = Math.min(entry.normalizedRaw.length, pos + probe.length + 85);
    const prefix = start > 0 ? "…" : "";
    const suffix = end < entry.normalizedRaw.length ? "…" : "";
    return prefix + entry.normalizedRaw.slice(start, end).trim() + suffix;
  }

  // ---------------------------------------------------------------------------
  // Полноценная страница поиска /search/ ([data-search-app])
  // ---------------------------------------------------------------------------

  function ensureSearchAppStructure(container) {
    let input = container.querySelector("[data-search-input]");
    let themeSelect = container.querySelector("[data-filter-theme]");
    let gradeSelect = container.querySelector("[data-filter-grade]");
    let lengthSelect = container.querySelector("[data-filter-length]");
    let poetSelect = container.querySelector("[data-filter-poet]");
    let statusEl = container.querySelector("[data-search-status]");
    let resultsEl = container.querySelector("[data-search-results]");
    let resetBtn = container.querySelector("[data-search-reset]");

    if (!input || !resultsEl) {
      container.innerHTML =
        '<form class="search-panel" data-search-form role="search">' +
        '  <div class="search-input-wrap">' +
        '    <label class="sr-only" for="stihoteka-search-input">Поиск по строчке, названию или поэту</label>' +
        '    <input id="stihoteka-search-input" class="search-input" type="search" name="q" data-search-input' +
        '      placeholder="Введите первую строчку, слово из стиха, название или поэта…" autocomplete="off">' +
        '    <button type="submit" class="btn btn--primary">Найти</button>' +
        "  </div>" +
        '  <div class="search-filters">' +
        '    <div class="filter-field">' +
        '      <label for="filter-poet">Поэт</label>' +
        '      <select id="filter-poet" class="filter-select" name="poet" data-filter-poet><option value="">Все поэты</option></select>' +
        "    </div>" +
        '    <div class="filter-field">' +
        '      <label for="filter-grade">Класс</label>' +
        '      <select id="filter-grade" class="filter-select" name="grade" data-filter-grade><option value="">Любой класс</option></select>' +
        "    </div>" +
        '    <div class="filter-field">' +
        '      <label for="filter-theme">Тема</label>' +
        '      <select id="filter-theme" class="filter-select" name="theme" data-filter-theme><option value="">Все темы</option></select>' +
        "    </div>" +
        '    <div class="filter-field">' +
        '      <label for="filter-length">Длина</label>' +
        '      <select id="filter-length" class="filter-select" name="length" data-filter-length><option value="">Любая длина</option></select>' +
        "    </div>" +
        "  </div>" +
        "</form>" +
        '<div class="search-toolbar">' +
        '  <div class="search-status" data-search-status aria-live="polite">Загрузка каталога…</div>' +
        '  <button type="button" class="btn btn--ghost btn--sm" data-search-reset hidden>Сбросить фильтры</button>' +
        "</div>" +
        '<div data-search-results></div>';

      input = container.querySelector("[data-search-input]");
      themeSelect = container.querySelector("[data-filter-theme]");
      gradeSelect = container.querySelector("[data-filter-grade]");
      lengthSelect = container.querySelector("[data-filter-length]");
      poetSelect = container.querySelector("[data-filter-poet]");
      statusEl = container.querySelector("[data-search-status]");
      resultsEl = container.querySelector("[data-search-results]");
      resetBtn = container.querySelector("[data-search-reset]");
    }

    return {
      form: container.querySelector("form"),
      input,
      themeSelect,
      gradeSelect,
      lengthSelect,
      poetSelect,
      statusEl,
      resultsEl,
      resetBtn,
    };
  }

  function populateSelectIfEmpty(select, options) {
    if (!select || select.options.length > 1) {
      return;
    }
    const fragment = document.createDocumentFragment();
    for (const opt of options) {
      const optionEl = document.createElement("option");
      optionEl.value = opt.value;
      optionEl.textContent = opt.label;
      fragment.appendChild(optionEl);
    }
    select.appendChild(fragment);
  }

  function initSearchApp(api) {
    const container = document.querySelector("[data-search-app]");
    if (!container) {
      return;
    }

    const PAGE_SIZE = 40;
    const ui = ensureSearchAppStructure(container);
    let allEntries = [];
    let debounceTimer = null;
    let visibleLimit = PAGE_SIZE;

    function readFiltersFromUrl() {
      const params = new URLSearchParams(window.location.search);
      return {
        q: params.get("q") || "",
        theme: params.get("theme") || "",
        grade: params.get("grade") || "",
        length: params.get("length") || "",
        poet: params.get("poet") || "",
      };
    }

    function applyFiltersToControls(filters) {
      if (ui.input) {
        ui.input.value = filters.q;
      }
      if (ui.themeSelect) {
        ui.themeSelect.value = filters.theme;
      }
      if (ui.gradeSelect) {
        ui.gradeSelect.value = filters.grade;
      }
      if (ui.lengthSelect) {
        ui.lengthSelect.value = filters.length;
      }
      if (ui.poetSelect) {
        ui.poetSelect.value = filters.poet;
      }
    }

    function readFiltersFromControls() {
      return {
        q: ui.input ? ui.input.value.trim() : "",
        theme: ui.themeSelect ? ui.themeSelect.value : "",
        grade: ui.gradeSelect ? ui.gradeSelect.value : "",
        length: ui.lengthSelect ? ui.lengthSelect.value : "",
        poet: ui.poetSelect ? ui.poetSelect.value : "",
      };
    }

    function syncUrl(filters) {
      try {
        const params = new URLSearchParams();
        if (filters.q) {
          params.set("q", filters.q);
        }
        if (filters.poet) {
          params.set("poet", filters.poet);
        }
        if (filters.grade) {
          params.set("grade", filters.grade);
        }
        if (filters.theme) {
          params.set("theme", filters.theme);
        }
        if (filters.length) {
          params.set("length", filters.length);
        }
        const queryString = params.toString();
        const nextUrl = window.location.pathname + (queryString ? "?" + queryString : "");
        if (nextUrl !== window.location.pathname + window.location.search) {
          window.history.replaceState(null, "", nextUrl);
        }
      } catch (_err) {
        // В ограниченных контекстах (file://) replaceState может быть запрещён
      }
    }

    function hasActiveFilters(filters) {
      return Boolean(
        filters.q || filters.theme || filters.grade || filters.length || filters.poet
      );
    }

    function renderResults(updateUrl) {
      const filters = readFiltersFromControls();
      if (updateUrl) {
        syncUrl(filters);
      }
      const active = hasActiveFilters(filters);
      if (ui.resetBtn) {
        ui.resetBtn.hidden = !active;
      }

      const { results, normQuery, tokens } = filterAndSearch(allEntries, filters);
      const count = results.length;
      const word = api.pluralizeRu(count, "стихотворение", "стихотворения", "стихотворений");

      if (ui.statusEl) {
        if (active) {
          ui.statusEl.textContent = "Найдено " + count + " " + word;
        } else {
          ui.statusEl.textContent = "Всего в каталоге " + count + " " + word;
        }
      }

      if (count === 0) {
        ui.resultsEl.innerHTML =
          '<div class="empty-state">' +
          '  <div class="empty-state-icon" aria-hidden="true">?</div>' +
          "  <h2>По вашему запросу ничего не найдено</h2>" +
          "  <p>Попробуйте ввести другое слово или строчку без знаков препинания, либо ослабить выбранные фильтры.</p>" +
          '  <div class="empty-state-actions">' +
          '    <button type="button" class="btn btn--primary" data-search-reset>Сбросить фильтры</button>' +
          '    <a class="btn" href="' + api.escapeHtml(api.resolveUrl("/poets/")) + '">Поэты</a>' +
          '    <a class="btn" href="' + api.escapeHtml(api.resolveUrl("/grades/")) + '">Классы 1–11</a>' +
          '    <a class="btn" href="' + api.escapeHtml(api.resolveUrl("/themes/")) + '">Темы</a>' +
          '    <a class="btn" href="' + api.escapeHtml(api.resolveUrl("/length/korotkie/")) + '">Короткие стихи</a>' +
          "  </div>" +
          "</div>";
        return;
      }

      const visibleResults = results.slice(0, visibleLimit);
      const remaining = count - visibleResults.length;
      const cardsHtml = visibleResults
        .map((entry) => {
          const titleHtml = highlightText(entry.title, tokens, api.escapeHtml);
          const poetHtml = highlightText(entry.poetShort, tokens, api.escapeHtml);
          const snippetRaw = extractDisplaySnippet(entry, normQuery, tokens);
          const snippetHtml = highlightText(snippetRaw, tokens, api.escapeHtml);
          const trainerUrl = entry.url + "#trainer";
          const learned = api.isPoemLearned(entry.id);
          const lengthBadge = LENGTH_SHORT_LABELS[entry.lengthCategory] || "";
          const linesWord = api.pluralizeRu(entry.lineCount, "строка", "строки", "строк");
          const gradesBadge =
            entry.grades.length > 0
              ? '<span class="badge">' + api.escapeHtml(entry.grades.join(", ")) + " кл.</span>"
              : "";
          const learnedBadge = learned
            ? '<span class="badge badge--learned">Выучено</span>'
            : "";

          return (
            '<article class="card">' +
            '  <h3 class="card-title"><a href="' + api.escapeHtml(entry.url) + '">' + titleHtml + "</a></h3>" +
            '  <div class="card-meta">' +
            "    <span>" + poetHtml + (entry.year ? ", " + api.escapeHtml(entry.year) : "") + "</span>" +
            '    <span class="badge">' + api.escapeHtml(entry.lineCount) + " " + linesWord + (lengthBadge ? " · " + lengthBadge : "") + "</span>" +
            gradesBadge +
            learnedBadge +
            "  </div>" +
            (snippetHtml ? '  <p class="card-excerpt">' + snippetHtml + "</p>" : "") +
            '  <div class="card-actions">' +
            '    <a class="btn btn--primary btn--sm" href="' + api.escapeHtml(entry.url) + '">Читать</a>' +
            '    <a class="btn btn--sm" href="' + api.escapeHtml(trainerUrl) + '">Учить наизусть</a>' +
            "  </div>" +
            "</article>"
          );
        })
        .join("");

      const moreHtml =
        remaining > 0
          ? '<div class="list-more-wrap">' +
            '  <button type="button" class="btn list-load-more" data-search-more>Показать ещё (осталось ' +
            remaining +
            ")</button>" +
            "</div>"
          : "";

      ui.resultsEl.innerHTML = '<div class="card-grid">' + cardsHtml + "</div>" + moreHtml;
    }

    function resetAll() {
      visibleLimit = PAGE_SIZE;
      applyFiltersToControls({ q: "", theme: "", grade: "", length: "", poet: "" });
      renderResults(true);
      if (ui.input) {
        ui.input.focus();
      }
    }

    function hydrateFilterOptions(entries) {
      const poetsMap = new Map();
      const themesSet = new Set();
      const gradesSet = new Set();

      for (const entry of entries) {
        if (entry.poetId && !poetsMap.has(entry.poetId)) {
          poetsMap.set(entry.poetId, entry.poetShort || entry.poetName || entry.poetId);
        }
        entry.themes.forEach((t) => themesSet.add(t));
        entry.grades.forEach((g) => gradesSet.add(g));
      }

      const poetOptions = Array.from(poetsMap.entries())
        .map(([value, label]) => ({ value, label }))
        .sort((a, b) => a.label.localeCompare(b.label, "ru"));
      populateSelectIfEmpty(ui.poetSelect, poetOptions);

      const gradeOptions = Array.from(gradesSet)
        .sort((a, b) => a - b)
        .map((g) => ({ value: String(g), label: g + " класс" }));
      populateSelectIfEmpty(ui.gradeSelect, gradeOptions);

      const themeOptions = Array.from(themesSet)
        .map((id) => ({ value: id, label: THEME_LABELS[id] || id }))
        .sort((a, b) => a.label.localeCompare(b.label, "ru"));
      populateSelectIfEmpty(ui.themeSelect, themeOptions);

      populateSelectIfEmpty(ui.lengthSelect, [
        { value: "short", label: LENGTH_LABELS.short },
        { value: "medium", label: LENGTH_LABELS.medium },
        { value: "long", label: LENGTH_LABELS.long },
      ]);
    }

    if (ui.form) {
      ui.form.addEventListener("submit", (event) => {
        event.preventDefault();
        visibleLimit = PAGE_SIZE;
        renderResults(true);
      });
    }

    if (ui.input) {
      ui.input.addEventListener("input", () => {
        window.clearTimeout(debounceTimer);
        debounceTimer = window.setTimeout(() => {
          visibleLimit = PAGE_SIZE;
          renderResults(true);
        }, 120);
      });
    }

    [ui.themeSelect, ui.gradeSelect, ui.lengthSelect, ui.poetSelect].forEach((sel) => {
      if (sel) {
        sel.addEventListener("change", () => {
          visibleLimit = PAGE_SIZE;
          renderResults(true);
        });
      }
    });

    container.addEventListener("click", (event) => {
      if (event.target.closest("[data-search-reset]")) {
        resetAll();
        return;
      }
      if (event.target.closest("[data-search-more]")) {
        visibleLimit += PAGE_SIZE;
        renderResults(false);
      }
    });

    window.addEventListener("popstate", () => {
      visibleLimit = PAGE_SIZE;
      applyFiltersToControls(readFiltersFromUrl());
      renderResults(false);
    });

    loadPreparedIndex(api)
      .then((entries) => {
        allEntries = entries;
        hydrateFilterOptions(entries);
        applyFiltersToControls(readFiltersFromUrl());
        renderResults(false);
      })
      .catch(() => {
        if (ui.statusEl) {
          ui.statusEl.textContent = "Не удалось загрузить поисковый индекс.";
        }
        ui.resultsEl.innerHTML =
          '<div class="empty-state">' +
          "  <h2>Поиск временно недоступен</h2>" +
          "  <p>Проверьте подключение или откройте разделы каталога напрямую.</p>" +
          '  <div class="empty-state-actions">' +
          '    <a class="btn btn--primary" href="' + api.escapeHtml(api.resolveUrl("/poets/")) + '">Каталог поэтов</a>' +
          '    <a class="btn" href="' + api.escapeHtml(api.resolveUrl("/alphabet/")) + '">Алфавитный указатель</a>' +
          "  </div>" +
          "</div>";
      });
  }

  // ---------------------------------------------------------------------------
  // Быстрый живой поиск на главной ([data-quick-search])
  // ---------------------------------------------------------------------------

  function initQuickSearch(api) {
    const forms = document.querySelectorAll("[data-quick-search]");
    if (!forms.length) {
      return;
    }

    forms.forEach((rootEl, qsIdx) => {
      const input =
        rootEl.querySelector("[data-quick-search-input]") ||
        rootEl.querySelector('input[name="q"]') ||
        rootEl.querySelector('input[type="search"]');
      if (!input) {
        return;
      }

      const listboxId = "quick-search-listbox-" + (qsIdx + 1);

      let dropdown = rootEl.querySelector("[data-quick-search-results]");
      if (!dropdown) {
        dropdown = document.createElement("div");
        dropdown.className = "quick-search-results";
        dropdown.setAttribute("data-quick-search-results", "");
        dropdown.hidden = true;
        rootEl.appendChild(dropdown);
      }

      let entries = null;
      let loading = false;
      let activeIndex = -1;
      let debounceTimer = null;

      function closeDropdown() {
        dropdown.hidden = true;
        activeIndex = -1;
        input.setAttribute("aria-expanded", "false");
        input.removeAttribute("aria-activedescendant");
      }

      function getOptionLinks() {
        return Array.from(dropdown.querySelectorAll('[role="option"]'));
      }

      function highlightOption(index) {
        const links = getOptionLinks();
        links.forEach((link, idx) => {
          const isSelected = idx === index;
          link.classList.toggle("is-highlighted", isSelected);
          link.setAttribute("aria-selected", isSelected ? "true" : "false");
        });
        if (index >= 0 && links[index] && links[index].id) {
          input.setAttribute("aria-activedescendant", links[index].id);
        } else {
          input.removeAttribute("aria-activedescendant");
        }
      }

      function ensureLoaded() {
        if (entries || loading) {
          return;
        }
        loading = true;
        loadPreparedIndex(api)
          .then((data) => {
            entries = data;
            loading = false;
            if (document.activeElement === input && input.value.trim()) {
              renderSuggestions(input.value);
            }
          })
          .catch(() => {
            loading = false;
          });
      }

      function renderSuggestions(rawQuery) {
        const query = String(rawQuery || "").trim();
        if (!query || query.length < 2) {
          closeDropdown();
          return;
        }
        if (!entries) {
          ensureLoaded();
          return;
        }

        const { results, tokens } = filterAndSearch(entries, { q: query });
        const searchPageUrl = api.resolveUrl("/search/") + "?q=" + encodeURIComponent(query);

        if (results.length === 0) {
          dropdown.innerHTML =
            '<div class="quick-search-empty">По запросу «' + api.escapeHtml(query) + "» ничего не найдено.</div>" +
            '<div class="quick-search-footer"><a href="' + api.escapeHtml(searchPageUrl) + '">Открыть расширенный поиск →</a></div>';
          dropdown.hidden = false;
          activeIndex = -1;
          input.setAttribute("aria-expanded", "true");
          input.removeAttribute("aria-activedescendant");
          return;
        }

        const top = results.slice(0, 6);
        const listHtml = top
          .map((entry, idx) => {
            const titleHtml = highlightText(entry.title, tokens, api.escapeHtml);
            const firstLineHtml = highlightText(entry.firstLine, tokens, api.escapeHtml);
            const optionId = listboxId + "-opt-" + idx;
            return (
              '<li class="quick-search-item" role="none">' +
              '  <a id="' + api.escapeHtml(optionId) + '" role="option" aria-selected="false" href="' + api.escapeHtml(entry.url) + '">' +
              '    <span class="quick-search-item-title">' + titleHtml + "</span>" +
              '    <span class="quick-search-item-meta">' + api.escapeHtml(entry.poetShort) + (entry.year ? ", " + api.escapeHtml(entry.year) : "") + "</span>" +
              (firstLineHtml ? '    <span class="quick-search-item-snippet">' + firstLineHtml + "</span>" : "") +
              "  </a>" +
              "</li>"
            );
          })
          .join("");

        const word = api.pluralizeRu(results.length, "результат", "результата", "результатов");
        dropdown.innerHTML =
          '<ul id="' + api.escapeHtml(listboxId) + '" class="quick-search-list" role="listbox" aria-label="Найденные стихотворения">' +
          listHtml +
          "</ul>" +
          '<div class="quick-search-footer">' +
          '  <a href="' + api.escapeHtml(searchPageUrl) + '">' +
          "    <span>Все результаты (" + results.length + " " + word + ")</span>" +
          '    <span aria-hidden="true">→</span>' +
          "  </a>" +
          "</div>";

        dropdown.hidden = false;
        activeIndex = -1;
        input.setAttribute("aria-expanded", "true");
        input.removeAttribute("aria-activedescendant");
      }

      input.setAttribute("role", "combobox");
      input.setAttribute("aria-autocomplete", "list");
      input.setAttribute("aria-expanded", "false");
      input.setAttribute("aria-controls", listboxId);

      input.addEventListener("focus", () => {
        ensureLoaded();
        if (input.value.trim().length >= 2) {
          renderSuggestions(input.value);
        }
      });

      input.addEventListener("input", () => {
        ensureLoaded();
        window.clearTimeout(debounceTimer);
        debounceTimer = window.setTimeout(() => renderSuggestions(input.value), 100);
      });

      input.addEventListener("keydown", (event) => {
        if (dropdown.hidden) {
          return;
        }
        const links = getOptionLinks();
        if (event.key === "ArrowDown") {
          event.preventDefault();
          activeIndex = Math.min(links.length - 1, activeIndex + 1);
          highlightOption(activeIndex);
        } else if (event.key === "ArrowUp") {
          event.preventDefault();
          activeIndex = Math.max(-1, activeIndex - 1);
          highlightOption(activeIndex);
        } else if (event.key === "Enter" && activeIndex >= 0 && links[activeIndex]) {
          event.preventDefault();
          window.location.href = links[activeIndex].getAttribute("href");
        } else if (event.key === "Escape") {
          closeDropdown();
        }
      });

      document.addEventListener("click", (event) => {
        if (!rootEl.contains(event.target)) {
          closeDropdown();
        }
      });

      if (rootEl.tagName === "FORM") {
        rootEl.addEventListener("submit", (event) => {
          const query = input.value.trim();
          const targetAction = api.resolveUrl("/search/");
          event.preventDefault();
          window.location.href = query
            ? targetAction + "?q=" + encodeURIComponent(query)
            : targetAction;
        });
      }
    });
  }

  function init() {
    const api = getApi();
    initSearchApp(api);
    initQuickSearch(api);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
