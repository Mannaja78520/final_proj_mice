#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>
#include "core/BusUpdate.h"

class Identity;
class Module;
class SDStore;
class SequencePlayer;
class ConfigStore;

// Single entry point for every command, no matter where it came from
// (RS485, web UI, WebSocket, USB serial, sequence file). Thread-safe via a
// recursive mutex: the async web server task and the main loop both call in.
//
// Core commands (module-independent):
//   PING                      -> PONG <id> <name> <type>
//   INFO                      -> one-line status JSON
//   SET ID <1-247>            -> stored in NVS immediately
//   SET NAME <name with spaces>
//   SET TYPE <lift|...>       -> stored, needs reboot
//   SET WIFI <ssid> <pass>    -> stored, needs reboot (no spaces in ssid)
//   CFG [<key> <value>|CLEAR] -> module settings in NVS (works without SD card)
//   MOVE <file>|MOVE STOP     -> run/stop a YAML sequence from /moves
//   REBOOT
// Everything else is forwarded to the active Module.
class CommandRouter {
public:
    void begin(Identity* id, Module* module, SDStore* sd, SequencePlayer* seq, ConfigStore* cfg);

    String handle(const String& line);

    // The same, for steps coming FROM the sequence player.
    //
    // THERE IS ONLY EVER ONE THING DRIVING THE SERVOS. A board can play a
    // sequence on its own clock (that is what lets a show survive the browser
    // being closed) while an app sends poses down the cable at the same time —
    // and then both drive the same joints and the moves overlap: the arm
    // fights itself, and stopping the app does not stop the board.
    //
    // So a MOTION command from outside stops the running sequence first (see
    // handle()). The player's own steps must not do that to themselves, which
    // is the whole difference between these two entry points.
    String handleFromSequence(const String& line);

    void loop(); // drives module + sequence + deferred reboot

    Module* module() { return module_; }
    SequencePlayer* seq() { return seq_; }

    // Full status document (id/name/type/sd/seq/module). WiFi section is
    // added by WebPortal on top. Thread-safe.
    void buildStatus(JsonDocument& doc);

    void requestReboot(uint32_t delayMs = 800);
    // Runs just before the restart: main.cpp sets it to drain the RS485 queue,
    // so a queued reply (FWEND's OK) is not cut off by the reboot.
    void (*beforeReboot)() = nullptr;

    // for callers that read identity/module state outside handle()/buildStatus()
    void lock();
    void unlock();

private:
    // In-memory sequence upload, used when no SD card is fitted. 8 KB is far
    // more than any real show sequence and leaves the heap alone.
    static const size_t RAM_SEQ_MAX = 8192;
    String ramUpload_, ramName_;
    bool   ramOpen_ = false;

    Identity* id_ = nullptr;
    Module* module_ = nullptr;
    SDStore* sd_ = nullptr;
    SequencePlayer* seq_ = nullptr;
    ConfigStore* cfg_ = nullptr;
    SemaphoreHandle_t mtx_ = nullptr;
    // who holds the lock and for how long, for PERF? (outermost lock only)
    uint8_t depth_ = 0;
    uint32_t heldAt_ = 0;
    char what_[16] = "";
    uint32_t rebootAt_ = 0;
    // Firmware arriving as commands, so the channel does not matter.
    BusUpdate fw_;

    // IN <ms> <command>: commands waiting for their time (router lock held).
    static const int LATER_SLOTS = 4;
    struct Later { uint32_t at; String line; } later_[LATER_SLOTS];
    String scheduleLater(String* argv, int argc);
    int clearLater();

    String handleLocked(const String& line);
    bool preemptSequence(const String& line);   // true when it stopped one
};
