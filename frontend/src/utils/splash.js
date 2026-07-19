export function hideSplashScreen() {
  const splash = document.getElementById("splash-screen");
  if (!splash || splash.classList.contains("splash-screen--hide")) {
    return;
  }

  splash.classList.add("splash-screen--hide");
  window.setTimeout(() => splash.remove(), 400);
}
