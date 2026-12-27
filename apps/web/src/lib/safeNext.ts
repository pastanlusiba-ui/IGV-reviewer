/** Only paths inside this app are followed after sign-in, so a crafted link cannot send people elsewhere. */
export function safeNext(next: unknown, fallback = "/projects") {
  if (typeof next !== "string" || !next.startsWith("/")) return fallback;
  const base = "http://app.invalid";
  const url = URL.canParse(next, base) ? new URL(next, base) : null;
  // Return the parsed form: browsers drop tabs and newlines and read "\" as "/".
  return url?.origin === base && !url.pathname.startsWith("//") ? url.pathname + url.search : fallback;
}
