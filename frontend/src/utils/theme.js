/** Everyday themes — good defaults for daily use */
export const EVERYDAY_THEMES = [
  {
    id: "balanced",
    label: "Balanced",
    hint: "Coral & teal",
    swatch: ["#e8a898", "#4a7c8c"],
  },
  {
    id: "warm",
    label: "Warm",
    hint: "Terracotta & sage",
    swatch: ["#e8a878", "#6b8f71"],
  },
  {
    id: "calm",
    label: "Calm",
    hint: "Teal & sand",
    swatch: ["#5cb8b8", "#c4a882"],
  },
];

/** Showcase themes — tap to preview on the live app (also work as ?theme=…) */
export const SHOWCASE_THEMES = [
  {
    id: "dracula",
    label: "Dracula",
    hint: "Purple & pink",
    swatch: ["#bd93f9", "#ff79c6"],
  },
  {
    id: "catppuccin",
    label: "Catppuccin",
    hint: "Dark mocha",
    swatch: ["#cba6f7", "#89b4fa"],
  },
  {
    id: "latte",
    label: "Latte",
    hint: "Light & soft",
    swatch: ["#8839ef", "#1e66f5"],
  },
  {
    id: "rose-pine",
    label: "Rosé Pine",
    hint: "Dusky rose",
    swatch: ["#ebbcba", "#c4a7e7"],
  },
  {
    id: "nord",
    label: "Nord",
    hint: "Arctic frost",
    swatch: ["#88c0d0", "#5e81ac"],
  },
  {
    id: "gruvbox",
    label: "Gruvbox",
    hint: "Retro warm",
    swatch: ["#fe8019", "#d3869b"],
  },
  {
    id: "tokyo-night",
    label: "Tokyo Night",
    hint: "Neon dusk",
    swatch: ["#bb9af7", "#7aa2f7"],
  },
  {
    id: "everforest",
    label: "Everforest",
    hint: "Forest calm",
    swatch: ["#a7c080", "#e69875"],
  },
  {
    id: "solarized",
    label: "Solarized",
    hint: "Warm light",
    swatch: ["#268bd2", "#2aa198"],
  },
  {
    id: "ayu",
    label: "Ayu",
    hint: "Mirage gold",
    swatch: ["#ffcc66", "#95e6cb"],
  },
];

export const THEMES = [...EVERYDAY_THEMES, ...SHOWCASE_THEMES];

const THEME_ALIASES = {
  catpuccino: "catppuccin",
  catppuccino: "catppuccin",
  "catppuccin-latte": "latte",
  tokyo: "tokyo-night",
  rosepine: "rose-pine",
  "gruvbox-dark": "gruvbox",
  "solarized-light": "solarized",
  "ayu-mirage": "ayu",
};

const STORAGE_KEY = "wishlist-theme";
const DEFAULT_THEME = "balanced";

export function normalizeThemeId(id) {
  if (!id) return null;
  const key = String(id).toLowerCase();
  return THEME_ALIASES[key] || key;
}

export function isValidTheme(id) {
  const normalized = normalizeThemeId(id);
  return THEMES.some((theme) => theme.id === normalized);
}

export function getStoredTheme() {
  const params = new URLSearchParams(window.location.search);
  const fromUrl = params.get("theme");
  if (fromUrl && isValidTheme(fromUrl)) {
    return normalizeThemeId(fromUrl);
  }

  const stored = localStorage.getItem(STORAGE_KEY);
  if (stored && isValidTheme(stored)) {
    return normalizeThemeId(stored);
  }

  return DEFAULT_THEME;
}

export function applyTheme(themeId) {
  const normalized = normalizeThemeId(themeId);
  const id = isValidTheme(normalized) ? normalized : DEFAULT_THEME;
  document.documentElement.dataset.theme = id;
  localStorage.setItem(STORAGE_KEY, id);
  return id;
}

export function initTheme() {
  return applyTheme(getStoredTheme());
}

export function swatchStyle(theme) {
  const [a, b] = theme.swatch || ["#ccc", "#999"];
  return { background: `linear-gradient(135deg, ${a} 0%, ${b} 100%)` };
}
