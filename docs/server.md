# Put Cupea on a server

For a small Ubuntu server (24.04 or 26.04 LTS), such as Vultr's 1 CPU and 1 GB plan. Two programs run
all the time: `cupea-api` answers the app, and `cupea-copy` copies. Caddy stands in front of the API and
adds https. Do the steps in order, and don't go past a **CHECK** that fails.

## Before you start

- Make the server with an Ubuntu **LTS** version and your SSH key.
- Point a name at it: an A record such as `cupea.example.com` with the server's IP address. The app needs
  https, and the certificate is made for a name. On Cloudflare, set it to **DNS only** (grey cloud).

Below, replace `cupea.example.com` with your name, and `SERVER_IP` with the address.

**CHECK**, on your own computer: `dig +short cupea.example.com` prints `SERVER_IP`.

## 1. The server (as root)

```bash
apt update && apt upgrade -y
apt install -y python3-venv git curl caddy sqlite3 ufw fail2ban unattended-upgrades
adduser --disabled-password --gecos "" cupea
timedatectl set-timezone UTC
```

The user `cupea` runs the programs. It has no password and cannot become root.

Firewall, blocking of people who guess passwords, and security updates by themselves:

```bash
ufw allow OpenSSH && ufw allow 80,443/tcp && ufw allow 443/udp && ufw --force enable
systemctl enable --now fail2ban
dpkg-reconfigure -f noninteractive unattended-upgrades
```

Swap, so that 1 GB of memory is not a hard wall. Skip it if `swapon --show` prints something.

```bash
fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
```

Only SSH keys may log in, never a password:

```bash
cat > /etc/ssh/sshd_config.d/00-hardening.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
EOF
sshd -t && systemctl reload ssh
```

The name must start with `00-`: the first value read wins, and many servers come with a file that allows
passwords.

**CHECK:** keep this window open. In a new one, `ssh root@SERVER_IP` still lets you in. Then here:

```bash
sshd -T | grep -E '^(passwordauthentication|permitrootlogin)'   # no, and without-password
timedatectl | grep synchronized                                 # yes: Telegram needs the right time
free -h && ufw status
```

## 2. Cupea (as the user cupea)

```bash
su - cupea
git clone https://github.com/haashiraaa/cupea.git
cd cupea
git checkout "$(git describe --tags --abbrev=0)"    # the newest release
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

cp .env.example .env
sed -i 's/^COOKIE_SECURE=.*/COOKIE_SECURE=true/' .env
cupea setup encryption-key
cupea setup jwt-secret
cupea setup database
cupea setup web                                      # the app's screens
grep ENCRYPTION_KEY= .env
exit
```

**Copy `ENCRYPTION_KEY` into your password manager.** Without it, everybody has to connect Telegram
again. Never send it, or the rest of `.env`, to anybody.

## 3. Keep it running (as root)

```bash
cp /home/cupea/cupea/deploy/cupea-*.service /etc/systemd/system/
sed 's/cupea.example.com/YOUR.NAME.HERE/' /home/cupea/cupea/deploy/Caddyfile > /etc/caddy/Caddyfile
systemctl daemon-reload
systemctl enable --now cupea-api cupea-copy
caddy validate --config /etc/caddy/Caddyfile
systemctl reload caddy
install -m 755 /home/cupea/cupea/deploy/deploy.sh ~/deploy.sh    # for updates, see below
```

Both start again after a crash and after a reboot.

## 4. Check it, and make your account

```bash
systemctl status cupea-api cupea-copy --no-pager
curl https://cupea.example.com/api/health
```

No certificate? See `journalctl -u caddy -n 50 --no-pager`. Usually the name does not point here yet.

The last line should say `"status":"ok"` and `"sign_up_open":true`. **Open `https://cupea.example.com` and
make your account right away.**

`SIGNUP_LIMIT` in `.env` says how many accounts there may be: 1, unless you change it. To let more people in,
raise it and restart `cupea-api`. It is a number, not a guest list: while there is room, anybody who finds
the address can take a place. So raise it when somebody is about to sign up. Accounts that exist always keep
working, also when you lower it.

On Android, install [the app](android.md). On an iPhone, add the page to the Home Screen: it then opens like
an app. `https://cupea.example.com/api/docs`
lets you try every request by hand.

**Already copying from the terminal?** What `cupea setup channels` picked belongs to no account and keeps
running next to what you pick in the app, so every message would arrive twice. Before you press start in the
app, run this as cupea, in its folder: `.venv/bin/cupea setup telegram --remove`.

## Look after it

| To | Run |
|---|---|
| read the logs | `journalctl -u cupea-copy -f` (or `-u cupea-api`) |
| restart after changing `.env` | `systemctl restart cupea-api cupea-copy` |
| give somebody a new password | as cupea, in its folder: `.venv/bin/cupea admin password NAME` |
| see what is wrong | `journalctl -u cupea-copy -p warning --since today` |

**Know when it is down.** A free uptime monitor (UptimeRobot, Better Stack) on
`https://cupea.example.com/api/health` tells you when the API stops. It does not see `cupea-copy`: the app
shows `offline` when that one is not running.

**Update** to a release, or go back to an older one (as root):

```bash
~/deploy.sh X.Y.Z        # such as 0.5.0; never a branch
```

Give a new release a few minutes before you deploy it: GitHub is still making its screens.

No `~/deploy.sh` yet? Put it there once. It never has to change, because it runs the `deploy/update.sh` of the
release you name:

```bash
curl -fsSL https://raw.githubusercontent.com/haashiraaa/cupea/main/deploy/deploy.sh -o ~/deploy.sh
chmod +x ~/deploy.sh
```

It saves the database in `/home/cupea/cupea/backups` first, and keeps the last five. Those copies are on
the same disk. If the server is lost, everybody makes their account and connects Telegram again.
An older release does not undo database changes; if it does not start, put a saved copy back.
