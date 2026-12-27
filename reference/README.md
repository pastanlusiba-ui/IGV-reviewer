# Reference only

Nothing in this folder is deployed or built. It keeps earlier work that so far existed only in Google Drive.

- `docs/`: planning notes from March 2026. Local folder paths were shortened; the text is otherwise unchanged.
- `server/api/`: the FastAPI scaffold for the Mac app.
- `server/worker/`: the AI worker scaffold. Every provider in it returns mock results.

**Do not host this server.** It ignores passwords, and it lets any project member overwrite the whole project whatever stages they are assigned to. The web app in `apps/web` replaces it.
