import Image from "next/image";
import Link from "next/link";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";

export default async function Home() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getUser();
  if (data.user) redirect("/projects");

  return (
    <main className="workspace">
      <section className="hero panel patterned">
        <Image src="/logo.png" alt="2IGV logo" width={96} height={96} priority />
        <p className="eyebrow">Systematic review workspace</p>
        <h1>Evidence reviews with AI assistance, not AI replacement.</h1>
        <p>Plan a review with your team, give each person their stages, and keep every decision with a human.</p>
        <div className="actions">
          <Link className="primary" href="/login">Sign in</Link>
          <Link className="secondary" href="/login?mode=signup">Create an account</Link>
        </div>
      </section>
    </main>
  );
}
