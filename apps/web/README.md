# 2IGV Reviewer Web

The web version of 2IGV: Next.js for the app, Supabase for accounts and data.

People can sign in, create projects, invite colleagues, assign review stages, and save project details and stage notes. Importing references, screening and the later stages come next.

## Connect Supabase

You need this once for the live app.

1. Create a project at [supabase.com](https://supabase.com).
2. Create the tables. From the repository root, run `npx --prefix apps/web supabase login`, `npx --prefix apps/web supabase link`, then `npx --prefix apps/web supabase db push`. Or paste each file in `supabase/migrations/` into the SQL Editor, oldest first.
3. Under Authentication, keep **Confirm email** switched on. Invitations are matched by email address, so without it anyone could sign up with an invited person's address. Set the minimum password length to 10.
4. Under Authentication > URL Configuration, set the Site URL to the app's address and add `<that address>/**` to the redirect URLs.
5. Copy `.env.example` to `.env.local` and fill in the project URL and the publishable (anon) key. On a host such as Vercel, add the same two variables there, with `apps/web` as the root directory. Never use the secret or service role key here.
6. Set up your own email sender under Authentication before inviting people. Supabase's built-in one is for testing only.

## Run it locally

Install Node 22 or later.

```bash
cd apps/web
npm install
npm run dev
```

Then open `http://localhost:3000`. To use a throwaway database on your own machine, start Docker and run `npx --prefix apps/web supabase start` from the repository root. It prints the URL and key for `.env.local`.

## Who can do what

The database enforces these rules (`supabase/migrations/`), so they hold even if someone bypasses the app.

| | Owner | Editor | Reviewer | Viewer |
|---|---|---|---|---|
| Read the whole project | yes | yes | yes | yes |
| Edit a stage | every stage | if assigned | if assigned | no |
| Edit project details | yes | yes | no | no |
| Invite, assign and remove people | yes | no | no | no |

Each project has one owner, who cannot be removed or demoted. Saving never overwrites a newer version from someone else.

## Checks

Before a pull request, run the same checks as GitHub: `npm run lint`, `npm run typecheck`, `npm test` and `npm run build`.

The permission tests need the local database: `npx --prefix apps/web supabase start`, then `export $(npx --prefix apps/web supabase status -o env | tr -d '"')` and `npm run test:db`. They create test accounts, so never point them at the live project.

## AI Key Rule

Never put provider API keys in browser/client code. Use `.env.local` with server-only variables such as `OPENAI_API_KEY`, `GEMINI_API_KEY`, `PERPLEXITY_API_KEY`, and `DEEPSEEK_API_KEY`.
