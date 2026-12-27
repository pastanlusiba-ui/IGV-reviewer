"use client";

import { unstable_rethrow } from "next/navigation";
import { useState, useTransition } from "react";
import type { ActionResult } from "@/lib/models";

/**
 * A form that calls a server action and shows the result.
 * What someone typed stays in place when saving fails. Pass `version` when the save must not
 * overwrite a newer one: it moves on only after this form's own saves, never when the page refreshes.
 */
export function ActionForm({
  action,
  submit,
  submitClass = "primary",
  version: loadedVersion,
  confirm,
  clearOnSuccess = false,
  className = "form",
  children
}: {
  action: (form: FormData) => Promise<ActionResult | void>;
  submit: string;
  submitClass?: string;
  version?: number;
  /** Ask for a second click, with this label, before calling the action. */
  confirm?: string;
  clearOnSuccess?: boolean;
  className?: string;
  children?: React.ReactNode;
}) {
  const [result, setResult] = useState<ActionResult | null>(null);
  const [version, setVersion] = useState(loadedVersion);
  const [confirming, setConfirming] = useState(false);
  const [pending, startTransition] = useTransition();

  return (
    <form
      className={className}
      onSubmit={(event) => {
        event.preventDefault();
        if (pending) return;
        if (confirm && !confirming) return setConfirming(true);
        const form = event.currentTarget;
        const data = new FormData(form);
        setResult(null);
        startTransition(async () => {
          try {
            const next = await action(data);
            if (!next) return;
            setResult(next);
            if (next.version !== undefined) setVersion(next.version);
            if (next.ok && clearOnSuccess) form.reset();
          } catch (error) {
            unstable_rethrow(error);
            setResult({ ok: false, message: "The server could not be reached. Check your connection and try again." });
          } finally {
            setConfirming(false);
          }
        });
      }}
    >
      {version !== undefined && <input type="hidden" name="version" value={version} />}
      {children}
      <button className={submitClass} disabled={pending}>
        {pending ? "Working…" : confirming ? confirm : submit}
      </button>
      {confirming && !pending && (
        <button type="button" className="secondary" onClick={() => setConfirming(false)}>
          Cancel
        </button>
      )}
      {result && (
        <p className={result.ok ? "notice saved" : "notice"} role={result.ok ? "status" : "alert"}>
          {result.message}
        </p>
      )}
    </form>
  );
}
