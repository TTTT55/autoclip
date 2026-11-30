# AutoClip single-VPS deployment (free-tier personal testing)

This deployment targets an ARM64 Ubuntu VPS with a persistent disk. It runs the
FastAPI app, FFmpeg, Faster-Whisper, Ollama and Caddy on one machine. The Vercel
frontend remains separate.

## Free-tier target and constraints

Oracle Cloud Infrastructure (OCI) Always Free currently documents up to
2 Ampere A1 OCPUs and 12 GB RAM in total, plus 200 GB of block-volume storage.
This is a small personal-test host, not a production inference server. Capacity
is not guaranteed in every home region. OCI can reclaim A1 instances it judges
idle, so do not treat this as guaranteed always-on hosting.

Use one A1 instance with 2 OCPUs, 12 GB RAM, Ubuntu 22.04/24.04 ARM64 and a
100-200 GB boot volume, staying within the account's Always Free quota. Confirm
the Console marks every resource Always Free before creating it. Do not add
paid load balancers, public IP options, storage or compute.

The compose file caps the API at 5 GB and Ollama at 6 GB, leaving a little
headroom for the OS and Caddy. It defaults to Qwen 3 1.7B and Whisper base,
CPU/int8 transcription, and disables optional OpenCV reframe analysis to keep
memory and CPU use manageable. This will be slow on 2 OCPUs. If the model does
not fit, lower OLLAMA_MODEL to a smaller Ollama model; do not raise container
memory limits beyond host capacity.

## Before deployment

1. Create an OCI account and select the intended home region carefully. A1
   Always Free capacity may be unavailable ("out of host capacity").
2. Create one VM.Standard.A1.Flex instance with 2 OCPUs and 12 GB memory.
3. Use Ubuntu ARM64 and a boot volume within the Always Free storage allowance.
4. Assign a public IPv4 address and configure OCI ingress for TCP 22, 80 and
   443. Do not expose ports 8000 or 11434.
5. Create a DNS name pointing to the VM public IPv4. A free dynamic-DNS name
   can be used for personal testing, provided its provider permits this use.
   Caddy obtains and renews HTTPS certificates automatically for a valid
   public DNS name. Without a DNS name and valid TLS, browser requests from
   Vercel may be blocked or fail.
6. Keep the SSH private key private. Restrict SSH ingress to your own IP when
   possible.

## Install Docker on Ubuntu

Install Docker Engine and the Compose plugin using Docker's official Ubuntu
instructions: https://docs.docker.com/engine/install/ubuntu/

Then:

```bash
sudo mkdir -p /opt/autoclip
sudo chown "$USER":"$USER" /opt/autoclip
cd /opt/autoclip
git clone https://github.com/TTTT55/autoclip.git .
cp .env.example .env
nano .env
```

Set:
- API_DOMAIN to the DNS name pointing at this server.
- AUTOCLIP_API_KEY to a unique secret generated with `openssl rand -hex 32`.
- AUTOCLIP_CORS_ORIGINS to the exact Vercel production origin, including
  `https://` and no trailing slash.
- Keep the low-memory model defaults initially.

Protect the environment file:

```bash
chmod 600 .env
mkdir -p data temp
```

## Start the stack

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f api ollama caddy
```

Pull the selected model once:

```bash
docker compose exec ollama ollama pull qwen3:1.7b
```

Wait for the API health check:

```bash
curl -fsS https://$API_DOMAIN/health
```

Expected response: `{"status":"ok"}`.

## Configure Vercel

In the frontend Vercel project, set:

- `NEXT_PUBLIC_AUTOCLIP_API_URL=https://your-api-domain`

Redeploy the frontend after changing this variable. Enter the same
`AUTOCLIP_API_KEY` in the AutoClip dashboard's API key field. The key is
sent as an `X-API-Key` request header and must never be added to a
`NEXT_PUBLIC_*` environment variable.

## Updates and operations

```bash
cd /opt/autoclip
git pull
docker compose up -d --build
docker compose logs --tail=200 api
docker compose exec ollama ollama list
docker stats
```

Generated media is stored in `./temp`; SQLite job metadata in `./data`.
Back up these directories before changing or recreating the VM. Ollama models
and Whisper downloads are stored in named Docker volumes.

## Important limitations

- This is a single-process personal test deployment. Do not increase Uvicorn
  workers: the current job pipeline uses in-process daemon threads and
  explicitly marks running jobs interrupted on API restart.
- Only one or a few jobs should be run sequentially on this small CPU instance.
- Local Qwen inference and video rendering will be slow. No GPU is included.
- The current app uses local filesystem paths for output downloads. This
  compose stack mounts persistent local storage, but it is not shared or
  replicated storage.
- No automated social publishing is enabled.
- Keep API key private. Rotate it by changing .env and recreating the API
  container: `docker compose up -d --force-recreate api`.
- This is not a production multi-user setup. Add a proper queue, object storage,
  backups, monitoring and stronger user authentication before opening it to
  public users.

## Troubleshooting

- `docker compose logs -f ollama`: model runtime and memory errors.
- `docker compose logs -f api`: Python, FFmpeg and transcription errors.
- `docker compose exec api ffmpeg -version`: verify FFmpeg is installed.
- `docker compose exec api python -c "import ctranslate2; print(ctranslate2.__version__)"`:
  verify the ARM64 CTranslate2 package imported.
- If A1 capacity is unavailable, do not create a paid shape accidentally;
  wait and retry or stop here until another free option is chosen.
