import { useEffect, useState } from "react";

function isStandalone() {
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
    window.navigator.standalone === true
  );
}

function isMobile() {
  return window.matchMedia("(max-width: 767px)").matches;
}

export default function InstallPrompt() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!isMobile() || isStandalone()) return;

    const dismissed = localStorage.getItem("wishlist-install-dismissed");
    if (!dismissed) {
      setVisible(true);
    }
  }, []);

  if (!visible) return null;

  return (
    <div className="install-prompt" role="region" aria-label="Install app">
      <div className="install-prompt__text">
        <strong>Add to Home Screen</strong>
        <span>
          Install Wishlist for the full app experience — icon, badge alerts, and
          no browser bar.
        </span>
      </div>
      <div className="install-prompt__actions">
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => {
            localStorage.setItem("wishlist-install-dismissed", "1");
            setVisible(false);
          }}
        >
          Not now
        </button>
        <button
          type="button"
          className="btn btn--primary btn--sm"
          onClick={() => setVisible(false)}
        >
          Got it
        </button>
      </div>
    </div>
  );
}
