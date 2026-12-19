// Before the first paint, so a reload in dark mode never flashes light. The key matches useTheme.ts. A file, not an
// inline script, because the backend's Content-Security-Policy allows scripts from this site only.
try {
  if (localStorage.getItem('theme') === 'dark')
    document.documentElement.classList.add('dark')
}
catch {
  // Storage can be blocked. Stay light.
}
