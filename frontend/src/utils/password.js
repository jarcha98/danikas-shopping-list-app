import { PASSWORD_MIN_LENGTH } from "./passwordConstants";

export function getPasswordChecks(password) {
  return {
    length: password.length >= PASSWORD_MIN_LENGTH,
    lower: /[a-z]/.test(password),
    upper: /[A-Z]/.test(password),
    number: /\d/.test(password),
    symbol: /[^A-Za-z0-9]/.test(password),
  };
}

export function isPasswordStrong(password) {
  const checks = getPasswordChecks(password);
  return Object.values(checks).every(Boolean);
}

export function passwordStrengthLabel(password) {
  const checks = getPasswordChecks(password);
  const score = Object.values(checks).filter(Boolean).length;
  if (!password) return "";
  if (score <= 2) return "Weak";
  if (score <= 4) return "Almost there";
  return "Strong";
}
