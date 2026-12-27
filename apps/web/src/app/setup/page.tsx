import { redirect } from "next/navigation";
import { supabaseConfig } from "@/lib/supabase/config";

export default function SetupPage() {
  if (supabaseConfig) redirect("/");
  return (
    <main className="panel compact">
      <h2>Not connected yet</h2>
      <p>
        This copy of 2IGV Reviewer has no database, so nobody can sign in. Follow “Connect Supabase” in
        apps/web/README.md, then restart or redeploy the app.
      </p>
    </main>
  );
}
