# Put Cupea on a server

For a small Ubuntu 24.04 server, such as Vultr's 1 CPU and 1 GB plan. Two programs run all the time:
`cupea-api` answers the app, and `cupea-copy` copies. Caddy stands in front of the API and adds https.

These steps have not been tried on a real server yet.

## Before you start

- Make the server with **Ubuntu 24.04 LTS** and your SSH key.
- Point a name at it: an A record such as `cupea.example.com` with the server's IP address. The app
  needs https, and the certificate is made for a name.

Below, replace `cupea.example.com` with your name.

## 1. The server (as root)

```bash
apt update && apt upgrade -y
apt install -y python3-venv git caddy sqlite3 ufw
ufw allow OpenSSH && ufw allow 80,443/tcp && ufw --force enable
adduser --disabled-password --gecos "" cupea
```

## 2. Cupea (as the user cupea)

```bash
su - cupea
git clone https://github.com/haashiraaa/cupea.git
cd cupea
python3 -m venv .venv
.venv/bin/pip install -e .
source .venv/bin/activate

cp .env.example .env
sed -i 's/^COOKIE_SECURE=.*/COOKIE_SECURE=true/' .env
cupea setup encryption-key
cupea setup jwt-secret
cupea setup database
exit
```

While the repository is private, `git clone` asks for a GitHub username and a token with read access.

**Copy `ENCRYPTION_KEY` from `.env` to a safe place.** Without it, everybody has to connect Telegram
again.

## 3. Keep it running (as root)

```bash
cp /home/cupea/cupea/deploy/cupea-*.service /etc/systemd/system/
sed 's/cupea.example.com/YOUR.NAME.HERE/' /home/cupea/cupea/deploy/Caddyfile > /etc/caddy/Caddyfile
systemctl daemon-reload
systemctl enable --now cupea-api cupea-copy
systemctl reload caddy
```

Both start again after a crash and after a reboot.

## 4. Check it, and make your account

```bash
curl https://cupea.example.com/api/health
systemctl status cupea-api cupea-copy --no-pager
```

The first line should say `"status":"ok"` and `"sign_up_open":true`. **Make your account right away:**
the first account can be made by anybody who finds the server. After that new accounts are off. To let
somebody else in, set `SIGN_UP_OPEN=true` in `.env`, restart `cupea-api`, and set it back afterwards.

Until the screens exist, `https://cupea.example.com/api/docs` lets you try every request.

## Look after it

| To | Run |
|---|---|
| read the logs | `journalctl -u cupea-copy -f` (or `-u cupea-api`) |
| restart after changing `.env` | `systemctl restart cupea-api cupea-copy` |
| give somebody a new password | as cupea, in its folder: `.venv/bin/cupea admin password NAME` |
| back up | as cupea, in its folder: `sqlite3 data/cupea.db ".backup backup.db"`; keep it apart from the key |

Update to a newer version:

```bash
su - cupea -c 'cd cupea && git pull --ff-only && .venv/bin/pip install -e . && .venv/bin/cupea setup database'
systemctl restart cupea-api cupea-copy
```
