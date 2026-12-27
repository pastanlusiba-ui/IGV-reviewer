import Image from "next/image";
import Link from "next/link";
import { requireUser } from "@/lib/supabase/server";
import { signOut } from "../login/actions";

export default async function AppLayout({ children }: { children: React.ReactNode }) {
  const { supabase, user } = await requireUser();
  const { data: profile } = await supabase.from("profiles").select("full_name").eq("id", user.id).maybeSingle();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Image src="/logo.png" alt="" width={72} height={72} priority />
          <div>
            <strong>2IGV Reviewer</strong>
            <span>Human-led AI review</span>
          </div>
        </div>
        <Link className="nav" href="/projects">Projects</Link>
        <div className="sidebar-note">
          <p>Signed in as {profile?.full_name ?? user.email}</p>
          <form action={signOut}>
            <button className="nav">Sign out</button>
          </form>
        </div>
      </aside>
      <main className="workspace">{children}</main>
    </div>
  );
}
