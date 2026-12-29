# NewtonHotline changelog

The version is set in `NewtonHotline.ns` (`kHlVersion`) and shown in the About slip.
When you build a release, set the same number in NTK's Project Settings.

## 1.0.3 (2026-12-28)

- Turning the screen: the app now lays itself out just after the rotation
  instead of during it, because 1.0.2 could still lock up in Einstein.

## 1.0.2 (2026-12-28)

- Fixed a hang when turning the screen while connected. The app no longer
  closes and reopens: the chat, the connection, open slips and the line being
  written all stay.
- Confirmed in Einstein: private messages, a refused `/nick`, and scrolling back.

## 1.0.1 (2026-12-28)

- `/nick` waits for the server to confirm the new name. Before, it said the
  name had changed even when the server refused, and showed two lines when it accepted.
- Confirmed in Einstein on a live server: connecting as a guest and chatting.

## 1.0.0 (2026-12-28)

- First version: public chat, private messages, the user list, server
  agreements, `/me` and `/nick`, remembered servers, guest and account login.
