# The Android app

The same screens as in the browser, in an app. The first screen says which Cupea server it uses, and
**Change** there picks another one. An app that was made without a server asks for it first. Copying goes on at the server, so the phone may be off.

## Install it

1. On the phone, open the [newest release](https://github.com/haashiraaa/cupea/releases/latest) and download
   `cupea.apk`.
2. Open the file. Android asks once whether your browser may install apps: allow it.
3. Check the server's address at the bottom, or type yours, such as `cupea.example.com`. Then log in or create
   an account.

Update by installing a newer `cupea.apk` over it. You stay logged in. Android 7 or newer.

## Make the signing key (once, before the first release with an app)

Android only installs an update that is signed with the same key. So the key is made once and kept for good.

```bash
cupea setup android-key
```

It writes the folder `~/cupea-android-key` and says how to add its two secrets on GitHub, `ANDROID_KEY` and
`ANDROID_KEY_PASSWORD`. **Back up that folder outside this computer, and never share it.** If the key is lost,
everybody has to remove the app and install it again. Whoever steals it can sign an app that phones accept as
an update of yours.

From then on every release has a `cupea.apk`. A release made without the secrets has none, and says so in its
workflow run.

## Put your server's address in it

On GitHub: the repository, Settings, Secrets and variables, Actions, the tab **Variables**, New repository
variable. Name `CUPEA_SERVER`, value such as `cupea.example.com`. From the next release on, the app opens with
that server. Somebody who already picked a server keeps theirs.

Anybody who downloads the app then sees the address. `SIGNUP_LIMIT` ([server.md](server.md)) decides whether
they can make an account.

## How it is made

- [Capacitor](https://capacitorjs.com) shows the files of `frontend/dist` in Android's own browser window.
  `frontend/android/` is the Android project, and `frontend/capacitor.config.ts` its settings.
- `frontend/src/app/` is all that differs from the browser: the server's address and the login token, which are
  encrypted with a key that Android guards, and the back button.
- The app only talks to `https` addresses. The server lets it in through `CORS_ORIGINS` in `.env`
  (`https://localhost` is the app).
- The version comes from the release. Nothing has to be raised by hand.

To build it yourself you need Node 22, Java 21 and the Android SDK:

```bash
cd frontend
npm ci && npm run build && npx cap sync android
cd android && ./gradlew assembleDebug     # app/build/outputs/apk/debug/app-debug.apk
```

A test build has another key, so remove it before you install a released one.
