# How Cupea works

**The core takes a new message, checks that it is fresh and not seen before, and passes it on.**

```
source            engine/copier.py                                      destination
telegram   --->   fresh?  claim it (mark as seen)   --->                telegram, console
```

## The order matters

1. **Fresh?** Older than `MAX_MESSAGE_AGE_SECONDS`, it is skipped.
2. **Claim it.** One database statement moves the channel's last seen id forward. If the id was
   already reached, the message is skipped. Two processes can never both claim a message.
3. **Send it.** If the destination says it is busy, the core waits as long as it was asked to and
   tries again, but only while the message will still be fresh.

The claim comes before the send, so a crash loses a message and never repeats one.

## Telegram

- Source and destination use one login, so they share one connection (`telegram/client.py`).
- Telegram makes the copy itself (`ForwardMessagesRequest` without the author). Cupea only names the
  message, so nothing is read, changed or downloaded, and it is one short request whatever is in it.
- Posts made by your own account in a From channel are copied too.
- Each copy is sent with an id worked out from the original. If a try did arrive but its answer was
  lost, Telegram refuses the next try, and Cupea counts it as delivered.
- Protected channels are refused when you pick them, when Cupea starts, and again on every message,
  because an owner can turn protection on at any time.
- Telegram sends new messages to one connection of a login. Only the worker's connection asks for them;
  every other one (the channel list, logging in and out) says it does not want them (`make_client`).

## The API and the worker

They are two processes that never talk to each other, only to the database.

```
app  --->  API (cupea jobs api)  --->  database  <---  worker (cupea jobs copy)  --->  Telegram
```

- The API writes what a person wants: this From, this To, on or off. The worker looks every 2 seconds
  and starts, stops or restarts one task per route (`workers/supervisor.py`).
- The worker writes back how it is going: `copying`, `retrying` or `failed`, with the reason. It also
  writes that it is alive every 30 seconds. When that stops for 90 seconds the API says `offline`.
- The app does not ask again and again how it goes: `GET /api/route/live` stays open and sends the route each
  time it changes (server-sent events). SQLite cannot call the API, so the API reads its change number
  (`PRAGMA data_version`) four times a second while somebody is looking (`db/watch.py`). When the line breaks the
  app opens it again, and asks every 5 seconds until it works.
- A route that breaks is tried again after 5 seconds, then 10, up to 5 minutes. One that needs its
  owner (login ended, channel locked) is switched off, and says why.
- What is set up from the terminal belongs to no account (`user_id` is empty) and runs next to the rest.

| Request | What it does |
|---|---|
| `GET /api/health` | is it running, and may a new account be made |
| `POST /api/auth/register`, `login`, `logout`, `password`, `delete`; `GET /api/auth/me` | accounts |
| `POST /api/telegram/code`, then `login`, then `password` if it says `password_needed` | connects Telegram |
| `GET /api/telegram`, `DELETE /api/telegram` | is it connected; disconnect |
| `GET /api/channels` | your channels, read from Telegram each time |
| `GET /api/route`, `PUT /api/route`, `POST /api/route/start`, `POST /api/route/stop` | From and To, and copying |
| `GET /api/route/live` | the same as `GET /api/route`, sent again at every change |

The API also gives out the app's screens (`api/web.py`), from `frontend/dist`. Every release has them ready
made, and `cupea setup web` puts them there.

The Android app gets a token in the answer to a login and sends it as `Authorization: Bearer`. A browser
sends `X-Cupea-Client: web` and gets an HttpOnly cookie in its place. A 401 always means "log in to
Cupea again"; trouble with Telegram is a 409 or a 502.

## Add a plug-in

A new destination is one file. This one appends to a text file:

1. Put its settings in `backend/src/schemas.py`.

   ```python
   class TextFileSettings(BaseModel):
       path: str
   ```

2. Write `backend/src/destinations/text_file.py`.

   ```python
   class TextFile(Destination):
       name = "text-file"            # stored in the database, so it never changes
       settings_model = TextFileSettings
       settings: TextFileSettings

       async def send(self, message: Message) -> None:
           with open(self.settings.path, "a") as file:
               file.write(message.text + "\n")
   ```

3. Import it in `backend/src/destinations/__init__.py`. That registers it.

A source is the same, with `listen()` in place of `send()`. What each must do is written in
`sources/base.py` and `destinations/base.py`.

**Known gap:** `cupea setup channels` and the API pick Telegram for both sides, and the worker builds
Telegram's settings (`workers/copier.py`). A second real source or destination also needs a way to
pick it there and to store its settings.

## The database

SQLite, one file. `users`, `telegram_logins` (hash and session encrypted), `pending_logins` (a login that
waits for its code, encrypted), `rate_limit_events`, `routes` (the To channel, the plug-in names, on or off,
and how it is going) and `route_sources` (each From channel, with the last message id seen).

After changing `db/orm/tables.py`: `alembic revision --autogenerate -m "what changed"`, read the new
file, then `cupea setup database`.
