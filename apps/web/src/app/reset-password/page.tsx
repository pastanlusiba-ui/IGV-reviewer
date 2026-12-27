import { ActionForm } from "@/components/ActionForm";
import { requireUser } from "@/lib/supabase/server";
import { setPassword } from "../login/actions";

export default async function ResetPasswordPage() {
  await requireUser();
  return (
    <main className="panel compact">
      <h2>Choose a new password</h2>
      <ActionForm action={setPassword} submit="Save password">
        <label>
          New password, at least 10 characters
          <input name="password" type="password" autoComplete="new-password" minLength={10} required />
        </label>
      </ActionForm>
    </main>
  );
}
