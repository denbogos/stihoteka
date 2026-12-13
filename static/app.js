/**
 * Стихотека — базовый клиентский модуль.
 * Управляет темой, размером шрифта, избранным, копированием, печатью,
 * карточкой «Стих дня», навигацией, регистрацией Service Worker и офлайн-индикатором.
 */
(function () {
  "use strict";

  const KEYS = Object.freeze({
    theme: "stihoteka:theme",
    fontSize: "stihoteka:fontSize",
    favorites: "stihoteka:favorites",
    progress: "stihoteka:progress",
  });

  const VALID_THEMES = ["light", "sepia", "dark"];
  const VALID_FONT_SIZES = ["sm", "md", "lg", "xl"];
  const THEME_COLORS = {
    light: "#7A1F2B",
    sepia: "#6E241C",
    dark: "#161412",
  };
  const FAVORITES_CACHE_NAME = "stihoteka-favorites-v1";
  const MONTHS_GENITIVE_RU = [
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
  ];

  // Безопасное хранилище с фолбэком в память для приватного режима браузера
  const memoryFallback = new Map();

  const storage = {
    get(key, fallback = null) {
      try {
        const value = window.localStorage.getItem(key);
        return value !== null ? value : fallback;
      } catch (_err) {
        return memoryFallback.has(key) ? memoryFallback.get(key) : fallback;
      }
    },
    set(key, value) {
      const str = String(value);
      memoryFallback.set(key, str);
      try {
        window.localStorage.setItem(key, str);
        return true;
      } catch (_err) {
        return false;
      }
    },
    remove(key) {
      memoryFallback.delete(key);
      try {
        window.localStorage.removeItem(key);
        return true;
      } catch (_err) {
        return false;
      }
    },
    getJson(key, fallback) {
      const raw = this.get(key, null);
      if (!raw) {
        return fallback;
      }
      try {
        const parsed = JSON.parse(raw);
        return parsed !== null && parsed !== undefined ? parsed : fallback;
      } catch (_err) {
        return fallback;
      }
    },
    setJson(key, value) {
      try {
        return this.set(key, JSON.stringify(value));
      } catch (_err) {
        return false;
      }
    },
  };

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

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function pluralizeRu(count, one, few, many) {
    const absN = Math.abs(Number(count) || 0);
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
  }

  // Единый кэшируемый загрузчик search-index.json
  let searchIndexPromise = null;

  function loadSearchIndex() {
    if (!searchIndexPromise) {
      const url = resolveUrl("/search-index.json");
      searchIndexPromise = fetch(url, { credentials: "same-origin" })
        .then((response) => {
          if (!response.ok) {
            throw new Error("HTTP " + response.status);
          }
          return response.json();
        })
        .then((data) => (Array.isArray(data) ? data : []))
        .catch((err) => {
          searchIndexPromise = null;
          throw err;
        });
    }
    return searchIndexPromise;
  }

  // Тост-уведомления (aria-live="polite")
  let toastRegion = null;

  function ensureToastRegion() {
    if (toastRegion && document.body.contains(toastRegion)) {
      return toastRegion;
    }
    toastRegion = document.querySelector(".toast-region");
    if (!toastRegion) {
      toastRegion = document.createElement("div");
      toastRegion.className = "toast-region";
      toastRegion.setAttribute("role", "status");
      toastRegion.setAttribute("aria-live", "polite");
      toastRegion.setAttribute("aria-atomic", "true");
      document.body.appendChild(toastRegion);
    }
    return toastRegion;
  }

  function showToast(message) {
    if (!message || !document.body) {
      return;
    }
    const region = ensureToastRegion();
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    region.appendChild(toast);

    window.requestAnimationFrame(() => {
      toast.classList.add("is-visible");
    });

    window.setTimeout(() => {
      toast.classList.remove("is-visible");
      window.setTimeout(() => {
        if (toast.parentNode) {
          toast.parentNode.removeChild(toast);
        }
      }, 220);
    }, 2600);
  }

  // ---------------------------------------------------------------------------
  // Тема оформления и размер шрифта
  // ---------------------------------------------------------------------------

  function getCurrentTheme() {
    const saved = storage.get(KEYS.theme, "");
    if (VALID_THEMES.includes(saved)) {
      return saved;
    }
    const attr = document.documentElement.getAttribute("data-theme") || "";
    return VALID_THEMES.includes(attr) ? attr : "light";
  }

  function applyTheme(theme, persist = true) {
    const next = VALID_THEMES.includes(theme) ? theme : "light";
    document.documentElement.setAttribute("data-theme", next);
    if (persist) {
      storage.set(KEYS.theme, next);
    }

    const themeMeta = document.querySelector('meta[name="theme-color"]');
    if (themeMeta && THEME_COLORS[next]) {
      themeMeta.setAttribute("content", THEME_COLORS[next]);
    }

    document.querySelectorAll("[data-theme-btn]").forEach((btn) => {
      const value = btn.getAttribute("data-theme-btn") || btn.getAttribute("data-theme") || "";
      const active = value === next;
      btn.setAttribute("aria-pressed", active ? "true" : "false");
      btn.classList.toggle("is-active", active);
    });
  }

  function getCurrentFontSize() {
    const saved = storage.get(KEYS.fontSize, "");
    if (VALID_FONT_SIZES.includes(saved)) {
      return saved;
    }
    const attr = document.documentElement.getAttribute("data-font-size") || "";
    return VALID_FONT_SIZES.includes(attr) ? attr : "md";
  }

  function applyFontSize(size, persist = true) {
    const next = VALID_FONT_SIZES.includes(size) ? size : "md";
    document.documentElement.setAttribute("data-font-size", next);
    if (persist) {
      storage.set(KEYS.fontSize, next);
    }

    document.querySelectorAll("[data-font-btn]").forEach((btn) => {
      const value = btn.getAttribute("data-font-btn") || btn.getAttribute("data-font-size") || "";
      const active = value === next;
      btn.setAttribute("aria-pressed", active ? "true" : "false");
      btn.classList.toggle("is-active", active);
    });
  }

  function bindReadingPreferences() {
    applyTheme(getCurrentTheme(), false);
    applyFontSize(getCurrentFontSize(), false);

    document.addEventListener("click", (event) => {
      const themeBtn = event.target.closest("[data-theme-btn]");
      if (themeBtn) {
        const value = themeBtn.getAttribute("data-theme-btn") || themeBtn.getAttribute("data-theme");
        if (value) {
          applyTheme(value, true);
        }
        return;
      }

      const fontBtn = event.target.closest("[data-font-btn]");
      if (fontBtn) {
        const value = fontBtn.getAttribute("data-font-btn") || fontBtn.getAttribute("data-font-size");
        if (value) {
          applyFontSize(value, true);
        }
        return;
      }

      const stepBtn = event.target.closest("[data-font-step]");
      if (stepBtn) {
        const direction = stepBtn.getAttribute("data-font-step");
        const idx = VALID_FONT_SIZES.indexOf(getCurrentFontSize());
        const nextIdx =
          direction === "inc"
            ? Math.min(VALID_FONT_SIZES.length - 1, idx + 1)
            : Math.max(0, idx - 1);
        applyFontSize(VALID_FONT_SIZES[nextIdx], true);
      }
    });
  }

  // ---------------------------------------------------------------------------
  // Прогресс заучивания (stihoteka:progress)
  // ---------------------------------------------------------------------------

  function getProgress() {
    const raw = storage.getJson(KEYS.progress, {});
    return raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {};
  }

  function isPoemLearned(poemId) {
    if (!poemId) {
      return false;
    }
    const progress = getProgress();
    const entry = progress[poemId];
    return Boolean(entry && (entry === true || entry.learned === true));
  }

  function setPoemLearned(poemId, learned) {
    if (!poemId) {
      return false;
    }
    const progress = getProgress();
    if (learned) {
      progress[poemId] = {
        learned: true,
        updatedAt: new Date().toISOString(),
      };
    } else {
      delete progress[poemId];
    }
    storage.setJson(KEYS.progress, progress);
    syncLearnedBadges();
    return Boolean(learned);
  }

  function syncLearnedBadges() {
    document.querySelectorAll("[data-learned-badge]").forEach((el) => {
      const root = el.closest("[data-poem-root]");
      const id = el.getAttribute("data-learned-badge") || (root ? root.getAttribute("data-poem-id") : "");
      if (!id) {
        return;
      }
      el.hidden = !isPoemLearned(id);
    });
  }

  // ---------------------------------------------------------------------------
  // Избранное (stihoteka:favorites) и Cache API
  // ---------------------------------------------------------------------------

  function normalizeFavoriteEntry(entry) {
    if (typeof entry === "string" && entry.trim()) {
      const id = entry.trim();
      return {
        id,
        title: id,
        poet: "",
        url: resolveUrl("/poems/" + id + "/"),
        firstLine: "",
        lineCount: 0,
        addedAt: "",
      };
    }
    if (!entry || typeof entry !== "object" || !entry.id) {
      return null;
    }
    return {
      id: String(entry.id),
      title: String(entry.title || entry.id),
      poet: String(entry.poet || ""),
      url: entry.url ? resolveUrl(String(entry.url)) : resolveUrl("/poems/" + entry.id + "/"),
      firstLine: String(entry.firstLine || ""),
      lineCount: Number(entry.lineCount) || 0,
      addedAt: String(entry.addedAt || ""),
    };
  }

  function getFavorites() {
    const raw = storage.getJson(KEYS.favorites, []);
    if (!Array.isArray(raw)) {
      return [];
    }
    const seen = new Set();
    const result = [];
    for (const item of raw) {
      const norm = normalizeFavoriteEntry(item);
      if (norm && !seen.has(norm.id)) {
        seen.add(norm.id);
        result.push(norm);
      }
    }
    return result;
  }

  function saveFavorites(list) {
    storage.setJson(KEYS.favorites, list);
    syncFavoritesUI();
  }

  function isFavorite(poemId) {
    if (!poemId) {
      return false;
    }
    return getFavorites().some((item) => item.id === poemId);
  }

  function cacheFavoritePage(url) {
    if (!url || !("caches" in window)) {
      return;
    }
    if (window.location.protocol !== "http:" && window.location.protocol !== "https:") {
      return;
    }
    try {
      const resolved = resolveUrl(url);
      window.caches
        .open(FAVORITES_CACHE_NAME)
        .then((cache) => cache.add(resolved))
        .catch(() => {
          // Игнорируем сбой кэширования в офлайне или ограниченном окружении
        });
    } catch (_err) {
      // Безопасно пропускаем
    }
  }

  function uncacheFavoritePage(url) {
    if (!url || !("caches" in window)) {
      return;
    }
    try {
      const resolved = resolveUrl(url);
      window.caches
        .open(FAVORITES_CACHE_NAME)
        .then((cache) => cache.delete(resolved))
        .catch(() => {});
    } catch (_err) {
      // Безопасно пропускаем
    }
  }

  function toggleFavorite(poemMeta) {
    if (!poemMeta || !poemMeta.id) {
      return false;
    }
    const id = String(poemMeta.id);
    const list = getFavorites();
    const existingIndex = list.findIndex((item) => item.id === id);

    if (existingIndex >= 0) {
      const [removed] = list.splice(existingIndex, 1);
      saveFavorites(list);
      uncacheFavoritePage(removed.url);
      showToast("Стих удалён из избранного");
      return false;
    }

    const entry = {
      id,
      title: String(poemMeta.title || id),
      poet: String(poemMeta.poet || ""),
      url: resolveUrl(poemMeta.url || "/poems/" + id + "/"),
      firstLine: String(poemMeta.firstLine || ""),
      lineCount: Number(poemMeta.lineCount) || 0,
      addedAt: new Date().toISOString(),
    };
    list.unshift(entry);
    saveFavorites(list);
    cacheFavoritePage(entry.url);
    showToast("Стих добавлен в избранное");
    return true;
  }

  function removeFavoriteById(poemId) {
    const list = getFavorites();
    const target = list.find((item) => item.id === poemId);
    const next = list.filter((item) => item.id !== poemId);
    if (next.length !== list.length) {
      saveFavorites(next);
      if (target) {
        uncacheFavoritePage(target.url);
      }
      showToast("Стих удалён из избранного");
    }
  }

  function extractPoemMetaFromElement(trigger) {
    const root = trigger.closest("[data-poem-root]");
    const id =
      trigger.getAttribute("data-poem-id") ||
      (root ? root.getAttribute("data-poem-id") : "") ||
      "";
    if (!id) {
      return null;
    }
    const title =
      trigger.getAttribute("data-poem-title") ||
      (root ? root.getAttribute("data-poem-title") : "") ||
      document.title;
    const poet =
      trigger.getAttribute("data-poem-poet") ||
      (root ? root.getAttribute("data-poem-poet") : "") ||
      "";
    const url =
      trigger.getAttribute("data-poem-url") ||
      (root ? root.getAttribute("data-poem-url") : "") ||
      window.location.pathname;
    const firstLine =
      trigger.getAttribute("data-poem-first-line") ||
      (root ? root.getAttribute("data-poem-first-line") : "") ||
      "";
    const lineCount =
      Number(
        trigger.getAttribute("data-poem-lines") ||
          (root ? root.getAttribute("data-poem-lines") : 0)
      ) || 0;

    return { id, title, poet, url, firstLine, lineCount };
  }

  function syncFavoritesUI() {
    const favorites = getFavorites();
    const favIds = new Set(favorites.map((item) => item.id));
    const count = favorites.length;

    document.querySelectorAll("[data-fav-count]").forEach((badge) => {
      badge.textContent = String(count);
      badge.setAttribute("data-empty", count === 0 ? "true" : "false");
    });

    document.querySelectorAll("[data-fav-toggle]").forEach((btn) => {
      const meta = extractPoemMetaFromElement(btn);
      if (!meta) {
        return;
      }
      const active = favIds.has(meta.id);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
      btn.classList.toggle("is-active", active);
      const labelEl = btn.querySelector("[data-fav-label]");
      const labelText = active ? "В избранном" : "В избранное";
      if (labelEl) {
        labelEl.textContent = labelText;
      } else {
        btn.textContent = (active ? "★ " : "☆ ") + labelText;
      }
    });

    renderFavoritesPage();
  }

  function renderFavoritesPage() {
    const container = document.querySelector("[data-favorites-list]");
    if (!container) {
      return;
    }

    const favorites = getFavorites();
    const summaryEl = document.querySelector("[data-favorites-summary]");
    const clearBtn = document.querySelector("[data-favorites-clear]");

    if (summaryEl) {
      if (favorites.length === 0) {
        summaryEl.textContent = "Список избранного пока пуст";
      } else {
        const word = pluralizeRu(
          favorites.length,
          "стихотворение",
          "стихотворения",
          "стихотворений"
        );
        summaryEl.textContent = "Сохранено " + favorites.length + " " + word;
      }
    }

    if (clearBtn) {
      clearBtn.hidden = favorites.length === 0;
    }

    if (favorites.length === 0) {
      container.innerHTML =
        '<div class="empty-state">' +
        '  <div class="empty-state-icon" aria-hidden="true">☆</div>' +
        "  <h2>В избранном пока нет стихов</h2>" +
        "  <p>Нажимайте кнопку «В избранное» на странице любого стихотворения — оно сохранится здесь и будет доступно для быстрого повторения даже без интернета.</p>" +
        '  <div class="empty-state-actions">' +
        '    <a class="btn btn--primary" href="' + escapeHtml(resolveUrl("/poets/")) + '">Выбрать поэта</a>' +
        '    <a class="btn" href="' + escapeHtml(resolveUrl("/grades/")) + '">Школьная программа</a>' +
        '    <a class="btn" href="' + escapeHtml(resolveUrl("/search/")) + '">Поиск по стихам</a>' +
        "  </div>" +
        "</div>";
      return;
    }

    const cardsHtml = favorites
      .map((item) => {
        const poemUrl = resolveUrl(item.url || "/poems/" + item.id + "/");
        const trainerUrl = poemUrl + "#trainer";
        const learned = isPoemLearned(item.id);
        const linesLabel =
          item.lineCount > 0
            ? '<span class="badge">' +
              escapeHtml(item.lineCount) +
              " " +
              pluralizeRu(item.lineCount, "строка", "строки", "строк") +
              "</span>"
            : "";
        const learnedBadge = learned
          ? '<span class="badge badge--learned">Выучено</span>'
          : "";
        const excerptHtml = item.firstLine
          ? '<p class="card-excerpt">' + escapeHtml(item.firstLine) + "</p>"
          : "";

        return (
          '<article class="card" data-fav-card="' + escapeHtml(item.id) + '">' +
          '  <h3 class="card-title"><a href="' + escapeHtml(poemUrl) + '">' + escapeHtml(item.title) + "</a></h3>" +
          '  <div class="card-meta">' +
          (item.poet ? "<span>" + escapeHtml(item.poet) + "</span>" : "") +
          linesLabel +
          learnedBadge +
          "  </div>" +
          excerptHtml +
          '  <div class="card-actions">' +
          '    <a class="btn btn--primary btn--sm" href="' + escapeHtml(trainerUrl) + '">Учить</a>' +
          '    <a class="btn btn--sm" href="' + escapeHtml(poemUrl) + '">Читать</a>' +
          '    <button type="button" class="btn btn--ghost btn--sm" data-fav-remove="' + escapeHtml(item.id) + '">Удалить</button>' +
          "  </div>" +
          "</article>"
        );
      })
      .join("");

    container.innerHTML = '<div class="card-grid">' + cardsHtml + "</div>";
  }

  function hydrateFavoritesMetadata() {
    const container = document.querySelector("[data-favorites-list]");
    if (!container) {
      return;
    }
    const favorites = getFavorites();
    const needsEnrichment = favorites.some((item) => !item.poet || !item.firstLine);
    if (!needsEnrichment) {
      return;
    }

    loadSearchIndex()
      .then((items) => {
        const byId = new Map(items.map((item) => [item.id, item]));
        let changed = false;
        const enriched = favorites.map((fav) => {
          const match = byId.get(fav.id);
          if (!match) {
            return fav;
          }
          const updated = {
            ...fav,
            title: match.title || fav.title,
            poet: match.poet_short || match.poet_name || fav.poet,
            url: match.url ? resolveUrl(match.url) : fav.url,
            firstLine: match.first_line || fav.firstLine,
            lineCount: match.line_count || fav.lineCount,
          };
          if (
            updated.title !== fav.title ||
            updated.poet !== fav.poet ||
            updated.firstLine !== fav.firstLine ||
            updated.lineCount !== fav.lineCount
          ) {
            changed = true;
          }
          return updated;
        });
        if (changed) {
          saveFavorites(enriched);
        }
      })
      .catch(() => {
        // Офлайн или нет индекса — оставляем локальные данные
      });
  }

  function bindFavoritesActions() {
    document.addEventListener("click", (event) => {
      const toggleBtn = event.target.closest("[data-fav-toggle]");
      if (toggleBtn) {
        const meta = extractPoemMetaFromElement(toggleBtn);
        if (meta) {
          toggleFavorite(meta);
        }
        return;
      }

      const removeBtn = event.target.closest("[data-fav-remove]");
      if (removeBtn) {
        const id = removeBtn.getAttribute("data-fav-remove");
        if (id) {
          removeFavoriteById(id);
        }
        return;
      }

      const clearBtn = event.target.closest("[data-favorites-clear]");
      if (clearBtn) {
        const current = getFavorites();
        current.forEach((item) => uncacheFavoritePage(item.url));
        saveFavorites([]);
        showToast("Избранное очищено");
      }
    });

    syncFavoritesUI();
    hydrateFavoritesMetadata();
  }

  // ---------------------------------------------------------------------------
  // Копирование стихотворения и печать
  // ---------------------------------------------------------------------------

  function readPoemTextForCopy() {
    const dataScript = document.getElementById("poem-data");
    if (dataScript) {
      try {
        const payload = JSON.parse(dataScript.textContent || "{}");
        if (payload && Array.isArray(payload.stanzas) && payload.stanzas.length > 0) {
          const headerParts = [];
          if (payload.title) {
            headerParts.push(payload.title);
          }
          if (payload.poet) {
            headerParts.push(payload.poet);
          }
          const body = payload.stanzas
            .map((stanza) => (Array.isArray(stanza) ? stanza.join("\n") : ""))
            .filter(Boolean)
            .join("\n\n");
          return headerParts.length > 0 ? headerParts.join(" — ") + "\n\n" + body : body;
        }
      } catch (_err) {
        // Переходим к фолбэку из DOM
      }
    }

    const poemTextEl =
      document.querySelector("[data-poem-text]") || document.querySelector(".poem-text");
    if (!poemTextEl) {
      return "";
    }
    const root = poemTextEl.closest("[data-poem-root]");
    const title = root ? root.getAttribute("data-poem-title") || "" : "";
    const poet = root ? root.getAttribute("data-poem-poet") || "" : "";
    const stanzas = poemTextEl.querySelectorAll(".poem-stanza");
    let body = "";
    if (stanzas.length > 0) {
      body = Array.from(stanzas)
        .map((stanza) => {
          const lines = stanza.querySelectorAll(".poem-line");
          if (lines.length > 0) {
            return Array.from(lines)
              .map((line) => line.textContent.trim())
              .join("\n");
          }
          return stanza.textContent.trim();
        })
        .filter(Boolean)
        .join("\n\n");
    } else {
      body = poemTextEl.textContent.trim();
    }
    if (title && poet) {
      return title + " — " + poet + "\n\n" + body;
    }
    return body;
  }

  function copyWithFallback(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function" && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(
        () =>
          new Promise((resolve, reject) => {
            try {
              execCommandCopy(text);
              resolve();
            } catch (err) {
              reject(err);
            }
          })
      );
    }
    return new Promise((resolve, reject) => {
      try {
        execCommandCopy(text);
        resolve();
      } catch (err) {
        reject(err);
      }
    });
  }

  function execCommandCopy(text) {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.top = "-9999px";
    textarea.style.left = "-9999px";
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();
    let ok = false;
    try {
      ok = document.execCommand("copy");
    } catch (_err) {
      ok = false;
    }
    document.body.removeChild(textarea);
    if (!ok) {
      throw new Error("Copy command failed");
    }
  }

  function bindCopyAndPrint() {
    document.addEventListener("click", (event) => {
      const copyBtn = event.target.closest("[data-copy-poem]");
      if (copyBtn) {
        const text = readPoemTextForCopy();
        if (!text) {
          showToast("Не удалось найти текст стихотворения");
          return;
        }
        copyWithFallback(text)
          .then(() => {
            showToast("Стих скопирован в буфер обмена");
            copyBtn.classList.add("is-copied");
            window.setTimeout(() => copyBtn.classList.remove("is-copied"), 1800);
          })
          .catch(() => {
            showToast("Скопировать автоматически не удалось — выделите текст вручную");
          });
        return;
      }

      const printBtn = event.target.closest("[data-print-poem]");
      if (printBtn) {
        window.print();
      }
    });
  }

  // ---------------------------------------------------------------------------
  // «Стих дня» ([data-poem-of-day]) — детерминированный выбор по локальной дате
  // ---------------------------------------------------------------------------

  function hashStringFNV1a(str) {
    let hash = 2166136261;
    for (let i = 0; i < str.length; i += 1) {
      hash ^= str.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return hash >>> 0;
  }

  function getLocalDateInfo() {
    const now = new Date();
    const year = now.getFullYear();
    const month = now.getMonth() + 1;
    const day = now.getDate();
    const isoDate =
      String(year) +
      "-" +
      String(month).padStart(2, "0") +
      "-" +
      String(day).padStart(2, "0");
    const humanDate = day + " " + MONTHS_GENITIVE_RU[now.getMonth()];
    return { isoDate, humanDate };
  }

  function initPoemOfDay() {
    const container = document.querySelector("[data-poem-of-day]");
    if (!container) {
      return;
    }

    const { isoDate, humanDate } = getLocalDateInfo();

    loadSearchIndex()
      .then((items) => {
        if (!items || items.length === 0) {
          return;
        }
        const idx = hashStringFNV1a("stihoteka-pod:" + isoDate) % items.length;
        const poem = items[idx];
        const poemUrl = resolveUrl(poem.url || "/poems/" + poem.id + "/");
        const trainerUrl = poemUrl + "#trainer";
        const poetLabel = poem.poet_short || poem.poet_name || "";
        const yearLabel = poem.year ? ", " + poem.year : "";
        const excerpt = poem.snippet || poem.first_line || "";
        const favActive = isFavorite(poem.id);

        container.innerHTML =
          '<div class="poem-of-day-head">' +
          '  <span class="eyebrow">Стих дня</span>' +
          '  <span class="poem-of-day-date">' + escapeHtml(humanDate) + "</span>" +
          "</div>" +
          '<h2 class="poem-of-day-title"><a href="' + escapeHtml(poemUrl) + '">' + escapeHtml(poem.title) + "</a></h2>" +
          '<p class="poem-of-day-poet">' + escapeHtml(poetLabel + yearLabel) + "</p>" +
          (excerpt ? '<blockquote class="poem-of-day-excerpt">' + escapeHtml(excerpt) + "</blockquote>" : "") +
          '<div class="poem-of-day-actions">' +
          '  <a class="btn btn--primary btn--sm" href="' + escapeHtml(poemUrl) + '">Читать</a>' +
          '  <a class="btn btn--gold btn--sm" href="' + escapeHtml(trainerUrl) + '">Учить наизусть</a>' +
          '  <button type="button" class="btn btn--sm' + (favActive ? " is-active" : "") + '"' +
          '    data-fav-toggle' +
          '    data-poem-id="' + escapeHtml(poem.id) + '"' +
          '    data-poem-title="' + escapeHtml(poem.title) + '"' +
          '    data-poem-poet="' + escapeHtml(poetLabel) + '"' +
          '    data-poem-url="' + escapeHtml(poemUrl) + '"' +
          '    data-poem-first-line="' + escapeHtml(poem.first_line || "") + '"' +
          '    data-poem-lines="' + escapeHtml(poem.line_count || 0) + '"' +
          '    aria-pressed="' + (favActive ? "true" : "false") + '">' +
          '    <span data-fav-label>' + (favActive ? "В избранном" : "В избранное") + "</span>" +
          "  </button>" +
          "</div>";
      })
      .catch(() => {
        // Если search-index.json недоступен, сохраняем предрендеренный HTML-фолбэк без изменений
      });
  }

  // ---------------------------------------------------------------------------
  // Мягкая пагинация и быстрый фильтр для длинных списков (>40 карточек)
  // ---------------------------------------------------------------------------

  function normalizeListFilter(value) {
    return String(value == null ? "" : value)
      .toLowerCase()
      .replace(/ё/g, "е")
      .trim();
  }

  function initCollapsibleLists() {
    const containers = document.querySelectorAll("[data-collapsible-list]");
    if (!containers.length) {
      return;
    }

    containers.forEach((container) => {
      const pageSize = Math.max(1, Number(container.getAttribute("data-page-size")) || 40);
      const cards = Array.from(container.querySelectorAll(".card"));
      if (cards.length <= pageSize) {
        return;
      }

      const items = cards.map((card) => ({
        el: card,
        haystack: normalizeListFilter(card.textContent || ""),
      }));

      let visibleLimit = pageSize;
      let query = "";

      const toolbar = document.createElement("div");
      toolbar.className = "list-toolbar";

      const filterInput = document.createElement("input");
      filterInput.type = "search";
      filterInput.className = "list-filter-input";
      filterInput.placeholder = "Быстрый фильтр по списку…";
      filterInput.setAttribute("aria-label", "Быстрый фильтр по списку");

      const countEl = document.createElement("span");
      countEl.className = "list-count";
      countEl.setAttribute("aria-live", "polite");

      toolbar.appendChild(filterInput);
      toolbar.appendChild(countEl);
      container.insertBefore(toolbar, container.firstChild);

      const moreWrap = document.createElement("div");
      moreWrap.className = "list-more-wrap";

      const moreBtn = document.createElement("button");
      moreBtn.type = "button";
      moreBtn.className = "btn list-load-more";
      moreWrap.appendChild(moreBtn);
      container.appendChild(moreWrap);

      function render() {
        const matched = [];
        for (const item of items) {
          const isMatch = !query || item.haystack.includes(query);
          if (isMatch) {
            matched.push(item.el);
          } else {
            item.el.hidden = true;
          }
        }

        const shown = Math.min(matched.length, visibleLimit);
        for (let i = 0; i < matched.length; i += 1) {
          matched[i].hidden = i >= visibleLimit;
        }

        countEl.textContent = "Показано " + shown + " из " + matched.length;
        const remaining = matched.length - shown;
        if (remaining > 0) {
          moreWrap.hidden = false;
          moreBtn.textContent = "Показать ещё (осталось " + remaining + ")";
        } else {
          moreWrap.hidden = true;
        }
      }

      filterInput.addEventListener("input", () => {
        query = normalizeListFilter(filterInput.value);
        visibleLimit = pageSize;
        render();
      });

      moreBtn.addEventListener("click", () => {
        visibleLimit += pageSize;
        render();
      });

      render();
    });
  }

  // ---------------------------------------------------------------------------
  // Мобильная навигация, PWA Service Worker и офлайн-баннер
  // ---------------------------------------------------------------------------

  function initMobileNav() {
    const toggle = document.querySelector("[data-nav-toggle]");
    const menu = document.querySelector("[data-nav-menu]");
    if (!toggle || !menu) {
      return;
    }

    function setOpen(open) {
      menu.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }

    toggle.addEventListener("click", () => {
      setOpen(!menu.classList.contains("is-open"));
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && menu.classList.contains("is-open")) {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  function initOfflineIndicator() {
    let banner = document.querySelector("[data-offline-banner]");
    if (!banner && document.body) {
      banner = document.createElement("div");
      banner.className = "offline-banner";
      banner.setAttribute("data-offline-banner", "");
      banner.setAttribute("role", "status");
      banner.setAttribute("aria-live", "polite");
      banner.textContent = "Нет подключения к сети — доступны сохранённые и ранее открытые стихи.";
      banner.hidden = true;
      const header = document.querySelector(".site-header");
      if (header && header.parentNode) {
        header.parentNode.insertBefore(banner, header.nextSibling);
      } else {
        document.body.insertBefore(banner, document.body.firstChild);
      }
    }

    function updateStatus() {
      if (!banner) {
        return;
      }
      const isOffline = typeof navigator.onLine === "boolean" && !navigator.onLine;
      banner.hidden = !isOffline;
    }

    window.addEventListener("online", () => {
      updateStatus();
      showToast("Подключение к сети восстановлено");
    });
    window.addEventListener("offline", updateStatus);
    updateStatus();
  }

  function registerServiceWorker() {
    if (!("serviceWorker" in navigator)) {
      return;
    }
    if (window.location.protocol !== "http:" && window.location.protocol !== "https:") {
      return;
    }
    window.addEventListener("load", () => {
      const swUrl = resolveUrl("/sw.js");
      const scope = resolveUrl("/");
      navigator.serviceWorker.register(swUrl, { scope }).catch(() => {
        // Регистрация SW не критична для чтения
      });
    });
  }

  // Синхронизация между вкладками браузера
  function bindStorageSync() {
    window.addEventListener("storage", (event) => {
      if (event.key === KEYS.theme) {
        applyTheme(getCurrentTheme(), false);
      } else if (event.key === KEYS.fontSize) {
        applyFontSize(getCurrentFontSize(), false);
      } else if (event.key === KEYS.favorites) {
        syncFavoritesUI();
      } else if (event.key === KEYS.progress) {
        syncLearnedBadges();
        renderFavoritesPage();
      }
    });
  }

  // Публичный API для других модулей (trainer.js, search.js)
  window.Stihoteka = {
    KEYS,
    storage,
    getBasePath,
    resolveUrl,
    escapeHtml,
    pluralizeRu,
    loadSearchIndex,
    showToast,
    applyTheme,
    applyFontSize,
    getFavorites,
    isFavorite,
    toggleFavorite,
    getProgress,
    isPoemLearned,
    setPoemLearned,
    syncLearnedBadges,
  };

  function init() {
    bindReadingPreferences();
    bindFavoritesActions();
    bindCopyAndPrint();
    syncLearnedBadges();
    initPoemOfDay();
    initCollapsibleLists();
    initMobileNav();
    initOfflineIndicator();
    registerServiceWorker();
    bindStorageSync();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
