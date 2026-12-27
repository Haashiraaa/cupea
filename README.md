<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo/name-on-dark.svg">
    <img src="docs/logo/name-on-light.svg" alt="Cupea" height="80">
  </picture>
</h1>

Copies new messages from Telegram channels you follow into a channel of your own.

You pick **From** (one or more channels) and **To** (one channel). Cupea reads through your own
Telegram login, and passes on every new message exactly as it was written. It keeps no messages.

It runs from the terminal, or on a server with accounts and an app: in the
browser, or [on Android](docs/android.md).

**Use it with permission.** Copying a channel for other people needs its owner's agreement. When an
owner has turned copying off, Telegram marks the channel as protected, and Cupea leaves it alone.

## Set it up

You need Python 3.11 or newer, and an API ID and hash from <https://my.telegram.org> (API
development tools). Use the Telegram account that is in the channel you copy from **and** may post
in the channel you copy to.

```bash
git clone https://github.com/haashiraaa/cupea.git
cd cupea
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

cupea setup encryption-key     # writes ENCRYPTION_KEY into .env; back it up
cupea setup database           # makes data/cupea.db
cupea setup telegram           # asks for the API ID, hash, phone number and code
cupea setup channels           # shows your channels and asks for From and To
```

## Run it

```bash
cupea jobs copy --dry-run      # prints what would be copied, and sends nothing
cupea jobs copy                # copies, until you press Ctrl+C
```

### With accounts and the app

```bash
cupea setup jwt-secret         # writes JWT_SECRET into .env
cupea setup web                # gets the app's screens; you need a release for this, not main
cupea jobs api                 # open http://127.0.0.1:8000
cupea jobs copy                # in a second terminal: copies for every account
```

To make the screens yourself, see [frontend/README.md](frontend/README.md).

Everybody connects their own Telegram and picks their own From and To. `SIGNUP_LIMIT`
in `.env` says how many accounts there may be: 1, unless you change it. Accounts are for people of 18 and
over. To run it all on a server, see [docs/server.md](docs/server.md).

Run the commands from the project folder, because that is where `.env` and `data/` are. Copying
works only while `cupea jobs copy` is running.

| Command | What it does |
|---|---|
| `cupea` | lists the groups; `cupea setup` lists the scripts in one |
| `cupea check channels` | your channels, their ids, which are locked and where you can post |
| `cupea setup channels --from ID --from ID --to ID` | picks without asking |
| `cupea setup telegram --remove` | logs out at Telegram and deletes the login here |
| `cupea admin password NAME` | gives an account a new password |
| `cupea setup encryption-key --rotate` | puts a new key first and keeps the old one for reading |

Settings are explained in [.env.example](.env.example).

## What it promises

- **Exactly the same.** Bold text, links, emoji, pictures and files stay as they were. Only the time and the
  channel differ, and it does not say "forwarded from".
- **Never late.** A message older than 60 seconds is dropped (`MAX_MESSAGE_AGE_SECONDS`). A copy gets
  a new time on Telegram, so an old trading signal would look new.
- **Never twice.** A message is marked as seen before it is sent. If Cupea crashes in between, that
  message is lost, not repeated.
- **Nothing kept.** Only the id of the last message seen in each channel is stored. What messages say
  is not stored or logged.
- **Passwords cannot be read**, by anybody. Only an argon2 hash is stored.
- **Your login is encrypted** in the database, and decrypted only when Cupea connects. Whoever has
  both `.env` and `data/` has your Telegram account, so keep them private.

## What it does not do yet

- Several pictures posted together arrive one by one.
- Edits and deletions in From are not repeated in To.
- Messages posted while Cupea is off, or cut off for longer than the age limit, are not copied.
- One Telegram login and one route for each account, and one for the terminal.
- It sends no emails, so an address is not checked, and a forgotten password needs whoever runs the
  server (`cupea admin password`).
- Whoever runs the server has the key, so they could read the Telegram logins on it. Only use a server
  of somebody you trust.
- The tests use a stand-in for Telegram. Copying between real channels has not been tried yet.

## How it is built

A small core with plug-ins around it. It follows my
[project rule](https://github.com/haashiraaa/project-rule), and
[docs/architecture.md](docs/architecture.md) says how a message travels and how to add a plug-in.

```
backend/src/
  engine/         the core: fresh, not seen before, pass it on
  sources/        plug-ins that read:  telegram
  destinations/   plug-ins that send:  telegram, console
  telegram/       what both Telegram plug-ins share: connection, login, channel list
  workers/        the long-running process behind `cupea jobs copy`
  api/  main.py   the API: accounts, Telegram, channels, start and stop
  db/             the tables, and every read and write
  config/  exceptions/  security/  plugins.py  schemas.py  logger.py
frontend/         the app's screens, and the Android app around them
scripts/          the `cupea` command: one file per script
alembic/          database changes
tests/            laid out like the code
docs/
deploy/           what a server needs: systemd and Caddy files, deploy.sh and update.sh
```

## Work on it

```bash
pip install -e ".[dev]"
ruff check . && pyright && pytest -q -n auto
alembic check                  # if a table changed
cd frontend && npm test && npm run build    # if a screen changed
```

Pull request titles are `feat: ...`, `fix: ...` and so on, because they write the changelog and the
version: see [docs/releasing.md](docs/releasing.md).

## License

[Apache 2.0](LICENSE)
