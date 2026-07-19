import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { formatAccountHeading } from "../admin";
import { platformAuthenticatorAvailable, passkeysAvailable } from "../utils/passkey";
import { countDealItems } from "../utils/appBadge";
import { itemsForUser, recentItems } from "../utils/listItems";
import { getPasswordChecks, passwordStrengthLabel } from "../utils/password";
import { PASSWORD_HINT } from "../utils/passwordConstants";

function DashboardPage({
  currentUser,
  loadingProtectedData,
  listItemsData,
  profileForm,
  setProfileForm,
  passwordForm,
  setPasswordForm,
  handleChangePassword,
  handleUpdateProfile,
  isChangingPassword,
  isUpdatingProfile,
  onLogout,
  isLoggingOut,
  onRegisterPasskey,
  isRegisteringPasskey,
}) {
  const formatPrice = (value) => {
    if (value == null || value === "") return null;
    return `$${Number(value).toFixed(2)}`;
  };

  const myItems = itemsForUser(listItemsData?.items, currentUser?.id);
  const myDeals = countDealItems(myItems);
  const checkedItems = myItems.filter((item) => item.checked).length;
  const recent = recentItems(myItems, 5);
  const [faceIdAvailable, setFaceIdAvailable] = useState(false);
  const passwordChecks = getPasswordChecks(passwordForm.new_password || "");
  const passwordsMatch =
    passwordForm.new_password &&
    passwordForm.new_password === passwordForm.confirm_password;

  useEffect(() => {
    platformAuthenticatorAvailable().then(setFaceIdAvailable);
  }, []);

  const passwordChangedAt = currentUser?.password_changed_at
    ? new Date(currentUser.password_changed_at)
    : null;
  const passwordChangedLabel =
    passwordChangedAt && !Number.isNaN(passwordChangedAt.getTime())
      ? passwordChangedAt.toLocaleString()
      : null;

  return (
    <div className="card">
      <h1 className="page-title">Overview</h1>
      <p className="page-subtitle">
        Welcome back
        {currentUser?.username ? `, ${formatAccountHeading(currentUser)}` : ""}
      </p>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-card__label">My items</div>
          <div className="stat-card__value">
            {loadingProtectedData ? "…" : myItems.length}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">On sale</div>
          <div className="stat-card__value stat-card__value--good">
            {loadingProtectedData ? "…" : myDeals}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">Checked off</div>
          <div className="stat-card__value">
            {loadingProtectedData ? "…" : checkedItems}
          </div>
        </div>
      </div>

      <section className="profile-settings">
        <h2 className="section-heading">Price alerts</h2>
        <p className="page-subtitle profile-settings__hint">
          Get a <strong>daily email</strong> listing items below the retail price
          we saved when you added them. On your phone, the app icon badge updates
          right away when something is on sale — add Wishlist to your home screen
          to see the red count.
        </p>

        <form onSubmit={handleUpdateProfile} className="profile-settings__form">
          <div className="form-group">
            <label className="form-label" htmlFor="profile-email">
              Email
            </label>
            <input
              id="profile-email"
              type="email"
              className="form-input"
              placeholder="you@example.com"
              value={profileForm.email}
              onChange={(e) =>
                setProfileForm({ ...profileForm, email: e.target.value })
              }
            />
          </div>

          <label className="detail-check profile-settings__toggle">
            <input
              type="checkbox"
              checked={profileForm.email_alerts_enabled}
              onChange={(e) =>
                setProfileForm({
                  ...profileForm,
                  email_alerts_enabled: e.target.checked,
                })
              }
            />
            <span>Email me a daily summary when items are below retail</span>
          </label>

          <button
            type="submit"
            className="btn btn--primary btn--sm"
            disabled={isUpdatingProfile}
          >
            {isUpdatingProfile ? "Saving…" : "Save alert settings"}
          </button>
        </form>
      </section>

      {passkeysAvailable() && currentUser?.email_verified && (
        <section className="profile-settings">
          <h2 className="section-heading">Face ID / Passkey</h2>
          <p className="page-subtitle profile-settings__hint">
            {currentUser?.has_passkey
              ? "You're set up to sign in quickly with Face ID or your device passkey."
              : faceIdAvailable
                ? "Add Face ID so you can sign in without typing your password."
                : "Add a passkey for faster sign-in on this device."}
          </p>
          {!currentUser?.has_passkey && (
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              onClick={onRegisterPasskey}
              disabled={isRegisteringPasskey}
            >
              {isRegisteringPasskey
                ? "Setting up…"
                : faceIdAvailable
                  ? "Set up Face ID"
                  : "Add passkey"}
            </button>
          )}
        </section>
      )}

      <section className="profile-settings">
        <h2 className="section-heading">Password</h2>
        <p className="page-subtitle profile-settings__hint">
          Update your login password for this account. Changing it signs out other sessions.
        </p>
        {passwordChangedLabel && (
          <p className="form-hint">Last changed: {passwordChangedLabel}</p>
        )}
        <form onSubmit={handleChangePassword} className="profile-settings__form">
          <div className="form-group">
            <label className="form-label" htmlFor="current-password">
              Current password
            </label>
            <input
              id="current-password"
              type="password"
              autoComplete="current-password"
              className="form-input"
              value={passwordForm.current_password}
              onChange={(e) =>
                setPasswordForm({
                  ...passwordForm,
                  current_password: e.target.value,
                })
              }
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="new-password">
              New password
            </label>
            <input
              id="new-password"
              type="password"
              autoComplete="new-password"
              className="form-input"
              value={passwordForm.new_password}
              onChange={(e) =>
                setPasswordForm({
                  ...passwordForm,
                  new_password: e.target.value,
                })
              }
              required
            />
            {passwordForm.new_password && (
              <p
                className={`password-strength password-strength--${passwordStrengthLabel(passwordForm.new_password)
                  .toLowerCase()
                  .replace(" ", "-")}`}
              >
                {passwordStrengthLabel(passwordForm.new_password)}
              </p>
            )}
            <ul className="password-checklist">
              <li className={passwordChecks.length ? "is-met" : ""}>
                At least 8 characters
              </li>
              <li className={passwordChecks.lower ? "is-met" : ""}>Lowercase letter</li>
              <li className={passwordChecks.upper ? "is-met" : ""}>Uppercase letter</li>
              <li className={passwordChecks.number ? "is-met" : ""}>Number</li>
              <li className={passwordChecks.symbol ? "is-met" : ""}>Symbol</li>
            </ul>
            <p className="form-hint">{PASSWORD_HINT}</p>
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="confirm-password">
              Confirm new password
            </label>
            <input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              className="form-input"
              value={passwordForm.confirm_password}
              onChange={(e) =>
                setPasswordForm({
                  ...passwordForm,
                  confirm_password: e.target.value,
                })
              }
              required
            />
            {passwordForm.confirm_password && !passwordsMatch && (
              <p className="form-error">Passwords do not match</p>
            )}
          </div>
          <button
            type="submit"
            className="btn btn--secondary btn--sm"
            disabled={
              isChangingPassword ||
              !passwordForm.current_password ||
              !passwordForm.new_password ||
              !passwordsMatch
            }
          >
            {isChangingPassword ? "Updating…" : "Update password"}
          </button>
        </form>
      </section>

      <section className="profile-settings profile-settings--logout">
        <button
          type="button"
          className="btn btn--ghost btn--sm profile-settings__logout"
          onClick={onLogout}
          disabled={isLoggingOut}
        >
          {isLoggingOut ? "Logging out…" : "Log out"}
        </button>
      </section>

      <h2 className="section-heading">My recent items</h2>
      {recent.length === 0 ? (
        <div className="empty-state">
          Nothing on your list yet —{" "}
          <Link to="/list">head to My List</Link> to add your first item.
        </div>
      ) : (
        <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
          {recent.map((item) => (
            <li key={item.id} className="recent-item">
              <Link to={`/list/${item.id}`} className="recent-item__link">
                <div
                  className={`recent-item__name${
                    item.checked ? " recent-item__name--checked" : ""
                  }`}
                >
                  {item.name}
                </div>
                <div className="recent-item__meta">
                  {item.checked ? "Checked off" : "Still looking"}
                  {item.target_price != null &&
                    ` · Target ${formatPrice(item.target_price)}`}
                  {item.price_status === "below_retail" && " · On sale"}
                  {item.price_status === "below_target" && " · At your price"}
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default DashboardPage;
