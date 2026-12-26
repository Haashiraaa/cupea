# How Cupea works

**The core takes a new message, checks that it is fresh and not seen before, and passes it on.**

```
source            engine/copier.py                                      destination
telegram   --->   has text?  fresh?  claim it (mark as seen)   --->     telegram, console
```

## The order matters

1. **Has text?** If not, it is skipped.
2. **Fresh?** Older than `MAX_MESSAGE_AGE_SECONDS`, it is skipped.
3. **Claim it.** One database statement moves the channel's last seen id forward. If the id was
   already reached, the message is skipped. Two processes can never both claim a message.
4. **Send it.** If the destination says it is busy, the core waits as long as it was asked to and
   tries again, but only while the message will still be fresh.

The claim comes before the send, so a crash loses a message and never repeats one.

## Telegram

- Source and destination use one login, so they share one connection (`telegram/client.py`).
- Posts made by your own account in a From channel are copied too.
- Each copy is sent with an id worked out from the original. If a try did arrive but its answer was
  lost, Telegram refuses the next try, and Cupea counts it as delivered.
- Protected channels are refused when you pick them, when Cupea starts, and again on every message,
  because an owner can turn protection on at any time.
- When Telegram ends the login, or the connection cannot be made again, `cupea jobs copy` ends with
  an error.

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

**Known gap:** `cupea setup channels` picks Telegram for both sides, and the worker builds
Telegram's settings (`workers/copier.py`). A second real source or destination also needs a way to
pick it there and to store its settings.

## The database

SQLite, one file. `telegram_logins` (hash and session encrypted), `routes` (the To channel and the
plug-in names) and `route_sources` (each From channel, with the last message id seen).

After changing `db/orm/tables.py`: `alembic revision --autogenerate -m "what changed"`, read the new
file, then `cupea setup database`.
