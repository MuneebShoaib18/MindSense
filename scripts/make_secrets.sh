#!/usr/bin/env sh
# Creates the local secret files used by docker-compose.yml. Run once per machine.
# The files live in ./secrets, which is git-ignored. Never commit or share them.
set -eu
mkdir -p secrets
chmod 700 secrets
if [ ! -f secrets/audio_kek ]; then
  # Key-encryption key (D-45): wraps every per-recording key. 32 random bytes, base64.
  openssl rand -base64 32 > secrets/audio_kek
  echo "Created secrets/audio_kek"
fi
if [ ! -f secrets/admin_password ]; then
  openssl rand -base64 18 > secrets/admin_password
  echo "Created secrets/admin_password (read it once to log in, then change it)"
fi
if [ ! -f secrets/jwt_secret ]; then
  # Signs login tokens (D-48). Changing it logs everyone out.
  openssl rand -base64 48 > secrets/jwt_secret
  echo "Created secrets/jwt_secret"
fi
chmod 600 secrets/*
