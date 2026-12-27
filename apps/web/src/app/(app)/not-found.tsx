import Link from "next/link";

export default function NotFound() {
  return (
    <section className="panel compact">
      <h2>Nothing to see here</h2>
      <p>This project does not exist, or you are not a member. Ask its owner to invite you.</p>
      <Link className="secondary" href="/projects">Back to projects</Link>
    </section>
  );
}
