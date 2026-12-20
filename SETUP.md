# Setting up laoshi on the ThinkCentre

Target: `https://laoshi.apocrypha.ro` on the Proxmox homelab, through the existing Cloudflare
Tunnel, with Supabase Auth as the only login. There is **no Cloudflare Access** in front of it.

The app runs four containers: `api` (FastAPI), `web` (SvelteKit), `stt` (faster-whisper) and
`tts` (Kokoro/edge-tts). Only `web` joins the `cloudflared` Docker network. Nothing publishes a
host port.

This build covers phases 0–4 of PLAN.md. Phase 4 tone feedback is experimental and needs local
STT; the plan's MFA-vs-cloud spike is still open. The in-app DeepSeek budget counter (Q2) is not
implemented. See README.md, "Not built yet".

You need: Docker Engine and Compose on the ThinkCentre, a Cloudflare account with the existing
tunnel, a Supabase account, a DeepSeek API key, and optionally a Qwen (DashScope) key for PDF
import.

## 1. Supabase project

1. Create a **new Supabase project**. Save the database password; it is shown once.
2. In **Authentication → Sign In / Providers → Email**, turn off **Allow new users to sign up**.
   The app has no sign-up page; the account is created here.
3. In **Authentication → Users → Add user → Create new user**, create the one owner account.
   Set an email and password and mark the user **auto-confirmed**.
4. In **Project Settings → API**, copy:
   - the **Project URL**;
   - the **anon/publishable key** (the public one; the browser needs it).
   Do **not** put the service role/secret key in any browser-facing value.
5. JWT verification: if the project uses the newer asymmetric JWT signing keys, leave
   `SUPABASE_JWT_SECRET` blank; the API fetches the project's JWKS from
   `SUPABASE_URL/auth/v1/.well-known/jwks.json`. For a project still using the legacy shared JWT
   secret, put that secret in `SUPABASE_JWT_SECRET`.
6. In **Connect → Connection pooling → Session mode**, copy the Postgres URI. It looks like
   `postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require`.
   Use the **session pooler** on port 5432, not the transaction pooler on 6543. URL-encode
   special characters in the password (`@` → `%40`, `#` → `%23`, `:` → `%3A`, …). If you are
   unsure, use an online URL encoder or `python -c "import urllib.parse; print(urllib.parse.quote('your password'))"`.

You do not need to run any SQL by hand. On first start the API applies
`supabase/migrations/0001_init.sql` and seeds the dictionary. The migration enables RLS on every
user-owned table and creates the auth user trigger.

## 2. Keys

- **DeepSeek**: create an API key at platform.deepseek.com. The app defaults to
  `deepseek-flash`. DeepSeek is prepaid; set a hard spend limit in the DeepSeek console.
- **Qwen vision** (only PDF import): create a DashScope API key. The default endpoint is the
  China `compatible-mode` endpoint; for the international region use
  `https://dashscope-intl.aliyuncs.com/compatible-mode/v1`. Set `QWEN_VISION_MODEL` to a
  vision model your account can use (`qwen-vl-max` by default).
- Everything else (STT/TTS/embeddings) runs locally in the homelab containers.

## 3. Cloudflare Tunnel

The browser must reach the SvelteKit container, and the tunnel container must be on the same
Docker network as `web`.

```sh
docker network ls
docker inspect cloudflared --format '{{json .NetworkSettings.Networks}}'
```

If the tunnel container has no user-defined network, create one and attach it (use your
cloudflared container's name):

```sh
docker network create cloudflared
docker network connect cloudflared cloudflared
```

In the Zero Trust dashboard open **Networks → Tunnels → your tunnel → Public hostname**, and set:

- hostname: `laoshi.apocrypha.ro` (or your chosen hostname);
- service: `http://laoshi-web:3000`.

`laoshi-web` is a network alias on the `web` container. If you changed the network name, set
`CLOUDFLARED_NETWORK` in `.env` to it.

**Remove any Cloudflare Access application or policy for this hostname.** Login is handled by
Supabase inside the app; an Access policy in front would add a second, unwanted gate. Keep the
tunnel itself.

## 4. Configure

On the ThinkCentre, from the repository root:

```sh
cp .env.example .env
$EDITOR .env
```

Required values:

| Variable | Value |
|---|---|
| `SUPABASE_URL` | Project URL |
| `SUPABASE_ANON_KEY` | anon/publishable key |
| `DATABASE_URL` | session pooler URI |
| `DEEPSEEK_API_KEY` | DeepSeek key |
| `ORIGIN` | the public URL, e.g. `https://laoshi.apocrypha.ro` |
| `TZ` | your timezone, default `Europe/Bucharest` |

Usually filled in: `SUPABASE_JWT_SECRET` (only if legacy JWT signing is in use),
`QWEN_API_KEY`/`QWEN_VISION_MODEL` for PDF import, and the optional `STT_CLOUD_*` variables if
you later switch STT to the cloud. `CLOUDFLARED_NETWORK` defaults to `cloudflared`.

Never commit `.env`.

## 5. Start

```sh
docker compose up -d --build
docker compose ps
docker compose logs -f api
```

What happens on the first start:

- The API image builds with CPU-only PyTorch for the local embedding model.
- The API applies `0001_init.sql`, then seeds **10,959 HSK 3.0 words** plus the CC-CEDICT entries
  that are outside the HSK list.
- `stt` downloads faster-whisper `small`; `tts` downloads Kokoro-82M voice packs; the API
  downloads the 384-dimension multilingual-e5-small embedding model on its first start and
  warms it before serving. These live in named Docker volumes and are reused later.
- First builds and downloads can take several minutes. Watch `docker compose logs -f api stt tts`.

## 6. Checks

```sh
curl -fsS https://laoshi.apocrypha.ro/api/health
```

Expected: `{"status":"ok","db":"ok","voice":{...},"embeddings":"...","llm":true,"vision":...}`.
`/api/health` is public so Compose can probe it; everything else needs a signed-in user.

Then:

1. Open `https://laoshi.apocrypha.ro` on the laptop and the phone. Sign in as the owner account.
   The home screen should show laoshi, an idle line, and the HSK estimate.
2. **Second-account check** (Phase 0 acceptance): in Supabase **Authentication → Users**, add a
   temporary second user, sign in with it in a private window, and confirm the app shows an
   empty study room with no words, sessions or memories. Delete the test user afterwards. RLS
   policies (`user_id = auth.uid()`) are on every user-owned table.
3. Open **Study**, browse HSK 1, and start a band test. Submit it; the HSK estimate on Home
   should update.
4. Open **Customize**; the voice provider list should include local Kokoro (and edge when the
   container has internet). Press **Test voice** on a Chinese voice, then turn **Voice** on.
5. Tone check (experimental): with **Voice** on and STT set to **Local**, open **Chat**, hold
   the microphone, and say `你好`. The answer should appear with a tone check and a pitch curve.
   The cloud STT fallback returns no word timings, so it produces no tone report. See
   [docs/TONE.md](docs/TONE.md) for the limitations and the unfinished MFA/cloud spike.
6. Sign in on the phone and add the app to the home screen (PWA).

## 7. Voice benchmark (PLAN 8)

Wait for `stt` and `tts` to be healthy, then:

```sh
# STT: record a 5 second Mandarin clip on the phone and copy it to the container.
docker compose cp /path/to/my-clip.wav stt:/models/sample.wav
docker compose exec stt python benchmark.py /models/sample.wav --models small medium

# TTS: test candidate voices on a mixed English + Chinese sentence.
docker compose exec tts python benchmark.py --providers local edge
docker compose exec tts python benchmark.py --providers local --voices zf_xiaoxiao zf_xiaoyi
```

Targets from the plan: STT under 2 seconds for a 5 second clip; reply audio must start under 4
seconds after the user stops talking. If local STT misses its target, configure
`STT_CLOUD_BASE_URL`/`STT_CLOUD_API_KEY` and select **cloud** as the STT provider in Customize.
If local TTS is too slow or a voice handles mixed text badly, select **edge** as the TTS provider.
Q3 (which voice to keep) is still yours to decide after listening.

## 8. Operations

- **Update from GitHub Actions** on an existing, seeded database: see [GHCR deployment](docs/ghcr.md).
  Apply pending migrations manually before running `bash scripts/deploy-ghcr.sh`.
- **Local build alternative**: `git pull --ff-only && docker compose up -d --build`. The API
  image runs its migration and seed commands before uvicorn, even with AUTO_MIGRATE=false.
  Avoid switching between these methods without checking the migration ledger.
- **Backups**: Supabase holds all learning data. Use Supabase backups/PITR. The Docker volumes
  hold model downloads and cached audio only; they can be recreated. The `laoshi-api-var` volume
  also holds cached TTS audio, not user data.
- **Reset the owner**: delete the owner user in Supabase **Authentication → Users**, then create
  it again with the same email (auto-confirm). The on-delete cascades remove the profile,
  character, deck, sessions, reviews, memories, mistakes, tests and idle lines; the shared
  `words` dictionary is untouched. The next sign-in recreates the profile and default character.
  This is destructive; do it only when you mean to start the study history over.
- **Reset the whole project**: create a fresh Supabase project and update `SUPABASE_URL`,
  `SUPABASE_ANON_KEY`, `DATABASE_URL` (and `SUPABASE_JWT_SECRET` if it uses legacy signing) in
  `.env`, then `docker compose up -d`. Migrations and the word seed run against the new project.
- **Logs**: `docker compose logs -f api web stt tts`.
- **Restart one service**: `docker compose restart api`.
- **Sign out** is in the profile menu and in Customize → Account.
- **Daily use** also keeps a free Supabase project from being paused. Check Supabase's current
  pause policy.

## 9. Troubleshooting

| Symptom | Check |
|---|---|
| `network cloudflared not found` | Create/attach the network in step 3, or fix `CLOUDFLARED_NETWORK` in `.env`. |
| Tunnel 502 / `laoshi-web` not found | Is the cloudflared container on the same network? Try `docker exec cloudflared getent hosts laoshi-web`. |
| Login page says the app is not connected | `PUBLIC_SUPABASE_URL`/`PUBLIC_SUPABASE_ANON_KEY` were not present when `web` started. `docker compose up -d --force-recreate web` after filling `.env`. |
| `Invalid login credentials` | The Supabase user is missing or not confirmed. Create/auto-confirm it in Authentication → Users. |
| API starts then exits: database connection failed | Use the session pooler URI and URL-encode the password. Check for `?sslmode=require`. |
| 401 from the API after a successful Supabase sign-in | `SUPABASE_URL` must match the project that issued the token. If the project uses legacy HS256 tokens, set `SUPABASE_JWT_SECRET`; for asymmetric keys leave it blank so JWKS can be fetched. |
| Voice is unavailable | Containers may still be downloading/loading models. `docker compose logs -f stt tts`; check Customize → Test voice. The API's `VOICE_ENABLED` must be `true`. |
| PDF import returns "Qwen vision is not configured" | Set `QWEN_API_KEY` (and the right region's `QWEN_BASE_URL`) and restart `api`. |
| Embeddings show `hash-fallback` in `/api/health` | The local embedding model failed to load. Check API logs; the API still works but memory similarity is weaker. |
| `hash-fallback` or missing voices after a rebuild | Model volumes are named; don't delete `laoshi-models`, `laoshi-stt-models`, `laoshi-tts-models` unless you want a re-download. |
| Tone check never appears | Voice must be on in Customize and the voice answer must contain voiced Chinese; tone timings are only returned by local STT, not the cloud fallback. Tone is experimental; check `docker compose logs api stt`. |

## 10. What not to change casually

- Do not expose the service role key or DeepSeek/Qwen keys to the browser. The `web` container
  receives only the public Supabase URL/key, `ORIGIN` and `API_INTERNAL_URL`.
- Do not disable RLS in Supabase. The API uses a privileged connection, but RLS is the guard for
  every other path into the project.
- Do not add a sign-up page. The owner account is created in Supabase.
