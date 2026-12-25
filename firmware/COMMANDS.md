# Command reference — WiFi / UART / RS485

One command language on every channel. Send a text line, get a text reply.
Replies start with `OK`, `ERR`, `PONG`, or are a bare value (`STAGE?` → `2`).

> This file is the authoritative reference. It is updated together with any
> firmware change that adds/changes commands or APIs.

**A board answers only the commands its build carries.** Since 2026-08-09 there
is one binary per module type (`pio run -e mice_nong` / `-e mice_lift` /
`-e mice_blank`), so this reference is the union: the core commands are on every
board, and a module's commands are only on a board built for that module.
`HELP` on the board itself always tells the truth for that board, and
`SET TYPE` only accepts a type its binary can boot.

## Channels

### 1. WiFi — website

The module page groups controls into Move it, Shows & files, and Setup & wiring.
The technical-details switch is available on all three tabs; it reveals the
module ID and firmware version. The hub light tool labels RGB controls in plain
words and reports command success or refusal beside the control used. Optional
saved shows and PC music controls expand on click; RGB EFFECT rainbow is unchanged.


Open `http://<name>.local/` or the IP printed on serial (e.g. `http://10.77.237.159/`).
Everything is clickable, and the **Console** card at the bottom sends any raw
command from this table. If the module can't join WiFi it opens its own AP
named after the module (pass in `config/conf_network.h`) with the same website
at `http://192.168.4.1/`.

**Every module in `ON` mode hosts that AP all the time — including while it is
connected to the show network.** It is not only a fallback:

* the credentials set with `SET WIFI` are always what gets tried, ahead of
  anything compiled into `config.h` (those are a factory fallback only);
* a module parked out of router range can join a *nearby module's* AP and
  reach the network through it, so one board in a good spot covers the ones
  around it;
* and a module you cannot reach at all is still reachable at `192.168.4.1`
  to fix its settings — which is the whole point of never needing a reboot.

Nothing about the radio needs a reboot any more. `WIFI` shows where it is and
`WIFI ON|OFF|AP|RETRY|SCAN|CLEAR` changes it on the spot, because a show cannot be
power-cycled to correct a typo'd network name.

### Groups — which modules are allowed to link

A module's fallback hotspot password is **derived from its group name**, so
modules in one group share it automatically and nothing has to be typed twice:

```
> GROUP mice-show
OK group "mice-show" appass=3f9a1c0b7e2d4a55
```

That is what makes automatic linking safe. With no venue WiFi, a grouped module
scans, finds a neighbour's hotspot and joins it **without ever having met it** —
because the only hotspot it can actually get into is a group-mate's. Two
companies working the same site each let their own modules find each other, and
neither can touch the other's.

An **ungrouped** module never goes hunting. It would be using the shared
compiled-in password, which proves nothing about who owns the board, so it
stays on its own hotspot and waits — exactly as before.

Set it from the hub's **Network** tab (tick the modules that belong together,
give the group a name) or with `GROUP` on any channel.

### Reaching a module through another one

A module parked out of router range joins a nearby module's AP — but it is then
on that module's private subnet, where the PC cannot see it. The module it
joined forwards for it:

```
PC --USB--> lift-test --its own AP--> nong
> PEERS                       # what can this module see?
[{"id":85,"name":"lift-test",...},{"id":67,"name":"nong","ip":"192.168.4.2"}]
> REACH nong PING             # ...and talk to it
PONG 67 nong nong
```

**A weak link is not a failed link.** A module far from the router still
*connects* — badly, and a show stutters. So signal strength is checked too: if
the show network is weak (below about -78 dBm) and a neighbouring module's
hotspot is clearly stronger, the module joins the neighbour and is reached
through it. It returns to the show network once that is properly good again
(-67 dBm), not merely less bad — the two thresholds differ on purpose, so a
module sitting near the boundary cannot flip between networks forever.

`WIFI` shows `via="<module>"` while a module is leaning on a neighbour. The
rule lives in `src/core/WifiLink.h` and is unit-tested on a PC, because a real
-80 dBm signal cannot be produced on a bench.

**One cable is enough for a whole installation with no venue WiFi.** Plug the
PC into any one module and let the others join *that* module's hotspot. The hub
addresses them as `usb:<port>@<name>` — over this cable, then through it to the
module called `<name>` — and wraps every call in `REACH`. The module's website,
Nong Studio, file upload and sequence playback all work on a module the PC has
no route to at all, because only the device string changed.

`REACH` takes an ip, a module name or a bus id, and gives back exactly what
that module answered — one command in, one reply line out, the same shape as
the RS485 bridge (`#3 GOTO 2`). Nothing upstream has to learn a new protocol.

It is for **finding and configuring** a module, not for driving one in a show:
it blocks for up to 800 ms waiting for the far module, so it refuses with
`ERR busy` while this module is moving rather than stall a joint mid-move. In
a show, address the module directly or use RS485.

### 2. WiFi — HTTP API (for scripts / show controller)

```
GET /api/cmd?c=<url-encoded command>      -> reply text
```
```bash
curl "http://lift.local/api/cmd?c=GOTO%202"
curl "http://10.77.237.159/api/cmd?c=RGB%20255%200%200"
curl "http://lift.local/api/cmd?c=PLAY%20/music/intro.mp3"
```

Other endpoints:

| Endpoint | What |
|---|---|
| `GET /api/status` | full status JSON (stage, rgb, audio, wifi, ...) |
| `GET /api/peers` | all modules found on the network |
| `GET /api/files?dir=/music[&offset=N][&limit=N]` | list SD files (`/music`, `/moves`, `/data`), one bounded page (default up to 200 files / 16 KB / 1.5 s). `X-More: 1` + `X-Next: <offset>` say the list was cut: ask again with `offset=<X-Next>`. `503` = card busy, retry |
| `GET /api/download?path=/music/a.mp3` | download a file. `Range: bytes=N-` continues a stopped download (206) |
| `POST /api/upload?dir=/music` | upload (multipart form file); `500` if the file on the card is shorter than what arrived, send it again |
| `GET /api/resume?path=/music/a.mp3` | `OK <n>`: bytes of an unfinished resumable upload already on the card |
| `POST /api/resume?path=/music/a.mp3&offset=N&total=T` | raw body (`application/octet-stream`) = the bytes starting at N. `OK <n>` = piece stored, `OK done <T>` = file complete and in place, `409 ERR at <n>` = send again from byte n. `offset=0` starts over |
| `GET /api/delete?path=/music/a.mp3` | delete a file |
| `WS /ws` | WebSocket: status JSON pushed every 500 ms. Push-only — frames sent to it are ignored, because the socket carries no login to check |
| `GET /api/cam.stream` | the **live view** (cam modules only): MJPEG, many frames down one connection. ~19 fps at QVGA against ~7 for repeated stills, because this server closes a connection after every response. **One viewer at a time** — a second is refused with 503, since the board has four connections in total |
| `GET /api/cam.jpg` | one JPEG from the camera (cam modules only). One frame per request on purpose — an MJPEG stream would hold one of the board's four connections open for as long as anyone watched |
| `POST /api/ota?md5=<32 hex>` | **new firmware over WiFi** (multipart, one `firmware.bin`). The **md5 is required** and the login is checked before a single byte is written — without either, a truncated or unauthorised upload used to switch the boot partition and *then* report the problem. Refused while the module is moving or a sequence is playing — add `?force=1` to override. Answers `OK updated, rebooting into the new firmware`, then reboots |

### 3. UART (USB serial)

115200 baud, newline-terminated. Plug in USB, open a monitor
(`pio device monitor`), type a command, press Enter:

```
PING
PONG 1 lift lift
GOTO 2
OK goto 2
```

**Website-like UI over USB:** open `tools/usb-console.html` in Chrome/Edge,
click Connect, pick the COM port — buttons, live status badges, RGB/volume
controls and a console, all over the USB cable (Web Serial; no WiFi needed).
The same page works with a USB-RS485 dongle: pick a bus address in the
dropdown or type `#3 ...` commands.

> A COM port belongs to **one program at a time**. `pio device monitor`,
> `tools/usb-console.html` and Nong Studio's *USB direct (Web Serial)* mode
> each take the cable for themselves. The MICE hub instead opens the port
> once and **shares** it, so the module website (`/mod?dev=usb:COM7`) and
> Nong Studio's *USB (shared)* link can drive one cable at the same time.
> Close the exclusive tools before using the hub on that port, and vice versa.

**Bridging — reach the whole RS485 fleet through one USB cable:** on the USB
console (and the website console) any line starting with `#` is forwarded
onto the RS485 bus by the module you're connected to:

```
#3 GOTO 2          -> "-> sent, module 3's reply appears when it answers"
@3 OK goto 2       (streamed back when module 3 replies)
#* PING            -> every module on the bus answers, staggered
```

So it never matters *which* connection you have: WiFi only, USB only, or
RS485 only — one link to one module reaches everything.

### 4. RS485 bus

Wiring (MAX485-style transceiver): `RO→GPIO16`, `DI→GPIO17`, `DE+/RE→GPIO4`
(tied together), `A/B` to the bus, common GND. 115200 baud 8N1.

Frame format (ASCII lines ending with `\n`):

```
#<id> <command>        request to module <id>        e.g.  #3 GOTO 2
@<id> <reply>          reply from module <id>        e.g.  @3 OK goto 2
#* <command>           broadcast: everyone executes, nobody replies
#* PING                discovery: every module replies, staggered by id % 24 x 10 ms
#* PING <lo> <hi>       ranged discovery: only ids lo..hi reply, slot (id-lo) % 24
#* CHIPS <lo> <hi> <salt>   ranged: "@<id> CHIP <chip>" - the permanent chip of every
                       board in the range; boards that share an id answer in two lanes
#~<chip> <command>     request to the ONE board with that chip (ids may collide, chips
                       never do)  e.g.  #~A0B1C2D3E4F5 SET ID 12 ; reply "@~<chip> <reply>"
```

`#>12>7 <command>`     through a gateway: board 7 on the bus behind gateway 12 (`#>12>7>3` = two
                       bridges, at most 4 hops); reply `@>12>7 <reply>`. `#>12>* PING 1 24` scans the
                       bus behind 12 (broadcasts never cross a bridge on their own). A board with a
                       second link ends its `CHIPS` reply with ` G`.

Over WiFi, a `#...` line sent to `GET /api/cmd?c=` answers "-> sent"; the reply is read from
`GET /api/busreplies?after=N` (lines `"<seq> @<addr> <reply>"`, last 8 kept, same login rule as a read
command). The hub does this for `wifi:<ip>:>12>7` (commands only, not files/status).

Past ~12 boards a plain `#* PING` is unreliable (about ten boards share each
10 ms slot and destroy each other's replies); the hub then asks range by range.
Boards on older firmware ignore `CHIPS` and `#~`, and answer a ranged PING like a
plain one. See `docs/architecture/scaling-ids.md`.

Examples:

```
#3 PING                -> @3 PONG 3 lift-left lift
#3 SET NAME lift-left  -> @3 OK name=lift-left
#* RGB 255 0 0            (all modules red, no replies)
#* PING                -> @1 PONG 1 ... then @3 PONG 3 ... (staggered)
```

A line longer than **4096 characters is discarded** on the bus (2048 on USB)
as garbage: a missed terminator looks exactly like a very long line. A reply has
to fit that to cross a board bridging the bus (`AMP VALID` is about 2850).
Firmware-update chunks stay under the 250 characters this limit
used to be — see below.

### Flashing new firmware, on any of the three channels

There are three ways to get an image onto a board, and only the third works
everywhere:

| way | how it gets in | works over |
|---|---|---|
| esptool | pulls **EN** and **IO0** with DTR/RTS to reach the ROM bootloader | USB only |
| `POST /api/ota` | the board's own web server writes the spare app slot | WiFi only |
| `FWBEGIN`/`FWDATA`/`FWEND` | the board writes its own spare app slot from ordinary command lines | **USB, RS485 and WiFi** |

So a board with no radio and no reset lines — an RS485-only module, or an STM32
later — is updated with the third one. There is nothing special about the
transport: the commands are text like every other command here.

```
#7 FWBEGIN 1294617 6f1c…      -> @7 OK FWBEGIN 1294617   (md5 required)
#7 FWDATA 0 150 f0e1d2…       -> @7 OK 0 150
#7 FWDATA 1 150 …             -> @7 OK 1 300
   …about 8600 chunks…
#7 FWEND                      -> @7 OK FWEND restarting
```

Each chunk carries its own number **and its own decoded length**. A chunk that
is not the one expected is refused — `ERR out of order: expected 41` — and so is
one that arrived short — `ERR chunk short: got 102 of 150 bytes`. The length is
there because a truncated line is still *valid* base64: measured on 2026-08-20,
one chunk in nine thousand lost 64 characters, decoded cleanly to 102 bytes, and
nothing noticed until `FWEND` found the image 48 bytes light. Neither refusal
advances the sequence, so the sender simply repeats that chunk. The md5 is checked at `FWEND`,
while the board is still running firmware that works; only a good image causes
the reboot. `FWABORT` at any point leaves the board on what it already had.

Chunks are ≤150 bytes because base64 costs a third and `#<id> FWDATA <seq> `
has to stay under 250 characters (the old line limit, kept). That makes an update slow — minutes,
not seconds — which is the price of not having a reset line.

The hub drives all of this for you: `POST /api/flash/bus?dev=<dev>&type=<type>`,
with progress on `GET /api/flash` like the other two.

## Writing your own controller app (Python etc.)

All three channels are **live at the same time** and speak the **same
protocol**, so one app can support WiFi, USB, and RS485 with the same code.

**Reply framing on serial.** The module logs to the same line it answers on, so
every reply is written as one `"\n" + reply + "\n"` — a blank line, the reply,
a newline. Read it as: skip `[tag]` log lines, and take the first line that has
a **blank line immediately before it**. That blank line is what tells a real
reply apart from the orphaned tail of a log line that was cut in half, which
otherwise gets mistaken for the answer and shifts every reply by one.

Since 2026-08-18 every log line is also emitted as a **single write** through one
helper (`src/core/Log.h`), so a log raised on another task — a WiFi event, the
OTA upload — can no longer land *inside* a reply and glue itself to the end of
it. A log line still carries exactly one `[tag] ` prefix, still ends with one
newline, and can never contain a newline in the middle: the tag list lives in
one place and the formatting is asserted byte for byte by the PC tests in
`test/test_logic`. What has NOT changed is the framing above — a reader that
connects mid-line can still catch a half-printed log, which is what the blank
line before a reply is for.

WiFi is optional: boot is non-blocking (USB/RS485 respond ~1 s after power-on
even with no network anywhere), and `SET WIFI OFF` turns the radio off
completely for installations that only use the bus. One app pattern:
send a command line, read a reply line. Machine-readable data is JSON:
`INFO` (= `/api/status`, includes the module's IP) and `FILES <dir>`
(= `/api/files`).

```python
# WiFi (HTTP)
import requests
st = requests.get("http://lift.local/api/status").json()
print(requests.get("http://lift.local/api/cmd", params={"c": "GOTO 2"}).text)

# USB serial
import serial, json
s = serial.Serial("COM5", 115200, timeout=2)
s.write(b"INFO\n")
line = s.readline().decode().strip()      # skip boot log lines starting with '['
st = json.loads(line)
s.write(b"GOTO 2\n"); print(s.readline())

# RS485 (via a USB-RS485 dongle) — address each module, or broadcast
s = serial.Serial("COM6", 115200, timeout=2)
s.write(b"#3 INFO\n")
reply = s.readline().decode().strip()     # "@3 {...}"
st = json.loads(reply.split(" ", 1)[1])
s.write(b"#* PING\n")                     # discover every module on the bus
```

Notes for app authors: on USB the boot log shares the port — ignore log lines,
but match them precisely as a bracket **tag** (`[wifi] …`, `[sd] …`,
`[  1234][I]…`), **not** just any line starting with `[`. Some replies are JSON
**arrays** that also start with `[` (`PIN VALID` → `[{…}]`, `FILES` →
`["…"]`); a naive "skip anything starting with `[`" drops them and makes pin
config look unsupported over USB (the hub had exactly this bug). On RS485 every
reply is prefixed `@<id> `. Status can be polled with `INFO`, or pushed: connect a WebSocket to
`ws://<ip>/ws` and status JSON arrives every 500 ms. SD files can be
written/read/deleted on **any** channel: over HTTP use
`/api/upload|download|delete`, over USB/RS485 use the `FBEGIN`/`FDATA`/
`FEND`/`FREAD`/`FDEL` commands (base64 chunks) — the pose editor uses both
interchangeably.

## Commands — every module type

| Command | Reply | Notes |
|---|---|---|
| `PING` | `PONG <id> <name> <type>` | safe on broadcast, used for discovery |
| `INFO` | one-line status JSON | same content as `/api/status` (minus wifi). Includes `chip` — the board's eFuse MAC as twelve hex digits, which is the only identifier on it that nobody can change: `id`, `name` and `type` are all set by a person. The hub matches on it to tell that the board on a cable and the board at an address are one board, and that two boards sharing a default id are not |
| `HELP` / `HELP <cmd>` | `POSE <a1..a10> [T <ms>] - move every joint…` | every command **this board** understands, straight from `config/commands.json` and filtered at build time to this binary's module type — so it can never advertise one it lacks |
| `SET ID <1-247>` | `OK id=3` | RS485 address, whole number only (`1.5` and `12abc` are refused), saved to chip immediately |
| `SET NAME <name>` | `OK name=...` | spaces allowed; also renames WiFi hostname, `<name>.local`, AP SSID |
| `SET TYPE <lift\|nong\|blank>` | `OK ... (reboot to apply)` | which module code runs after reboot. Only types this binary was BUILT with are accepted — on a `mice_nong` board, `SET TYPE lift` answers `ERR unknown type (nong,blank)` |
| `SET WIFI <ssid> [pass]` | `OK joining "..." now (WIFI for progress)` | **quote an ssid containing spaces**: `SET WIFI "MSI 3058" mypass`. Omit pass for an open network |
| `SET WIFI ON\|OFF\|AP` | `OK wifi off — applied now, no reboot` | radio mode: `OFF` = no WiFi at all (USB/RS485 only, fastest boot), `AP` = always host own hotspot, `ON` = join network with AP fallback (default) |
| `CFG` | `CFG leds=30 speed=900 ...` | list settings stored on the chip |
| `GROUP` | `GROUP "mice-show" appass=3f9a1c0b7e2d4a55` | which installation this module belongs to, and the hotspot password that follows from it |
| `GROUP <name>` | `OK group "mice-show" appass=...` | join a group. Applied immediately — the module's hotspot password changes with it |
| `GROUP CLEAR` | `OK ungrouped (shared fallback password)` | leave the group; back to the compiled-in fallback password |
| `APPASS` | `APPASS default appass=12345678` | this module's own WiFi (hotspot) password and where it comes from: `set` by the owner, `group`, or the `default` 12345678 |
| `APPASS <password>` | `OK appass=...` | choose the hotspot password (8-63 characters, no spaces). Wins over the group one; the hotspot comes back up with it at once |
| `APPASS CLEAR` | `OK appass=...` | forget the chosen password; back to the group one, or 12345678 when ungrouped |
| `FACTORY LOGIN` | `OK factory login: ...` | **USB cable only** (not WiFi, web, RS485 or mesh; the hub refuses to forward it). `admin` and `super_admin` go back to the shipped password and the hotspot password to its group/default one. Added accounts stay. Sent by `tools/reset_passwords.py --board COMx` |
| `TALK` / `TALK?` | `TALK on https://192.168.4.1/talk heap=61234` | the secure talk page: is it up, where, and memory free |
| `TALK ON` | `OK TALK on https://192.168.4.1/talk ...` | raise the secure page a phone needs for its microphone. It costs RAM, so it is on demand, and goes off by itself after 10 quiet minutes. The first time, the board makes its own certificate (the phone warns once) |
| `TALK OFF` | `OK talk off` | take it down |
| `PEERPASS` | `PEERPASS nong,lift-2` | the group-mates whose hotspot password this module holds (names only) |
| `PEERPASS <wifi> <password>` | `OK peer nong` | remember a group-mate's hotspot password. The hub sends these by itself to every module in a group, so a module can still link to one whose owner changed its password |
| `PEERPASS CLEAR` | `OK peers forgotten` | forget them all |
| `PEERS` | `[{"id":85,"name":"lift-test",...},...]` | the other modules this one can see. Same list as `/api/peers`. `[]` while WiFi is off |
| `REACH <ip\|name\|id> <command>` | whatever that module answered | run a command on **another** module through this one. Refused while this module is moving — it blocks up to 800 ms and would stall a joint |
| `WIFI` | `WIFI mode=on state=online ssid="manny" ip=192.168.137.42 rssi=-51 ap="nong" apip=192.168.4.1 apclients=1` | where the radio is right now, in one line |
| `WIFI ON\|OFF\|AP` | `OK wifi on — applied now, no reboot` | same as `SET WIFI ON\|OFF\|AP`; **takes effect immediately** |
| `WIFI CLEAR` | `OK forgot the stored network, now using "manny" from the firmware` | forget credentials set on this board and fall back to the one compiled into `config/conf_network.h`. The way back after pointing a module at a bench hotspot |
| `WIFI RETRY` | `OK retrying "manny" now` | try the stored network again without waiting for the 60 s clock |
| `MESH` | `MESH mode=off up=0 ...` | status of the router-less ESP-NOW mesh (off by default) |
| `MESH <id\|*> <command>` | the other board's reply, `@<id> ...` | run a command on another board through the mesh; resent up to 3 times, reply cut at 200 characters |
| `SET MESH ON\|OFF` | `OK` | turn the mesh on or off (stored, default off) |
| `WIFI SCAN` | `OK 4 network(s): "manny"(-48dBm) ...` | which 2.4GHz networks this board can actually see. Asynchronous — ask again a moment later for the result |
| `CFG <key> <value>` | `OK ... (reboot to apply)` | keys: `encoder leds speed speed_mms stages stage_mm mm_per_rev counts_per_rev max_rpm counts_per_stage volume speed_dps max_dps safe_dps music_dps link` — works without SD card, overrides module.yaml |
| `CFG CLEAR [key]` | `OK cleared ...` | remove one / all stored settings |
| `PIN?` | `{"motor_a":{"gpio":33,...},...}` | current hardware pin map (JSON) |
| `PINS` / `PINS?` | same as `PIN?` | aliases, so either spelling works |
| `PIN VALID` | `[{"g":0,"c":"strap"},...]` | which GPIOs are usable + class (ok/strap/in/flash/rgb) |
| `PIN <name> <gpio>` | `OK motor_a=33 (reboot to apply)` | wire a function to a GPIO (`-1` = disable). Stored in NVS, applied at boot |
| `PIN CLEAR [name]` | `OK cleared ...` | reset one / all pins to the compile-time defaults |
| `FILES [dir] [offset] [limit]` | `[{"n":"a.mp3","s":1234},...]` | list SD files as JSON (`/music`, `/moves`, `/data`), one page of at most `limit` (default 40, max 200) files and 3500 bytes so it fits an RS485 line. A reply with `limit` files may have more: ask again with `offset+limit` |
| `FBEGIN <file>` | `OK writing /moves/wave.yaml` | start writing an SD file over the text channel (bare name → `/moves`) |
| `FDATA <base64>` | `OK 120` | append a chunk (keep chunks ≤120 bytes so an RS485 frame fits) |
| `FEND` | `OK wrote /moves/wave.yaml` | finish the write |
| `FREAD <file> <off> <n>` | `<base64>` / `EOF` | read n bytes (≤120) from an SD file |
| `FDEL <file>` | `OK deleted /moves/wave.yaml` | delete an SD file |
| `MOVE <file>` | `OK playing /moves/demo.yaml` | run a YAML sequence from SD (`MOVE demo.yaml` looks in `/moves`) |
| `MOVE STOP` | `OK move stopped` | ends the show, and silences the speaker with it |
| `IN <ms> <command>` | `OK in 5000 MOVE demo.yaml` | start at a later time: the board waits `<ms>` (0-600000) on its own clock, then runs the command. Put the files on the card first, then this short line is all the network has to carry. 4 can wait at once; `IN CLEAR`, `STOP` and `MOVE STOP` cancel them. Not kept over a reboot |
| `OTA` | `OTA running=app0 size=1294617 target=app1 room=1966080 free=671463` | where an update over WiFi would go, and whether it fits. Two app slots exist, so the running firmware is never the one being written |
| `REBOOT` | `OK rebooting` | restarts ~1 s later |
| `FWBEGIN <bytes> <md5hex>` | `OK FWBEGIN 1294617` | start new **firmware**: reserve the spare app slot for an image of this size. The md5 is **required** — the per-chunk length catches a truncated line and the byte total catches a short image, but only the md5 catches a *corrupted* one |
| `FWDATA <seq> <bytes> <base64>` | `OK 0 150` | one firmware chunk (≤150 bytes), carrying its own decoded length. `<bytes>` is **required** and must be 1..150 — a missing or non-numeric length reads as 0 and used to switch the check off. Out of order is refused with `ERR out of order: expected N`; a line damaged in flight with `ERR chunk short: got 102 of 150 bytes`. Neither is written, and neither advances the sequence, so the sender just repeats it |
| `FWEND` | `OK FWEND restarting` | check the whole image against its md5, then reboot into it |
| `FWABORT` | `OK update abandoned …` | stop, and keep running the firmware already there |
| `FWSTAT` | `FWSTAT 4500/1294617 next=30` | how far an update has got |
| `PERF?` | `PERF loop_avg_us=1010 loop_max_us=4200 work_max_us=300 passes=990 frames=50 frame_max_ms=21 heap=150000 heap_min=120000 heap_big=90000 stack_free=5000 window_ms=1000 up_s=600 boots=1 reset=poweron` | is the board keeping up. Loop, frame and stack figures cover the time since the last `PERF?`; `heap_min` is since boot; `boots` counts resets since power-on (above 1 = it restarted); `reset` is why the last one happened (`CRASH`, `WATCHDOG`, `BROWNOUT` mean trouble); `sd_retries` is how many SD card writes needed another try since boot |
| `CRASH?` | `CRASH task=loopTask pc=0x400d1234 cause=28 vaddr=0x0 elf=1a2b3c4d5 bt=0x400d1234,0x400d5678` or `CRASH none (...)` | where the last panic happened, from the core dump in flash (kept through power cuts and OTA). Decode pc and bt with `xtensa-esp32-elf-addr2line -pfiaC -e firmware.elf` of the build whose SHA-256 starts with elf= |
| `AUTH <user> <pass>` | `OK <user>` / `ERR bad login` | check Setup-page login (accounts stored in NVS) |
| `USER LIST <user> <pass>` | `["manny",...]` | list accounts (caller must be valid) |
| `USER ADD <user> <pass> <new> <newpass>` | `OK added ...` | add an account (any logged-in user can) |
| `USER DEL <user> <pass> <target>` | `OK removed ...` | delete an account (never the last one) |
| `USER PASS <user> <pass> <newpass>` | `OK password changed` | change your own password |

### Setup page login

The module website has a **Setup** button (top-right). It gates the config
cards — Settings (id/name/type/WiFi), Hardware pins, and (nong) the Zero
calibration — behind a login. Accounts live in the board's NVS memory
(default **manny / 12345678**); after logging in you can **add users**, delete
them, and change your password. Passwords can't contain spaces. This is a
convenience gate on the UI — the command channel itself stays open for
scripts/RS485 (local installation), but `USER ADD/DEL/LIST/PASS` require valid
credentials.

### Hardware pins (configured from the web, stored on the board)

Instead of editing pins in the firmware before flashing, each board's **pin
map lives in its own NVS memory** and is set from the website
(**Hardware pins** card) or with the `PIN` commands. The board reads it at
boot, so one firmware binary fits any wiring — a pin change needs a reboot to
apply. Pin names come from `PIN?`: `motor_a motor_b motor_pwm enc_a enc_b
limit_top limit_down rs485_rx rs485_tx rs485_de sd_cs sd_sck sd_miso sd_mosi
i2s_bclk i2s_lrc i2s_dout servo1..servo8`. `-1` disables a pin. GPIO 6–11 are
the flash pins (never usable); 34–39 are input-only (fine for `enc_*`/`limit_*`,
not for outputs); 0/2/5/12/15 are boot-strapping pins (usable with care). The
**WS2812/RGB data pin stays compile-time** (FastLED fixes it at build time) —
it's shown as `rgb` in `PIN VALID` and can't be reassigned from the web.

## Commands — lift module

Every UP/DOWN/HOME/GOTO phase has an independent deadline. Defaults are
`travel_timeout_ms=30000` and `home_timeout_ms=30000`; configure with
`CFG <key> <ms>` or module.yaml, range 1..600000 ms (fractional ms truncate).
Zero/negative/nonfinite/out-of-range CFG values are refused; invalid SD values
retain the previous finite setting. The active phase snapshots its deadline;
settings/SPEED updates and repeated motion commands cannot extend it. A new
motion requires STOP first while already moving.

Timeout (`travel_timeout` or `home_timeout`), missing limit pins or both limits
asserted stops motor output, cancels pending GOTO and invalidates home. Status
reports `state: fault`, `fault`, `stage: -1`, `homed: false`, both configured
timeouts and the active `motion_timeout_ms` (zero when stopped).
STOP remains available and retains the fault. Inspect the mechanism and inputs,
STOP, then `FAULT CLEAR`; clearing requires stopped output and noncontradictory
configured inputs. It never moves. HOME must be requested separately. A fault
keeps `busy()` true so a waiting sequence cannot interpret failure as arrival;
FAULT CLEAR preempts/cancels that sequence instead of resuming it.
The defaults and switch behavior have not been verified on the physical lift;
a single stuck-low switch still looks like an endpoint, not a diagnosed sensor.


**No encoder?** Set `encoder: 0` (module.yaml) or `CFG encoder 0`. The lift
then only moves between the limit switches: `UP`/`DOWN`/`HOME` work normally,
`GOTO` accepts only stage `0` (bottom limit) and the top stage, `STAGE?` knows
the stage only while a limit switch is pressed (`-1` in between), and the
web UI shows only the endpoint stage buttons. `SPEED <v> MS` still works
(open-loop mapping, no encoder needed).

| Command | Reply | Notes |
|---|---|---|
| `UP` / `DOWN` | `OK up` / `OK down` | run until limit switch or `STOP` |
| `STOP` | `OK stopped` | also cancels `GOTO`, and silences the speaker |
| `HOME` | `OK homing` | slow down to bottom limit, zeroes the encoder |
| `GOTO <stage>` | `OK goto 2` | 0..stages-1; auto-homes first if position unknown |
| `FAULT?` | `FAULT travel_timeout` / `OK no fault` | read the latched motion fault |
| `FAULT CLEAR` | `OK fault cleared; HOME required for position reference` | stopped only; cancels waiting sequence; never resumes motion |
| `STAGE?` | `2` (or `-1` if not homed) | current stage |
| `SPEED <100-1023>` | `OK speed pwm=900 (~0.23 m/s)` | travel speed as raw PWM (persist with `CFG speed`) |
| `SPEED <v> MS` | `OK speed=0.20 m/s (pwm 781, 500mm in ~2.5s)` | travel speed in m/s, e.g. `SPEED 0.2 MS` (also `MMS` for mm/s); persist with `CFG speed_mms` |
| `SPEED?` | mode, pwm, m/s, time per stage | check the current speed setting |
| `TIME?` | `EST 2.5 s (500 mm @ 200 mm/s)` | estimated time for one full stage |
| `TIME? <stage>` | `EST 5.0 s (1000 mm to stage 2 @ 200 mm/s)` | estimated time from the current position to `<stage>` |
| `RGB <r> <g> <b> [bright]` | `OK rgb set` | 0-255 each; sets both panels to the same colour and enables sync |
| `RGB 1\|2 <r> <g> <b>` / `RGB1 <r> <g> <b>` / `RGB2 <r> <g> <b>` | `OK rgb1 set` / `OK rgb2 set` | set panel 1 or panel 2 independently (disables sync) |
| `RGB SYNC [on\|off]` | `OK sync=on` | sync both panels to the same colour or allow independent colours |
| `RGB BRIGHT <0-255>` | `OK bright=128` | |
| `RGB EFFECT <name>` | `OK effect=rainbow` | `solid rainbow chase breathe off` |
| `PLAY <file> [LOOP]` | `OK playing /music/a.mp3` / `OK looping /music/a.mp3` | mp3/wav from SD; `PLAY a.mp3` looks in `/music`. `LOOP` repeats the track until `PLAY STOP`, `MOVE STOP`, or the show ends. `LOOP` is taken off the END, so a file name may still contain spaces. The lap is not seamless: the file is reopened, so there is a brief gap |
| `PLAY STOP` | `OK audio stopped` | |
| `VOL <0-100>` | `OK vol=70` | runtime only; persist with `CFG volume` |
| `AMP <id>` | `OK amp=pcm5102a_tpa3118 (reboot to apply)` | which amplifier is wired; ids come from `config/amps.json` |
| `AMP VALID` | `[{"id":"tpa3118",…}]` | every amp this firmware knows, for the Amplifier picker |
| `AMP?` | `{"id":"pcm5102a_tpa3118","mode":"i2s",…,"to":{"i2s_bclk":"the PCM5102A board, pin BCK",…}}` | the amp this board is set to, with its wiring line and where each wire goes (`to`) |
| `STREAM ON [port] [rate]` | `OK stream on udp 4210 22050 Hz mono` | live audio from the PC: the board plays what arrives on that UDP port |
| `STREAM OFF` | `OK stream off` | |
| `STREAM TEST` | `OK test tone 440 Hz 3 s through the stream path` | a tone made on the board, played through the same ring and feed as live sound; stops by itself |
| `STREAM?` | `{"on":true,"fill":22,"underruns":0,"max_gap_ms":9,…}` | is it playing, and is it breaking up |

### Dual 3-wire MOSFET RGB panels — `PIN rgb1_r..rgb2_b`

Lift drives two independent 3-wire (R, G, B) MOSFET RGB panels via 6 LEDC PWM
channels (`rgb1_r`, `rgb1_g`, `rgb1_b` default `13, 25, 26`; `rgb2_r`, `rgb2_g`,
`rgb2_b` default `18, 19, 23`). All 6 pins are configurable from the board's
**Hardware pins** page and stored in NVS. Lift disables the SPI microSD card
(`sd_cs = -1`), freeing GPIOs 18, 19, 23 and storing sequences on internal
LittleFS flash instead.

### Live audio from the PC — `STREAM`

The robot as a speaker the PC talks through (A24-32). The PC sends raw 16-bit
mono PCM in UDP datagrams; the board fills a 200 ms ring buffer and feeds I2S
from the module loop. Nothing decodes, and the SD card is not touched - a board
whose card is out still plays.

It is UDP and not the web server on purpose: a TCP retransmission stalls
playback, and the async server stops answering for the length of a track while
an SD decode holds the SPI mutex. A late packet is dropped instead.

`STREAM?` is the acceptance test, not decoration:

| field | means |
|---|---|
| `fill` | how full the buffer is, 0-100 |
| `packets` / `dropped` | datagrams taken / thrown away because the buffer was full |
| `underruns` | times it ran dry; it then holds silence until half full again |
| `max_gap_ms` | longest gap between two feeds - the starvation number |
| `via` | `udp` (from the hub) or `ws` (a browser on `/ws/audio`, e.g. a phone on the robot's WiFi) |
| `lrc` | what the LRC pin really carries, read back from the chip: `lrc` is right, `mclk` means the library's MCLK took the pin |
| `trims` / `pads` | samples skipped / repeated to follow the sender's clock (one in 256 at most) |

Measured on a real nong (id 67, MAX98357A, WiFi, ten servos and RS485 running,
2026-09-07): 250 datagrams, 0 dropped, `max_gap_ms` **9** against a 200 ms
buffer.

Starting a stream stops a file that is playing, and `PLAY` stops the stream:
one output, one owner.

**It cracked, and SD playback did not (fixed 2026-09-28).** The audio library
installs I2S with MCLK on GPIO0, which is the nong's LRC pin. `PLAY` re-pinned
after the driver came up; `STREAM ON` never did, so every stream played with a
broken word clock. `AudioStream::start` now runs the same re-pin, and `lrc` in
`STREAM?` shows the result on the board.

**From a phone, no hub: `/ws/audio`.** A browser cannot send UDP, so the board
also takes the same PCM over a WebSocket: text `START <rate>`, then binary
frames of 16-bit little-endian mono, closing the socket stops it. The
handshake is gated like `STREAM ON` (a logged-in session). The ring is 400 ms
here, because TCP delivers in bursts after a WiFi hiccup instead of dropping.

### Which amplifier is wired — `AMP`

The amp is a per-board wiring fact, stored in NVS beside the pins, and it
decides how the chip drives the speaker:

| mode | amps | wires | what the ESP32 sends |
|---|---|---|---|
| `analog` | TPA3118, TPA3116, TPA3110, PAM8403 | **DOUT only** | 1-bit delta-sigma through an RC filter into a line input |
| `i2s` | MAX98357A, PCM5102A | BCLK + LRC + DOUT | digital I2S |
| `dac` | any analog amp on GPIO25/26 | none (fixed pins) | the ESP32's own 8-bit DAC |
| `none` | — | — | `PLAY` answers that no speaker is wired |

An analog amp fed digital I2S plays **loud noise, not sound** — that is the
whole reason this is a setting. Pick it by name under Setup → Hardware pins,
which shows the wiring sentence for the amp you chose and only the GPIO boxes
that amp actually uses. Adding an amp is one entry in `config/amps.json`.

Defaults out of the box: **nong → MAX98357A** (BCLK 12, LRC 0, DOUT 2 — the
only three pins a full nong has left) and **lift → TPA3118** (DOUT 2 alone).
Neither is fixed: change it on the page, no reflash.

⚠ On a nong, LRC sits on **GPIO0**, which must be HIGH at reset. If the board
drops into download mode with the amp plugged in, add a 10k pull-up from GPIO0
to 3V3, or switch that board to an analog amp, which uses GPIO2 alone.

### Speed in m/s — how it works (rack & pinion)

Mechanics are configured in `config/esp32_hardware.h` / `module.yaml` / `CFG`:
rack **module 2** with a **25-tooth pinion** gives `mm_per_rev = π × 2 × 25 =
157.08 mm` of rack travel per pinion revolution. Rack speed at full PWM =
`max_rpm / 60 × mm_per_rev` (100 RPM → 0.262 m/s), and `SPEED <v> MS` maps m/s
to PWM linearly. With `stage_mm: 500`, one stage at 0.2 m/s takes ~2.5 s
(`TIME?` computes this live). The mapping is open loop — calibrate `max_rpm`
by comparing the `measured ... m/s` value shown in the web UI (encoder-based)
against the commanded speed. `counts_per_rev` = encoder counts per **pinion**
revolution (encoder counts/rev × gearbox ratio) makes positions and measured
speed correct.

## Commands — nong module (humanoid upper body)

Two arms, no fingers. **Hardware: 10 servos + (optional) microSD card +
(optional) I2S speaker** (no encoder, no RGB strip; those belong to the lift
wiring, so `RGB` answers `ERR unknown cmd` on a nong board. The speaker shares
lift's `PLAY`/`VOL` commands and parser — wire the amp, set its pins under
Setup → Hardware pins, and put mp3/wav files in `/music`). **The SD card is
optional** — without it the nong still runs fully on live commands
(POSE/JOINT/HOME/SETZERO… from Nong Studio over WiFi/USB/RS485); the card is
only needed to store `/moves` sequences and to remember calibration across
reboots. One ESP32 drives the whole humanoid by default. Each arm: universal
joint in the shoulder + universal joint in the elbow, every universal joint =
**2 servos** → 8 arm joints, **plus 2 body joints**: `WAIST` (yaws the whole
upper body left/right so nong can look to the side) and `SHRUG` (lifts both
shoulders a little). **10 logical joints**, always in this order (angles are
**joint degrees** — the physical joint angle — neutral 90, clamped to each
joint's own `[min,max]`; a 2-servo universal joint cannot reach the full 0–180,
so the arm default range is 30–150, and SHRUG runs 77–103 = 26° (90 ±13),
which is what the 4-bar linkage fitted on 2026-08-19 actually swings. The servo itself runs its own travel — 180 or 270°; the firmware converts
joint→servo through the gear, so the servo uses its full range while the joint
stays safe):

| # | name | axis | # | name | axis |
|---|---|---|---|---|---|
| 1 | `L_SH_P` | left shoulder pitch | 6 | `R_SH_R` | right shoulder roll |
| 2 | `L_SH_R` | left shoulder roll | 7 | `R_EL_P` | right elbow pitch |
| 3 | `L_EL_P` | left elbow pitch | 8 | `R_EL_R` | right elbow roll |
| 4 | `L_EL_R` | left elbow roll | 9 | `WAIST` | body yaw (turn left/right) |
| 5 | `R_SH_P` | right shoulder pitch | 10 | `SHRUG` | both shoulders up/down |

As built: shoulders are **PDI-1181MG (270°)**, elbows **MG90S (180°)**, WAIST a
**TianKongRC 35kg (270°)**, SHRUG an **MG90S (180°)** — but every joint's servo
type, gear, pulse and travel is set per joint at runtime (see `SERVO`/`RANGE`
below), so any of them can be swapped later.

Moves are interpolated with a smooth ease-in/out over a duration `T`; without
`T` the duration is `largest joint delta ÷ speed` (deg/s). Poses/sequences are
authored in the desktop editor (`code/nong/main_python_set_nong`), exported as
YAML, copied to `/moves/` on the SD card, and picked + run from the website's
**Sequences** card (or `MOVE <file>`).

**Move times are physically honest.** The servos cannot exceed `max_dps`
(default 400 deg/s, MG90S), so any commanded `T` shorter than
`largest joint delta ÷ max_dps` is **raised** to that minimum — otherwise the
interpolation would "finish" before the real arm arrives and the next step
would start from a pose that was never reached. Longer times are always
allowed. The reply reports the effective `T`; the editor enforces the same
floor while authoring.

**Every move is also held under a safety speed, `safe_dps`** (default 60 deg/s,
`CFG safe_dps <5-1000>` + reboot, reported in `INFO` as `safe_dps`). It is
measured from where the arm IS now, not from the pose the editor thinks it is
in, and it caps the PEAK speed of the cosine ease: `T >= largest delta × π/2 ÷
safe_dps`. An explicit `T` never goes past it. Added 2026-09-17 after the arm
hit something on a fast jump.

**A show that follows its song may lift that cap, for that file only**
(A48-23, user 2026-10-27). The file says `- pace: music [N]` and the board runs
`PACE MUSIC [N]`: the cap becomes N deg/s, or `music_dps` when no N is given
(`CFG music_dps <0-1000>`, default 0 = only each servo's own `max_dps`). It ends
when that show ends, on `STOP`, or at a restart; `- pace: normal` ends it early.
Collision, joint-limit and the gap checks in Studio still run at the faster
timing. Raise it on the real robot step by step (handoff/tasks/lab-day.md).

**Passing through a keyframe** (A54-1, user 2026-10-29: the moves stutter).
Every move used to start and stop on its keyframe. `PASS <start a1..a10> <end
a1..a10>` (deg/s per joint) makes the NEXT `POSE` a cubic Hermite from the
start speeds to the end speeds instead (a joint at 0 and 0 keeps the cosine).
It is played only when the arm really moves at the start speeds (the move in
front ended as planned, at most `NONG_PASS_GRACE_MS` ago), the pose keeps its
asked `T` (no floor lengthened it) and no joint passes its `max_dps` or the cap
in force; otherwise it is the ordinary move. A PASS pose that arrives up to
`NONG_PASS_LEAD_MS` before the move in front ends waits and starts exactly at
its end (the hub sends it early). Files say `- pass: "..."` right before the
pose; a board without PASS skips that step (logged) and stops on every key as
before. Studio, the hub, `tools/nong_sim` and `tools/smooth_sequence.py` share
the curve (`main_python/motion_smooth.py`). Not yet run on a real board.

| Command | Reply | Notes |
|---|---|---|
| `PASS <start a1..a10> <end a1..a10>` | `OK pass` | speeds for the next `POSE`; bare `PASS` forgets them; forwarded to the partner board |
| `PACE MUSIC [deg/s]` | `OK PACE MUSIC cap=120 deg/s` | the music cap until the show ends, `STOP` or a restart; forwarded to the partner board |
| `PACE NORMAL` | `OK PACE NORMAL cap=60 deg/s` | back to `safe_dps` |
| `PACE?` | `PACE MUSIC cap=servo max only` | the pace in force and its cap |
| `POSE <a1..a10> [T <ms>]` | `OK pose T=800ms` | all 10 joints; `-` keeps a joint; a shorter list (e.g. an old 8-joint pose) leaves the rest untouched; no `T` = duration from speed; `T` below the physical minimum is raised |
| `POSE?` | `90.0 45.0 ...` | current 10 angles |
| `JOINT <1-10\|name> <deg> [T <ms>]` | `OK L_EL_P=120.0 T=500ms` | one joint, e.g. `JOINT WAIST 60` |
| `HOME [T <ms>]` / `ZERO` | `OK home T=1000ms` | move to the `neutral` pose — the angles `NEUTRAL` sets, not a flat 90 |
| `NEUTRAL [<1-10\|name\|ALL> <deg>]` | `OK neutral L_SH_P = 95 deg (press Home to go there)` | the angle each joint goes to **on boot** and on `HOME`. Per joint, clamped to that joint's limits, saved to NVS + `/data/nong_cal.yaml`. Does **not** move the arm |
| `NEUTRAL <a1..a10>` | `OK neutral set for all 10 joints` | the whole start pose in one line; `-` keeps a joint |
| `NEUTRAL HERE` | `OK neutral = 90 150 90 ... (the arm starts here from now on)` | where the arm is **now** becomes the start pose; the module page's *Keep where the arm is now* button. Does not move the arm; the 2-ESP partner is sent the numbers |
| `NEUTRAL?` | `NEUTRAL L_SH_P=95 L_SH_R=85 ...` | the start angle of every joint |
| `OFFSET [<1-10\|name\|ALL> <deg>]` | `OK offset L_EL_P = 3.0 deg on the arm` | correct ONE joint that was assembled a few degrees out - a servo horn only refits in whole teeth. The value is in **joint** degrees (what you see on the arm); the board scales it into the servo-degree `trim` by that joint's own gear, so the same number moves every joint the same visible amount. Range -30..30. **The arm moves** - that is how you aim it. No args reports every joint. Saved to NVS + `/data/nong_cal.yaml` |
| `OFFSET?` | `OFFSET L_SH_P=0.0 L_EL_P=3.0 ...` | how far each joint is being corrected, in joint degrees |
| `SETZERO` | `OK zero set ...` | calibrate: the current pose becomes home (jog the arms straight first; trim absorbs the offset, the arm doesn't move). **Leaves `NEUTRAL` alone** — it used to overwrite it with 90, which silently threw away the chosen start pose. Saved to SD if present |
| `STOP` | `OK stopped` | freeze mid-move (pose holds), and silence the speaker |
| `RELAX` | `OK relaxed (servos limp)` | servos unpowered — pose the arms by hand |
| `ATTACH` | `OK attached` | power the servos again, hold current pose |
| `SPEED <deg_per_s>` | `OK speed=120 deg/s` | 5–`max_dps`; persist with `CFG speed_dps` |
| `SPEED?` | `SPEED 120 deg/s (90 deg in ~0.75s)` | |
| `TIME? [a1..a10]` | `EST 800 ms @ 120 deg/s (min 225 ms @ max 400 deg/s)` | estimated + minimum duration of a move (editor helper) |
| `LIMIT?` | `{"min":[..],"max":[..],"gear_pinion":[..],"gear_gear":[..],"pulse_min":[..],"pulse_max":[..],"max_dps":[..],"servo_range":[..],"frame_hz":[..],"neutral":[..],"offset":[..]}` | per-joint joint limits + gear + servo + start angle + offset (JSON; `offset` is in JOINT degrees, unlike the servo-degree `trim` in the YAML). This is the one reply Nong Studio reads before deciding what to send |
| `LIMIT <1-8\|name> <min> <max>` | `OK L_EL_P limit 30..150` | set one **joint's** travel; clamps the pose, saved to `/data/nong_cal.yaml` |
| `GEAR [<1-8\|name\|ALL> <pinion> <gear>]` | `OK gear L_SH_P 15:18 ...` | **per-joint** servo→joint reduction; no args reports all 10 |
| `PULSE [<1-8\|name\|ALL> <minUs> <maxUs> [maxDps]]` | `OK pulse L_SH_P 500-2500us` | **per-joint** servo pulse range (+ optional speed limit); no args reports all 10 |
| `RANGE [<1-10\|name\|ALL> <deg>]` | `OK servo travel L_SH_P = 270 deg` | **per-joint SERVO travel**: 180 for a normal servo, 270 for a wide-angle one (60–360); no args reports all 10 |
| `RATE [<1-10\|name\|ALL> <hz>]` | `OK frame rate L_SH_P = 330 Hz` | **per-joint SERVO frame rate**: 50 for a normal hobby servo, **330 for the PDI-1181MG** digital servo (40–400). A wrong rate can make a digital servo chatter or cut torque ("disable itself"); no args reports all 10 |
| `SERVO [<1-10\|name\|ALL> <type>]` | `OK L_SH_P = pdi1181mg (500-2500us, 375 deg/s, 270 deg travel, 330 Hz)` | apply a servo preset — sets pulse + speed + travel + **frame rate**: `mg90s` (50Hz), `pdi1181mg` (270°, 330Hz), `tiankong35`, `generic180`, `generic270` (or a custom servo with `PULSE` + `RANGE` + `RATE`) |
| `JCFG <1-10\|name> <pinion> <gear> <pmin> <pmax> <dps> <range> <hz> <min> <max> [neutral]` | `OK L_SH_P 14:19 500-2500us 375dps 180deg 330Hz limit 25..155` | **one joint's whole setup in a single line** — exactly what `GEAR`+`PULSE`+`RANGE`+`RATE`+`LIMIT` do in five. Nong Studio's *send rig* uses it: 10 lines instead of 50, ~1.6 s down to ~0.3 s. Validated identically, so a batch cannot smuggle in a value the individual commands would refuse |
| `CAL` | `CAL chip=saved sd=no card ...` | where the calibration is stored |
| `CAL CLEAR` | `OK calibration cleared ...` | forget it on the chip **and** the card; reboot loads the defaults |

**Joint limits + gear are dynamic and persistent — with or without an SD
card.** Angles are **joint degrees**; each joint is clamped to its own
`[min,max]` (a 2-servo universal joint binds near the ends — full 0–180 is not
reachable, default 30–150). `LIMIT`/`GEAR`/`PULSE`/`RANGE`/`RATE`/`SERVO`/
`SETZERO` change them live and save them **twice**:

| where | when | why |
|---|---|---|
| the chip's own memory (NVS) | always | so a board with **no SD card** keeps its calibration across a power cycle |
| `/data/nong_cal.yaml` | only if a card is fitted | a readable copy to inspect, back up, or move to another board |

At boot the card file is applied first and the chip copy second, so the chip
copy wins — it is written by every calibration command whether or not a card is
present, and can never be older than the file. `CAL` reports which copies
exist; `CAL CLEAR` forgets both and a reboot returns to the compile-time
defaults.
The **gear** (pinion on the servo, gear on the joint) means the joint
turns `pinion/gear` of the servo; the firmware converts each commanded joint
angle to `servo = travel/2 + (joint−90)×gear/pinion` using **that joint's own**
ratio and travel. Every joint's **rotation axis** (roll/pitch/yaw) is set in the
editor's Rig setup.

#### Servo travel (180 vs 270) — not the same as the joint limits

Two different numbers, and mixing them up is the usual mistake:

| | what it describes | set with |
|---|---|---|
| `servo_range` | how far the **servo** turns end to end — a property of the servo you bought (MG90S 180, wide-angle 270) | `RANGE` / `SERVO` |
| `joint_min`/`joint_max` | how far the **joint** may turn — a property of your mechanism | `LIMIT` |

Poses, sequences and neutral 90 are always **joint** degrees, so **fitting a
270° servo is a one-number change** — `RANGE 1 270` (or `SERVO 1 generic270`)
— and every saved sequence keeps working unchanged. Joint 90 sits at the
middle of the travel whatever the travel is (90° on a 180 servo, 135° on a
270), so the arm does not move at home; away from home the joint now turns the
correct amount instead of the amount a 180° servo would have given. Check the
motion away from home afterwards and re-run `SETZERO` if the joint needs
re-trimming. Each joint is independent: a 270 shoulder and a 180 elbow is fine.

### module.yaml keys (nong)

# order: 1-8 arms, then 9 WAIST, 10 SHRUG. A single number instead of a list
# applies to all 10 joints.
```yaml
servo_pins: [32, 33, 25, 26, 21, 22, 27, 14, 13, 15]  # pin per joint, -1 = other board
joint_min:  [30, 30, 30, 30, 30, 30, 30, 30, 30, 87]  # per-joint JOINT limits (deg):
joint_max:  [150,150,150,150,150,150,150,150,150, 93] # arms 30..150, WAIST wide,
                                              #   SHRUG tiny (~6 deg, 87..93)
trim:       [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]    # added at the servo (mounting offset)
invert:     [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]    # 1 = servo mounted mirrored
neutral:    [90, 90, 90, 90, 90, 90, 90, 90, 90, 90]  # HOME pose
# As built: shoulders PDI-1181MG 15:18 (270°), elbows MG90S 12:13 (180°),
# WAIST TianKongRC 35kg 1:1 (270°), SHRUG MG90S 1:1 (180°).
gear_pinion:  [15, 15, 12, 12, 15, 15, 12, 12, 1, 1]   # pinion teeth (on the servo)
gear_gear:    [18, 18, 13, 13, 18, 18, 13, 13, 1, 1]   # gear teeth (on the joint)
pulse_min:    [500,500,500,500,500,500,500,500,500,500]      # servo pulse (us)
pulse_max:    [2500,2500,2400,2400,2500,2500,2400,2400,2500,2400]
servo_range:  [270,270,180,180,270,270,180,180,270,180] # SERVO travel in deg —
                                              # 270 = wide-angle. NOT the joint's
                                              # range (that is joint_min/max)
frame_hz:     [50,50,50,50,50,50,50,50,50,50]  # SERVO frame rate (Hz): DEFAULT
                                              # 50 everywhere (it works). PDI-1181MG
                                              # datasheet says 330, but 330 tripped a
                                              # marginal shoulder — keep 50 unless a
                                              # servo needs more and current is safe.
speed_dps: 120                                # deg/s when a POSE has no T
max_dps: [375,375,400,400,375,375,400,400,200,400] # per-joint speed limit (floor
                                              # for move times); WAIST is slower
safe_dps: 60                                  # safety cap on peak joint speed, every move
music_dps: 0                                  # cap while a show follows its song (PACE MUSIC); 0 = servo max only
link: 0                                       # 1 on the LEADER only (2-ESP humanoid, below)
peer: 0                                       # partner module id (0 = broadcast to all)
```

### 2-ESP humanoid (link + peer)

**Use one ESP32 if you can** — the default pins drive all 10 servos from one
board (WAIST/SHRUG default to GPIO 13 and 15; if you also wire SD and RS485,
set those two to free GPIOs in the web pin config). Only if one board is not
enough (wiring runs, power) split the humanoid over two boards, e.g. one per
arm. All boards run the **same firmware** (upload once):

1. Flash both boards, `SET TYPE nong` on each, wire them to the same RS485
   bus, give them different ids (`SET ID`).
2. On each board set `servo_pins` so it drives only its own joints
   (`-1` for the others). Example right-arm + body board:
   `servo_pins: [-1, -1, -1, -1, 32, 33, 25, 26, 13, 15]`.
3. The board with the SD card (where sequences run) is the **leader**:
   `CFG link 1`, and **select its partner** with `CFG peer <id>` (the other
   board's RS485 id) — or use the "2-ESP pair" row on the leader's website
   (Nong Arms card). Every `POSE / JOINT / HOME / RELAX / ATTACH / SPEED`
   the leader executes is repeated to the partner as `#<id> POSE ... T <ms>`
   **with the resolved duration**, so both boards move seamlessly as one
   robot. `peer 0` broadcasts to every module instead — fine when the
   humanoid is the only thing on the bus, but with several robots always set
   the id. The partner keeps `link 0` — never set `link 1` on two boards.

Every board tracks all 10 logical angles (even joints it doesn't drive), so
`POSE?`/status on the leader always shows the whole humanoid.

## Commands — dummy module (hand-posed nong)

A copy of the nong with the **same 10 joints in the same order**, and a
potentiometer on each joint instead of a servo. It moves nothing: a person
bends it and it reports angles. It answers `POSE?` exactly like the robot, so
Nong Studio reads it with the same code, and a pose read from the dummy can be
sent to the robot unchanged (the robot still applies its own `LIMIT` and
`max_dps`). It sits on the same RS485 bus with its **own bus id**, and has USB
and WiFi like every module.

Wiring (defaults, all changeable): one CD74HC4067 16-channel analog mux, SIG on
GPIO36, S0-S3 on 25 26 27 14, joint *n* on mux channel *n-1*. With `DMUX OFF`
each joint's `CH` is its own ADC1 pin (32-39; at most six joints, because ADC2
does not work while WiFi is on).

Angle = `90 + dir × (raw − zero) × span ÷ 4095`, clamped to `min`..`max`.

| Command | Reply | Notes |
|---|---|---|
| `POSE?` | `90.0 45.0 - ...` | the 10 joint angles the dummy is held in; `-` = no pot on that joint (the robot's `POSE` reads `-` as "leave it") |
| `POT?` | `2048 1830 -1 ...` | raw readings 0-4095, smoothed; `-1` = no pot |
| `DCAL <1-10\|name\|ALL> <field> <value>` | `OK L_EL_P ZERO=2100` | one field of a joint's pot: `CH` (mux channel 0-15, or ADC pin with no mux, `-1` = none), `ZERO` (reading at 90°), `SPAN` (pot travel in degrees across the whole range, default 270), `DIR` (`1` or `-1`), `MIN` / `MAX` (joint limits, default = the robot's) |
| `DCAL CLEAR` | `OK dummy calibration back to defaults` | forget every field |
| `DCAL?` | `{"ch":[..],"zero":[..],"span":[..],"dir":[..],"min":[..],"max":[..],"mux":{"sig":36,"sel":[25,26,27,14]}}` | everything above, as JSON |
| `DZERO <1-10\|name\|ALL> [deg]` | `OK zeroed 10 joint(s) at 90.0` | hold the dummy at `deg` (default 90) and each joint works out its own `ZERO` from where it is now |
| `DMUX <sig> <s0> <s1> <s2> <s3>` / `DMUX OFF` | `OK mux on 36` | the multiplexer pins; applies at once, no reboot |
| `DMUX?` | `{"sig":36,"sel":[25,26,27,14]}` | the multiplexer pins |

Calibration lives in the board's own memory (NVS), so it survives a reboot
with no SD card. The status JSON (`INFO`, the website) carries `module.joints`
(angles, `null` = no pot), `module.raw` and `module.cal`.

## Commands — gacha module (prize dispenser)

A gachapon (user 2026-10-22): one motor turns a holder with pockets, one hall
sensor sits at the **loading place** (the ball comes in from the back there and
does not fall yet), and a magnet is under every pocket. A prize falls after the
holder turns `drop` pockets on. Motion is counted in **magnet arrivals**, never
in time; no arrival for `timeout` ms = stuck, motor off, `last.result` = `jam`.
No SD card on this module. Build: `pio run -e mice_gacha`.

Wiring defaults (change with `PIN`, reboot): motor `motor_a` 25, `motor_b` 26,
`motor_pwm` -1 (2-pin H-bridge; set it for an EN + IN1/IN2 driver), `hall` 33
(internal pull-up, magnet pulls LOW). RS485 16/17/4 as on every module.

| Command | Reply | Notes |
|---|---|---|
| `GDISPENSE [FORCE] [<who>]` | `OK dispensing seq=7 stock=11` | turn `drop` pockets so one prize falls. Refused `ERR event closed`, `ERR empty`, `ERR busy`. `FORCE` = the admin's extra: skips closed/empty, still counted (`forced`). `<who>` (text) is kept in `last.who` |
| `GSPIN <n> [MAG]` | `OK turning 2 magnet(s)` | test turn: n pockets (n magnets with `MAG`), negative = backwards; not a prize, stock untouched |
| `GNUDGE <pwm> <ms>` | `OK nudging` | idle-only manual movement: nonzero signed PWM within motor range, duration 1 to `GACHA_NUDGE_MAX_MS` (default 1000 ms). Asynchronous; poll `G?` and `STOP` at any time. No stock/dispense count or pocket-position claim |
| `GCALIB` | `OK calibrating` | idle-only, asynchronous Hall-band scan, bounded to 5 seconds. Estimates `advance` from motor-on time across the band, reverses half that time and verifies Hall at rest; saves only on success. It does not measure capsule mass or geometric centre |
| `GTEST [<pockets>]` | `OK testing` | default one pocket; finite 1–100 magnet-pass budget. Each pocket runs a separate settle/verification cycle. Poll `test_done` / `test_total`, `testing` and `motion_result`; no prizes counted |
| `GDRAIN [<max>]` | `OK drain started` | idle/open-only sequence of counted dispenses, finite maximum 1–999. Without a maximum requires known positive stock; uncounted stock requires an explicit maximum. Stops at empty, limit, closure, STOP or fault |
| `GHOME` | `OK finding the next magnet` | find and verify the next magnet at rest; only successful Hall verification establishes `pos` = 0 and `pos_known` = true |
| `STOP` | `OK stopped` | motor off now (safety: never needs a login) |
| `GSTOCK <n>` / `GSTOCK ADD <n>` / `GSTOCK OFF` | `OK stock=12` | balls in the machine now / put more in / stop counting (`stock` -1, never empty) |
| `GEVENT NAME <text>` / `OPEN` / `CLOSE` / `RESET` | `OK event open` | the event name (40 chars), open or closed, `RESET` = this event's counts to zero (given, forced, loaded, seq) |
| `GITEM [<type>]` | `OK item "keychain"` | which item type this machine holds; the hub's gacha app routes "give type X" by it |
| `GCFG <key> <value>` / `GCFG CLEAR` | `OK drop=2` | `magnets` `slots` (pockets) `drop` `speed` (50-1023) `dir` (1/-1) `timeout` `debounce` `settle` (ms) `active_low` (0/1), `intake` (gravity dwell, ms), `overshoot`/`return` (ms) and their `_speed`, `center_speed` (creep into the hall), `advance` (0–100 ms), `first` (pockets of the first dispense, default 2), `first_speed` (its slow speed), `accel`/`decel` (ramp, ms), `brake_at` (start slowing at this % of the learned travel), `seek` (when the wheel stopped off the hall: the furthest it searches to each side, ms. It goes back and forth, and after running past the magnet it returns in shorter and shorter pulses. `GSTATUS` `seek_slips` counts those. No magnet for 2.5 s while travelling: the duty steps up to `speed` at most (`stall_pwm`); `jam_why` says `no_magnet` / `lost_magnet` / `off_magnet`), `pause` (ms), `fallback` (ms, 0 disables). Magnets must be a whole multiple of pockets. CLEAR restores every setting, including learned advance, and is refused while moving |
| `GPRIME RESET` | `OK next dispense is the first one` | the wheel is empty again: the next dispense turns `first` pockets at `first_speed`. `GSTOCK` on an empty wheel (stock 0) does the same, `GEVENT RESET` does not (the balls stay in the wheel); `G?` reports `primed`. With stock not counted the board cannot tell an empty wheel: set the stock before testing, or send this after a test on an empty wheel |
| `GCFG?` | `{"magnets":4,"slots":4,"drop":1,...,"per_slot":1}` | the settings |
| `G?` | `{"state":"idle","at_hall":true,"hits":42,"pos":0,"item":"","event":"","open":true,"stock":12,"empty":false,"loaded":12,"given":3,"forced":1,"total":40,"last":{"seq":3,"result":"done","who":"","forced":false,"ms":1830},"cfg":{...},"motor":true}` | everything; the same object is `module` in `INFO` / `/api/status` |
| `GCOUNT RESET` | `OK lifetime counts cleared` | `hits` and `total` to zero |

`state`: `idle` `turning` `homing` `dispensing`. `last.result`: `turning`
`done` `jam` `stopped` `timed`. An app that asked for a prize polls `G?` until
`last.seq` is its seq and `last.result` is not `turning`.

Rocking uses the configured forward/reverse durations and speeds. Centering
uses debounced Hall, nonblocking motor steps and the configured `timeout` as
its own deadline; no Hall by that deadline gives `jam`, motor off, without a
success pause. When Hall is found, `pause` (default 5000 ms) keeps the motor
off before completion. `STOP` cancels every phase, including `GNUDGE`.
`motion_result` reports the current/last motion (`turning`, `done`, `jam`,
`stopped`, `timed`), including GSPIN/GHOME/GNUDGE/GCALIB/GTEST/GDRAIN, without replacing the last prize's
separate `last.seq` / `last.result` record.
`at_hall` is the debounced sensor state (`hall_raw` is the raw input); neither
proves the physical magnet centre or that a capsule fell. Timed `fallback`
is disabled by default, reports `timed` instead of `done`, and clears `pos_known`.
The UI waits for the final `motion_result`; an accepted command or an active
Hall input alone is not a successful test. `phase` and `phase_ms_left` report
progress; `test_done` / `test_total` count verified pockets in a self-test.
Changing `magnets`, `slots`, `dir` or `active_low` clears the logical pocket
reference (`pos_known` false, `pos` 0); `GCFG CLEAR` also clears it. Polarity
changes and CLEAR discard the previous Hall state and prime from fresh input.
Rejected settings preserve the existing reference. Use GHOME to establish it again.

A turn that starts off the Hall (the holder slid back past its magnet) does not
count a magnet met within less than half a pocket of travel. The learned pocket
length is forgotten on `GCFG CLEAR` and when `magnets`, `slots`, `dir`,
`active_low` or `center_speed` change.

Other apps (simple API): over WiFi `GET /api/cmd?c=G%3F` needs no login;
`GDISPENSE` needs a login session (`POST /api/login`), or go through the hub's
gacha app, which logs in for you. Over RS485: `#<id> GDISPENSE <who>`.
Everything except the motion state is stored in NVS namespace `gacha`, so the
event and the counts survive a reboot.

## Commands — cam module (ESP32-CAM)

An AI-Thinker ESP32-CAM running the same firmware core as every other module:
same identity, same command language, same website, same RS485 address, same
update over WiFi. What it cannot do is move anything — the camera and the
on-board SD card between them use every usable GPIO, so a camera board can
never also drive a servo. That is why `cam` is its own module type.

Its pins are **not** configurable. Every other pin in this firmware lives in
NVS because a lift or a humanoid is wired by whoever builds it; the camera is
wired by the factory, and "changing" one of those pins could only break it.
They are compile-time constants in `config/esp32_hardware_cam_module.h` and the
Hardware pins page does not offer them.

| Command | Reply | Notes |
|---|---|---|
| `SNAP` | `OK captured 24310 bytes (...)` | take one picture and report its size — proves the sensor works |
| `SNAP <file>` | `OK saved /photos/front.jpg` | save it to the SD card (`/photos`, `.jpg` added if missing) |
| `CAM` | `CAM size=svga quality=12 flash=off vflip=0 hmirror=0 psram=1 shots=3` | what the sensor is set to |
| `CAM SIZE <name>` | `OK size=vga` | `qqvga qvga vga svga xga sxga uxga` — above SVGA needs PSRAM |
| `CAM BOARD` | `CAM BOARD auto running=ai-thinker known=ai-thinker,esp-eye,...` | which camera board is chosen, which one is running, and the boards this build knows (an S3 build lists only S3 boards) |
| `CAM BOARD <name>\|AUTO` | `OK camera board esp-eye - takes effect after a reboot (REBOOT)` | pick the board by hand; it is tried FIRST at boot, and if it does not answer the others are still tried. Kept in NVS |
| `CAM QUALITY <10-63>` | `OK quality=12` | 10 is the best picture, 63 the smallest file |
| `CAM FLASH ON\|OFF` | `OK flash=on` | the white flood LED (GPIO 4, shared with the SD card's data line) |
| `CAM LIST` | `CAM CONTROLS 24` then one line each: `brightness=0 range -2..2 def=0` | every setting the sensor has, with its value, range and default |
| `CAM SET <name> <value>` | `OK brightness=2` | one setting, by the name `CAM LIST` gives. A sensor that does not implement it answers `ERR this sensor has no <name>` — the OV2640 has no `sharpness` |
| `CAM AUTO` | `OK back to default (23 of 24 settings)` | every setting back to the driver's default. The count is honest: a control this sensor lacks is not counted |

The settings are **declared in `config/cam_controls.json`**, which generates
both the table and the code that applies it — so adding one is one entry there
and no C++. Frame **size** is deliberately not part of `CAM AUTO`: the frame
buffer was allocated for the size the board booted with.

Changing size drops the two frames already in flight, because with one frame
buffer the next capture would otherwise hand back the picture taken *before*
the change — which is what made changing size look like it did nothing.
| `CAM VFLIP 0\|1` / `CAM HMIRROR 0\|1` | `OK vflip=1` | for a camera mounted upside down or behind glass |

The **picture itself** is `GET /api/cam.jpg`, not a command: a JPEG is far too
big for a one-line reply, which is what RS485 and serial are. Those channels get
`SNAP` instead — it reports the size and where the file went.

`CAM` reports `psram=0` on a board whose PSRAM is missing or broken. That is not
cosmetic: without it the driver keeps one small frame buffer instead of two full
ones, so sizes above SVGA are refused rather than failing at capture time.

## Sequence files (`/moves/*.yaml` on SD)

Each step key maps to a command, so anything above works in a file. **The list
is declared, not written here**: every step is a `steps` entry on the command
it calls in `config/commands.json`, and `tools/gen_tables.py` generates the
table the player walks (`core/SeqSteps.h`). Adding a step key is one entry
there — no C++ changes — and a build only carries the steps for the module
types it was built with.

A step's value is passed to the command when there is one, so
`- home: T 700` runs `HOME T 700`. The old `- home: 1` form still works: the
`1` is a placeholder because YAML needs a value, and the handlers ignore a
token they were not expecting.

| YAML step | Runs | Waits? |
|---|---|---|
| `- goto: 2` | `GOTO 2` | waits until arrived |
| `- home: 1` | `HOME` | waits until homed |
| `- up: 1` / `- down: 1` | `UP` / `DOWN` | waits until limit |
| `- stop: 1` | `STOP` | no |
| `- wait: 1000` | (pause ms) | yes |
| `- rgb: [255, 0, 0]` or `- rgb: "255 0 0"` | `RGB 255 0 0` | no |
| `- effect: rainbow` | `RGB EFFECT rainbow` | no |
| `- bright: 200` | `RGB BRIGHT 200` | no |
| `- play: /music/a.mp3` | `PLAY /music/a.mp3` | no (plays in background) |
| `- play: /music/a.mp3 LOOP` | `PLAY /music/a.mp3 LOOP` | no. Repeats until the show ends or `MOVE STOP`. A sequence that reaches its own end silences a LOOPING track; a one-shot is left to finish on purpose |
| `- vol: 80` | `VOL 80` | no |

### Only one thing drives the servos

A board plays a sequence on its **own clock** — that is what lets a show
survive the browser being closed. An app (Nong Studio, the module website, your
own script) can be sending poses down the same cable at the same time. Both
would then drive the same joints, the moves overlap, and the arm fights itself.

So **a command that moves the robot stops the sequence first**:

```
> MOVE wave.yaml
OK playing /moves/wave.yaml
> POSE 90 90 90 90 90 90 90 90 90 90 T 500
OK pose T=500ms (sequence stopped)
```

Whoever moved the robot last owns it. The reply says so, on the same line, so
an app cannot silently lose track of what the board is doing.

Which commands count is declared once, in `config/commands.json`
(`"motion": true`), and compiled into the same table `HELP` reads:

| stops a running sequence | does not |
|---|---|
| `POSE` `JOINT` `HOME` `ZERO` `STOP` `RELAX` `ATTACH` `SETZERO` `NEUTRAL` `OFFSET` (nong) | `SPEED` `LIMIT` `GEAR` `PULSE` `RANGE` `RATE` `SERVO` `JCFG` `CAL` |
| `UP` `DOWN` `STOP` `HOME` `GOTO` (lift) | `RGB` `PLAY` `VOL`, every `?` query, `CFG`, `INFO`, file transfer |

Changing the **speed** of a running show changes it, rather than ending it —
that is the point of the second column.

The sequence player's own steps do not stop the sequence they came from
(`CommandRouter::handleFromSequence`). And on a two-board humanoid the leader's
forwarded poses arrive at the follower as ordinary commands, so the follower
drops its own sequence and follows the leader — which is what "leader" means.

### Chaining — one show from several files

A sequence can start another when it ends, so a show is built from short files
that can each be run and edited on their own:

```yaml
name: intro
next: wave.yaml      # when intro finishes, wave.yaml starts by itself
steps:
  - pose: "90 90 90 90 90 90 90 90 90 90 T 800"
```

`next` may be a bare name (looked up in `/moves`) or a full path. It runs only
when the sequence actually **ends** — `loop: true` never does, so loop wins.
Chains are limited to 16 files deep, so a file that points back at itself stops
instead of running forever. `MOVE STOP` ends the whole chain.

### Speed per sequence

Every sequence Nong Studio writes starts with its **own** speed:

```yaml
steps:
  - speed: 150       # deg/s for THIS sequence
  - pose: "..."
```

so each file runs at its own pace, and in a chain each hand-over sets the speed
again instead of sequence B inheriting whatever A left the module on. The
editor reads this step back when re-editing, so a sequence keeps its speed.

`speed` applies to any `pose`/`joint` step that carries no `T`. Studio always
writes an explicit `T`, so the speed is what the *times were computed from* —
change it in the editor and every keyframe time is recalculated.

A `speed` step may appear **anywhere**, so one move can run at its own pace:

```yaml
steps:
  - speed: 120
  - pose: "... T 900"
  - speed: 30        # this one gesture is slow
  - pose: "... T 3200"
  - speed: 120       # back to the sequence speed
  - pose: "... T 900"
```

That is what Nong Studio's per-keyframe **°/s** box writes: it re-times only
that move and restores the sequence speed after it. The editor reads these
steps back, so a per-move speed survives a round trip through the file.

Nong Studio writes this from the **"then run…"** box next to the sequence name,
which offers the files already on the card.
| `- pose: "90 45 120 90 90 135 60 90 T 800"` | `POSE ... T 800` | waits until the move finishes |
| `- joint: "L_EL_P 120 T 500"` | `JOINT L_EL_P 120 T 500` | waits until the move finishes |
| `- speed: 150` | `SPEED 150` | no (deg/s on nong, PWM on lift) |
| `- relax: 1` / `- attach: 1` | `RELAX` / `ATTACH` | no |
| `- cmd: "ANY RAW COMMAND"` | as-is | no |

Top-level keys: `name:`, `loop: true|false`, `steps:`. Examples in
`sd_card_example/moves/demo.yaml` (lift), `nong_wave.yaml` (humanoid, as
exported by the pose editor) and `rgb_show.yaml` (looping RGB-only light
show — the strip can be fully scripted from the SD card with no PC).
