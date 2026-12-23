#include "core/WebPortal.h"
#include "core/BrownoutGuard.h"
#include "core/Log.h"
#include "core/UserStore.h"
// COMMAND_DOCS: what each command is allowed to do, generated from
// config/commands.json. The gate below reads it instead of keeping its own list.
#include "core/CommandHelp.h"
#include "core/CommandRouter.h"
#include "core/Identity.h"
#include "core/RS485Bus.h"
#include "modules/Module.h"
#include "core/SDStore.h"
#include "core/Util.h"
#include "core/WifiLink.h"
#include "core/WifiList.h"
#include "core/SequencePlayer.h"
#include "core/BuildTypes.h"
#include "core/AudioStream.h"
#include "core/SecureTalk.h"
#if MICE_HAS_CAM
#include "modules/cam/CamModule.h"
#endif
#include <Update.h>

#if MICE_HAS_CAM
// The running module, but only when it really is the camera.
//
// `static_cast` asks no questions: on a board whose stored type is not "cam"
// the module is a BlankModule, and casting it to CamModule* produced a
// non-null pointer into an object far too small — which take() then read and
// wrote past. Comparing the type the module reports is the check that cast
// cannot do for itself.
CamModule* WebPortal::camModule() {
    Module* m = router_ ? router_->module() : nullptr;
    if (!m || String(m->type()) != "cam") return nullptr;
    return static_cast<CamModule*>(m);
}
#endif
// The page for THIS build's module type, generated from the master
// src/web/WebUI.h by tools/gen_tables.py into $BUILD_DIR/generated/.
#include "web/ModuleUI.h"
// The shared design system, generated from shared/web/mice.css into the same
// folder. Served at /mice.css, which is exactly the URL the hub serves it on,
// so the page links one stylesheet whether it is reached over WiFi or USB.
#include "web/MiceCss.h"
#include "web/MiceJs.h"
#include "web/CastJs.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <ESPmDNS.h>
#include <SD.h>
#include <config.h>
#include <memory>

WebPortal* WebPortal::self_ = nullptr;

void WebPortal::begin(Identity* id, CommandRouter* router, SDStore* sd, RS485Bus* rs485) {
    self_ = this;
    id_ = id;
    router_ = router;
    sd_ = sd;
    rs485_ = rs485;
    wifiModeCfg_ = id_->wifiMode();
    appliedHost_ = id_->hostname();

    // log why every disconnect happens — makes "wrong password" vs
    // "network invisible (5GHz-only hotspot)" obvious on the serial monitor
    WiFi.onEvent([](WiFiEvent_t, WiFiEventInfo_t info) {
        uint8_t r = info.wifi_sta_disconnected.reason;
        const char* hint = "";
        if (r == 201) hint = " (AP not found: wrong SSID, or 5GHz-only network — ESP32 is 2.4GHz only)";
        else if (r == 202 || r == 15) hint = " (auth failed: wrong password, or WPA3-only network)";
        LOGF(wifi, "disconnected, reason=%u%s", r, hint);
    }, WiFiEvent_t::ARDUINO_EVENT_WIFI_STA_DISCONNECTED);

    WiFi.persistent(false);
    // NO MODEM SLEEP.
    //
    // The ESP32 defaults to WIFI_PS_MIN_MODEM as a station: the radio dozes
    // between beacons and only wakes on the access point's DTIM, so a request
    // that arrives just after a beacon waits for the next one. Measured on the
    // bench before this line existed: a POSE over WiFi took a flat ~90 ms
    // median while the same command over USB took 25 ms — and dragging a
    // slider at 10 updates a second felt like exactly that.
    //
    // It costs power, which for a module bolted to a set and mains-powered is
    // the cheaper side of the trade. A battery-powered module type would want
    // this back.
    WiFi.setSleep(false);
    // A BOARD THAT CANNOT SURVIVE ITS OWN RADIO STARTING comes up without it.
    // Only at BOOT, and only after repeated brownout resets - see
    // core/BrownoutGuard.h. An explicit WIFI ON still turns the radio on,
    // because refusing the operator's own command would make the board feel
    // broken rather than careful.
    applyMode(brownout.tripped() ? String("off") : wifiModeCfg_);
    if (brownout.tripped()) LOGF(wifi, "%s", brownout.why().c_str());
}

// Bring the radio to `mode` immediately. Called at boot and again by every
// WIFI / SET WIFI command, so there is exactly ONE piece of code that decides
// what the radio does — boot and a live change cannot drift apart.
// Saved home networks: slot 0 is the one SET WIFI wrote (or the compiled
// factory one), slots 1-2 are SET WIFI2/3. See WifiList.h.
bool WebPortal::savedNets(bool present[3]) const {
    present[0] = id_->wifiSsid().length() || String(WIFI_SSID).length();
    present[1] = id_->wifiSsidN(1).length();
    present[2] = id_->wifiSsidN(2).length();
    return present[0] || present[1] || present[2];
}

bool WebPortal::selectNet(int n) {
    if (n == 0) {
        homeSsid_ = id_->wifiSsid().length() ? id_->wifiSsid() : String(WIFI_SSID);
        homePass_ = id_->wifiSsid().length() ? id_->wifiPass() : String(WIFI_PASS);
    } else {
        homeSsid_ = id_->wifiSsidN(n);
        homePass_ = id_->wifiPassN(n);
    }
    if (n != 0 && !homeSsid_.length()) return false;
    netIdx_ = n;
    staSsid_ = homeSsid_;
    staPass_ = homePass_;
    onRelay_ = false;
    relayName_ = "";
    return true;
}

void WebPortal::applyMode(const String& mode) {
    wifiModeCfg_ = mode;
    // the setup network is ALWAYS what gets tried: credentials entered on the
    // module win over the ones compiled into config.h, which are only a
    // factory fallback for a board nobody has set up yet.
    selectNet(0);                  // any mode change goes back to the show
    homeSsid_ = staSsid_;          // network (slot 0); relaying is decided from there
    onRelay_ = false;              // (selectNet does it too; kept visible: a stale relay must not survive a mode change)
    relayName_ = "";

    if (mode == "off") { radioOff(); return; }

    // ORDER MATTERS: the radio first, the website second. AsyncWebServer::begin
    // binds a TCP socket, and lwip has no mailbox until an interface exists —
    // calling it first panics the chip with
    //   assert failed: tcpip_api_call ... (Invalid mbox)
    // in a boot loop. Found by flashing it.
    if (mode == "ap") {
        WiFi.mode(WIFI_AP);
        raiseAp();
        ensureServer();
        startAp();
        return;
    }

    // "on" — BOTH at once, for two different reasons that want the same thing:
    //   fallback: the show network may not be up yet, and the module's own AP
    //             is how you reach it to fix that;
    //   sharing:  a module parked out of router range can join THIS module's
    //             AP and still be reached from the hub.
    // The ESP32 does AP+STA on one radio natively. The AP starts on channel 1
    // and follows the STA to its channel once connected — an AP client is
    // dropped for a moment at that point, which is why the hub retries.
    WiFi.mode(WIFI_AP_STA);
    raiseAp();
    ensureServer();
    beginSta();
}

void WebPortal::radioOff() {
    WiFi.softAPdisconnect(true);
    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
    apMode_ = false;
    wstate_ = W_IDLE;
    LOGF(wifi, "disabled — USB/RS485 only (WIFI ON to re-enable)");
}

void WebPortal::ensureServer() {
    if (serverStarted_) return;
    setupRoutes();
    server_.begin();
    serverStarted_ = true;
}

// Put our AP on air. No mode change and no state change — applyMode() owns
// both, so this can be called from either branch.
void WebPortal::raiseAp() {
    String apName = appliedHost_.length() > 30 ? appliedHost_.substring(0, 30) : appliedHost_;
    WiFi.setHostname(appliedHost_.c_str());
    // The password comes from the GROUP, so every module in one installation
    // shares it automatically and modules from anywhere else cannot get in.
    String apPass = id_->apPassword();
    WiFi.softAP(apName.c_str(), apPass.c_str());
    LOGF(wifi, "AP \"%s\" pass \"%s\" group \"%s\" ip=%s",
         apName.c_str(), apPass.c_str(),
         id_->group().length() ? id_->group().c_str() : "(none)",
         WiFi.softAPIP().toString().c_str());
}

// While a module relays it takes its hotspot off the scan: its station side is
// on a neighbour's 192.168.4.1/24 and a third module joining it could not be
// routed. Shown again on RETURN. Re-calling softAP restarts the hotspot.
void WebPortal::hideAp(bool hidden) {
    String apName = appliedHost_.length() > 30 ? appliedHost_.substring(0, 30) : appliedHost_;
    WiFi.softAP(apName.c_str(), id_->apPassword().c_str(), 1, hidden ? 1 : 0);
}

void WebPortal::beginSta() {
    // core 2.x: the hostname must be stored BEFORE the STA interface is
    // created — the core applies it on the STA_START event, ahead of the
    // DHCP request. Set any later and the router sees "esp32-XXXXXX".
    WiFi.setHostname(appliedHost_.c_str());
    WiFi.config(IPAddress(0, 0, 0, 0), IPAddress(0, 0, 0, 0), IPAddress(0, 0, 0, 0)); // re-arm DHCP
    WiFi.begin(staSsid_.c_str(), staPass_.length() ? staPass_.c_str() : nullptr); // nullptr = open network
    wstate_ = W_CONNECTING;
    wstateAt_ = millis();
    LOGF(wifi, "connecting to \"%s\" as \"%s\" in the background — "
         "USB/RS485 already live", staSsid_.c_str(), appliedHost_.c_str());
}

// Fall back to being reachable over our own AP only. The AP itself is already
// on air (raiseAp at mode time); this is the STATE change that says clients
// should use 192.168.4.1, plus the retry clock.
void WebPortal::startAp() {
    apMode_ = true;
    wstate_ = W_AP;
    wstateAt_ = millis();
    lastStaRetry_ = millis();
    networkUp();
}

// SET WIFI <ssid> <pass> — store and JOIN NOW. Without this the only way to
// correct a typo'd SSID was a power cycle.
void WebPortal::applyCreds(const String& ssid, const String& pass) {
    id_->setWifi(ssid, pass);
    id_->setWifiMode("on");
    applyMode("on");
}


// Scan finished: pick the link we should be on.
//
// A neighbour is identified by its AP SSID being the NAME of a module we know
// (every module's hotspot is named after the module, and peers_ is how we
// learned those names). A board that has never seen another module therefore
// has nothing to lean on — which is correct: there is nothing to prove is a
// module rather than someone's phone.
void WebPortal::checkLink(int n) {
    int mainRssi = 0;
    wifilink::PeerPick pick;
    // the router's channel first: it says which hotspots are online (WifiLink.h)
    for (int i = 0; i < n; i++)
        if (WiFi.SSID(i) == homeSsid_) { routerCh_ = WiFi.channel(i); break; }
    const bool nameRule = id_->relayRule() == "name";
    for (int i = 0; i < n; i++) {
        String ssid = WiFi.SSID(i);
        int rssi = WiFi.RSSI(i);
        if (ssid == homeSsid_) {
            if (!mainRssi || rssi > mainRssi) mainRssi = rssi;
            continue;
        }
        if (ssid == appliedHost_) continue;       // our own AP
        if (!ssid.length()) continue;

        // one-way joins only: a name that sorts before ours could be the very
        // board leaning on our hotspot (A13-7, wifilink::mayJoin)
        // (or, by default, only a hotspot that is itself online: wifilink::mayJoinRule)
        if (nameRule) {
            if (!wifilink::mayJoin(WiFi.softAPSSID().c_str(), ssid.c_str())) continue;
        } else if (!wifilink::mayJoinRule(false, WiFi.softAPSSID().c_str(), ssid.c_str(),
                                          WiFi.channel(i), routerCh_)) {
            continue;
        }

        PeerDiscovery::Peer p;
        bool known = peers_.find(ssid, p);

        // A module we have met is always a candidate. One we have NOT met is
        // a candidate too, but only when this module belongs to a group —
        // because then the access-point password is derived from the group,
        // so the only network we can actually get into is a group-mate's.
        // That is what makes hunting for a neighbour safe: another company's
        // modules in the same room will simply refuse us, and ours refuse
        // them. Ungrouped boards never hunt; they would be using the shared
        // fallback password, which proves nothing about who owns the module.
        //
        // Without this, a cold start with no venue WiFi left every module
        // sitting on its own access point unable to find any of the others:
        // a neighbour was only recognised by a name we had already seen, and
        // a module that just booted has seen nobody.
        if (!known) {
            if (!id_->group().length()) continue;
            if (ssid == homeSsid_) continue;
            if (triedAp_ == ssid) continue;   // did not work last time; rotate
        }
        pick.feed(known, rssi, ssid.c_str());
    }

    // A KNOWN module beats every guess — the old inline tie-break was
    // order-dependent and let a stronger unknown win depending on scan order.
    int bestRssi = 0;
    bool bestKnown = false;
    const char* bestNameC = pick.best(bestRssi, bestKnown);
    String bestName(bestNameC ? bestNameC : "");

    wifilink::Action act = wifilink::decide(onRelay_, mainRssi, bestRssi);
    // A module another one leans on never leaves for a relay of its own: hiding
    // its hotspot would kick that module (online rule; model: flips 0.55 -> lower)
    if (act == wifilink::RELAY && !nameRule && WiFi.softAPgetStationNum() > 0) act = wifilink::STAY;
    switch (act) {
        case wifilink::RELAY:
            LOGF(wifi, "\"%s\" is weak (%d dBm) — going through \"%s\" (%d dBm)",
                 homeSsid_.c_str(), mainRssi, bestName.c_str(), bestRssi);
            staSsid_ = bestName;
            // a password the hub handed over for THAT module first (its owner
            // may have changed it), else our own - a group-mate's default
            staPass_ = id_->peerPass(bestName);
            if (!staPass_.length()) staPass_ = id_->apPassword();
            onRelay_ = true;
            relayName_ = bestName;
            if (!nameRule) hideAp(true);   // nobody may lean on a relay
            // remember an UNKNOWN one we are about to try, so that if it does
            // not let us in we move on to a different candidate next time
            triedAp_ = bestKnown ? String("") : bestName;
            beginSta();
            break;
        case wifilink::RETURN:
            LOGF(wifi, "\"%s\" is strong again (%d dBm) — leaving \"%s\"",
                 homeSsid_.c_str(), mainRssi, relayName_.c_str());
            staSsid_ = homeSsid_;
            staPass_ = homePass_;
            onRelay_ = false;
            relayName_ = "";
            if (!nameRule) hideAp(false);
            beginSta();
            break;
        default:
            // scanning stopped the connect attempt; put it back
            if (WiFi.status() != WL_CONNECTED)
                WiFi.begin(staSsid_.c_str(), staPass_.length() ? staPass_.c_str() : nullptr);
            break;
    }
}

String WebPortal::peersJson() {
    // peers_.begin() runs only once the network is up. With WiFi off, PEERS read a
    // null identity and the board panicked (LoadProhibited) - found on QEMU 2026-11-22.
    if (!peersStarted_) return "[]";
    String selfIp = apMode_ ? WiFi.softAPIP().toString() : WiFi.localIP().toString();
    return peers_.peersJson(selfIp);   // caller already holds the router mutex
}

// Run one command on ANOTHER module and hand back its reply.
//
// This is the last step of "a module is always reachable". A board parked out
// of router range joins a nearby module's AP (see applyMode) — but then the
// PC cannot see it, because it is on the other module's private subnet. So
// the module it joined forwards for it:
//
//     PC --USB--> lift  --its own AP-->  nong
//     REACH nong POSE 90 90 ...      -> "OK POSE"
//
// It is deliberately the SAME shape as the RS485 bridge (`#3 GOTO 2`): one
// command in, one reply line out, so nothing upstream has to learn a new
// protocol — the hub's dev= routing and the module website's console both
// work unchanged.
//
// It BLOCKS for up to REACH_TIMEOUT_MS, which is why it refuses while the
// module is moving: this loop also interpolates the servos, and a joint that
// stops mid-move is worse than a command that says "busy". Reaching through
// is for finding and configuring a module, not for driving one in a show —
// in a show you address it directly, or over RS485.
//
String WebPortal::reach(const String& target, const String& command) {
    if (wifiModeCfg_ == "off") return "ERR wifi is off (WIFI ON first)";
    if (wstate_ != W_ONLINE && wstate_ != W_AP) return "ERR no network yet";
    if (router_->module() && router_->module()->busy())
        return "ERR busy — the module is moving (reaching through would stall it)";

    PeerDiscovery::Peer p;
    if (!peers_.find(target, p))
        return "ERR no module \"" + target + "\" — try its ip, or PEERS to list them";

    String url = "http://" + p.ip + "/api/cmd?c=";
    for (unsigned i = 0; i < command.length(); i++) {   // percent-encode
        char c = command[i];
        if (isalnum(c) || c == '-' || c == '_' || c == '.' || c == '~') url += c;
        else if (c == ' ') url += '+';
        else {
            char buf[4];
            snprintf(buf, sizeof(buf), "%%%02X", (uint8_t)c);
            url += buf;
        }
    }

    // Retry, because a single attempt is not reliable and the reason is
    // structural: a module in AP_STA has ONE radio serving both the show
    // network and its own AP, so it time-slices and drops the odd packet.
    // Measured on the bench over a phone hotspot — one attempt at 800 ms
    // scored 1 of 6, while the far module answered the PC 6 of 6 the whole
    // time, so the far module was never the problem. Over a direct module AP
    // (one hop, no sharing) one attempt was already 7 of 7.
    //
    // The budget stays bounded and the busy() guard above still means this
    // can never happen while a joint is moving.
    int code = 0;
    String body;
    for (int attempt = 0; attempt < REACH_TRIES && code <= 0; attempt++) {
        HTTPClient http;
        http.setConnectTimeout(REACH_TIMEOUT_MS);
        http.setTimeout(REACH_TIMEOUT_MS);
        http.setReuse(false);   // a fresh connection each time; never a half-open one
        if (!http.begin(url)) return "ERR cannot reach " + p.ip;
        code = http.GET();
        if (code > 0) body = http.getString();
        http.end();
        // no pause between attempts: the failed one already spent its own
        // timeout, and a delay() here would be exactly the kind of blocking
        // wait the radio path is not allowed to contain
    }
    if (code <= 0) return "ERR " + p.name + " did not answer (" + p.ip + ")";
    body.trim();
    // never let a multi-line body break "one command, one reply line"
    int nl = body.indexOf('\n');
    if (nl >= 0) body = body.substring(0, nl);
    return body.length() ? body : ("ERR " + p.name + " sent an empty reply");
}

// One command, one line back. Never blocks: SCAN is asynchronous and the
// answer is collected in loop().
String WebPortal::wifiCommand(const String& arg) {
    String a = arg;
    a.trim();
    a.toUpperCase();

    // SAY WHY THE RADIO IS OFF, on the one command somebody types when they
    // notice it is. The boot log carries this too, but a board that has been
    // resetting for ten minutes has scrolled its boot log away — and "wifi is
    // off" with no reason reads as a setting somebody changed, which sends the
    // next half hour into the wrong place entirely.
    if (a.length() == 0 && brownout.tripped()) {
        return "WIFI off — " + brownout.why();
    }

    if (a == "ON" || a == "OFF" || a == "AP") {
        String m = a;
        m.toLowerCase();
        id_->setWifiMode(m);
        applyMode(m);
        return "OK wifi " + m + " — applied now, no reboot";
    }
    // Forget the credentials typed into this board and go back to the network
    // compiled into config.h. Without this a board could only ever be moved
    // from one network to ANOTHER named one — there was no way home. That
    // matters when a module has been pointed at a neighbouring module's
    // hotspot for a bench test and now has to rejoin the real show network.
    if (a == "CLEAR") {
        id_->setWifi("", "");
        id_->clearWifiBackups();
        applyMode("on");
        return "OK forgot the stored network, now using \"" + staSsid_ +
               "\" from the firmware";
    }
    if (a == "RETRY") {
        if (wifiModeCfg_ == "off") return "ERR wifi is off (WIFI ON first)";
        applyMode("on");
        return "OK retrying \"" + staSsid_ + "\" now";
    }
    if (a == "SCAN") {
        if (wifiModeCfg_ == "off") return "ERR wifi is off (WIFI ON first)";
        if (scanState_) return "OK scanning — ask again in a moment";
        if (scanText_.length()) { String r = scanText_; scanText_ = ""; return r; }
        if (wstate_ == W_DIAGNOSING) return "OK a scan is already running — ask again in a moment";
        // A connect attempt in flight makes esp_wifi_scan_start refuse
        // (ESP_ERR_WIFI_STATE), and in "on" mode the STA retries constantly —
        // so the scan failed EVERY time until the attempt is stopped first.
        // Found on the bench: "ERR scan failed", over and over. The
        // credentials are kept, and loop() re-joins once the scan lands.
        WiFi.scanDelete();
        // Only stand the radio down when it is CONNECTING. A connect in
        // flight makes esp_wifi_scan_start refuse — but a connection that is
        // already up does not, and disconnecting an established link to scan
        // it actively breaks the scan:
        //
        //   OK scanning - ask again in a moment
        //   [wifi] disconnected, reason=8        <- our own disconnect
        //   [wifi] connecting to "SIRILUK#CD"    <- re-join, killing the scan
        //
        // WiFi.disconnect() is asynchronous, so its event lands AFTER the
        // scan has started and aborts it. Every scan then came back
        // "ERR scan failed" while the module sat happily on the network it
        // could not see. Read off the board's own log.
        if (WiFi.status() != WL_CONNECTED) {
            WiFi.setAutoReconnect(false);   // or the core re-connects and blocks the scan
            WiFi.disconnect(false, false);
        }
        if (WiFi.scanNetworks(true) == WIFI_SCAN_FAILED) {  // async: never stall the servo loop
            WiFi.setAutoReconnect(true);
            return "ERR could not start a scan";
        }
        scanState_ = 1;
        scanAt_ = millis();
        return "OK scanning — ask again in a moment";
    }
    if (a.length()) return "ERR usage: WIFI [ON|OFF|AP|RETRY|SCAN|CLEAR]";

    // no argument: where are we?
    String s = "WIFI mode=" + wifiModeCfg_;
    s += " state=";
    switch (wstate_) {
        case W_CONNECTING: s += "connecting"; break;
        case W_DIAGNOSING: s += "scanning"; break;
        case W_ONLINE:     s += "online"; break;
        case W_AP:         s += "ap-only"; break;
        default:           s += "idle"; break;
    }
    s += " ssid=\"" + staSsid_ + "\" net=" + String(netIdx_ + 1);
    if (onRelay_) s += " via=\"" + relayName_ + "\"";   // leaning on a neighbour
    if (wstate_ == W_ONLINE) {
        s += " ip=" + WiFi.localIP().toString() + " rssi=" + String(WiFi.RSSI());
    }
    if (wifiModeCfg_ != "off") {
        s += " ap=\"" + WiFi.softAPSSID() + "\" apip=" + WiFi.softAPIP().toString() +
             " apclients=" + String(WiFi.softAPgetStationNum());
    }
    return s;
}

void WebPortal::networkUp() {
    MDNS.end();
    if (MDNS.begin(appliedHost_.c_str())) {
        MDNS.addService("http", "tcp", 80);
        if (!peersStarted_) {
            peers_.begin(id_);
            peersStarted_ = true;
        } else {
            peers_.announce();
        }
        LOGF(wifi, "mdns http://%s.local/", appliedHost_.c_str());
    }
}

// Async scan after a failed connect: says whether the SSID is visible at all
// on 2.4GHz and what auth it uses. Answers "why won't it join?" directly.
void WebPortal::startDiagnostic() {
    LOGF(wifi, "could not join \"%s\" — scanning...", staSsid_.c_str());
    WiFi.scanNetworks(true); // async, result polled in loop()
    wstate_ = W_DIAGNOSING;
    wstateAt_ = millis();
}

void WebPortal::finishDiagnostic(int n) {
    bool seen = false;
    for (int i = 0; i < n; i++) {
        if (WiFi.SSID(i) == staSsid_) {
            seen = true;
            LOGF(wifi, "\"%s\" IS visible (ch%d, %ddBm, enc=%d) -> check the password"
                 " / disable WPA3-only on the router",
                 staSsid_.c_str(), WiFi.channel(i), WiFi.RSSI(i), (int)WiFi.encryptionType(i));
        }
    }
    if (!seen) {
        LOGF(wifi, "\"%s\" NOT visible on 2.4GHz. If it's a phone/laptop hotspot,"
                 " switch it to 2.4GHz (iPhone: Maximize Compatibility)", staSsid_.c_str());
        if (n > 0) {
            // Built into ONE string and logged ONCE. This used to be a
            // printf, then a printf per network, then a println: twelve
            // writes for one line, any of which another task could split.
            String seen;
            for (int i = 0; i < n && i < 10; i++) seen += " \"" + WiFi.SSID(i) + "\"";
            LOGF(wifi, "networks I can see:%s", seen.c_str());
        }
    }
    WiFi.scanDelete();
}

// Re-apply the module name everywhere it is visible on the network: DHCP
// hostname (what the router's client list shows), mDNS <name>.local, the
// fleet-discovery TXT records, and the AP's SSID. Called from loop()
// whenever SET NAME changed the identity.
void WebPortal::applyHostname(const String& host) {
    appliedHost_ = host;
    LOGF(wifi, "name changed, applying hostname \"%s\"", host.c_str());
    if (wstate_ == W_AP) {
        raiseAp();      // rename the AP in place
        networkUp();
    } else {
        // A new hostname is only announced reliably when the STA interface is
        // recreated from scratch, exactly like at boot. The radio needs a
        // moment between powering down and back up — but this runs in the SAME
        // loop as the servo interpolation, so it must not be a delay(): a
        // blocked loop is a joint that stops mid-move. Power it down now and
        // let loop() bring it back on the next pass.
        WiFi.disconnect(true); // also powers the STA off
        staRestartAt_ = millis() + 150;
    }
}

void WebPortal::pushConsole(const String& line) {
    if (serverStarted_ && ws_.count()) ws_.textAll("> " + line);
}

// A hub told us who it is. Remembered with the time, so the board can offer a
// way back to it while that is still true - and stop when it is not.
void WebPortal::noteHub(AsyncWebServerRequest* req) {
    if (!req || !req->hasHeader("X-Mice-Hub")) return;
    String who = req->header("X-Mice-Hub");
    who.trim();
    // An address and nothing else. This ends up in an href on the board's own
    // page, so anything that is not host:port is dropped rather than escaped.
    for (unsigned i = 0; i < who.length(); i++) {
        char ch = who[i];
        bool ok = isalnum(ch) || ch == '.' || ch == ':' || ch == '-';
        if (!ok) return;
    }
    if (who.length() > 40) return;
    hub_ = who;
    hubAt_ = millis();
}

String WebPortal::lastHub() const {
    if (!hub_.length()) return "";
    if (millis() - hubAt_ > HUB_TTL_MS) return "";   // it has gone quiet
    return hub_;
}

String WebPortal::statusJson() {
    // buildStatus includes the wifi section, so INFO over USB/RS485 and
    // /api/status over HTTP return identical JSON
    JsonDocument doc;
    router_->buildStatus(doc);
    // Which hub last spoke to this board, if one still is. Only here, not in
    // buildStatus: it is a fact about this HTTP server's callers, and INFO
    // over a cable is answered by a board that has no callers.
    String hub = lastHub();
    if (hub.length()) doc["hub"] = hub;
    String out;
    serializeJson(doc, out);
    return out;
}

// ---------------------------------------------------------------- login
// A session is a random token in a cookie, kept in RAM. Nothing is written to
// flash: the password already lives in UserStore, and a token that survived a
// reboot would outlive the person holding the board.
//
// Idle timeout is long enough for a show and short enough that a phone left on
// a bench does not stay logged in overnight.
static const uint32_t SESSION_IDLE_MS = 12UL * 60 * 60 * 1000;

String WebPortal::cookieToken(AsyncWebServerRequest* req) {
    if (!req->hasHeader("Cookie")) return "";
    String all = req->header("Cookie");
    int at = all.indexOf("mice_board=");
    if (at < 0) return "";
    int end = all.indexOf(';', at);
    return all.substring(at + 11, end < 0 ? all.length() : end);
}

bool WebPortal::allowed(AsyncWebServerRequest* req) {
    const String tok = cookieToken(req);
    if (tok.length() < 8) return false;
    const uint32_t now = millis();
    for (int i = 0; i < SESSIONS; i++) {
        if (!sessions_[i].token[0]) continue;
        if (now - sessions_[i].seen > SESSION_IDLE_MS) { sessions_[i].token[0] = 0; continue; }
        if (tok == sessions_[i].token) { sessions_[i].seen = now; return true; }
    }
    return false;
}

// What a command is allowed to do is DECLARED, not listed here. See
// config/commands.json: query reports only, safety must never be refused.
// A command this build does not know needs a session — fail closed, so a new
// command is protected the moment it exists and before anyone remembers to
// think about it.
bool WebPortal::allowedCommand(AsyncWebServerRequest* req, const String& cmd) {
    String verb = cmd;
    verb.trim();
    int sp = verb.indexOf(' ');
    if (sp > 0) verb = verb.substring(0, sp);
    verb.trim();
    for (int i = 0; i < COMMAND_DOC_COUNT; i++) {
        if (!verb.equalsIgnoreCase(COMMAND_DOCS[i].name)) continue;
        if (COMMAND_DOCS[i].query || COMMAND_DOCS[i].safety) return true;
        break;
    }
    return allowed(req);
}

String WebPortal::newSession(const String& user) {
    char tok[25];
    for (int i = 0; i < 24; i++) {
        const char* pool = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
        tok[i] = pool[esp_random() % 62];
    }
    tok[24] = 0;
    // Reuse the oldest slot rather than refusing: being unable to log in on a
    // fifth device is a worse failure than forgetting the first one.
    int slot = 0;
    for (int i = 1; i < SESSIONS; i++)
        if (sessions_[i].seen < sessions_[slot].seen) slot = i;
    memcpy(sessions_[slot].token, tok, sizeof(tok));
    memset(sessions_[slot].user, 0, sizeof(sessions_[slot].user));
    strncpy(sessions_[slot].user, user.c_str(), sizeof(sessions_[slot].user) - 1);
    sessions_[slot].seen = millis();
    return String(tok);
}

String WebPortal::sessionUser(AsyncWebServerRequest* req) {
    const String tok = cookieToken(req);
    if (tok.length() < 8) return "";
    const uint32_t now = millis();
    for (int i = 0; i < SESSIONS; i++) {
        if (!sessions_[i].token[0]) continue;
        if (now - sessions_[i].seen > SESSION_IDLE_MS) { sessions_[i].token[0] = 0; continue; }
        if (tok == sessions_[i].token) { return String(sessions_[i].user); }
    }
    return "";
}

void WebPortal::endSession(AsyncWebServerRequest* req) {
    const String tok = cookieToken(req);
    for (int i = 0; i < SESSIONS; i++)
        if (tok == sessions_[i].token) sessions_[i].token[0] = 0;
}

void WebPortal::setupRoutes() {
    ws_.onEvent([this](AsyncWebSocket*, AsyncWebSocketClient* client, AwsEventType type,
                       void* arg, uint8_t* data, size_t len) {
        if (type == WS_EVT_CONNECT) {
            client->text(statusJson());
        } else if (type == WS_EVT_DATA) {
            // PUSH ONLY. No page and no hub ever sends on this socket - status
            // goes out, nothing comes in. The HTTP gate cannot be applied here
            // (the handshake cookie is not reachable from this event), so a
            // frame that arrives is by definition not ours to run: before
            // 2026-08-25 any WiFi neighbour could open the socket and drive
            // the board (A22-1 panel).
            (void)arg;
            (void)data;
            (void)len;
        }
    });
    server_.addHandler(&ws_);

    // /ws/audio - text "START <rate>" opens the speaker, binary frames are
    // 16-bit little-endian mono PCM at that rate, closing the socket is STOP.
    // The gate sits on the HANDSHAKE (the filter sees the request and its
    // cookie), the same rule as STREAM ON: making the robot talk needs a
    // login, and an unknown socket never reaches the speaker.
    wsAudio_.setFilter([this](AsyncWebServerRequest* req) {
        return allowedCommand(req, "STREAM ON");
    });
    wsAudio_.onEvent([this](AsyncWebSocket*, AsyncWebSocketClient* client, AwsEventType type,
                            void* arg, uint8_t* data, size_t len) {
        AudioStream* st = AudioStream::instance();
        if (type == WS_EVT_DISCONNECT) {
            if (client->id() == audioClient_ && st) st->wsClose();
            if (client->id() == audioClient_) audioClient_ = 0;
            return;
        }
        if (type != WS_EVT_DATA || !st) return;
        AwsFrameInfo* info = (AwsFrameInfo*)arg;
        if (info->opcode == WS_TEXT && info->index == 0 && info->final) {
            String t;
            for (size_t i = 0; i < len && i < 24; i++) t += (char)data[i];
            if (t.startsWith("START")) {
                audioClient_ = client->id();          // newest sender wins
                st->wsOpen((uint32_t)t.substring(5).toInt());
                client->text("OK");
            } else if (t.startsWith("STOP") && client->id() == audioClient_) {
                st->wsClose();
            }
            return;
        }
        // Binary, possibly split across several events by TCP: push takes
        // the bytes in order and carries a half sample over the seam.
        if (client->id() == audioClient_) st->push(data, len);
    });
    server_.addHandler(&wsAudio_);

    server_.on("/", HTTP_GET, [](AsyncWebServerRequest* req) {
        req->send_P(200, "text/html", WEB_UI_HTML);
    });

    // One stylesheet for every page in the product. Cached hard: it only
    // changes when the firmware is reflashed, and a phone on a busy venue
    // AP should not re-fetch it on every status refresh.
    server_.on("/mice.css", HTTP_GET, [](AsyncWebServerRequest* req) {
        AsyncWebServerResponse* res = req->beginResponse_P(200, "text/css", MICE_CSS);
        res->addHeader("Cache-Control", "max-age=86400");
        req->send(res);
    });

    server_.on("/mice.js", HTTP_GET, [](AsyncWebServerRequest* req) {
        // The shared script, from flash. Same file the hub serves, so a page
        // behaves the same whether it came over WiFi or through a cable.
        AsyncWebServerResponse* r =
            req->beginResponse_P(200, "text/javascript", MICE_JS);
        r->addHeader("Cache-Control", "max-age=86400");
        req->send(r);
    });

    // The sound engine (shared/web/cast.js) - same file the hub serves.
    server_.on("/cast.js", HTTP_GET, [](AsyncWebServerRequest* req) {
        AsyncWebServerResponse* r =
            req->beginResponse_P(200, "text/javascript", CAST_JS);
        r->addHeader("Cache-Control", "max-age=86400");
        req->send(r);
    });

    // ---- logging in --------------------------------------------------
    // The accounts already existed (UserStore, the USER command); until now
    // nothing on the HTTP side ever asked. The page had a login card that only
    // hid other cards.
    server_.on("/api/login", HTTP_POST, [this](AsyncWebServerRequest* req) {
        String user = req->hasParam("user", true) ? req->getParam("user", true)->value()
                    : (req->hasParam("user") ? req->getParam("user")->value() : "");
        String pass = req->hasParam("pass", true) ? req->getParam("pass", true)->value()
                    : (req->hasParam("pass") ? req->getParam("pass")->value() : "");
        if (!users.verify(user, pass)) {
            // Deliberately the same answer for a wrong name and a wrong
            // password: telling a stranger which half they got right is how
            // they learn a valid user name.
            req->send(401, "application/json", "{\"ok\":false,\"error\":\"wrong login\"}");
            LOGF(sys, "login refused for \"%s\"", user.c_str());
            return;
        }
        // mustChange: THIS account is still on the shipped password. A warning,
        // not a lock (user 2026-09-17): the default logins are re-added on every
        // boot, so "any account" would be true forever and Setup never opened.
        AsyncWebServerResponse* res = req->beginResponse(
            200, "application/json",
            String("{\"ok\":true,\"mustChange\":") +
            (pass == UserStore::shippedPassword() ? "true" : "false") +
            ",\"user\":\"" + user + "\",\"role\":\"" + users.role(user) + "\"}");
        res->addHeader("Set-Cookie",
                       "mice_board=" + newSession(user) + "; Path=/; HttpOnly; SameSite=Lax");
        req->send(res);
        LOGF(sys, "login ok for \"%s\"", user.c_str());
    });

    server_.on("/api/logout", HTTP_POST, [this](AsyncWebServerRequest* req) {
        endSession(req);
        AsyncWebServerResponse* res =
            req->beginResponse(200, "application/json", "{\"ok\":true}");
        res->addHeader("Set-Cookie", "mice_board=; Path=/; Max-Age=0; SameSite=Lax");
        req->send(res);
    });

    // Whether this browser may change anything. The page asks so it can grey
    // out what will be refused, instead of offering a button that fails.
    server_.on("/api/whoami", HTTP_GET, [this](AsyncWebServerRequest* req) {
        bool auth = allowed(req);
        String u = sessionUser(req);
        String r = auth ? users.role(u) : "";
        bool mc = auth ? users.mustChange(u) : users.firstPassword();
        req->send(200, "application/json",
                  String("{\"authed\":") + (auth ? "true" : "false") +
                  ",\"user\":\"" + u + "\"" +
                  ",\"role\":\"" + r + "\"" +
                  ",\"mustChange\":" + (mc ? "true" : "false") + "}");
    });

    server_.on("/api/status", HTTP_GET, [this](AsyncWebServerRequest* req) {
        noteHub(req);
        req->send(200, "application/json", statusJson());
    });

    server_.on("/api/peers", HTTP_GET, [this](AsyncWebServerRequest* req) {
        router_->lock(); // identity strings must not move while we copy them
        String out = peersJson();
        router_->unlock();
        req->send(200, "application/json", out);
    });

    server_.on("/api/cmd", HTTP_GET, [this](AsyncWebServerRequest* req) {
        if (!req->hasParam("c")) { req->send(400, "text/plain", "ERR missing c"); return; }
        String c = req->getParam("c")->value();
        c.trim();
        // Reading is free; changing something is not. Which is which comes
        // from commands.json, not from a list here.
        if (!allowedCommand(req, c)) {
            req->send(401, "text/plain", "ERR log in first");
            return;
        }
        // '#' lines bridge onto the RS485 bus: control other modules through
        // this one (their replies stream into the console via the WebSocket)
        if (c.startsWith("#") && rs485_) {
            req->send(200, "text/plain", rs485_->bridge(c, router_));
            return;
        }
        req->send(200, "text/plain", router_->handle(c));
    });

    // Replies from the bus (or from boards behind a bridge), newer than ?after=N.
    // A command sent with "#<id> ..." or "#>12>7 ..." answers "-> sent"; the real
    // reply arrives later, and this is how a client without a WebSocket reads it.
    server_.on("/api/busreplies", HTTP_GET, [this](AsyncWebServerRequest* req) {
        if (!allowedCommand(req, "INFO")) { req->send(401, "text/plain", "ERR log in first"); return; }
        uint32_t after = req->hasParam("after") ? (uint32_t)req->getParam("after")->value().toInt() : 0;
        uint32_t newest = 0;
        String body = rs485_ ? rs485_->repliesSince(after, newest) : String();
        AsyncWebServerResponse* r = req->beginResponse(200, "text/plain", body);
        r->addHeader("X-Newest", String(newest));
        req->send(r);
    });

    server_.on("/api/files", HTTP_GET, [this](AsyncWebServerRequest* req) {
        String dir = req->hasParam("dir") ? req->getParam("dir")->value() : "/data";
        if (!Util::safePath(dir)) { req->send(400, "text/plain", "ERR bad dir"); return; }
        // Paged: a folder of hundreds of files used to be walked in one go (O(n^2)
        // SD reads, SD lock held, nong #67 froze). offset/limit ask for the rest;
        // X-More: 1 and X-Next say the answer was cut and where to continue.
        dirlist::Limits lim;
        if (req->hasParam("offset")) lim.offset = (uint32_t)req->getParam("offset")->value().toInt();
        if (req->hasParam("limit")) {
            long n = req->getParam("limit")->value().toInt();
            if (n >= 1 && n <= 1000) lim.limit = (uint32_t)n;
        }
        String body;
        dirlist::Result res;
        if (!sd_->listPage(dir.c_str(), lim, body, res)) {
            AsyncWebServerResponse* busy = req->beginResponse(503, "text/plain", "ERR sd busy, retry");
            busy->addHeader("Retry-After", "1");
            req->send(busy);
            return;
        }
        AsyncWebServerResponse* r = req->beginResponse(200, "application/json", body);
        if (res.more) {
            r->addHeader("X-More", "1");
            r->addHeader("X-Next", String(res.next));
        }
        req->send(r);
    });

    server_.on("/api/delete", HTTP_GET, [this](AsyncWebServerRequest* req) {
        if (!allowed(req)) { req->send(401, "text/plain", "ERR log in first"); return; }
        if (!req->hasParam("path")) { req->send(400, "text/plain", "ERR missing path"); return; }
        String path = req->getParam("path")->value();
        if (!Util::safePath(path)) { req->send(400, "text/plain", "ERR bad path"); return; }
        req->send(200, "text/plain", sd_->remove(path.c_str()) ? "OK" : "ERR delete failed");
    });

    server_.on("/api/download", HTTP_GET, [this](AsyncWebServerRequest* req) {
        if (!req->hasParam("path")) { req->send(400, "text/plain", "ERR missing path"); return; }
        String path = req->getParam("path")->value();
        if (!Util::safePath(path)) { req->send(400, "text/plain", "ERR bad path"); return; }
        sd_->lock();
        bool exists = SD.exists(path);
        sd_->unlock();
        if (!exists) { req->send(404, "text/plain", "ERR not found"); return; }

        auto file = std::make_shared<File>();
        sd_->lock();
        *file = SD.open(path, FILE_READ);
        const size_t size = *file ? file->size() : 0;
        sd_->unlock();
        if (!*file) { req->send(500, "text/plain", "ERR open failed"); return; }

        // "Range: bytes=N-" or "bytes=N-M" lets a browser or a script continue
        // a download that stopped. Any other form gets the whole file.
        size_t from = 0, len = size;
        bool partial = false;
        if (req->hasHeader("Range")) {
            const String r = req->header("Range");
            const int dash = r.indexOf('-');
            if (r.startsWith("bytes=") && dash > 6 && r.indexOf(',') < 0) {
                from = strtoul(r.c_str() + 6, nullptr, 10);
                size_t last = size ? size - 1 : 0;
                if ((size_t)dash + 1 < r.length())
                    last = std::min<size_t>(last, strtoul(r.c_str() + dash + 1, nullptr, 10));
                if (from >= size || last < from) {
                    sd_->lock(); file->close(); sd_->unlock();
                    AsyncWebServerResponse* no = req->beginResponse(416, "text/plain", "ERR bad range");
                    no->addHeader("Content-Range", "bytes */" + String((unsigned)size));
                    req->send(no);
                    return;
                }
                len = last - from + 1;
                partial = true;
                sd_->lock(); file->seek(from); sd_->unlock();
            }
        }

        // if the client aborts mid-download, ~File() would otherwise touch the
        // SPI bus without the SD mutex (racing audio decode on the main loop)
        req->onDisconnect([this, file]() {
            sd_->lock();
            if (*file) file->close();
            sd_->unlock();
        });

        AsyncWebServerResponse* res;
        if (size == 0) {
            res = req->beginResponse(200, "application/octet-stream", "");
        } else {
            res = req->beginResponse(
                "application/octet-stream", len,
                [this, file, len](uint8_t* buf, size_t maxLen, size_t index) -> size_t {
                    sd_->lock();
                    size_t n = file->read(buf, std::min(maxLen, len - index));
                    if (index + n >= len) file->close();
                    sd_->unlock();
                    return n;
                });
        }
        if (partial) {
            res->setCode(206);
            res->addHeader("Content-Range", "bytes " + String((unsigned)from) + "-" +
                           String((unsigned)(from + len - 1)) + "/" + String((unsigned)size));
        }
        res->addHeader("Accept-Ranges", "bytes");
        String fname = path.substring(path.lastIndexOf('/') + 1);
        res->addHeader("Content-Disposition", "attachment; filename=\"" + fname + "\"");
        req->send(res);
    });

    // Upload that can continue. GET says how many bytes are already on the card;
    // POST sends the next piece as a raw body starting at exactly that byte. The
    // bytes wait in "<path>.resume" and replace <path> only when all have arrived,
    // so a dropped connection or a failed SD write costs one piece, not the file.
    server_.on("/api/resume", HTTP_GET, [this](AsyncWebServerRequest* req) {
        if (!allowed(req)) { req->send(401, "text/plain", "ERR log in first"); return; }
        String path = req->hasParam("path") ? req->getParam("path")->value() : "";
        if (!path.startsWith("/") || !Util::safePath(path)) { req->send(400, "text/plain", "ERR bad path"); return; }
        const String tmp = path + ".resume";
        size_t have = 0;
        sd_->lock();
        if (SD.exists(tmp)) { File f = SD.open(tmp); if (f) { have = f.size(); f.close(); } }
        sd_->unlock();
        req->send(200, "text/plain", "OK " + String((unsigned)have));
    });

    server_.on("/api/resume", HTTP_POST,
        [this](AsyncWebServerRequest* req) {
            if (!allowed(req)) { req->send(401, "text/plain", "ERR log in first"); return; }
            String path = req->hasParam("path") ? req->getParam("path")->value() : "";
            if (!path.startsWith("/") || !Util::safePath(path) ||
                !req->hasParam("offset") || !req->hasParam("total")) {
                req->send(400, "text/plain", "ERR usage: path, offset, total");
                return;
            }
            const size_t offset = strtoul(req->getParam("offset")->value().c_str(), nullptr, 10);
            const size_t total = strtoul(req->getParam("total")->value().c_str(), nullptr, 10);
            const String tmp = path + ".resume";
            size_t have = 0;
            bool done = false;
            sd_->lock();
            if (req->_tempFile) req->_tempFile.close();
            if (SD.exists(tmp)) { File f = SD.open(tmp); if (f) { have = f.size(); f.close(); } }
            // _tempObject is set by the body handler only when this piece was accepted
            const bool good = req->_tempObject && have == offset + req->contentLength();
            if (good && have == total) {
                sd_->changed();
                SD.remove(path);
                done = SD.rename(tmp, path);
            }
            sd_->unlock();
            if (!good)
                req->send(409, "text/plain", "ERR at " + String((unsigned)have));
            else if (have == total && !done)
                req->send(500, "text/plain", "ERR rename failed");
            else
                req->send(200, "text/plain", String(done ? "OK done " : "OK ") + String((unsigned)have));
        },
        nullptr,
        [this](AsyncWebServerRequest* req, uint8_t* data, size_t len, size_t index, size_t bodyLen) {
            if (!allowed(req)) return;
            if (index == 0) {
                if (!req->hasParam("path") || !req->hasParam("offset") || !req->hasParam("total")) return;
                const String path = req->getParam("path")->value();
                if (!path.startsWith("/") || !Util::safePath(path)) return;
                const size_t offset = strtoul(req->getParam("offset")->value().c_str(), nullptr, 10);
                const size_t total = strtoul(req->getParam("total")->value().c_str(), nullptr, 10);
                if (offset + bodyLen > total) return;
                const String tmp = path + ".resume";
                sd_->lock();
                if (offset == 0) {
                    SD.remove(tmp);
                    req->_tempFile = SD.open(tmp, FILE_WRITE);
                } else if (SD.exists(tmp)) {
                    File f = SD.open(tmp);
                    const bool at = f && f.size() == offset;
                    if (f) f.close();
                    if (at) req->_tempFile = SD.open(tmp, FILE_APPEND);
                }
                if (req->_tempFile) {
                    req->_tempFile.setBufferSize(4096);   // fewer, larger SD writes
                    req->_tempObject = malloc(1);
                }
                sd_->unlock();
                // what already arrived stays in .resume for the next try
                req->onDisconnect([this, req]() {
                    if (req->_tempFile) {
                        sd_->lock();
                        req->_tempFile.close();
                        sd_->unlock();
                    }
                });
            }
            if (req->_tempFile && len) {
                sd_->lock();
                req->_tempFile.write(data, len);
                sd_->unlock();
            }
        });

    server_.on("/api/upload", HTTP_POST,
        [this](AsyncWebServerRequest* req) {
            if (!allowed(req)) { req->send(401, "text/plain", "ERR log in first"); return; }
            // _tempObject is set only after the final chunk closed cleanly
            // (the request destructor free()s it for us)
            bool ok = req->_tempObject != nullptr;
            req->send(ok ? 200 : 500, "text/plain", ok ? "OK" : "ERR upload failed (sd?)");
        },
        [this](AsyncWebServerRequest* req, String filename, size_t index,
               uint8_t* data, size_t len, bool final) {
            // Gate HERE: chunks write mid-request, so a late 401 came after the file landed.
            if (!allowed(req)) return;
            // The destination is worked out from THIS request's own data on
            // every chunk — `dir` is a URL query (every caller sends it so)
            // and `filename` arrives with each callback. They must not be
            // members: two uploads at once used to rewrite each other's paths,
            // one request renaming or deleting the other's target. Two uploads
            // to the SAME name still race (last rename wins) — that is inherent.
            String dir = req->hasParam("dir") ? req->getParam("dir")->value() : "/data";
            if (!Util::safePath(dir)) return;
            int slash = filename.lastIndexOf('/');
            if (slash >= 0) filename = filename.substring(slash + 1);
            const String dest = dir + "/" + filename;
            const String tmp = dest + ".part";
            if (!Util::safePath(dest)) return;   // ".." cannot ride in a name

            if (index == 0) {
                // Same rule as SDStore::openWrite: land in a .part file and
                // only replace the real one once the whole upload arrived.
                // FILE_WRITE truncates on open, so uploading over an existing
                // name and then losing the connection used to destroy the file
                // that was already there and deliver nothing in its place.
                sd_->lock();
                SD.remove(tmp.c_str());            // leftover from a dead upload
                req->_tempFile = SD.open(tmp.c_str(), FILE_WRITE);
                sd_->unlock();
                // client aborts mid-upload: close under the SD mutex, not in
                // ~File(), and take the incomplete .part with it so the card
                // is not littered with half files.
                req->onDisconnect([this, req, tmp]() {
                    if (req->_tempFile) {
                        sd_->lock();
                        req->_tempFile.close();
                        SD.remove(tmp.c_str());
                        sd_->unlock();
                    }
                });
            }
            if (req->_tempFile) {
                sd_->lock();
                if (len) req->_tempFile.write(data, len);
                if (final) {
                    req->_tempFile.close();
                    // Compare what is on the card with what arrived: a failed
                    // write used to leave a short file in place of dest with a
                    // 200. write()'s own return value is not trusted here.
                    File done = SD.open(tmp.c_str());
                    const bool whole = done && done.size() == index + len;
                    if (done) done.close();
                    if (whole) { sd_->changed(); SD.remove(dest.c_str()); }
                    if (whole && SD.rename(tmp.c_str(), dest.c_str()))
                        req->_tempObject = malloc(1);   // mark success
                    else
                        SD.remove(tmp.c_str());
                }
                sd_->unlock();
            }
        });

#if MICE_HAS_CAM
    // ---- one camera frame ---------------------------------------------
    // A JPEG is far too big for a one-line reply on RS485 or serial, so the
    // picture lives here and those channels get SNAP instead. One frame per
    // request on purpose: an MJPEG stream would hold one of this board's four
    // connections open for as long as someone watched it, and the rest of the
    // site would stop answering.
    server_.on("/api/cam.jpg", HTTP_GET, [this](AsyncWebServerRequest* req) {
        CamModule* cam = camModule();
        if (!cam) {
            req->send(503, "text/plain",
                      "this board is not running as a camera. Its firmware has "
                      "the camera, but its stored type is something else, so it "
                      "started blank. Set it: SET TYPE cam, then reboot.");
            return;
        }
        camera_fb_t* fb = cam->take();
        if (!fb) {
            req->send(503, "text/plain", "no picture — the camera did not start");
            return;
        }
        // Copy the frame, hand the driver's buffer straight back, and send the
        // copy. Sending the driver's buffer directly was tried on the real
        // board and gave a 200 with 353 bytes of a 13,000-byte frame: the
        // frame was reclaimed and refilled while the send was still queued.
        // A private copy cannot be pulled out from under the response.
        //
        // ~3-5 KB per frame at QVGA, freed as soon as it is sent. If the copy
        // cannot be made, say so: a 503 is a picture you did not get, a crash
        // is a board that went away.
        size_t len = fb->len;
        uint8_t* copy = (uint8_t*)malloc(len);
        if (copy) memcpy(copy, fb->buf, len);
        cam->give(fb);                       // the driver may refill it now
        if (!copy) {
            req->send(503, "text/plain", "out of memory for a frame");
            return;
        }
        AsyncWebServerResponse* res =
            req->beginResponse_P(200, "image/jpeg", copy, len);
        res->addHeader("Cache-Control", "no-store");
        req->onDisconnect([copy]() { free(copy); });
        req->send(res);
    });
#endif

#if MICE_HAS_CAM
    // ---- the live view: MANY frames down ONE connection ----------------
    //
    // A still costs ~25 ms to capture and ~120 ms to deliver, because this
    // server closes the connection after every response (measured: keep-alive
    // honoured 0 times out of 15). So a live view built from stills spends
    // five times longer opening sockets than taking pictures.
    //
    // An MJPEG stream pays that once. The response never ends: each part is a
    // boundary, a small header and one JPEG, produced a chunk at a time as the
    // TCP window allows.
    //
    // ONE viewer at a time. This board has four connections in total, and a
    // stream holds one for as long as someone watches — a second viewer would
    // be one connection from locking everyone out of the website.
    server_.on("/api/cam.stream", HTTP_GET, [this](AsyncWebServerRequest* req) {
        CamModule* cam = camModule();
        if (!cam) {
            req->send(503, "text/plain",
                      "this board is not running as a camera. Set it: "
                      "SET TYPE cam, then reboot.");
            return;
        }
        // A viewer whose connection died without a clean disconnect used to
        // latch this flag forever, and nobody could watch again until the
        // board rebooted. Hit within minutes of writing it. So a stream that
        // has produced nothing for three seconds is treated as gone.
        if (camStreaming_ && millis() - camStreamAt_ < 3000) {
            req->send(503, "text/plain",
                      "someone is already watching — one live view at a time");
            return;
        }
        camStreaming_ = true;
        camStreamAt_ = millis();
        // Per-response state: which frame we are sending and how far in. Freed
        // when the client goes away, which is the only way this ever ends.
        struct Stream {
            CamModule* cam = nullptr;
            camera_fb_t* fb = nullptr;
            String head;
            size_t sent = 0;      // bytes of the current part already produced
        };
        Stream* st = new Stream();
        st->cam = cam;
        AsyncWebServerResponse* res = req->beginChunkedResponse(
            "multipart/x-mixed-replace; boundary=MICE",
            [this, st](uint8_t* buf, size_t maxLen, size_t) -> size_t {
                if (!st->fb) {                       // start the next part
                    st->fb = st->cam->take();
                    if (!st->fb) return RESPONSE_TRY_AGAIN;
                    st->head = "\r\n--MICE\r\nContent-Type: image/jpeg\r\n"
                               "Content-Length: " + String((unsigned)st->fb->len) +
                               "\r\n\r\n";
                    st->sent = 0;
                }
                size_t hl = st->head.length();
                size_t total = hl + st->fb->len;
                size_t left = total - st->sent;
                size_t n = left < maxLen ? left : maxLen;
                if (!n) return RESPONSE_TRY_AGAIN;
                for (size_t i = 0; i < n; i++) {
                    size_t at = st->sent + i;
                    buf[i] = at < hl ? (uint8_t)st->head[at]
                                     : st->fb->buf[at - hl];
                }
                st->sent += n;
                camStreamAt_ = millis();   // this viewer is alive
                if (st->sent >= total) {             // part done: next frame
                    st->cam->give(st->fb);
                    st->fb = nullptr;
                }
                return n;
            });
        req->onDisconnect([this, st]() {
            if (st->fb) st->cam->give(st->fb);
            delete st;
            camStreaming_ = false;
        });
        req->send(res);
    });
#endif

    // ---- OTA: new firmware over WiFi, no cable ------------------------
    //
    // The partition table already has two app slots (min_spiffs.csv: app0 and
    // app1, 1.875 MB each), so this writes the one that is NOT running and
    // switches to it at reboot. A failed or half-sent update therefore cannot
    // brick the board: the old firmware is still in the other slot, untouched,
    // and it is what boots if the new image never validates.
    //
    // Refused while the module is MOVING. Writing flash blocks for milliseconds
    // at a time, which is exactly what makes a servo loop stutter, and a show
    // interrupted by a reboot is worse than an update that waited.
    server_.on("/api/ota", HTTP_POST,
        [this](AsyncWebServerRequest* req) {
            // Replacing the firmware is the least undoable thing here.
            if (!allowed(req)) { req->send(401, "text/plain", "ERR log in first"); return; }
            bool ok = req->_tempObject != nullptr;
            if (ok) {
                req->send(200, "text/plain",
                          "OK updated, rebooting into the new firmware");
                router_->requestReboot(600);
            } else {
                req->send(500, "text/plain",
                          otaErr_.length() ? otaErr_ : String("ERR update failed"));
            }
        },
        [this](AsyncWebServerRequest* req, String filename, size_t index,
               uint8_t* data, size_t len, bool final) {
            if (index == 0) {
                otaErr_ = "";
                // THE LOGIN IS CHECKED HERE, NOT ONLY IN THE HANDLER ABOVE.
                //
                // AsyncWebServer runs THIS handler as the bytes arrive and the
                // completion handler only afterwards - so a check that lived
                // solely up there ran after Update.end(true) had already
                // switched the boot partition. The 401 was true and far too
                // late: anyone on the venue WiFi could curl -F an image onto a
                // board and the refusal arrived once it was flashed.
                //
                // Found 2026-08-21. It is the same shape as the md5 hole found
                // the same day: a guard that exists and is not armed.
                if (!allowed(req)) {
                    otaErr_ = "ERR log in first";
                    return;
                }
                bool force = req->hasParam("force") &&
                             req->getParam("force")->value() == "1";
                if (!force && router_->module() && router_->module()->busy()) {
                    otaErr_ = "ERR the module is moving — stop it first, or add force=1";
                    return;
                }
                if (!force && router_->seq() && router_->seq()->running()) {
                    otaErr_ = "ERR a sequence is playing — MOVE STOP first, or add force=1";
                    return;
                }
                LOGF(ota, "receiving new firmware...");
                // An upload that never reached `final` — browser closed, WiFi
                // dropped, PC walked away, power glitch on the sending side —
                // used to leave Update OPEN. begin() then failed forever after
                // with "Already Running", so a module up a truss could not be
                // updated again without someone physically rebooting it. The
                // abandoned attempt is worthless; clear it and start clean.
                if (Update.isRunning()) {
                    LOGF(ota, "an earlier upload never finished — dropping it");
                    Update.abort();
                }
                if (!Update.begin(UPDATE_SIZE_UNKNOWN)) {
                    otaErr_ = "ERR cannot start the update: " + String(Update.errorString());
                    return;
                }
                // AND THE IMAGE IS CHECKED. With UPDATE_SIZE_UNKNOWN and no
                // md5 registered, Update.end(true) verifies nothing at all: a
                // truncated upload answered "OK updated, rebooting" and booted
                // whatever arrived. The bus path already required an md5 - this
                // one did not, so the same hole was open on the transport most
                // likely to drop a connection halfway.
                String md5 = req->hasParam("md5") ? req->getParam("md5")->value()
                                                  : String();
                if (md5.length() != 32) {
                    Update.abort();
                    otaErr_ = "ERR send the image md5 as ?md5=<32 hex> - "
                              "without it nothing can tell a good image from a "
                              "damaged one";
                    return;
                }
                if (!Update.setMD5(md5.c_str())) {
                    Update.abort();
                    otaErr_ = "ERR that md5 is not 32 hex characters";
                    return;
                }
                // And make the NEXT one recoverable without a reboot: if this
                // upload dies before `final`, drop it as the socket closes.
                req->onDisconnect([]() {
                    if (Update.isRunning()) {
                        LOGF(ota, "upload cut off — dropping it");
                        Update.abort();
                    }
                });
            }
            if (otaErr_.length()) return;         // already refused this upload
            if (len && Update.write(data, len) != len) {
                otaErr_ = "ERR write failed: " + String(Update.errorString());
                Update.abort();
                return;
            }
            if (final) {
                if (Update.end(true)) {
                    LOGF(ota, "%u bytes written, rebooting", (unsigned)(index + len));
                    req->_tempObject = malloc(1);  // mark success
                } else {
                    otaErr_ = "ERR update did not finish: " + String(Update.errorString());
                }
            }
        });

    server_.onNotFound([](AsyncWebServerRequest* req) {
        req->send(404, "text/plain", "not found");
    });
}

void WebPortal::loop() {
    if (wifiModeCfg_ == "off") return;
    uint32_t now = millis();

    if (serverStarted_ && now - lastPush_ >= 500) {
        lastPush_ = now;
        ws_.cleanupClients();
        wsAudio_.cleanupClients();
        SecureTalk::loop();   // the secure talk page shuts itself when idle
        if (ws_.count()) ws_.textAll(statusJson());
    }

    // pick up SET NAME without a reboot: rename hostname/AP/mDNS to match
    if (now - lastHostCheck_ >= 2000) {
        lastHostCheck_ = now;
        router_->lock(); // identity strings can move under SET NAME
        String host = id_->hostname();
        router_->unlock();
        if (host != appliedHost_) applyHostname(host);
    }

    // a hostname change asked for the STA to come back up — do it here, on a
    // later pass, instead of blocking inside applyHostname()
    if (staRestartAt_ && (int32_t)(now - staRestartAt_) >= 0) {
        staRestartAt_ = 0;
        beginSta();          // networkUp() runs again once connected
    }

    // a scan, collected without blocking the loop. Purpose decides what the
    // results are for: 1 = the user asked, 2 = are we on the best link?
    if (scanState_) {
        int n = WiFi.scanComplete();
        if (n >= 0 && scanState_ == 2) {
            // Record the results for a WIFI SCAN too. The two scans share one
            // radio, so a link check that happens to be running is exactly
            // when a user asks — and silently eating the answer left them
            // polling "ask again in a moment" for ever.
            scanText_ = "OK " + String(n) + " network(s):";
            for (int i = 0; i < n && i < 12; i++) {
                scanText_ += " \"" + WiFi.SSID(i) + "\"(" + String(WiFi.RSSI(i)) + "dBm)";
            }
            checkLink(n);
            WiFi.scanDelete();
            scanState_ = 0;
        } else if (n >= 0) {
            scanText_ = "OK " + String(n) + " network(s):";
            for (int i = 0; i < n && i < 12; i++) {
                scanText_ += " \"" + WiFi.SSID(i) + "\"(" + String(WiFi.RSSI(i)) + "dBm)";
            }
            if (!n) scanText_ += " none — 2.4GHz only, is the hotspot on?";
            WiFi.scanDelete();
            scanState_ = 0;
        } else if (n == WIFI_SCAN_FAILED) {
            scanText_ = "ERR scan failed";
            scanState_ = 0;
        } else if (now - scanAt_ >= SCAN_TIMEOUT_MS) {
            // A scan can simply never finish — most often when the radio is
            // still settling right after boot. Without this the module answers
            // "ask again in a moment" for ever and the state machine stays
            // parked, because the whole of it waits for scanState_ to clear.
            // Say so and let the caller try again.
            WiFi.scanDelete();
            scanText_ = "ERR the scan did not finish — try again in a moment";
            scanState_ = 0;
        }
        // Scanning REQUIRES dropping the connection (esp_wifi_scan_start
        // refuses while a connect is in flight), so a scan is a deliberate
        // interruption of the link and has to be undone properly.
        //
        // Bare WiFi.begin() was not enough: wstate_ stayed W_ONLINE the whole
        // time, so the module reported "online" while holding no address at
        // all — seen on the bench as
        //     state=online ssid="manny" ip=0.0.0.0
        // and the hub could not reach it. Go back through beginSta() so the
        // state machine re-establishes the link the same way it does at boot,
        // including the DHCP re-arm and the connect timeout.
        if (!scanState_) {
            WiFi.setAutoReconnect(true);     // the scan is over; normal service
            if (wifiModeCfg_ == "on" && WiFi.status() != WL_CONNECTED) beginSta();
        }
    }

    // Is there a better link than the one we are on?
    //
    // A weak WiFi does not fail, it just performs badly: commands arrive late
    // and a show stutters. So a module far from the router leans on a nearer
    // module's hotspot instead. Falling back only when the connect FAILS never
    // catches this case. wifilink::decide() holds the rule and is unit-tested
    // on a PC, because a real -80 dBm signal cannot be produced on a bench.
    if (wifiModeCfg_ == "on" && serverStarted_ && !scanState_ &&
        wstate_ != W_CONNECTING && wstate_ != W_DIAGNOSING &&
        now - lastLinkCheck_ >= LINK_CHECK_MS) {
        lastLinkCheck_ = now;
        int rssi = (wstate_ == W_ONLINE && !onRelay_) ? WiFi.RSSI() : 0;
        // No known peers means nothing to lean on, so scanning would only
        // ever answer "stay". That is not free: a scan drops the link for a
        // moment and fights any scan the user asked for. On a weak network
        // with no neighbours it fired every 60 s for nothing, and WIFI SCAN
        // kept coming back "ERR scan failed" because the two collided.
        // A GROUPED board with no neighbours yet must still look, or it
        // never gets any. Measured on the bench 2026-08-19 with three boards:
        // two in one group, no venue WiFi, each on its own access point, each
        // listing only itself - forever. peers_.count() > 0 is a condition
        // that can only become true by finding a peer, and finding a peer is
        // the thing it gates. Chicken and egg.
        //
        // The cost the old guard was protecting against is real - a scan every
        // 60 s that finds nothing - so this does not remove it, it narrows it:
        // only a board that BELONGS TO A GROUP goes looking on its own, and
        // only while it has no network. That board can open exactly one kind
        // of access point, a group-mate's, because the password is derived
        // from the group name (Identity::apPassword) - so the scan it pays for
        // is a scan that can actually succeed.
        bool lonelyInGroup = id_->group().length() && WiFi.status() != WL_CONNECTED;
        bool worthLooking = onRelay_ || peers_.count() > 0 || lonelyInGroup;
        if (worthLooking && (onRelay_ || rssi == 0 || rssi < wifilink::WEAK_RSSI)) {
            WiFi.scanDelete();
            // Same rule as WIFI SCAN: only stand the radio down when it is
            // CONNECTING. Disconnecting a live link aborts the very scan we
            // just asked for, because the disconnect event arrives after it.
            if (WiFi.status() != WL_CONNECTED) {
                WiFi.setAutoReconnect(false);
                WiFi.disconnect(false, false);
            }
            if (WiFi.scanNetworks(true) != WIFI_SCAN_FAILED) { scanState_ = 2; scanAt_ = now; }
            else WiFi.setAutoReconnect(true);
        }
    }

    // While a scan is running the radio is DELIBERATELY disconnected — the
    // ESP32 refuses to scan with a connect in flight. None of the recovery
    // paths below may act on that, because WiFi.begin() aborts a scan that is
    // already running. That is what made every scan come back "0 networks":
    // the W_ONLINE watchdog saw "not connected", helpfully re-joined, and
    // killed the scan it knew nothing about.
    //
    // Everything above this line still runs: status pushes, the hostname
    // check, and collecting the scan itself.
    if (scanState_) return;

    switch (wstate_) {
        case W_CONNECTING:
            if (WiFi.status() == WL_CONNECTED) {
                apMode_ = false;
                wstate_ = W_ONLINE;
                // the AP deliberately STAYS up: that is how a module out of
                // router range gets on the network through this one
                if (!onRelay_) routerCh_ = WiFi.channel();
                LOGF(wifi, "connected, ip=%s — still sharing AP \"%s\"",
                     WiFi.localIP().toString().c_str(), WiFi.softAPSSID().c_str());
                networkUp();
            } else if (now - wstateAt_ >= WIFI_CONNECT_TIMEOUT_MS) {
                // a saved backup network left to try? go there before giving up
                bool have[3];
                savedNets(have);
                int nx = onRelay_ ? -1 : wifilist::next(netIdx_, have);
                if (nx >= 0 && selectNet(nx)) {
                    LOGF(wifi, "could not join slot %d — trying backup \"%s\"", nx, staSsid_.c_str());
                    beginSta();
                } else {
                    startDiagnostic();
                }
            }
            break;

        case W_DIAGNOSING: {
            int n = WiFi.scanComplete();
            if (n >= 0) {
                finishDiagnostic(n);
                startAp();
            } else if (n == WIFI_SCAN_FAILED || now - wstateAt_ >= 10000) {
                WiFi.scanDelete();
                startAp();
            }
            break;
        }

        case W_AP:
            // the AP is only a fallback in "on" mode: the real network may
            // appear later (hotspot turned on after boot), keep retrying
            if (wifiModeCfg_ == "on") {
                if (WiFi.status() == WL_CONNECTED) {
                    apMode_ = false;
                    wstate_ = W_ONLINE;
                    LOGF(wifi, "joined \"%s\" late, ip=%s (fallback AP stays up)",
                         staSsid_.c_str(), WiFi.localIP().toString().c_str());
                    networkUp();
                } else {
                    // One try per tick, the next saved network each time and
                    // round to the main one again. With several saved the gap
                    // is shorter, so the whole list is covered in about a minute.
                    bool have[3];
                    savedNets(have);
                    int cnt = (int)have[0] + (int)have[1] + (int)have[2];
                    if (now - lastStaRetry_ >= (cnt > 1 ? 20000u : 60000u)) {
                        lastStaRetry_ = now;
                        int nx = wifilist::next(netIdx_, have);
                        if (nx < 0) nx = wifilist::first(have);
                        if (nx >= 0) selectNet(nx);
                        WiFi.begin(staSsid_.c_str(), staPass_.length() ? staPass_.c_str() : nullptr);
                    }
                }
            }
            break;

        case W_ONLINE:
            // STA dropped? try to get back on the network.
            //
            // "connected" is not enough: after a scan the link can come back
            // associated but with NO address, and the module then reports
            // itself online while nothing can reach it — the bench showed
            // `state=online ... ip=0.0.0.0`. An address is what actually makes
            // it reachable, so that is what is checked.
            if (now - lastWifiCheck_ >= 10000) {
                lastWifiCheck_ = now;
                bool noIp = (uint32_t)WiFi.localIP() == 0;
                if (WiFi.status() != WL_CONNECTED || noIp) {
                    LOGF(wifi, "link lost (%s) — re-establishing",
                         noIp ? "no address" : "disconnected");
                    if (!onRelay_ && netIdx_ != 0) selectNet(0);   // main network first again
                    beginSta();       // full re-join, not a bare reconnect
                }
            }
            break;

        default:
            break;
    }
}
