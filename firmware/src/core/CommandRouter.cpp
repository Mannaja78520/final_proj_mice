#include "core/CommandRouter.h"
#include "core/Log.h"
#include "core/CommandHelp.h"
#include "core/ConfigStore.h"
#include "core/Identity.h"
#include "core/MeshLink.h"
#include "core/SDStore.h"
#include "core/SequencePlayer.h"
#include "core/Util.h"
#include "core/WebPortal.h"
#include "core/SecureTalk.h"
#include "core/WifiArgs.h"
#include "modules/Module.h"
#include "modules/ModuleFactory.h"
#include "core/HwConfig.h"
#include "core/UserStore.h"
#include "core/Perf.h"
#include <WiFi.h>
#include <config.h>
#include <mbedtls/base64.h>
#include <esp_ota_ops.h>

// default folder for a bare filename in the file-transfer commands
static String fullPath(const String& p) {
    return p.startsWith("/") ? p : "/moves/" + p;
}

void CommandRouter::begin(Identity* id, Module* module, SDStore* sd, SequencePlayer* seq, ConfigStore* cfg) {
    id_ = id;
    module_ = module;
    sd_ = sd;
    seq_ = seq;
    cfg_ = cfg;
    mtx_ = xSemaphoreCreateRecursiveMutex();
}

void CommandRouter::lock() {
    xSemaphoreTakeRecursive(mtx_, portMAX_DELAY);
    if (depth_++ == 0) { heldAt_ = micros(); strcpy(what_, "other"); }
}
void CommandRouter::unlock() {
    // a long hold here is a servo frame waiting - PERF? names the holder
    if (--depth_ == 0) perf::held(micros() - heldAt_, what_);
    xSemaphoreGiveRecursive(mtx_);
}

// Read-only commands that touch nothing the router lock guards: the SD card has
// its own lock, PERF? its own counters. Taking the router lock for them made a
// FILES listing hold every servo frame for 20 ms (nong 67, 2026-09-21).
// /api/files already ran without it. Add a command here ONLY if it reads no
// module, identity or sequence state.
static bool needsNoLock(const String& line) {
    String argv[2];
    Util::tokenize(line, argv, 2);
    String c = argv[0];
    c.toUpperCase();
    return c == "FILES" || c == "FREAD" || c == "PERF?";
}

String CommandRouter::handle(const String& line) {
    if (needsNoLock(line)) return handleLocked(line);
    lock();
    // Anything that moves the robot takes the robot: the board stops playing
    // its own sequence rather than running two clocks into the same servos.
    //
    // AFTER the command, not before, and only if the module actually took it.
    // A binary can carry a type the board is not currently set to (flash the
    // nong firmware, leave the board on `blank`), and then POSE is a motion
    // command that nothing can execute — stopping a running show for it would
    // end the show and put nothing in its place. Found on a real board.
    // Nothing can interleave: the sequence player steps from router.loop(),
    // under this same recursive lock.
    String reply = handleLocked(line);
    bool stopped = reply.startsWith("ERR unknown cmd") ? false
                                                       : preemptSequence(line);
    // Say so, on the same line (this channel is one command, one line). The
    // app that sent the command is usually the one that lost track of what the
    // board was doing, and silence is how that stays unnoticed.
    if (stopped && !reply.startsWith("ERR")) reply += " (sequence stopped)";
    unlock();
    return reply;
}

// Steps played BY the sequence must not stop the sequence they came from.
String CommandRouter::handleFromSequence(const String& line) {
    lock();
    String reply = handleLocked(line);
    unlock();
    return reply;
}

// Stop a sequence this board is playing, when a motion command arrives from
// anywhere else. Which commands count is declared once, in
// config/commands.json (`"motion": true`), and compiled into the same table
// HELP reads — so a new moving command cannot be added and forgotten here.
//
// Configuration commands (SPEED, LIMIT, SERVO, CFG…) are deliberately NOT
// motion: changing the speed of a running show should change it, not end it.
bool CommandRouter::preemptSequence(const String& line) {
    if (!seq_ || !seq_->running()) return false;
    String argv[2];
    if (Util::tokenize(line, argv, 2) == 0) return false;
    String cmd = argv[0];
    cmd.toUpperCase();
    if (!commandIsMotion(cmd)) return false;
    LOGF(seq, "%s arrived while playing %s — stopping the sequence, "
              "the command takes over", cmd.c_str(), seq_->file().c_str());
    seq_->stop();
    return true;
}

int CommandRouter::clearLater() {
    int n = 0;
    for (auto& s : later_)
        if (s.line.length()) { s.line = ""; n++; }
    return n;
}

String CommandRouter::scheduleLater(String* argv, int argc) {
    String a = argc >= 2 ? argv[1] : String("");
    a.toUpperCase();
    if (argc == 2 && a == "CLEAR") return "OK in cleared " + String(clearLater());
    bool digits = argc >= 3 && a.length() > 0 && a.length() <= 6;
    for (unsigned i = 0; digits && i < a.length(); i++) digits = isdigit(a[i]);
    if (!digits || a.toInt() > 600000) return "ERR usage: IN <ms 0-600000> <command> | IN CLEAR";
    if (argv[2].equalsIgnoreCase("IN") || argv[2].startsWith("#"))
        return "ERR IN takes a plain command for this board";
    for (auto& s : later_) {
        if (s.line.length()) continue;
        s.at = millis() + (uint32_t)a.toInt();
        s.line = Util::joinFrom(argv, argc, 2);
        return "OK in " + a + " " + s.line;
    }
    return "ERR IN is full (" + String(LATER_SLOTS) + " waiting), send IN CLEAR";
}

String CommandRouter::handleLocked(const String& line) {
    String argv[16]; // roomy: file names with spaces come through as tokens
    int argc = Util::tokenize(line, argv, 16);
    if (argc < 0) return "ERR too many words (max 16)";
    if (argc == 0) return "ERR empty";
    if (xSemaphoreGetMutexHolder(mtx_) == xTaskGetCurrentTaskHandle())
        strlcpy(what_, argv[0].c_str(), sizeof(what_));   // only the holder names it
    String cmd = argv[0];
    cmd.toUpperCase();

    if (cmd == "IN") return scheduleLater(argv, argc);
    // The panic button also cancels what has not started yet.
    // (equals, not ==: STOP belongs to the modules, the router only watches it go by)
    if (cmd.equals("STOP") || (cmd == "MOVE" && argc >= 2 && argv[1].equalsIgnoreCase("STOP")))
        clearLater();

    if (cmd == "PING") {
        return "PONG " + String(id_->id()) + " " + id_->name() + " " + id_->type();
    }

    if (cmd == "HELP" || cmd == "?") {
        // Straight from config/commands.json (compiled in), so the board can
        // never advertise a command it does not have, or hide one it does.
        return commandHelp(id_->type(), argc >= 2 ? argv[1] : String(""));
    }

    // GROUP — which installation this module belongs to.
    //
    // Modules only ever link to modules in the same group, because the
    // fallback access point's password is derived from the group name. Two
    // companies working the same site can each let their own modules find
    // each other automatically without ever touching the other's.
    //
    //   GROUP                -> the current group (and the AP password)
    //   GROUP <name>         -> join that group, applied immediately
    //   GROUP CLEAR          -> ungrouped, back to the shared fallback
    if (cmd == "GROUP") {
        if (argc == 1) {
            String g = id_->group();
            return "GROUP " + (g.length() ? "\"" + g + "\"" : String("(none)")) +
                   " appass=" + id_->apPassword();
        }
        String g = Util::joinFrom(argv, argc, 1);
        // CLEAR is only CLEAR when it is the WHOLE argument. Testing argv[1]
        // alone meant `GROUP clear skies` matched, so a group whose name starts
        // with "clear" silently UNGROUPED the module instead of joining it —
        // and since the AP password is derived from the group name, that board
        // quietly left the installation.
        String up = g;
        up.toUpperCase();
        if (up == "CLEAR") g = "";
        if (g.length() > 32) return "ERR group name too long (32 max)";
        id_->setGroup(g);
        // the AP password changes with the group, so the radio has to come
        // back up for it to mean anything — no reboot, same as SET WIFI
        if (WebPortal::instance()) WebPortal::instance()->wifiCommand(id_->wifiMode());
        return g.length() ? "OK group \"" + g + "\" appass=" + id_->apPassword()
                          : String("OK ungrouped (shared fallback password)");
    }

    // APPASS — this module's own WiFi password (user 2026-09-28: a default
    // to get in the first time, then the owner can change it).
    //   APPASS            -> which password is in use and where it comes from
    //   APPASS <8-63>     -> set it, the WiFi comes back up with it at once
    //   APPASS CLEAR      -> back to the group one, or 12345678 ungrouped
    if (cmd == "APPASS") {
        if (argc == 1) {
            const char* from = id_->apPassOverride().length() ? "set"
                             : (id_->group().length() ? "group" : "default");
            return String("APPASS ") + from + " appass=" + id_->apPassword();
        }
        String p = Util::joinFrom(argv, argc, 1);
        String up = p;
        up.toUpperCase();
        if (up == "CLEAR") p = "";
        if (!id_->setApPass(p)) return "ERR 8-63 characters, no spaces";
        if (WebPortal::instance()) WebPortal::instance()->wifiCommand(id_->wifiMode());
        return "OK appass=" + id_->apPassword();
    }

    // TALK — the secure page a phone needs for its microphone (SecureTalk).
    //   TALK | TALK?   -> on or off, its address, free memory
    //   TALK ON        -> raise it (on demand: TLS costs RAM)
    //   TALK OFF       -> take it down
    if (cmd == "TALK" || cmd == "TALK?") {
        String a = argc > 1 ? argv[1] : "";
        a.toUpperCase();
        if (a == "ON") {
            String why;
            return SecureTalk::start(why) ? "OK " + SecureTalk::status() : "ERR " + why;
        }
        if (a == "OFF") { SecureTalk::stop(); return "OK talk off"; }
        return SecureTalk::status();
    }

    // PEERPASS — the hub hands each module its group-mates' WiFi passwords,
    // because a module cannot know a password its neighbour's owner chose.
    //   PEERPASS                 -> the names it holds (never the passwords)
    //   PEERPASS <wifi> <pass>   -> remember one
    //   PEERPASS CLEAR           -> forget them all
    if (cmd == "PEERPASS") {
        if (argc == 1) return "PEERPASS " + id_->peerNames();
        String a = argv[1];
        a.toUpperCase();
        if (argc == 2 && a == "CLEAR") { id_->clearPeerPass(); return "OK peers forgotten"; }
        if (argc != 3) return "ERR usage: PEERPASS <wifi name> <password> | CLEAR";
        return id_->setPeerPass(argv[1], argv[2]) ? "OK peer " + argv[1]
                                                  : "ERR bad name or password (8-63, no spaces)";
    }

    // WIFI — see it and change it live. SET WIFI still works and does the
    // same thing; this is the short form you actually type on a bench.
    if (cmd == "WIFI") {
        if (!WebPortal::instance()) return "ERR no radio on this build";
        return WebPortal::instance()->wifiCommand(argc >= 2 ? Util::joinFrom(argv, argc, 1) : String(""));
    }

    // PEERS — the other modules this one can see, as JSON. Already served at
    // /api/peers over HTTP; over USB/RS485 it is the only way to find out
    // what is on the far side of a module's own AP.
    if (cmd == "PEERS") {
        if (!WebPortal::instance()) return "ERR no radio on this build";
        return WebPortal::instance()->peersJson();
    }

    // REACH <ip|name|id> <command> — run a command on another module and hand
    // its reply straight back. Same shape as the RS485 bridge, over WiFi: a
    // module sitting on another module's AP is invisible to the PC, and this
    // is how it is still reachable. PEERS lists what can be reached.
    if (cmd == "REACH") {
        if (argc < 3) return "ERR usage: REACH <ip|name|id> <command>";
        if (!WebPortal::instance()) return "ERR no radio on this build";
        return WebPortal::instance()->reach(argv[1], Util::joinFrom(argv, argc, 2));
    }

    // MESH — router-less multi-hop over ESP-NOW (MeshLink.h). `MESH` = status,
    // `MESH <id|*> <command>` = run a command on another board through the mesh.
    if (cmd == "MESH") {
        if (argc == 1) return MeshLink::status();
        if (argc < 3) return "ERR usage: MESH <id|*> <command>";
        return MeshLink::command(argv[1], Util::joinFrom(argv, argc, 2));
    }

    if (cmd == "INFO") {
        JsonDocument doc;
        buildStatus(doc);
        String out;
        serializeJson(doc, out);
        return out;
    }

    if (cmd == "SET") {
        if (argc < 3) return "ERR usage: SET ID|NAME|TYPE|WIFI ...";
        String what = argv[1];
        what.toUpperCase();
        if (what == "ID") {
            // toInt() reads "1.5" as 1 and "12abc" as 12 (found in the QEMU sweep
            // 2026-11-22): a typo would silently pick another id. Digits only.
            bool digits = argv[2].length() > 0 && argv[2].length() <= 3;
            for (unsigned i = 0; i < argv[2].length(); i++)
                if (argv[2][i] < '0' || argv[2][i] > '9') digits = false;
            int v = digits ? argv[2].toInt() : 0;
            if (v < 1 || v > 247) return "ERR id must be 1-247";
            id_->setId((uint8_t)v);
            return "OK id=" + String(id_->id());
        }
        if (what == "NAME") {
            id_->setName(Util::joinFrom(argv, argc, 2));
            return "OK name=" + id_->name();
        }
        if (what == "TYPE") {
            String t = argv[2];
            t.toLowerCase();
            if (!ModuleFactory::isKnown(t)) return "ERR unknown type (" + ModuleFactory::knownTypesCsv() + ")";
            id_->setType(t);
            return "OK type=" + t + " (reboot to apply)";
        }
        // SET WIFI2 / SET WIFI3 "ssid" [pass] — backup networks, tried in order
        // after the main one fails to join (WifiList.h). Empty = forget it.
        // SET MESH ON|OFF — router-less mesh over ESP-NOW (off by default; MeshLink.h)
        if (what == "MESH") {
            String m = argv[2];
            m.toLowerCase();
            if (m != "on" && m != "off") return "ERR usage: SET MESH ON|OFF";
            id_->setMeshMode(m);
            return "OK mesh=" + m + (m == "on" ? " (needs a group; starts within a few seconds)" : "");
        }
        // SET RELAY ONLINE|NAME — which hotspot a far module may join (WifiLink.h)
        if (what == "RELAY") {
            String r = argv[2];
            r.toLowerCase();
            if (r != "online" && r != "name") return "ERR usage: SET RELAY ONLINE|NAME";
            id_->setRelayRule(r);
            return "OK relay rule=" + r;
        }
        if (what == "WIFI2" || what == "WIFI3") {
            int slot = what == "WIFI2" ? 1 : 2;
            std::string sSsid, sPass;
            String ssid, pass;
            if (argc >= 3 && wifiargs::parse(Util::joinFrom(argv, argc, 2).c_str(), sSsid, sPass)) {
                ssid = sSsid.c_str();
                pass = sPass.c_str();
            }
            id_->setWifiN(slot, ssid, pass);
            return ssid.length() ? "OK backup wifi " + String(slot + 1) + " = \"" + ssid + "\""
                                 : "OK backup wifi " + String(slot + 1) + " cleared";
        }
        if (what == "WIFI") {
            String a = argv[2];
            a.toUpperCase();
            // radio mode: OFF = USB/RS485 only, AP = own hotspot only, ON = normal
            if (argc == 3 && (a == "OFF" || a == "ON" || a == "AP")) {
                a.toLowerCase();
                if (WebPortal::instance()) return WebPortal::instance()->wifiCommand(a);
                id_->setWifiMode(a);      // no radio yet (very early boot)
                return "OK wifi mode=" + a + " (reboot to apply)";
            }
            // Credentials. Real network names very often contain SPACES
            // ("MSI 3058", "BT Hub 5"), and the tokenizer splits on them — so
            // a quoted name is the only way to say which part is the SSID:
            //     SET WIFI "MSI 3058" mypassword
            //     SET WIFI "manny" "qwertyui"
            //     SET WIFI plainssid mypassword
            // Unquoted still works exactly as before; empty pass = open network.
            //
            // The rules live in WifiArgs.h, which has no Arduino in it and is
            // unit-tested on a PC (firmware/test/test_logic). There must be no
            // second copy here: a credential parser that is wrong does not
            // crash and reads back looking perfect — it just never connects.
            std::string sSsid, sPass;
            if (!wifiargs::parse(Util::joinFrom(argv, argc, 2).c_str(), sSsid, sPass))
                return "ERR need an ssid — SET WIFI \"my ssid\" [pass]";
            String ssid(sSsid.c_str()), pass(sPass.c_str());
            // Join NOW. "reboot to apply" meant a typo'd SSID could only be
            // corrected by power-cycling the module, which at a show means
            // the arm stops wherever it happens to be.
            if (WebPortal::instance()) {
                WebPortal::instance()->applyCreds(ssid, pass);
                return "OK joining \"" + ssid + "\" now (WIFI for progress)";
            }
            id_->setWifi(ssid, pass);
            id_->setWifiMode("on"); // setting credentials implies the radio is wanted
            return "OK wifi stored for \"" + ssid + "\" (reboot to apply)";
        }
        return "ERR unknown SET target";
    }

    if (cmd == "CFG") {
        if (argc == 1) return "CFG " + cfg_->list();
        String k = argv[1];
        k.toLowerCase();
        if (k == "clear") {
            if (argc >= 3) {
                String k2 = argv[2];
                k2.toLowerCase();
                return cfg_->clear(k2) ? "OK cleared " + k2 : "ERR unknown key";
            }
            cfg_->clearAll();
            return "OK cleared all";
        }
        if (argc < 3) return "ERR usage: CFG [<key> <value>|CLEAR [key]]";
        String why;
        if (!cfg_->set(k, argv[2].toFloat(), &why)) {
            // An out-of-range value and an unknown key are different mistakes.
            // Saying "keys: ..." for a value that was simply too large sent
            // people looking for a spelling error that was not there.
            if (why.startsWith("ERR unknown setting"))
                return "ERR keys: " + cfg_->keys();
            return why;
        }
        return "OK " + k + "=" + argv[2] + " (reboot to apply)";
    }

    // ---- login accounts for the Setup page (stored in NVS) ----
    //   AUTH <user> <pass>                 -> OK <user> [role] | ERR bad login
    //   USER LIST <user> <pass>            -> [{"name":...,"role":...,"mustChange":...}]
    //   USER ADD  <user> <pass> <new> <newpass> [role]
    //   USER DEL  <user> <pass> <target>
    //   USER PASS <user> <pass> <newpass> [target]  -> change your own password (or super_admin changes target)
    //   USER RENAME <user> <pass> <newname> [target]-> rename self (or super_admin renames target)
    if (cmd == "AUTH") {
        if (argc < 3) return "ERR usage: AUTH <user> <pass>";
        if (!users.verify(argv[1], argv[2])) return "ERR bad login";
        return "OK " + argv[1] + " " + users.role(argv[1]);
    }
    if (cmd == "USER") {
        if (argc < 2) return "ERR usage: USER LIST|ADD|DEL|PASS|RENAME <user> <pass> ...";
        String sub = argv[1];
        sub.toUpperCase();
        // every USER op requires a valid caller (argv[2]=user, argv[3]=pass)
        if (argc < 4 || !users.verify(argv[2], argv[3])) return "ERR auth";
        String caller = argv[2];
        bool callerIsSuper = users.isSuper(caller);

        if (sub == "LIST") return users.listJson(caller);
        if (sub == "ADD") {
            if (!callerIsSuper) return "ERR only super_admin can add accounts";
            if (argc < 6) return "ERR usage: USER ADD <user> <pass> <new> <newpass> [role]";
            String role = (argc >= 7) ? argv[6] : "user";
            return users.add(argv[4], argv[5], role) ? "OK added " + argv[4]
                                                     : "ERR exists or bad name/pass (no spaces)";
        }
        if (sub == "DEL") {
            if (!callerIsSuper) return "ERR only super_admin can remove accounts";
            if (argc < 5) return "ERR usage: USER DEL <user> <pass> <target>";
            String target = argv[4];
            if (users.isSuper(target) && users.countSupers() <= 1) {
                return "ERR cannot remove the last super_admin";
            }
            return users.remove(target) ? "OK removed " + target
                                        : "ERR not found or last user";
        }
        if (sub == "PASS") {
            if (argc < 5) return "ERR usage: USER PASS <user> <pass> <newpass> [target]";
            String newpass = argv[4];
            String target = (argc >= 6) ? argv[5] : caller;
            if (target != caller && !callerIsSuper) {
                return "ERR only super_admin can change someone else's password";
            }
            return users.setPass(target, newpass) ? "OK password changed" : "ERR bad password";
        }
        if (sub == "RENAME") {
            if (argc < 5) return "ERR usage: USER RENAME <user> <pass> <newname> [target]";
            String newname = argv[4];
            String target = (argc >= 6) ? argv[5] : caller;
            if (target != caller && !callerIsSuper) {
                return "ERR only super_admin can rename someone else's account";
            }
            return users.rename(target, newname) ? "OK renamed " + target + " to " + newname
                                                 : "ERR exists or bad name";
        }
        return "ERR USER LIST|ADD|DEL|PASS|RENAME";
    }

    // ---- hardware pin map (stored in NVS, set from the web; reboot to apply)
    //   PIN?                 -> current assignments (JSON)
    //   PIN VALID            -> which GPIOs are usable + why (JSON)
    //   PIN <name> <gpio>    -> set a pin (-1 = disable), reboot to apply
    //   PIN CLEAR [name]     -> reset one / all to compile defaults
    if (cmd == "PIN" || cmd == "PIN?" || cmd == "PINS" || cmd == "PINS?") {
        if (cmd == "PIN?" || cmd == "PINS" || cmd == "PINS?" || argc == 1)
            return hw.listJson();
        String k = argv[1];
        k.toLowerCase();
        if (k == "valid") return HwConfig::validPinsJson();
        if (k == "clear") {
            if (argc >= 3) {
                String k2 = argv[2]; k2.toLowerCase();
                return hw.clear(k2) ? "OK cleared " + k2 + " (reboot to apply)" : "ERR unknown pin";
            }
            hw.clearAll();
            return "OK cleared all pins (reboot to apply)";
        }
        if (argc < 3) return "ERR usage: PIN <name> <gpio> | PIN? | PIN VALID | PIN CLEAR [name]";
        int gpio = argv[2].toInt();
        if (!hw.set(k, gpio))
            return "ERR bad pin/gpio (gpio -1..39, not 6-11 flash; name from PIN?)";
        return "OK " + k + "=" + String(gpio) + " (reboot to apply)";
    }

    if (cmd == "FILES") {
        // same JSON as GET /api/files — so USB/RS485 apps can browse the SD
        // FILES [dir] [offset] [limit] - one page. A reply must fit the RS485
        // line (4096 bytes), so the page is small; a page with `limit` files
        // may have more behind it - ask again with offset+limit.
        String dir = argc >= 2 ? argv[1] : "/data";
        if (!Util::safePath(dir)) return "ERR bad dir";
        dirlist::Limits lim;
        lim.limit = 40;
        lim.maxBytes = 3500;
        if (argc >= 3) lim.offset = (uint32_t)argv[2].toInt();
        if (argc >= 4) {
            long n = argv[3].toInt();
            if (n >= 1 && n <= 200) lim.limit = (uint32_t)n;
        }
        String body;
        dirlist::Result res;
        if (!sd_->listPage(dir.c_str(), lim, body, res)) return "ERR sd busy";
        return body;
    }

    // ---- SD file transfer as plain text commands ----
    // So the editor (and any script) can write/read/delete SD files over USB
    // serial and RS485 too, not only via the WiFi HTTP API. Data is base64
    // in small chunks (RS485 frames are limited to ~250 chars).
    //   FBEGIN <file>          start writing (bare name goes to /moves)
    //   FDATA <base64>         append a chunk
    //   FEND                   finish -> OK wrote /moves/x.yaml 812
    //   FREAD <file> <off> <n> read n bytes (<=120) -> base64, "EOF" at end
    //   FDEL <file>            delete
    // Uploading with NO SD card falls back to MEMORY.
    //
    // A browser stops requestAnimationFrame in a hidden tab, so a show driven
    // live from Nong Studio freezes the moment you switch away. The robot has
    // to own its playback — which meant MOVE <file>, which meant a card. A
    // board without one could not run a sequence unattended at all.
    //
    // Same commands, same order: the editor's existing "Send to robot" needs
    // no change. With a card it writes a file; without one it fills a RAM slot
    // that MOVE will play. The slot survives a stop (so it can be replayed)
    // but not a reboot — it is a live show buffer, not storage.
    if (cmd == "FBEGIN") {
        if (argc < 2) return "ERR usage: FBEGIN <file>";
        String path = fullPath(Util::joinFrom(argv, argc, 1));
        if (!Util::safePath(path)) return "ERR bad path";
        if (sd_->available()) {
            // A card IS fitted. If the write cannot be opened, say so — do not
            // quietly fall back to memory and report "no SD card", which is
            // both untrue and dangerous: the sender believes the sequence is
            // stored, and it disappears at the next reboot. The card being
            // full, write-protected or badly named all land here, and each one
            // is worth knowing about.
            if (sd_->openWrite(path.c_str())) return "OK writing " + path;
            return "ERR the card is fitted but " + path + " could not be opened "
                   "(full, write-protected, or a bad name?)";
        }
        ramUpload_ = "";
        ramUpload_.reserve(1024);
        ramName_ = path;
        ramOpen_ = true;
        return "OK writing " + path + " (memory — no SD card)";
    }
    if (cmd == "FDATA") {
        if (argc < 2) return "ERR usage: FDATA <base64>";
        if (!sd_->writing() && !ramOpen_) return "ERR no FBEGIN";
        uint8_t buf[192];
        size_t n = 0;
        if (mbedtls_base64_decode(buf, sizeof(buf), &n,
                                  (const uint8_t*)argv[1].c_str(), argv[1].length()) != 0)
            return "ERR bad base64";
        if (ramOpen_) {
            // A runaway upload must not exhaust the heap and take the robot
            // down mid-show; refuse politely instead.
            if (ramUpload_.length() + n > RAM_SEQ_MAX) {
                ramOpen_ = false;
                ramUpload_ = "";
                return "ERR sequence too big for memory (max " + String(RAM_SEQ_MAX) +
                       " bytes without an SD card)";
            }
            for (size_t i = 0; i < n; i++) ramUpload_ += (char)buf[i];
            return "OK " + String(n);
        }
        if (!sd_->writeChunk(buf, n)) return "ERR write failed";
        return "OK " + String(n);
    }
    if (cmd == "FEND") {
        if (ramOpen_) {
            ramOpen_ = false;
            seq_->setText(ramUpload_, ramName_);
            String name = ramName_;
            ramUpload_ = "";
            return "OK held " + name + " in memory (" + String(seq_->text().length()) +
                   " bytes) — MOVE plays it; lost on reboot";
        }
        if (!sd_->writing()) return "ERR no FBEGIN";
        String path = sd_->writePath();
        sd_->closeWrite(true);
        return "OK wrote " + path;
    }
    if (cmd == "FREAD") {
        if (argc < 4) return "ERR usage: FREAD <file> <offset> <len>";
        String path = fullPath(argv[1]);
        if (!Util::safePath(path)) return "ERR bad path";
        uint32_t off = (uint32_t)argv[2].toInt();
        int len = argv[3].toInt();
        if (len < 1 || len > 120) len = 120; // keeps the reply inside one RS485 frame
        uint8_t buf[120];
        int n = sd_->readChunk(path.c_str(), off, buf, len);
        if (n < 0) return "ERR cannot read " + path;
        if (n == 0) return "EOF";
        unsigned char b64[168];
        size_t olen = 0;
        mbedtls_base64_encode(b64, sizeof(b64), &olen, buf, n);
        return String((const char*)b64);
    }
    if (cmd == "FDEL") {
        if (argc < 2) return "ERR usage: FDEL <file>";
        String path = fullPath(Util::joinFrom(argv, argc, 1));
        if (!Util::safePath(path)) return "ERR bad path";
        return sd_->remove(path.c_str()) ? "OK deleted " + path : "ERR delete failed";
    }

    if (cmd == "MOVE") {
        if (argc < 2) return "ERR usage: MOVE <file>|STOP";
        String a = argv[1];
        a.toUpperCase();
        if (a == "STOP") {
            seq_->stop();
            // A sequence's `play:` step belongs to the sequence: ending the
            // show must end its sound too, or the music outlives the move.
            if (module_) module_->silence();
            return "OK move stopped";
        }
        String path = Util::joinFrom(argv, argc, 1);
        if (!path.startsWith("/")) path = "/moves/" + path;
        String err;
        // With no card there is no file to open — play what was sent instead,
        // so the robot runs the show on its own and the browser can be closed.
        // Only when it IS the sequence asked for: RAM holds one upload, and
        // silently playing a different show than the one named is worse than
        // refusing.
        if (!sd_->available() && seq_->hasText()) {
            const String& held = seq_->textName();
            bool match = held.length() == 0 || path == held ||
                         path == "/moves/" + held;
            if (!match)
                return "ERR no SD card - the board holds \"" + held +
                       "\" in memory, not " + path +
                       " (send FBEGIN/FCHUNK/FEND again to swap it)";
            if (!seq_->startText(seq_->text(), err)) return "ERR " + err;
            return "OK playing " + held + " (from memory)";
        }
        if (!seq_->start(path, err)) return "ERR " + err;
        return "OK playing " + path;
    }

    // OTA — can this board take new firmware over WiFi, and where would it go?
    //
    // Two app slots exist (min_spiffs.csv: app0/app1, 1.875 MB each), so an
    // update is written to the one that is NOT running and only becomes the
    // boot choice once it is complete and valid. This reports which is which,
    // so "will it fit" is a question with an answer before you start.
    if (cmd == "OTA") {
        const esp_partition_t* run = esp_ota_get_running_partition();
        const esp_partition_t* next = esp_ota_get_next_update_partition(nullptr);
        String out = "OTA running=" + String(run ? run->label : "?") +
                     " size=" + String(ESP.getSketchSize());
        if (next) {
            // The target is the OTHER slot, and OTA overwrites all of it. So
            // the room for a new image is that partition's whole size. This
            // used to subtract the RUNNING sketch's size — a different
            // partition entirely — which understated the space, and underflowed
            // into a huge number whenever the running image was the larger one.
            out += " target=" + String(next->label) +
                   " room=" + String((unsigned)next->size) +
                   " free=" + String((unsigned)next->size);
        } else {
            out += " target=none (this build has no second app slot)";
        }
        return out;
    }

    // ---- FIRMWARE over whatever channel this command arrived on ----
    // See core/BusUpdate.h for why this exists at all. Short version: esptool
    // needs DTR and RTS to reach the ROM bootloader and RS485 has neither, and
    // the WiFi updater needs a web server the board may not be running. Both
    // are ways of getting an image IN; this is the board writing its own spare
    // OTA slot from ordinary commands, so the channel stops mattering.
    if (cmd == "FWBEGIN") {
        // The md5 is REQUIRED, not optional - see the note in BusUpdate.cpp.
        // Making it optional meant an update could run with no integrity check
        // and nothing saying so.
        if (argc < 3) return "ERR usage: FWBEGIN <bytes> <md5hex>";
        return fw_.begin((size_t)argv[1].toInt(), argv[2]);
    }
    if (cmd == "FWDATA") {
        if (argc < 4) return "ERR usage: FWDATA <seq> <bytes> <base64>";
        return fw_.data((uint32_t)argv[1].toInt(), (size_t)argv[2].toInt(),
                        argv[3]);
    }
    if (cmd == "FWEND") {
        String out = fw_.end();
        // The reply has to LEAVE before the board does, and on RS485 that means
        // the driver has to finish clocking it out. requestReboot waits, so the
        // sender learns the image was accepted instead of losing the answer to
        // the restart and having to guess.
        if (out.startsWith("OK")) requestReboot();
        return out;
    }
    if (cmd == "FWABORT") return fw_.abort();
    if (cmd == "FWSTAT") return fw_.stat();
    if (cmd == "PERF?") return perf::report();
    if (cmd == "CRASH?") return perf::lastCrash();

    if (cmd == "REBOOT") {
        requestReboot();
        return "OK rebooting";
    }

    String reply;
    if (module_->handleCommand(argv, argc, reply)) return reply;
    return "ERR unknown cmd: " + cmd;
}

void CommandRouter::buildStatus(JsonDocument& doc) {
    // The radio's own state needs no router lock: read it first, so the
    // WiFi driver calls do not hold up the servo frames waiting on the lock.
    bool sta = WiFi.status() == WL_CONNECTED;
    bool ap = WiFi.getMode() & WIFI_MODE_AP;
    String ip = sta ? WiFi.localIP().toString() : (ap ? WiFi.softAPIP().toString() : "");
    String ssid = sta ? WiFi.SSID() : "";
    int rssi = sta ? WiFi.RSSI() : 0;
    lock();
    strcpy(what_, "status");
    doc["id"] = id_->id();
    // Which physical board this is, so a hub that meets it twice - down a
    // cable and over WiFi - knows it is meeting one board.
    doc["chip"] = Identity::chip();
    doc["name"] = id_->name();
    doc["type"] = id_->type();
    doc["group"] = id_->group();   // which installation it belongs to
    doc["fw"] = FW_VERSION;
    doc["sd"] = sd_->available();
    JsonArray types = doc["types"].to<JsonArray>();
    ModuleFactory::appendKnownTypes(types);
    // What this BOARD can do, so the websites render themselves from what is
    // really here rather than from a hardcoded list of module types. Core adds
    // what every board has; the module adds its own.
    JsonArray caps = doc["caps"].to<JsonArray>();
    caps.add("pins");
    caps.add("sequences");
    caps.add("users");
    caps.add("rs485");
    if (sd_->available()) caps.add("sd");
    if (module_) module_->addCapabilities(caps);
    JsonObject seq = doc["seq"].to<JsonObject>();
    seq["running"] = seq_->running();
    seq["file"] = seq_->file();
    // wifi info here (not only on the web) so INFO over USB/RS485 tells an
    // app where to find the module's website/HTTP API
    JsonObject wifi = doc["wifi"].to<JsonObject>();
    wifi["mode"] = sta ? "sta" : (ap ? "ap" : "off");
    wifi["wmode"] = id_->wifiMode();   // configured mode: on | ap | off (default on)
    wifi["ip"] = ip;
    wifi["ssid"] = ssid;
    wifi["rssi"] = rssi;
    wifi["host"] = id_->hostname();
    module_->status(doc["module"].to<JsonObject>());
    unlock();
}

void CommandRouter::requestReboot(uint32_t delayMs) {
    rebootAt_ = millis() + delayMs;
    if (rebootAt_ == 0) rebootAt_ = 1; // 0 means "not scheduled"
}

void CommandRouter::loop() {
    lock();
    strcpy(what_, "loop");
    module_->loop();
    seq_->loop();
    unlock();

    for (auto& s : later_) {
        lock();
        String due;
        if (s.line.length() && (int32_t)(millis() - s.at) >= 0) { due = s.line; s.line = ""; }
        // still under the lock, so a STOP cannot slip in between
        if (due.length()) {
            String reply = handle(due);
            LOGF(sys, "IN: %s -> %s", due.c_str(), reply.c_str());
        }
        unlock();
    }

    if (rebootAt_ && (int32_t)(millis() - rebootAt_) >= 0) {
        LOGF(sys, "rebooting...");
        if (beforeReboot) beforeReboot();
        delay(50);
        ESP.restart();
    }
}
