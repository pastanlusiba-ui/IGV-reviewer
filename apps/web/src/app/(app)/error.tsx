"use client";

export default function AppError({ reset }: { reset: () => void }) {
  return (
    <section className="panel compact">
      <h2>This page could not be loaded</h2>
      <p>Your saved work is not affected. Check your connection and try again.</p>
      <button className="primary" onClick={reset}>Try again</button>
    </section>
  );
}
