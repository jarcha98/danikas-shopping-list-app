import { useEffect, useId, useRef, useState } from "react";
import { categoryKey, normalizeCategory } from "../utils/categories";

const STARTER_CATEGORIES = [
  "Clothes",
  "Home",
  "Kitchen",
  "Tech",
  "Beauty",
  "Gifts",
];

function CategoryAssignMenu({
  item,
  categories,
  onAssign,
  isSaving,
  isOpen,
  onOpenChange,
}) {
  const menuId = useId();
  const rootRef = useRef(null);
  const inputRef = useRef(null);
  const [newCategory, setNewCategory] = useState("");

  const current = normalizeCategory(item.category);
  const currentKey = current ? categoryKey(current) : "";
  const categoryKeys = new Set(categories.map(categoryKey));
  const suggestedCategories = STARTER_CATEGORIES.filter(
    (value) => !categoryKeys.has(categoryKey(value))
  ).slice(0, 4);

  useEffect(() => {
    if (!isOpen) return undefined;

    const handlePointerDown = (event) => {
      if (!rootRef.current?.contains(event.target)) {
        onOpenChange(false);
      }
    };

    const handleEscape = (event) => {
      if (event.key === "Escape") {
        onOpenChange(false);
      }
    };

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleEscape);
    inputRef.current?.focus();

    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [isOpen, onOpenChange]);

  const toggleOpen = () => {
    if (isSaving) return;
    setNewCategory("");
    onOpenChange(!isOpen);
  };

  const assign = async (value) => {
    const next = normalizeCategory(value);
    if (next === current) {
      onOpenChange(false);
      return;
    }
    await onAssign(item, next);
    onOpenChange(false);
    setNewCategory("");
  };

  const handleNewCategory = async (event) => {
    event.preventDefault();
    if (!normalizeCategory(newCategory)) return;
    await assign(newCategory);
  };

  return (
    <div
      className={`category-assign${isOpen ? " category-assign--open" : ""}`}
      ref={rootRef}
    >
      <button
        type="button"
        className={`category-assign__trigger${
          current ? " category-assign__trigger--set" : ""
        }`}
        onClick={toggleOpen}
        disabled={isSaving}
        aria-expanded={isOpen}
        aria-controls={menuId}
        aria-haspopup="menu"
      >
        <span className="category-assign__trigger-icon" aria-hidden="true">
          <svg
            viewBox="0 0 20 20"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            focusable="false"
          >
            <path
              d="M10.8 2.5H4.7a1.7 1.7 0 0 0-1.2.5l-.8.8a1.7 1.7 0 0 0 0 2.4l8.1 8.1a1.7 1.7 0 0 0 2.4 0l4-4a1.7 1.7 0 0 0 0-2.4l-4-4a1.7 1.7 0 0 0-1.2-.5Z"
              stroke="currentColor"
              strokeWidth="1.5"
            />
            <circle cx="6.7" cy="6.7" r="1.1" fill="currentColor" />
          </svg>
        </span>
        <span className="category-assign__trigger-label">
          {isSaving ? "Saving…" : current || "Category"}
        </span>
      </button>

      {isOpen && (
        <div id={menuId} className="category-assign__menu" role="menu">
          {current && (
            <button
              type="button"
              className="category-assign__option"
              role="menuitem"
              onClick={() => assign("")}
            >
              None
            </button>
          )}
          {categories.map((category) => {
            const key = categoryKey(category);
            const isActive = key === currentKey;
            return (
              <button
                key={key}
                type="button"
                className={`category-assign__option${
                  isActive ? " category-assign__option--active" : ""
                }`}
                role="menuitem"
                onClick={() => assign(category)}
              >
                {category}
                {isActive ? " ✓" : ""}
              </button>
            );
          })}
          {suggestedCategories.length > 0 && (
            <>
              <div className="category-assign__group-label">Suggestions</div>
              {suggestedCategories.map((category) => (
                <button
                  key={`suggest-${categoryKey(category)}`}
                  type="button"
                  className="category-assign__option category-assign__option--suggested"
                  role="menuitem"
                  onClick={() => assign(category)}
                >
                  {category}
                </button>
              ))}
            </>
          )}
          <form className="category-assign__new" onSubmit={handleNewCategory}>
            <input
              ref={inputRef}
              type="text"
              className="category-assign__input"
              placeholder="New category…"
              value={newCategory}
              onChange={(e) => setNewCategory(e.target.value)}
              maxLength={40}
            />
            <button
              type="submit"
              className="btn btn--secondary btn--sm"
              disabled={!normalizeCategory(newCategory)}
            >
              Set
            </button>
          </form>
        </div>
      )}
    </div>
  );
}

export default CategoryAssignMenu;
