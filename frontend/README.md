# The app's screens

React, TypeScript, Vite, Tailwind and TanStack Query. The look is "Split": blue on top, dark blue below,
Red Hat Display.

```bash
npm ci
npm run dev        # http://localhost:5173, with `cupea jobs api` running next to it
npm test
npm run build      # makes dist/, which `cupea jobs api` then gives out
```

```
src/
  App.tsx         which screen to show: an account first, then Telegram, then copying
  app/            only for the Android app: its server and login, the back button
  api/            every call to the server, and the types it answers with
  components/     the parts screens are made of, icons, the bot
  features/       server/  accounts/  telegram/  copying/
  lib/            navigation (the part of the address after #), dates
  index.css       colours and font
```

- The login is a cookie that scripts cannot read. Any 401 leads back to the first screen.
- The page may only talk to its own server: `backend/src/api/web.py` sets that rule.
- `android/` is the Android app: see [docs/android.md](../docs/android.md).
- `public/` holds the icons for a phone's Home Screen, made from `docs/logo/`.
