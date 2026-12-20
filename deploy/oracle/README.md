# Deploy the backend to Oracle Cloud (Always Free)

Runs the API on one free ARM server, behind [Caddy](https://caddyserver.com/) for automatic HTTPS. Vectors stay in Qdrant Cloud, the LLM on Groq and the frontend on Vercel.

```text
Browser -> Vercel (frontend)
        -> Caddy :443 -> FastAPI + BM25 + embedding model + reranker   (this server)
                              -> Qdrant Cloud, Groq
```

## 1. Create the server

In the Oracle console: **Compute > Instances > Create instance**.

| Setting | Value |
|---|---|
| Image | Canonical Ubuntu 24.04 |
| Shape | Ampere, `VM.Standard.A1.Flex`, **2 OCPUs, 6 GB memory** |
| Networking | A new VCN with a public subnet, and a public IPv4 address |
| SSH keys | Upload your public key (for example `~/.ssh/id_rsa.pub`) |
| Advanced options > Management > cloud-init script | Paste [`setup.sh`](setup.sh) |

Two OCPUs is the whole Always Free ARM allowance, so check that the shape is marked **Always Free-eligible**. The 1 GB AMD shape is too small for the models.

"Out of capacity" means the region has no free ARM servers at that moment. Try another availability domain, or try again later.

## 2. Open the web ports

In the instance's subnet, open its security list and add an ingress rule: source `0.0.0.0/0`, protocol TCP, destination ports `80,443`.

## 3. Start it

Wait about three minutes for the setup script, then run these from the project folder on your computer, with the server's public IP in place of `SERVER_IP`:

```bash
scp backend/.env ubuntu@SERVER_IP:/opt/cloudflare-assistant/backend/.env
ssh ubuntu@SERVER_IP "cd /opt/cloudflare-assistant/deploy/oracle && chmod 600 ../../backend/.env && docker compose up -d --build"
```

The first start builds the image and downloads about 1.5 GB of model weights.

## 4. Check it

For the IP `1.2.3.4` the address is `https://1-2-3-4.sslip.io`. `/health` should report `"pipeline": "ready"`.

To make the website use it, set `VITE_API_URL` to that address in Vercel and redeploy.

## Update and inspect

Run on the server, in `/opt/cloudflare-assistant/deploy/oracle`:

```bash
git pull && docker compose up -d --build   # deploy the latest main
docker compose logs -f backend             # watch the logs
```

## Good to know

- Rate limits are kept in memory, so this server and any other deployment count separately. They share the same Groq quota.
- Oracle can reclaim Always Free servers that stay idle for 7 days: CPU, network **and** memory all under 20%. The loaded models use more memory than that on a 6 GB server.
- Stopping and starting the instance can change its public IP. If it does, update `deploy/oracle/.env` and `VITE_API_URL`, or use a reserved IP.
