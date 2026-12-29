# NewtonHotline

Version 1.0.2. See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

A chat-only Hotline client for the MessagePad 2000/2100 (Newton OS 2.1). It's built the same way as NewtonGo and NewtonGammon and connects through Newton Internet Enabler (1.1 or 2.0).

- Public chat, with `/me` and `/nick`
- The user list, and private messages
- The server's agreement, with Agree and Disconnect
- Remembers up to 80 servers you've connected to
- Guest or account login
- Works upright and sideways

![Two screens from the test simulator](screenshots.png)

## Files

| File | What it is |
|---|---|
| `NewtonHotline.pkg` | The ready-to-install package |
| `NewtonHotline.f` | The whole program as one NTK text file, with Mac (CR) line endings |
| `NewtonHotline.ns` | The same source with Unix line endings, for reading or for git |
| `icon/` | Extras icon: Mac resource file for NTK, plus PICT and PNG |
| `pkg/` | Script and compiler patch for building the package without NTK |
| `tests/` | A simulated Newton and Hotline sessions to test against (Python 3 with Pillow) |

After changing `NewtonHotline.ns`, make the NTK copy again:

    tr '\n' '\r' < NewtonHotline.ns > NewtonHotline.f

## Using it

Install `NewtonHotline.pkg` like any other package. It appears in Extras as **Hotline**.

1. Tap **Connect**. Enter the server (`host` or `host:port`; the usual port is 5500) and a nickname. Leave Login and Password empty to join as a guest. Then tap **Connect**.
2. If the server has an agreement, read it (**Next page** for more) and tap **Agree**. Closing the slip any other way disconnects.
3. Write on the **Say** line and tap **Send**, or press Return on a keyboard.
4. Tap **Users** to see who's there. Pick someone to send them a private message.

More:

- The scroll arrows look back through the last 200 messages. While you're looking back, the title says **New messages below** when something arrives.
- `/me waves` sends an action, and `/nick NewName` changes your nickname. Some servers don't let guests do that, and a line tells you if nothing changed.
- **Servers** in the Connect slip lists the servers you've joined, by the name each one gives itself. **Forget** removes the one filled in.
- Turning the screen keeps the chat, the connection and the line you were writing.
- **i > Prefs** has switches for the private message sound and the joining and leaving lines, and the connection log.

## Good to know

- The password shows as you type and is never saved. Hotline sends it only lightly disguised, so anyone on the way could read it.
- Servers that accept only encrypted (TLS) connections won't work.
- Text from other people can be MacRoman or UTF-8. Emoji and other characters the Newton's fonts lack show as `?`. What you send goes out as MacRoman, as from classic clients, so accented letters may look wrong in some modern ones.
- Private chat rooms aren't supported. Invitations are declined, and a line tells you who asked.
- Only the first 8 KB of a very long message or user list is kept.
- If the Newton goes to sleep, the connection drops. Tap **Connect** again.

## Building with NTK 1.6.4

1. In NTK, choose **File > New Project**, then open **Project > Settings**:
   - Application Name: `Hotline`
   - Application Symbol: `NewtonHotline:fstltna`
   - Platform: `Newton 2.1`
2. Add `NewtonHotline.f` to the project.
3. Choose **File > New Layout**, draw one plain **clView** of any size, save it as `NewtonHotline.lyt`, add it to the project and mark it as the main layout.
4. Make sure `NewtonHotline.f` is **above** `NewtonHotline.lyt` in the project window (**Project > Process Earlier**).
5. Give the clView an **afterScript** slot with this one line:

   ```
   foreach slot, val in kHlBase do thisView.(slot) := val;
   ```

6. For the icon, copy `icon/NewtonHotline Icons` into your BasiliskII shared folder together with its `.rsrc` and `.finf` entries. Add it to the project and pick "NewtonHotline icon" in Project Settings (and "NewtonHotline icon!" for the mask).
7. Choose **Project > Build Package** and download it.

If NTK reports an undefined constant, the fixes in NewtonGo's README apply here too.

## Building without NTK

The included package was made with [tntk](https://github.com/ekoeppen/tntk) on Linux. You need CMake, a C++ compiler, flex, bison and Python 3 with Pillow.

    git clone https://github.com/ekoeppen/tntk && cd tntk
    cmake -S . -B build -DUSE_DCL=OFF
    patch -p1 -d build/_deps/newt0-src < ../NewtonHotline/pkg/newt0-fixes.patch
    cmake --build build
    cd ../NewtonHotline
    python3 pkg/build.py ../tntk/build/tntk ../tntk/examples/native

The patch matters; NewtonGammon's README explains why.

## What's been tested

    python3 tests/test_hotline.py                            the source
    python3 tests/test_hotline.py -p                         the compiled package
    python3 tests/test_hotline.py -p --live HOST:PORT        also against a real server

The tests run the program in a simulated Newton. They cover login and refused login, chat in both text encodings, private messages, the user list, agreements, long, split and damaged messages, dropped connections and line wrapping.

The live test logs two simulated Newtons in to a real server and has them talk to each other. It expects an otherwise empty server with an agreement and guest login. It passes against [Mobius](https://github.com/jhalter/mobius) (source of 27 December 2026).

In Einstein, on a live Mobius server: connecting as a guest, sending chat, private messages, a refused `/nick`, scrolling back, turning the screen both ways while connected, disconnecting, and staying connected for over 10 minutes without typing.

**Not tested yet:** a real Newton, building in NTK, and servers other than Mobius.

## For anyone reading the source

Hotline is a binary protocol, and two Newton OS traps shape the reading code (Apple's Q&A "InputSpec Input Form 'Frame or 'Binary Buffer Bug" and Newton Technology Journal 3.2):

- Changing between `'binary` and the other input forms loses data that has already arrived, so everything is read as `'binary`, starting with the handshake.
- Creating the target binary inside the input spec can reset the Newton, so it's always made first.

Login leaves out the version number. Servers then use the simple login of client 1.2.3, and let you in before the agreement is answered.
