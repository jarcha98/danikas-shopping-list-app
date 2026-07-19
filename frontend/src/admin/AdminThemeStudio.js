import { useEffect, useState } from "react";
import {
  EVERYDAY_THEMES,
  SHOWCASE_THEMES,
  applyTheme,
  getStoredTheme,
  swatchStyle,
} from "../utils/theme";
import AdminBlock from "./AdminBlock";

function ThemeOption({ theme, isActive, onPick, compact = false }) {
  return (
    <button
      type="button"
      className={`theme-studio__option${compact ? " theme-studio__option--compact" : ""}${
        isActive ? " theme-studio__option--active" : ""
      }`}
      onClick={() => onPick(theme.id)}
      aria-pressed={isActive}
      title={theme.hint}
    >
      <span
        className="theme-studio__swatch"
        style={swatchStyle(theme)}
        aria-hidden="true"
      />
      <span className="theme-studio__name">{theme.label}</span>
      {!compact && <span className="theme-studio__hint">{theme.hint}</span>}
    </button>
  );
}

/** Live theme picker — preview colours on the real app, then lock in a favourite */
export default function AdminThemeStudio({ showBlockChrome = true }) {
  const [activeTheme, setActiveTheme] = useState(getStoredTheme);

  useEffect(() => {
    setActiveTheme(getStoredTheme());
  }, []);

  const handlePick = (themeId) => {
    applyTheme(themeId);
    setActiveTheme(themeId);
  };

  const studio = (
    <div className="theme-studio" aria-label="Theme studio">
      <p className="theme-studio__section-title">Everyday</p>
      <div className="theme-studio__options theme-studio__options--everyday">
        {EVERYDAY_THEMES.map((theme) => (
          <ThemeOption
            key={theme.id}
            theme={theme}
            isActive={activeTheme === theme.id}
            onPick={handlePick}
          />
        ))}
      </div>

      <p className="theme-studio__section-title">More styles</p>
      <div className="theme-studio__scroll">
        {SHOWCASE_THEMES.map((theme) => (
          <ThemeOption
            key={theme.id}
            theme={theme}
            isActive={activeTheme === theme.id}
            onPick={handlePick}
            compact
          />
        ))}
      </div>

      <p className="theme-studio__foot">
        Active: <strong>{activeTheme}</strong> — share via{" "}
        <code>?theme={activeTheme}</code>
      </p>
    </div>
  );

  if (!showBlockChrome) {
    return studio;
  }

  return (
    <AdminBlock
      title="Theme studio"
      description="Tap a palette to preview it across the whole app. Open My List in another tab to compare while you pick."
    >
      {studio}
    </AdminBlock>
  );
}
