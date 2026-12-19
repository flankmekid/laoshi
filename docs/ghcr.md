# Updating Laoshi from GitHub Container Registry

The **Laoshi images** workflow publishes Linux amd64 images on pushes to
`main`. You can also run it manually on `main`. GitHub hosts the builders.
Publication never connects to your server, applies migrations or restarts services.
Each package uses the full Git commit as its tag. The five builds use separate
layer caches. The prewarm job uses the API image with its own command.

## Optional lightweight speech

Select Cloud (edge-tts) in Customize and save settings for each account that wants
speech. Microsoft receives text for synthesis. Local profiles stay local and
cannot generate new audio on the lightweight image. Set `LAOSHI_TTS_IMAGE=tts-edge`
in the server's existing `.env` and deploy as usual. This replaces Kokoro and Torch
with an on-demand Edge proxy and skips bulk prewarming. Remove the setting and
redeploy to restore the full image. Both configurations pull four images.

## First switch

1. Finish any running local Compose build first. Check `df -h /` and
   `docker system df`. Keep the old images until you verify the new release.
   The first download and extraction still need space and disk I/O.
2. Push the workflow, overlay, deployment script and docs together. Check
   [Actions](https://github.com/flankmekid/laoshi/actions) for a successful
   validation and all five publishes at the commit you intend to run. The job
   uses the built-in GitHub token with package write access. No server credentials
   or application secrets belong in the repository. Keep the packages private.
3. On the server, use the same Linux account and Docker context as before.
   Run `docker login ghcr.io -u flankmekid` once. At the password prompt use a
   GitHub classic personal access token with `read:packages` and access to the
   packages. Keep it out of shell history and Laoshi's environment file.
4. Use the existing checkout and its existing `.env`. You need Bash, Git,
   Python 3, curl and a recent Docker Compose plugin supporting `!reset`
   and `up --wait`. Run the following in the same shell.

   ```bash
   cd ~/laoshi
   git pull --ff-only origin main
   bash scripts/deploy-ghcr.sh --check
   ```

   Check that the printed SHA matches the successful workflow. The check only
   validates local Compose configuration. No images are downloaded in this step.

5. Confirm that your database is already seeded and migrated for this release.
   The GHCR overlay starts uvicorn directly. It skips both startup SQL commands,
   including dictionary seeding. Back up the database before future schema
   changes and apply only pending SQL files in order. If you previously used
   the Python migration runner, check `public.laoshi_migrations` before switching
   back to that runner. Manually applied SQL may be absent from its records.
6. Deploy with `bash scripts/deploy-ghcr.sh`. The script downloads all four
   images before updating services, reuses the existing project and named volumes,
   waits up to 20 minutes for health checks, then starts the one-off prewarm job
   and checks the web proxy. Prewarm can exit successfully with code 0.

## Later releases and rollback

After the workflow succeeds, repeat steps 4–6. Always use the script for updates.
Plain `docker compose up` uses the original local build configuration.
For diagnostics use `docker compose ps -a` and `docker compose logs --tail=80 api web stt tts`.
If a pull fails, check the selected SHA, registry permissions and disk space.
The deployment stops before replacing containers on pull failure. If startup
fails after replacement, the previous services are not restored automatically.

For an earlier **GHCR** release, confirm its schema compatibility and image
availability first. With a clean working tree, check out the known-good revision
using `git switch --detach <full-sha>` and run its deployment script. Use
`git switch main` when ready to resume updates. This does not roll back SQL.
Keep old working tags when cleaning package storage.
