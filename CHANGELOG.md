# NewtonHotline changelog

The version is set in `NewtonHotline.ns` (`kHlVersion`) and shown in the About slip.
When you build a release, set the same number in NTK's Project Settings.

## 1.0.1 (2026-12-28)

- `/nick` waits for the server to confirm the new name. Before, it said the
  name had changed even when the server refused, and showed two lines when it accepted.
- Confirmed in Einstein on a live server: connecting as a guest and chatting.

## 1.0.0 (2026-12-28)

- First version: public chat, private messages, the user list, server
  agreements, `/me` and `/nick`, remembered servers, guest and account login.
