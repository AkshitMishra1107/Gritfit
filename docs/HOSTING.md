# Free hosting and presentation

The local app is the persistent free default. Use the temporary sharing command below for a public presentation without a card or cloud account. Render and Vercel configurations remain optional. Keep provider effects disabled for a presentation. Do not enter important personal data into a temporary preview.

## Share the live app without a card

On Windows, run this from the project folder:

```powershell
.\share-demo.ps1
```

If the Python dependencies are already installed, `python scripts/share_demo.py` also works. On macOS/Linux, first install `cloudflared` from [Cloudflare's downloads guide](https://developers.cloudflare.com/tunnel/downloads/), then run the same Python command.

The command starts the actual Gritfit backend and web app against a separate temporary SQLite database, disables external effects, strips inherited provider/admin/tunnel credentials, and opens a [Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/). No Cloudflare sign-in or domain is needed. On Windows x64, a missing tunnel helper is downloaded from the official Cloudflare GitHub release into temporary storage and checked against the release's SHA-256 digest before it runs.

Share the printed `https://…trycloudflare.com` link. Visitors can choose **Explore the live demo**. The normal personal database and private `.env` are not loaded by the shared instance. Anyone with the link can reach this temporary test app, so use sample data. Keep the laptop awake and the command running during the presentation. Ctrl+C stops the tunnel and server and removes the temporary database and downloaded helper. `--duration 3600` can automatically stop sharing after one hour.

Verify a generated link with `python scripts/verify_demo.py https://YOUR-LINK.trycloudflare.com`. The public health, assets, demo recovery and export flow was verified successfully from the card-free tunnel. A Quick Tunnel is a temporary presentation link, not permanent cloud hosting; restarting the sharing command creates a new link.

## Render alternative

[`render.yaml`](../render.yaml) describes one Python web service on Render's **Free** plan. It builds from `build/free-local-app`, installs `requirements.txt`, starts Uvicorn on Render's `$PORT`, and checks `/api/health`. It explicitly sets `GRITFIT_ENABLE_EXTERNAL=false` and uses temporary SQLite storage.

1. Sign in to [Render Dashboard](https://dashboard.render.com) and choose **New → Blueprint**.
2. Connect the GitHub repository `AkshitMishra1107/Gritfit`, select branch `build/free-local-app`, and use its root `render.yaml`.
3. Review the generated service and confirm **Free** is selected. The blueprint does not request a paid database, disk, or background worker.
4. Create the service and wait for its build/health check. Open the assigned `onrender.com` URL, choose **Open demo**, and follow [DEMO_SCRIPT.md](DEMO_SCRIPT.md).
5. A successful deployment must return JSON from `/api/health`, serve the Gritfit sign-in page at `/`, and let **Open demo** load the dashboard. A green host badge alone does not establish this.

After it starts, run `python scripts/verify_demo.py https://YOUR-SERVICE.onrender.com` from the repository to verify the health response, assets and isolated recovery flow. This uses a disposable demo, sends no provider request and does not touch personal accounts. The same check runs against a real local server in GitHub Actions.

Render's free service sleeps after 15 idle minutes; waking can take about a minute. Local filesystem changes, including SQLite accounts and recordings, are lost on sleep, restart or redeployment. The scheduler runs while the service is awake; it cannot promise continuous reminder delivery from a sleeping free preview. These limits are described in [Render's free service documentation](https://render.com/docs/free).

## Vercel preview

Root `index.py` exports the existing FastAPI app. It chooses `/tmp/gritfit.sqlite` before app initialization when Vercel supplies `VERCEL=1` and no explicit database path. `vercel.json` includes the web assets in the Python function bundle. This fixes the read-only project-filesystem startup path; it does not add durable storage.

Use the repository root as the project root, the FastAPI preset/automatic detection, and no static output-directory override. Keep `GRITFIT_DB` unset in Vercel unless it points at a supported writable location. The local `.env` example's `data/gritfit.sqlite` is intended for a local process.

The checked branch preview redirects unauthenticated visitors to **Login – Vercel**. This is deployment protection, not the Gritfit login. A deployment can report success and still require that extra sign-in. The account owner can share an authorized preview or review the project's deployment-protection settings. Do not weaken those settings to expose personal data. See [Vercel Authentication](https://vercel.com/docs/deployment-protection/methods-to-protect-deployments/vercel-authentication).

Vercel function-local storage can reset and is not shared reliably across function instances. Its function lifecycle also does not guarantee the long-running local scheduler remains active. Use this configuration for an isolated presentation; use `start.ps1`, `python run.py`, or Docker with persistent storage for a working personal installation. See [Vercel's FastAPI guide](https://vercel.com/docs/frameworks/backend/fastapi).

## Persistent installation

Run locally with the database in `data/`, or use Docker Compose's named volume. Keep private backups. For public multi-user service, use a host with durable private database/audio storage, HTTPS, secrets, monitoring and an active worker; the free preview configurations do not provide those production guarantees.

## Current setup boundary

Configuration is committed without host tokens or provider keys. Render requested card verification even with **$0/month Free** selected. The owner declined to add a card, so that setup is cancelled and no Render service is required for this delivery. No card details were entered. Use the verified card-free sharing command for live demonstrations, or run the persistent local app for personal use.

Live provider callbacks, external recipient delivery and Android permission flows remain the explicitly deferred account/device connectivity work.
