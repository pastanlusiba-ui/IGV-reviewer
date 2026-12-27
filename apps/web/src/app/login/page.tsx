import Link from "next/link";
import { redirect } from "next/navigation";
import { ActionForm } from "@/components/ActionForm";
import { safeNext } from "@/lib/safeNext";
import { createClient } from "@/lib/supabase/server";
import { requestPasswordReset, signIn, signUp } from "./actions";

export default async function LoginPage({
  searchParams
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { mode, next, link } = await searchParams;
  const supabase = await createClient();
  const { data } = await supabase.auth.getUser();
  if (data.user) redirect(safeNext(next));

  const email = (
    <label>
      Email
      <input name="email" type="email" autoComplete="email" required />
    </label>
  );

  if (mode === "signup") {
    return (
      <main className="panel compact">
        <h2>Create an account</h2>
        <p>If a colleague invited you, use the email address they invited.</p>
        <ActionForm key="signup" action={signUp} submit="Create account" clearOnSuccess>
          <label>
            Your name
            <input name="full_name" autoComplete="name" maxLength={120} required />
          </label>
          {email}
          <label>
            Password, at least 10 characters
            <input name="password" type="password" autoComplete="new-password" minLength={10} required />
          </label>
        </ActionForm>
        <Link href="/login">I already have an account</Link>
      </main>
    );
  }

  if (mode === "forgot") {
    return (
      <main className="panel compact">
        <h2>Reset your password</h2>
        <ActionForm key="forgot" action={requestPasswordReset} submit="Email me a link">
          {email}
        </ActionForm>
        <Link href="/login">Back to sign in</Link>
      </main>
    );
  }

  return (
    <main className="panel compact">
      <h2>Sign in</h2>
      {link === "failed" && (
        <p className="notice">
          That link did not sign you in. If you were confirming your email, sign in below. If you were resetting your
          password, ask for a new link and open it in this browser.
        </p>
      )}
      <ActionForm key="signin" action={signIn} submit="Sign in">
        <input type="hidden" name="next" value={safeNext(next)} />
        {email}
        <label>
          Password
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
      </ActionForm>
      <Link href="/login?mode=signup">Create an account</Link>
      <Link href="/login?mode=forgot">I forgot my password</Link>
    </main>
  );
}
