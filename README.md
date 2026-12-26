<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo/name-on-dark.svg">
    <img src="docs/logo/name-on-light.svg" alt="Cupea" height="80">
  </picture>
</h1>

Copies new messages from Telegram channels you follow into a channel of your own.

You pick **From** (one or more channels) and **To** (one channel). Cupea reads through your own
Telegram login, and passes on every new message exactly as it was written. It keeps no messages.

This is the first version: it runs from the terminal. Accounts, screens and an Android app come next.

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

Run the commands from the project folder, because that is where `.env` and `data/` are. Copying
works only while `cupea jobs copy` is running.

| Command | What it does |
|---|---|
| `cupea` | lists the groups; `cupea setup` lists the scripts in one |
| `cupea check channels` | your channels, their ids, which are locked and where you can post |
| `cupea setup channels --from ID --from ID --to ID` | picks without asking |
| `cupea setup telegram --remove` | logs out at Telegram and deletes the login here |
| `cupea setup encryption-key --rotate` | puts a new key first and keeps the old one for reading |

Settings are explained in [.env.example](.env.example).

## What it promises

- **Never late.** A message older than 60 seconds is dropped (`MAX_MESSAGE_AGE_SECONDS`). A copy gets
  a new time on Telegram, so an old trading signal would look new.
- **Never twice.** A message is marked as seen before it is sent. If Cupea crashes in between, that
  message is lost, not repeated.
- **Nothing kept.** Only the id of the last message seen in each channel is stored. What messages say
  is not stored or logged.
- **Your login is encrypted** in the database, and decrypted only when Cupea connects. Whoever has
  both `.env` and `data/` has your Telegram account, so keep them private.

## What it does not do yet

- Text and captions only. Pictures, files, bold text and hidden links are left out; so are messages
  with no text.
- Edits and deletions in From are not repeated in To.
- Messages posted while Cupea is off, or cut off for longer than the age limit, are not copied.
- One login and one route.
- It does not start again by itself after it ends with an error. Run it under something that
  restarts it, such as systemd.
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
  db/             the tables, and every read and write
  config/  exceptions/  security/  plugins.py  schemas.py  logger.py
scripts/          the `cupea` command: one file per script
alembic/          database changes
tests/            laid out like the code
docs/
```

## Work on it

```bash
pip install -e ".[dev]"
ruff check . && pyright && pytest -q -n auto
alembic check                  # if a table changed
```

Pull request titles are `feat: ...`, `fix: ...` and so on, because they write the changelog and the
version: see [docs/releasing.md](docs/releasing.md).

## License

[Apache 2.0](LICENSE)
