#!/bin/bash
# Prepares a fresh Ubuntu server: installs Docker and downloads the project.
# Paste it as the cloud-init script when creating the instance, or run it
# there with sudo. It is safe to run again.
set -euo pipefail

REPO=https://github.com/akashp2002/CLOUDFLARE_ASSISTANT.git
APP_DIR=/opt/cloudflare-assistant

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-compose-v2 git curl
systemctl enable --now docker
usermod -aG docker ubuntu

if [ ! -d "$APP_DIR/.git" ]; then
  git clone --depth 1 "$REPO" "$APP_DIR"
fi

# A hostname for the HTTPS certificate. sslip.io resolves 1-2-3-4.sslip.io to
# 1.2.3.4, so no domain is needed. To use your own, edit this file.
if [ ! -f "$APP_DIR/deploy/oracle/.env" ]; then
  ip=$(curl -4 -fsS --retry 5 https://checkip.amazonaws.com)
  echo "API_DOMAIN=${ip//./-}.sslip.io" > "$APP_DIR/deploy/oracle/.env"
fi

chown -R ubuntu:ubuntu "$APP_DIR"
echo "Ready. $(cat "$APP_DIR/deploy/oracle/.env")"
