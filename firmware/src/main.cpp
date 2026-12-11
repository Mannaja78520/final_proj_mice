// Modular show-module firmware.
//
// One binary serves every module type: the stored identity (NVS) decides
// which Module implementation boots. Control is identical over three
// channels — RS485 bus, the module's own website (WiFi), and USB serial —
// all funneled through CommandRouter.
//
//   src/core/     shared services (identity, sd, rs485, web, audio, rgb, sequences)
//   src/modules/  one folder per module type ("lift" today, more later)
//   config/       pin map + defaults
#include <Arduino.h>
#include <config.h>
#include "sim/MICESim.h"

#include "core/Identity.h"
#include "core/Log.h"
#include "core/PortWrite.h"
#include "core/ConfigStore.h"
#include "core/HwConfig.h"
#include "core/UserStore.h"
#include "core/SDStore.h"
#include "core/SequencePlayer.h"
#include "core/CommandRouter.h"
#include "core/BrownoutGuard.h"
#include "core/Perf.h"
#include "core/RS485Bus.h"
#include "core/MeshLink.h"
#include "core/WebPortal.h"
#include "modules/Module.h"
#include "modules/ModuleFactory.h"

Identity identity;
ConfigStore cfgstore;
SDStore sdstore;
SequencePlayer sequence;
CommandRouter router;
RS485Bus rs485;
WebPortal portal;
Module* module = nullptr;

static String serialBuf;

// Write a reply as ONE call, newline included.
//
// The protocol is "one command in, exactly one reply line out", and
// Serial.println() breaks that: it is print(text) followed by a separate
// print("\r\n"), so a WiFi event — which runs on another task — can land
// between them and glue its log line onto the end of the reply. Seen on the
// bench:
//
//   OK joining "lift-test" now (WIFI for progress)[wifi] disconnected, reason=8
//
// Through MICE::writeOnce, the same call every LOG uses — one line, one write,
// for the reason spelled out in core/PortWrite.h. Built into one String first
// so it IS one buffer.
//
// The leading newline is this path's own: it terminates any log line that was
// still half-printed when the reply came, so a reply always starts clean even
// if a reader connected mid-line.
static void emitLine(const String& s) {
    const String out = "\n" + s + "\n";
    MICE::writeOnce(out.c_str(), out.length());
}

void setup() {
  // FIRST, before anything draws current: was the last reset a brownout, and
  // how many in a row? A board whose supply cannot start it resets forever and
  // is never reachable on ANY channel, including the two that need no radio.
  // See core/BrownoutGuard.h — after two in a row the radio stays off so the
  // board can at least be talked to over USB and RS485.
  brownout.begin();
  perf::begin();

  // load the runtime pin map from NVS first (fast) so every service below
  // uses the web-configured pins, then park the RS485 transceiver in receive
  // mode — until DE is driven LOW a floating pin could jam the shared bus
  hw.begin();
  pinMode(hw.pins.rs485De, OUTPUT);
  digitalWrite(hw.pins.rs485De, LOW);

  // A TX ring buffer, so a reply is copied and loop() moves on. Without it one
  // 1.2 KB INFO at 115200 held the servo loop for 108 ms (measured 2026-09-21,
  // PERF? slow_part=usb) - and the hub polls INFO over the cable. Before begin().
  Serial.setTxBufferSize(4096);
  Serial.begin(115200);
  delay(100);
  // Close whatever the ROM bootloader left half-printed: after a reset it
  // prints at another baud and does not always finish its last line, so the
  // first log would be glued onto that. Through the same one call as
  // everything else that reaches this port.
  MICE::writeOnce("\n", 1);
  LOGF(boot, "fw %s", FW_VERSION);

  identity.begin();
  cfgstore.begin();
  users.begin();   // login accounts for the Setup page (default manny/12345678)
  sdstore.begin(); // optional: everything below also works without a card

  module = ModuleFactory::create(identity.type(), &sdstore);

  // settings precedence: defaults < /data/module.yaml (if card) < CFG in NVS
  {
    JsonDocument doc;
    if (sdstore.loadYaml("/data/module.yaml", doc)) {
      module->applySettings(doc.as<JsonVariant>());
      LOGF(boot, "applied /data/module.yaml");
    }
  }
  {
    JsonDocument doc;
    if (cfgstore.applyTo(doc)) {
      module->applySettings(doc.as<JsonVariant>());
      LOGF(boot, "applied CFG overrides from NVS");
    }
  }

  sequence.begin(&sdstore, &router);
  router.begin(&identity, module, &sdstore, &sequence, &cfgstore);
  module->begin();
  rs485.begin(&identity, &router);
  portal.begin(&identity, &router, &sdstore, &rs485);
  MeshLink::begin(&identity, &router);
  MeshLink::onReply([](const String& line) { emitLine(line); portal.pushConsole(line); });

  // modules may put frames on the bus themselves (nong "link" mode
  // broadcasts POSE to follower boards so multiple ESP32s move in sync)
  module->busSend = [](const String& line) { rs485.send(line); };
  router.beforeReboot = [] { rs485.drain(2000); };

  // replies from other modules on the bus surface on USB and the web console,
  // so a PC connected to just this module can master the whole RS485 fleet
  rs485.onBusLine([](const String& line) {
    emitLine(line);
    portal.pushConsole(line);
  });

  LOGF(boot, "id=%u name=\"%s\" type=%s",
       (unsigned)identity.id(), identity.name().c_str(), identity.type().c_str());
  // The boot survived the radio starting, which is the only thing a
  // marginal supply ever fails at. See BrownoutGuard::markBooted.
  brownout.markBooted();
  LOGF(boot, "ready — commands on USB serial, RS485 (#<id> CMD) and "
       "http://%s.local/", identity.hostname().c_str());
}

// A forgotten password. Handled HERE and not in CommandRouter, so only a person
// with a USB cable in this board can order it: WiFi, RS485 and mesh all go
// through the router, which does not know the word.
static String factoryLogin() {
  users.factoryReset();
  identity.setApPass("");
  portal.wifiCommand(identity.wifiMode());
  LOGF(boot, "factory login restored over USB; change the password now");
  return "OK factory login: admin, super_admin and the board's WiFi are back to the factory passwords - change them now";
}

void loop() {
  perf::passBegin();
  rs485.loop();
  perf::part("rs485");
  router.loop();   // module motion/rgb/audio + sequences + deferred reboot
  perf::part("module");
  portal.loop();
  perf::part("web");
  MeshLink::loop();
  perf::part("mesh");

  // USB serial accepts the same command lines (handy for bring-up).
  // Lines starting with '#' are bridged onto the RS485 bus (address any
  // module through this one: "#3 GOTO 2", "#* PING").
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      serialBuf.trim();
      if (serialBuf.length()) {
#ifdef MICE_SIM
        String simReply;
        if (MICEsim::handle(serialBuf, simReply)) {   // QEMU test hooks (src/sim)
          emitLine(simReply);
          serialBuf = "";
          continue;
        }
#endif
        emitLine(serialBuf.equalsIgnoreCase("FACTORY LOGIN") ? factoryLogin()
                 : serialBuf[0] == '#' ? rs485.bridge(serialBuf, &router)
                                       : router.handle(serialBuf));
      }
      serialBuf = "";
    } else if (c != '\r') {
      // Bound it. Without this a host that sends bytes and never a
      // terminator — a wrong baud rate, a half-open terminal, a cable
      // picking up noise — grows this String until the heap is gone and
      // the board dies with no message. The RS485 reader has had this
      // guard for a long time (RS485Bus.cpp:25); the USB reader beside it
      // never got one. 250 ate FILES listings too - same fix, same day.
      if (serialBuf.length() > 2048) serialBuf = "";  // missed terminator
      serialBuf += c;
    }
  }

  // Let the other tasks actually run.
  //
  // This loop takes the router mutex on every pass (router.loop() drives the
  // module and the sequence player under it) and then immediately comes back
  // for more. The web server runs in its own task and needs that same mutex to
  // answer a command — so it spent most of its time queued behind a loop that
  // was doing nothing. Measured on the bench: a POSE over WiFi took ~90 ms
  // while an ICMP ping to the same board took 17 ms; the missing 70 ms was
  // this.
  //
  // delay(1) yields to the scheduler for one tick. Nothing here needs to spin
  // faster: the servos are written at their frame rate (50 Hz by default) from
  // a millis() clock, not once per pass.
  perf::part("usb");
  perf::passEnd();
  delay(1);
}
