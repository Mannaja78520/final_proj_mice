// Runs the nong's real arithmetic on a PC — no board, no servos.
//
// These assert BEHAVIOUR, which the source-reading QC checks cannot: that a
// joint angle becomes the right pulse for a given gear and travel, that a move
// is never shorter than the servos can achieve, and that a sequence chain
// cannot run forever. Each one is a bug that was actually hit.
//
//   pio test -e native
#include <unity.h>
#include "modules/nong/NongMath.h"
#include "modules/dummy/DummyMath.h"
#include "modules/gacha/GachaMath.h"
#include "core/WifiArgs.h"
#include "core/WifiLink.h"
#include "core/WifiList.h"
#include "core/BusSlot.h"
#include "core/MeshLogic.h"
#include "core/Log.h"
#include "core/Id3.h"
#include "core/DirList.h"
#include "modules/cam/CamPick.h"
#include <algorithm>
#include <cstdarg>
#include <cstring>
#include <string>
#include <vector>

using namespace nongmath;

static const uint32_t MIN_MS = 80;

// ---------------------------------------------------------------- gear maths
// Joint 90 is home and must sit at the MIDDLE of the servo's travel whatever
// that travel is, so swapping a 180 servo for a 270 does not move the arm and
// does not invalidate a single saved pose.
void test_home_is_mid_travel_on_any_servo(void) {
    TEST_ASSERT_EQUAL_INT(1500, jointToUs(90, 180, 1, 1, 0, 500, 2500, false));
    TEST_ASSERT_EQUAL_INT(1500, jointToUs(90, 270, 1, 1, 0, 500, 2500, false));
    TEST_ASSERT_EQUAL_INT(1500, jointToUs(90, 270, 14, 19, 0, 500, 2500, false));
}

// The shoulder case that started the whole calibration hunt: 14:19 through a
// 180 deg sweep must put joint 25..155 across very nearly the full pulse band.
void test_shoulder_14_19_uses_the_whole_band(void) {
    const int lo = jointToUs(25, 180, 14, 19, 0, 500, 2500, false);
    const int hi = jointToUs(155, 180, 14, 19, 0, 500, 2500, false);
    TEST_ASSERT_INT_WITHIN(25, 520, lo);
    TEST_ASSERT_INT_WITHIN(25, 2480, hi);
}

// Same gear on a 270 scale reaches far less of the band — this is exactly why
// a 270 setting made the arm fall short and the gear got faked to compensate.
void test_same_gear_on_270_falls_short(void) {
    const int lo = jointToUs(25, 270, 14, 19, 0, 500, 2500, false);
    TEST_ASSERT_TRUE(lo > 800);          // ~847, nowhere near the 520 it needs
}

// Bigger gear = more servo travel per joint degree. Inverting mirrors about
// the centre and must leave home untouched.
void test_gear_direction_and_invert(void) {
    const int small = jointToUs(120, 180, 1, 1, 0, 500, 2500, false);
    const int big   = jointToUs(120, 180, 14, 19, 0, 500, 2500, false);
    TEST_ASSERT_TRUE(big > small);
    TEST_ASSERT_EQUAL_INT(1500, jointToUs(90, 180, 14, 19, 0, 500, 2500, true));
    const int normal   = jointToUs(120, 180, 1, 1, 0, 500, 2500, false);
    const int inverted = jointToUs(120, 180, 1, 1, 0, 500, 2500, true);
    TEST_ASSERT_EQUAL_INT(3000, normal + inverted);   // mirrored about 1500
}

// A pulse must never leave the configured band, whatever nonsense is asked for.
void test_pulse_never_escapes_the_band(void) {
    for (int j = -400; j <= 400; j += 7) {
        const int us = jointToUs((float)j, 270, 19, 14, 60.0f, 500, 2500, false);
        TEST_ASSERT_TRUE(us >= 500 && us <= 2500);
    }
}

// ---------------------------------------------------------------- move times
// The floor is PER JOINT: the slowest joint on this move decides, not the
// biggest angle. A tiny move of a slow joint can outlast a big move of a fast
// one, and the editor enforces the identical rule.
void test_time_floor_is_per_joint(void) {
    float from[3] = {90, 90, 90};
    float to[3]   = {90, 90, 120};
    float fast[3] = {400, 400, 400};
    float slow[3] = {400, 400, 30};      // joint 3 is the slow one
    TEST_ASSERT_EQUAL_UINT32(75 > MIN_MS ? 75 : MIN_MS,
                             minDuration(from, to, fast, 3, MIN_MS));
    TEST_ASSERT_EQUAL_UINT32(1000, minDuration(from, to, slow, 3, MIN_MS));
}

void test_time_never_below_the_minimum(void) {
    float from[2] = {90, 90};
    float to[2]   = {90.2f, 90};
    float dps[2]  = {400, 400};
    TEST_ASSERT_EQUAL_UINT32(MIN_MS, minDuration(from, to, dps, 2, MIN_MS));
    TEST_ASSERT_EQUAL_UINT32(MIN_MS, durationFor(from, to, 2, 120.0f, MIN_MS));
}

// Show speed sets the requested time; halving the speed doubles it.
void test_duration_scales_with_speed(void) {
    float from[1] = {90};
    float to[1]   = {150};               // 60 deg
    TEST_ASSERT_EQUAL_UINT32(500,  durationFor(from, to, 1, 120.0f, MIN_MS));
    TEST_ASSERT_EQUAL_UINT32(1000, durationFor(from, to, 1, 60.0f,  MIN_MS));
}

// A zero or silly speed must not divide by zero or return garbage.
void test_bad_speed_is_survivable(void) {
    float from[1] = {90};
    float to[1]   = {150};
    TEST_ASSERT_TRUE(durationFor(from, to, 1, 0.0f, MIN_MS) >= MIN_MS);
    float dps[1] = {0};
    TEST_ASSERT_TRUE(minDuration(from, to, dps, 1, MIN_MS) >= MIN_MS);
}

// PACE MUSIC (user 2026-10-27): with no music cap a move gets only the servos'
// floor, so a 90 deg move at 400 deg/s takes 225 ms instead of 2356 ms; with a
// cap back on (lab ramp-up, music_dps 120) the cap decides again.
void test_move_floor_music_pace(void) {
    float from[2] = {90, 90};
    float to[2]   = {90, 180};
    float dps[2]  = {400, 400};
    TEST_ASSERT_EQUAL_UINT32(minDuration(from, to, dps, 2, MIN_MS), moveFloor(from, to, dps, 2, MIN_MS, 0));
    TEST_ASSERT_UINT32_WITHIN(1, 225, moveFloor(from, to, dps, 2, MIN_MS, 0));
    TEST_ASSERT_EQUAL_UINT32(safeDuration(from, to, 2, 60.0f, MIN_MS), moveFloor(from, to, dps, 2, MIN_MS, 60));
    TEST_ASSERT_UINT32_WITHIN(2, 1178, moveFloor(from, to, dps, 2, MIN_MS, 120));
    float slow[2] = {30, 30};          // a servo slower than the cap still wins
    TEST_ASSERT_EQUAL_UINT32(3000, moveFloor(from, to, slow, 2, MIN_MS, 120));
}

// Safety cap (2026-09-17): no joint's PEAK speed on the cosine ease may pass
// safeDps. A 90 deg jump at 60 deg/s needs 90 * pi/2 / 60 = 2.356 s.
void test_safe_duration_caps_peak_speed(void) {
    float from[2] = {90, 90};
    float to[2]   = {90, 180};
    const uint32_t ms = safeDuration(from, to, 2, 60.0f, MIN_MS);
    TEST_ASSERT_UINT32_WITHIN(2, 2356, ms);
    // sample the eased path: the fastest step never beats 60 deg/s (+1% slack)
    float peak = 0, prev = 90;
    for (int k = 1; k <= 1000; k++) {
        float t = (float)k / 1000.0f;
        float x = 90 + 90 * ease(t);
        float v = (x - prev) / ((float)ms / 1000.0f / 1000.0f);
        if (v > peak) peak = v;
        prev = x;
    }
    TEST_ASSERT_TRUE(peak <= 60.6f);
    TEST_ASSERT_TRUE(safeDuration(from, to, 2, 0.0f, MIN_MS) >= MIN_MS);
}

// ---------------------------------------------------------------- easing
void test_ease_is_smooth_and_bounded(void) {
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, ease(0.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.5f, ease(0.5f));
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 1.0f, ease(1.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, ease(-3.0f));   // clamped
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 1.0f, ease(9.0f));
    float prev = -1.0f;                                     // monotonic
    for (float t = 0.0f; t <= 1.0f; t += 0.05f) {
        const float e = ease(t);
        TEST_ASSERT_TRUE(e >= prev - 0.0001f);
        prev = e;
    }
}

// ------------------------------------------------- PASS: through a keyframe
// A54-1 (user 2026-10-29: the moves stutter). The same numbers as
// main_python/motion_smooth.py curve(10, 40, 50, 80, 0.3, 0.37) = 19.4147, so
// the board plays exactly the curve Studio drew and checked.
// a pose that arrives mid-move (user 2026-12-17: the arm jerks)
void test_a_new_pose_mid_move_keeps_the_speed(void) {
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 60.0f, carrySpeed(50, 120, 60, 0.8f, 200));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, -60.0f, carrySpeed(120, 50, -60, 0.8f, 200));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 40.0f, carrySpeed(50, 120, 60, 0.8f, 40));   // the cap
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, carrySpeed(50, 120, -60, 0.8f, 200));  // turns back
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, carrySpeed(50, 50, 60, 0.8f, 200));    // stays put
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 15.0f, carrySpeed(50, 55, 60, 1.0f, 200));   // short way left
}

void test_a_carried_speed_never_leaves_the_two_poses(void) {
    const float T[] = {0.1f, 0.4f, 2.0f}, D[] = {-90, -7, 3, 40, 110};
    for (float secs : T) for (float d : D) for (int v = -250; v <= 250; v += 10) {
        const float q0 = 90, q1 = q0 + d, v0 = carrySpeed(q0, q1, (float)v, secs, 200);
        const float lo = q0 < q1 ? q0 : q1, hi = q0 < q1 ? q1 : q0;
        for (int k = 0; k <= 50; k++) {
            const float q = curve(q0, q1, v0, 0, secs, k / 50.0f);
            TEST_ASSERT_TRUE(q > lo - 0.01f && q < hi + 0.01f);
        }
    }
}

void test_pass_curve_matches_studio(void) {
    TEST_ASSERT_FLOAT_WITHIN(0.002f, 19.4147f, curve(10, 40, 50, 80, 0.3f, 0.37f));
    // rest to rest it IS the old cosine, so a file without PASS plays as before
    TEST_ASSERT_FLOAT_WITHIN(0.002f, 10 + 30 * ease(0.37f), curve(10, 40, 0, 0, 0.3f, 0.37f));
    // it leaves at the start speed and arrives at the end speed: no stop
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 50.0f, curveSpeed(10, 40, 50, 80, 0.3f, 0.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 80.0f, curveSpeed(10, 40, 50, 80, 0.3f, 1.0f));
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 10.0f, curve(10, 40, 50, 80, 0.3f, -1.0f));   // clamped
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 40.0f, curve(10, 40, 50, 80, 0.3f, 2.0f));
}
void test_pass_needs_its_start_speed_and_limits(void) {
    const float a[2] = {10, 90}, b[2] = {40, 90}, v0[2] = {50, 0}, v1[2] = {80, 0};
    const float fast[2] = {400, 400}, slow[2] = {60, 60};
    TEST_ASSERT_TRUE(passFits(a, b, v0, v1, 2, 0.3f, fast, 0.0f));
    TEST_ASSERT_FALSE(passFits(a, b, v0, v1, 2, 0.3f, slow, 0.0f));   // a servo too slow
    TEST_ASSERT_FALSE(passFits(a, b, v0, v1, 2, 0.3f, fast, 60.0f));  // the cap in force
    TEST_ASSERT_FALSE(passFits(a, b, v0, v1, 2, 0.0f, fast, 0.0f));
    // the arm at rest (a lengthened or resumed move before) cannot start at 50 deg/s
    const float rest[2] = {0, 0}, moving[2] = {50.4f, 0};
    TEST_ASSERT_FALSE(passStarts(rest, v0, 2, 1.0f));
    TEST_ASSERT_TRUE(passStarts(moving, v0, 2, 1.0f));
}

// ------------------------------------------------------------ SET WIFI args
// Both of these were found by flashing a board and watching it refuse to join
// a network that was working. Neither crashes; both just quietly never
// connect, and both read back looking exactly right.

// Several saved WiFi (SET WIFI, SET WIFI2, SET WIFI3): the board walks them in
// order, skips empty slots, and says "spent" after the last so the caller can
// fall back to its own hotspot.
void test_wifi_list_walks_saved_networks_in_order(void) {
    bool all[3] = {true, true, true};
    TEST_ASSERT_EQUAL_INT(0, wifilist::first(all));
    TEST_ASSERT_EQUAL_INT(1, wifilist::next(0, all));
    TEST_ASSERT_EQUAL_INT(2, wifilist::next(1, all));
    TEST_ASSERT_EQUAL_INT(-1, wifilist::next(2, all));
}
void test_wifi_list_skips_empty_slots(void) {
    bool gap[3] = {true, false, true};
    TEST_ASSERT_EQUAL_INT(2, wifilist::next(0, gap));
    bool backup_only[3] = {false, false, true};
    TEST_ASSERT_EQUAL_INT(2, wifilist::first(backup_only));
    bool none[3] = {false, false, false};
    TEST_ASSERT_EQUAL_INT(-1, wifilist::first(none));
    bool one[3] = {true, false, false};
    TEST_ASSERT_EQUAL_INT(-1, wifilist::next(0, one));   // single network: no backup to move to
}

// The census answers: every id 1..255 gets its own slot, and the longest reply
// line (60 characters) finishes before the next id starts - so a bus of 255
// modules cannot garble its own census.
void test_census_slots_never_overlap(void) {
    uint32_t frame = busslot::lineMs(60);
    for (uint32_t id = 1; id < 255; id++)
        TEST_ASSERT_TRUE(busslot::censusDelayMs(id) + frame <= busslot::censusDelayMs(id + 1));
    TEST_ASSERT_TRUE(busslot::censusDelayMs(255) + frame < 1700);   // hub listens >= 1.6 s, then until quiet
}

// Relay host choice by the router's channel (WifiLink.h hostState/mayJoinRule):
// a hotspot on the router's channel is online, one on channel 1 is not, and
// channel 1 with no better information falls back to the old name rule.
void test_online_host_follows_router_channel(void) {
    TEST_ASSERT_EQUAL_INT(wifilink::HOST_YES, wifilink::hostState(6, 6));
    TEST_ASSERT_EQUAL_INT(wifilink::HOST_NO, wifilink::hostState(1, 6));
    TEST_ASSERT_EQUAL_INT(wifilink::HOST_NO, wifilink::hostState(11, 6));
    TEST_ASSERT_EQUAL_INT(wifilink::HOST_YES, wifilink::hostState(11, 0));   // router unseen: not channel 1
    TEST_ASSERT_EQUAL_INT(wifilink::HOST_AMBIGUOUS, wifilink::hostState(1, 0));
    TEST_ASSERT_EQUAL_INT(wifilink::HOST_AMBIGUOUS, wifilink::hostState(1, 1));
}
void test_online_rule_ignores_name_order_and_old_rule_keeps_it(void) {
    // a far board "m09" may lean on the online "m01" (sorts BEFORE it): refused by the old rule
    TEST_ASSERT_FALSE(wifilink::mayJoinRule(true, "m09", "m01", 6, 6));
    TEST_ASSERT_TRUE(wifilink::mayJoinRule(false, "m09", "m01", 6, 6));
    // an offline hotspot (channel 1) is never joined, however its name sorts
    TEST_ASSERT_FALSE(wifilink::mayJoinRule(false, "m01", "m09", 1, 6));
    // ambiguous: the old name rule still decides
    TEST_ASSERT_FALSE(wifilink::mayJoinRule(false, "m09", "m01", 1, 1));
    TEST_ASSERT_TRUE(wifilink::mayJoinRule(false, "m01", "m09", 1, 1));
}


// ---- mesh forwarding (MeshLogic.h): no router, boards repeat each other's frames ----
static void mesh_tag(const uint8_t* key, size_t kl, const uint8_t* d, size_t n, uint8_t out[8]) {
    uint64_t h = 1469598103934665603ULL;           // stand-in keyed hash (firmware uses HMAC-SHA256)
    for (size_t i = 0; i < kl; i++) { h ^= key[i]; h *= 1099511628211ULL; }
    for (size_t i = 0; i < n; i++) { h ^= d[i]; h *= 1099511628211ULL; }
    for (int i = 0; i < 8; i++) out[i] = (uint8_t)(h >> (8 * i));
}
static uint32_t mesh_seed = 12345;
static uint32_t mesh_rng() { mesh_seed = mesh_seed * 1664525u + 1013904223u; return mesh_seed >> 8; }
static const uint8_t MESH_KEY[] = {'g', 'r', 'o', 'u', 'p'};
static mesh::MeshNode mesh_node(uint8_t id, const uint8_t* key = MESH_KEY, size_t kl = 5, uint8_t ttl = 6) {
    mesh::Config c; c.id = id; c.ttl = ttl; c.key = key; c.keyLen = kl; c.tag = mesh_tag; c.rng = mesh_rng;
    return mesh::MeshNode(c);
}
// deliver every due frame of `from` to the nodes in `to`, for `ms` milliseconds
static void mesh_run(mesh::MeshNode** nodes, int n, const bool link[4][4], uint32_t ms) {
    for (uint32_t t = 0; t < ms; t++)
        for (int i = 0; i < n; i++) {
            uint8_t buf[mesh::MAX_FRAME];
            size_t k = nodes[i]->poll(t, buf, sizeof buf);
            if (k) for (int j = 0; j < n; j++) if (j != i && link[i][j]) nodes[j]->rx(buf, k, t);
        }
}
void test_mesh_reaches_a_board_two_hops_away_and_the_reply_comes_back(void) {
    mesh::MeshNode a = mesh_node(1), b = mesh_node(2), c = mesh_node(3);
    mesh::MeshNode* nodes[3] = {&a, &b, &c};
    bool link[4][4] = {{0, 1, 0}, {1, 0, 1}, {0, 1, 0}};      // a-b, b-c: a cannot hear c
    TEST_ASSERT_TRUE(a.send(3, mesh::TYPE_CMD, "PING", 4, 0));
    mesh_run(nodes, 3, link, 300);
    mesh::Delivery d;
    TEST_ASSERT_TRUE(c.nextDelivery(d));
    TEST_ASSERT_EQUAL_STRING("PING", d.payload);
    TEST_ASSERT_EQUAL_INT(1, d.src);
    TEST_ASSERT_EQUAL_INT(2, d.hops);                          // a -> b -> c
    TEST_ASSERT_FALSE(b.nextDelivery(d));                      // b only repeated it
    TEST_ASSERT_TRUE(c.send(1, mesh::TYPE_REPLY, "PONG", 4, 300));
    mesh_run(nodes, 3, link, 700);                             // (the helper clock restarts at 0)
    TEST_ASSERT_TRUE(a.nextDelivery(d));
    TEST_ASSERT_EQUAL_STRING("PONG", d.payload);
    TEST_ASSERT_EQUAL_INT(mesh::TYPE_REPLY, d.type);
}
void test_mesh_refuses_forged_and_foreign_frames(void) {
    static const uint8_t OTHER[] = {'e', 'v', 'i', 'l'};
    mesh::MeshNode a = mesh_node(1), b = mesh_node(2), evil = mesh_node(9, OTHER, 4);
    uint8_t buf[mesh::MAX_FRAME];
    evil.send(2, mesh::TYPE_CMD, "MOVE", 4, 0);
    size_t k = evil.poll(100, buf, sizeof buf);
    TEST_ASSERT_TRUE(k > 0);
    TEST_ASSERT_EQUAL_INT(mesh::RX_BAD, b.rx(buf, k, 100));    // other group's key
    a.send(2, mesh::TYPE_CMD, "PING", 4, 0);
    k = a.poll(100, buf, sizeof buf);
    buf[mesh::HEADER] ^= 1;                                    // one payload bit flipped in the air
    TEST_ASSERT_EQUAL_INT(mesh::RX_BAD, b.rx(buf, k, 100));
    buf[mesh::HEADER] ^= 1;
    TEST_ASSERT_EQUAL_INT(mesh::RX_DELIVERED, b.rx(buf, k, 100));
}
void test_mesh_drops_a_replayed_old_frame_even_after_the_ring_forgot_it(void) {
    mesh::MeshNode a = mesh_node(1), b = mesh_node(2);
    uint8_t first[mesh::MAX_FRAME], buf[mesh::MAX_FRAME];
    a.send(2, mesh::TYPE_CMD, "PING", 4, 0);
    size_t k0 = a.poll(100, first, sizeof first);
    TEST_ASSERT_EQUAL_INT(mesh::RX_DELIVERED, b.rx(first, k0, 100));
    for (int i = 0; i < 100; i++) {                 // 100 newer frames push it out of the 64-entry ring
        a.send(2, mesh::TYPE_CMD, "PING", 4, 200 + i);
        size_t k = a.poll(300 + i, buf, sizeof buf);
        b.rx(buf, k, 300 + i);
    }
    TEST_ASSERT_EQUAL_INT(mesh::RX_DROPPED_OLD, b.rx(first, k0, 900));   // the capture is refused
}
void test_mesh_drops_repeats_and_respects_ttl_and_suppression(void) {
    mesh::MeshNode a = mesh_node(1), b = mesh_node(2, MESH_KEY, 5, 6);
    uint8_t buf[mesh::MAX_FRAME];
    a.send(7, mesh::TYPE_CMD, "X", 1, 0);
    size_t k = a.poll(100, buf, sizeof buf);
    TEST_ASSERT_EQUAL_INT(mesh::RX_FORWARDING, b.rx(buf, k, 100));
    TEST_ASSERT_EQUAL_INT(mesh::RX_DROPPED_DUP, b.rx(buf, k, 101));   // the same frame again
    TEST_ASSERT_EQUAL_INT(mesh::RX_DROPPED_DUP, b.rx(buf, k, 102));   // and again
    TEST_ASSERT_EQUAL_INT(mesh::RX_DROPPED_DUP, b.rx(buf, k, 103));   // 3 other boards repeated it
    uint8_t out[mesh::MAX_FRAME];
    TEST_ASSERT_EQUAL_INT(0, (int)b.poll(1000, out, sizeof out));      // so b stays quiet
    // ttl 1 is delivered but never repeated
    mesh::MeshNode c = mesh_node(1, MESH_KEY, 5, 1), d = mesh_node(2);
    c.send(7, mesh::TYPE_CMD, "Y", 1, 0);
    k = c.poll(100, buf, sizeof buf);
    TEST_ASSERT_EQUAL_INT(mesh::RX_DONE, d.rx(buf, k, 100));
    TEST_ASSERT_EQUAL_INT(0, (int)d.poll(1000, out, sizeof out));
}

// "MSI 3058" is one network name, not an ssid and a password.
void test_quoted_ssid_keeps_its_spaces(void) {
    std::string ssid, pass;
    TEST_ASSERT_TRUE(wifiargs::parse("\"MSI 3058\" mypass", ssid, pass));
    TEST_ASSERT_EQUAL_STRING("MSI 3058", ssid.c_str());
    TEST_ASSERT_EQUAL_STRING("mypass", pass.c_str());
}

// THE one that cost an afternoon on the bench: quoting the password too
// stored the quote characters as part of it.
void test_quoted_password_loses_its_quotes(void) {
    std::string ssid, pass;
    TEST_ASSERT_TRUE(wifiargs::parse("\"manny\" \"qwertyui\"", ssid, pass));
    TEST_ASSERT_EQUAL_STRING("manny", ssid.c_str());
    TEST_ASSERT_EQUAL_STRING("qwertyui", pass.c_str());
}

void test_unquoted_still_works(void) {
    std::string ssid, pass;
    TEST_ASSERT_TRUE(wifiargs::parse("homewifi secret123", ssid, pass));
    TEST_ASSERT_EQUAL_STRING("homewifi", ssid.c_str());
    TEST_ASSERT_EQUAL_STRING("secret123", pass.c_str());
}

// An open network has no password, and a password may itself hold spaces.
void test_open_network_and_spaced_password(void) {
    std::string ssid, pass;
    TEST_ASSERT_TRUE(wifiargs::parse("guestnet", ssid, pass));
    TEST_ASSERT_EQUAL_STRING("", pass.c_str());
    TEST_ASSERT_TRUE(wifiargs::parse("\"my net\" \"two words\"", ssid, pass));
    TEST_ASSERT_EQUAL_STRING("two words", pass.c_str());
}

void test_rubbish_is_rejected(void) {
    std::string ssid, pass;
    TEST_ASSERT_FALSE(wifiargs::parse("", ssid, pass));
    TEST_ASSERT_FALSE(wifiargs::parse("   ", ssid, pass));
    TEST_ASSERT_FALSE(wifiargs::parse("\"unclosed", ssid, pass));
}

// ------------------------------------------------- which WiFi to be on
// You cannot make a real -80 dBm signal appear on a bench, and this is the
// behaviour that only matters in a big venue - so it is decided by a pure
// function and proved here instead.
using namespace wifilink;

void test_a_good_link_is_left_alone(void) {
    TEST_ASSERT_EQUAL_INT(STAY, decide(false, -50, -40));   // peer stronger, but we are fine
    TEST_ASSERT_EQUAL_INT(STAY, decide(false, -67, -30));
}

// The whole point: a link can be connected AND too weak to run a show on.
void test_a_weak_link_moves_to_a_stronger_neighbour(void) {
    TEST_ASSERT_EQUAL_INT(RELAY, decide(false, -85, -45));
    TEST_ASSERT_EQUAL_INT(RELAY, decide(false, 0, -60));    // main not visible at all
}

// ...but only if the neighbour is actually better. Swapping a bad link for
// an equally bad one just costs a disconnection.
void test_no_move_to_an_equally_bad_neighbour(void) {
    TEST_ASSERT_EQUAL_INT(STAY, decide(false, -85, -80));   // only 5 dB better
    TEST_ASSERT_EQUAL_INT(STAY, decide(false, -85, -90));   // worse
    TEST_ASSERT_EQUAL_INT(STAY, decide(false, -85, 0));     // no neighbour at all
}

// THE ONE THAT MATTERS: no flapping. A module sitting near the threshold must
// not swap networks forever - every swap drops the link for a second, which at
// a show looks like the robot randomly freezing.
void test_it_cannot_flap(void) {
    // weak enough to leave...
    TEST_ASSERT_EQUAL_INT(RELAY, decide(false, -80, -50));
    // ...and once relaying, that same -80 is NOT good enough to go back
    TEST_ASSERT_EQUAL_INT(STAY, decide(true, -80, -50));
    // there must be a real gap between the two thresholds
    TEST_ASSERT_TRUE(GOOD_RSSI > WEAK_RSSI);
}

void test_it_returns_when_the_network_is_properly_back(void) {
    TEST_ASSERT_EQUAL_INT(RETURN, decide(true, -50, -40));
    TEST_ASSERT_EQUAL_INT(STAY, decide(true, 0, -40));      // main gone: stay put
}

// ---- picking the candidate to aim at (WebPortal::checkLink used to inline
// this as an order-dependent tie-break that contradicted its own comment) --

// A met module's hotspot password comes from the group, so we can actually get
// in; a stronger stranger may simply refuse us. Signal does not outrank known.
// A13-7: two lonely group-mates each joined the OTHER's hotspot. Exactly one
// of any two names may join, and joins only run one way, so no ring.
void test_only_one_of_two_group_mates_joins(void) {
    TEST_ASSERT_TRUE(mayJoin("lift-test", "nong"));
    TEST_ASSERT_FALSE(mayJoin("nong", "lift-test"));
    TEST_ASSERT_FALSE(mayJoin("nong", "nong"));        // same name: nobody joins
    TEST_ASSERT_FALSE(mayJoin(nullptr, "nong"));
    // a chain of three: a->b, b->c, never c->a
    TEST_ASSERT_TRUE(mayJoin("a", "b"));
    TEST_ASSERT_TRUE(mayJoin("b", "c"));
    TEST_ASSERT_FALSE(mayJoin("c", "a"));
}

void test_a_known_module_beats_a_stronger_guess(void) {
    PeerPick p;
    p.feed(false, -40, "Stranger");
    p.feed(true,  -70, "LiftA");
    int rssi; bool known;
    TEST_ASSERT_EQUAL_STRING("LiftA", p.best(rssi, known));
    TEST_ASSERT_TRUE(known);
    TEST_ASSERT_EQUAL_INT(-70, rssi);
}

// ...and the same whichever order the scan reports them in.
void test_the_pick_does_not_depend_on_scan_order(void) {
    int rssi; bool known;
    PeerPick p;
    p.feed(true, -70, "LiftA");
    p.feed(false, -40, "Stranger");
    TEST_ASSERT_EQUAL_STRING("LiftA", p.best(rssi, known));
    TEST_ASSERT_TRUE(known);
}

void test_within_a_kind_the_stronger_signal_wins(void) {
    int rssi; bool known;
    PeerPick p;
    p.feed(true, -60, "Weak");
    p.feed(true, -45, "Strong");
    p.feed(false, -35, "Guess");
    p.best(rssi, known);
    TEST_ASSERT_TRUE(known);
    TEST_ASSERT_EQUAL_INT(-45, rssi);

    PeerPick q;                       // no known ones at all: best guess
    q.feed(false, -55, "Far");
    q.feed(false, -42, "Near");
    const char* name = q.best(rssi, known);
    TEST_ASSERT_FALSE(known);
    TEST_ASSERT_EQUAL_INT(-42, rssi);
    TEST_ASSERT_EQUAL_STRING("Near", name);
}

void test_an_empty_scan_picks_nothing(void) {
    int rssi = -1; bool known = true;
    PeerPick p;
    p.feed(true, 0, "Ghost");         // rssi 0 means not seen: ignored
    TEST_ASSERT_NULL(p.best(rssi, known));
    TEST_ASSERT_EQUAL_INT(0, rssi);
    TEST_ASSERT_FALSE(known);
}

// The caller feeds c_str() of a loop-local String that is REASSIGNED every
// iteration; a borrowed pointer would name whatever was scanned last.
void test_fed_names_are_copied_not_borrowed(void) {
    char buf[16];
    std::strcpy(buf, "LiftA");
    PeerPick p;
    p.feed(true, -60, buf);
    std::strcpy(buf, "LastScanned");   // the scan moved on
    int rssi; bool known;
    TEST_ASSERT_EQUAL_STRING("LiftA", p.best(rssi, known));
}

// ------------------------------------------------------------------- logging
// A log line goes out as ONE write, and these assert the BYTES that write
// carries. The interleaving bug this helper exists to stop cannot be
// reproduced on a PC, but every property that makes the fix work can be:
// the tag is machine-readable, the line ends exactly once, and nothing inside
// it can ever look like a second line.
static std::string logline(mlog::Tag tag, const char* fmt, ...) {
    char buf[256];
    va_list ap;
    va_start(ap, fmt);
    const size_t n = mlog::vformat(buf, sizeof(buf), tag, fmt, ap);
    va_end(ap);
    return std::string(buf, n);
}

// The hub tells a log line from a JSON reply by the bracket tag alone
// (main.py:_LOG_LINE, ^BRACKET word BRACKET). Get this wrong and pin config
// answers unsupported over USB while WiFi works — which is exactly what
// happened once already.
void test_log_line_starts_with_a_machine_readable_tag(void) {
    TEST_ASSERT_EQUAL_STRING("[wifi] joined home\n", logline(mlog::wifi, "joined home").c_str());
    TEST_ASSERT_EQUAL_STRING("[boot] fw 1.2.3\n", logline(mlog::boot, "fw %s", "1.2.3").c_str());
    TEST_ASSERT_EQUAL_STRING("[sd] ok, 32 MB\n", logline(mlog::sd, "ok, %d MB", 32).c_str());
}

// Every tag in the list must produce its own name. A tag that renders as ?
// means the enum and the name table have drifted, which the X-macro exists to
// make impossible — so this is the test that proves the X-macro works.
void test_every_tag_has_its_own_name(void) {
    for (int i = 0; i < mlog::TAG_COUNT; i++) {
        const char* name = mlog::tagName((mlog::Tag)i);
        TEST_ASSERT_TRUE(name && name[0] && name[0] != '?');
    }
    TEST_ASSERT_EQUAL_STRING("boot", mlog::tagName(mlog::boot));
    TEST_ASSERT_EQUAL_STRING("cam", mlog::tagName(mlog::cam));
}

// ONE line ending, at the end. A log line with a newline in the middle reads
// as two lines to anything parsing this port, and a reply is one line — so an
// embedded newline would forge a second, empty reply.
void test_a_log_line_can_never_look_like_two(void) {
    const std::string s = logline(mlog::seq, "step 1\n step 2\n\n");
    TEST_ASSERT_EQUAL_UINT(1, (unsigned)std::count(s.begin(), s.end(), '\n'));
    TEST_ASSERT_EQUAL_CHAR('\n', s[s.size() - 1]);
    TEST_ASSERT_TRUE(s.find("step 1  step 2") != std::string::npos);  // became spaces
}

// A message longer than the buffer is CUT and says so. Silently losing the end
// of a diagnostic is how you debug the wrong problem for an hour.
void test_an_over_long_line_is_cut_visibly(void) {
    const std::string big(400, 'x');
    const std::string s = logline(mlog::wifi, "%s", big.c_str());
    TEST_ASSERT_TRUE(s.size() <= 256);
    TEST_ASSERT_EQUAL_UINT(1, (unsigned)std::count(s.begin(), s.end(), '\n'));
    TEST_ASSERT_TRUE(s.find("...") != std::string::npos);
    TEST_ASSERT_EQUAL_CHAR('\n', s[s.size() - 1]);
}

// The SSID list that used to be twelve separate writes now goes through one
// call, so the whole line either arrives or is visibly truncated.
void test_the_ssid_list_is_one_line(void) {
    std::string seen;
    for (int i = 0; i < 10; i++) seen += " \"network-" + std::to_string(i) + "\"";
    const std::string s = logline(mlog::wifi, "networks I can see:%s", seen.c_str());
    TEST_ASSERT_EQUAL_UINT(1, (unsigned)std::count(s.begin(), s.end(), '\n'));
    TEST_ASSERT_TRUE(s.rfind("[wifi] networks I can see:", 0) == 0);
}

// Unity calls these around every test. Nothing here holds state — every
// function under test is pure — so they are deliberately empty.
void setUp(void) {}
void tearDown(void) {}

// ---- the dummy: pot reading -> joint angle -----------------------------
// A reading at zero is 90 deg; a full span of counts is `span` degrees.
void test_dummy_pot_at_zero_is_ninety() {
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 90.0f,
        dummymath::potToDeg(2048, 2048, 270, 1, 0, 180, 4095));
    // 4095/270 counts per degree: 30 degrees up is 455 counts
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 120.0f,
        dummymath::potToDeg(2048 + 455, 2048, 270, 1, 0, 180, 4095));
}
// A pot mounted backwards turns the same reading the other way.
void test_dummy_dir_flips_the_angle() {
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 60.0f,
        dummymath::potToDeg(2048 + 455, 2048, 270, -1, 0, 180, 4095));
}
// The robot's limits hold: a dummy bent past them reports the limit.
void test_dummy_clamps_to_the_limits() {
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 150.0f,
        dummymath::potToDeg(4095, 2048, 270, 1, 30, 150, 4095));
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 30.0f,
        dummymath::potToDeg(0, 2048, 270, 1, 30, 150, 4095));
}
// DZERO round trip: after zeroing at deg, the same reading means deg.
void test_dummy_zero_round_trips() {
    for (int dir = -1; dir <= 1; dir += 2) {
        const float z = dummymath::zeroFor(1500, 72.5f, 300, dir, 4095);
        TEST_ASSERT_FLOAT_WITHIN(0.01f, 72.5f,
            dummymath::potToDeg(1500, z, 300, dir, 0, 180, 4095));
    }
}

// ---------------------------------------------------------------- gacha
// One hall, a magnet under every pocket (user 2026-10-22). The holder rests
// ON a magnet at the receive position: leaving it must not count, or every
// dispense would stop one pocket early and keep the prize.
void test_gacha_resting_on_a_magnet_counts_nothing() {
    gachamath::HallCounter h;
    TEST_ASSERT_FALSE(h.feed(true, 0, 5));
    TEST_ASSERT_FALSE(h.feed(false, 10, 5));
    TEST_ASSERT_FALSE(h.feed(false, 20, 5));
}

void test_gacha_one_arrival_is_one_pass_after_debounce() {
    gachamath::HallCounter h;
    h.feed(false, 0, 5);
    TEST_ASSERT_FALSE(h.feed(true, 10, 5));     // not held long enough yet
    TEST_ASSERT_TRUE(h.feed(true, 15, 5));      // held 5 ms: counted once
    TEST_ASSERT_FALSE(h.feed(true, 30, 5));     // still over it: no second count
}

void test_gacha_a_bounce_is_not_a_pass() {
    gachamath::HallCounter h;
    h.feed(false, 0, 5);
    h.feed(true, 10, 5);
    TEST_ASSERT_FALSE(h.feed(false, 12, 5));    // 2 ms blip
    TEST_ASSERT_FALSE(h.feed(false, 40, 5));
    TEST_ASSERT_FALSE(h.stable);
}

void test_gacha_ramp_goes_from_one_speed_to_the_other() {
    TEST_ASSERT_EQUAL(260, gachamath::ramp(0, 300, 260, 500));
    TEST_ASSERT_EQUAL(380, gachamath::ramp(150, 300, 260, 500));
    TEST_ASSERT_EQUAL(500, gachamath::ramp(900, 300, 260, 500));
    TEST_ASSERT_EQUAL(380, gachamath::ramp(125, 250, 500, 260));
    TEST_ASSERT_EQUAL(500, gachamath::ramp(0, 0, 260, 500));
}

void test_gacha_passes_per_slot_needs_a_whole_number() {
    TEST_ASSERT_EQUAL(1, gachamath::passesPerSlot(4, 4));
    TEST_ASSERT_EQUAL(2, gachamath::passesPerSlot(8, 4));
    TEST_ASSERT_EQUAL(0, gachamath::passesPerSlot(6, 4));
    TEST_ASSERT_EQUAL(0, gachamath::passesPerSlot(4, 0));
}

void test_gacha_refusals_and_force() {
    TEST_ASSERT_NULL(gachamath::refusal(false, true, 3, false));
    TEST_ASSERT_EQUAL_STRING("event closed", gachamath::refusal(false, false, 3, false));
    TEST_ASSERT_EQUAL_STRING("empty", gachamath::refusal(false, true, 0, false));
    TEST_ASSERT_NULL(gachamath::refusal(false, true, -1, false));   // stock not counted
    TEST_ASSERT_NULL(gachamath::refusal(false, false, 0, true));    // admin force
    TEST_ASSERT_EQUAL_STRING("busy", gachamath::refusal(true, true, 3, true));
    TEST_ASSERT_EQUAL(0, gachamath::stockAfter(1));
    TEST_ASSERT_EQUAL(0, gachamath::stockAfter(0));
    TEST_ASSERT_EQUAL(-1, gachamath::stockAfter(-1));
}

// ---------------------------------------------------------------- ID3 tags
// The cover picture sits in this tag. Its length is read, never its bytes:
// walking it byte by byte froze the robot at a show's first song.
void test_id3_size_is_four_seven_bit_bytes() {
    // 0x02 0x01 = 2*128 + 1 = 257 bytes after the 10-byte header
    const uint8_t h[10] = {'I', 'D', '3', 3, 0, 0, 0x00, 0x00, 0x02, 0x01};
    TEST_ASSERT_EQUAL_UINT32(10 + 257, id3::tagBytes(h));
    // a 600 KB cover: every one of the four bytes carries 7 bits
    const uint32_t big = 600000;
    const uint8_t c[10] = {'I', 'D', '3', 4, 0, 0, (uint8_t)((big >> 21) & 0x7F),
                           (uint8_t)((big >> 14) & 0x7F), (uint8_t)((big >> 7) & 0x7F),
                           (uint8_t)(big & 0x7F)};
    TEST_ASSERT_EQUAL_UINT32(10 + big, id3::tagBytes(c));
}
// ID3v2.4 may close the tag with a 10-byte footer, flagged in the header.
void test_id3_v4_footer_is_skipped_too() {
    const uint8_t h[10] = {'I', 'D', '3', 4, 0, 0x10, 0, 0, 0x01, 0x00};
    TEST_ASSERT_EQUAL_UINT32(10 + 128 + 10, id3::tagBytes(h));
    const uint8_t v3[10] = {'I', 'D', '3', 3, 0, 0x10, 0, 0, 0x01, 0x00};
    TEST_ASSERT_EQUAL_UINT32(10 + 128, id3::tagBytes(v3));   // no footer before v2.4
}
// Audio that starts at byte 0 is not skipped: 0 means "no tag, play from here".
void test_not_a_tag_skips_nothing() {
    const uint8_t mp3[10] = {0xFF, 0xFB, 0x90, 0x64, 0, 0, 0, 0, 0, 0};
    TEST_ASSERT_EQUAL_UINT32(0, id3::tagBytes(mp3));
    const uint8_t badSize[10] = {'I', 'D', '3', 3, 0, 0, 0, 0, 0x80, 0};
    TEST_ASSERT_EQUAL_UINT32(0, id3::tagBytes(badSize));      // not syncsafe
    const uint8_t v5[10] = {'I', 'D', '3', 5, 0, 0, 0, 0, 0, 1};
    TEST_ASSERT_EQUAL_UINT32(0, id3::tagBytes(v5));           // unknown version
}

// ------------------------------------------------------- camera board choice
static const char* const CAM_NAMES[] = {"ai-thinker", "esp-eye", "m5stack", "wrover-kit"};

void test_cam_auto_keeps_table_order(void) {
    int o[4];
    TEST_ASSERT_EQUAL_INT(4, camTryOrder(4, -1, o));
    for (int i = 0; i < 4; i++) TEST_ASSERT_EQUAL_INT(i, o[i]);
}

void test_cam_chosen_board_goes_first_and_is_not_repeated(void) {
    int o[4];
    TEST_ASSERT_EQUAL_INT(4, camTryOrder(4, 2, o));
    int want[4] = {2, 0, 1, 3};
    for (int i = 0; i < 4; i++) TEST_ASSERT_EQUAL_INT(want[i], o[i]);
}

void test_cam_pick_out_of_range_is_auto(void) {
    int o[4];
    camTryOrder(4, 9, o);
    TEST_ASSERT_EQUAL_INT(0, o[0]);
    TEST_ASSERT_EQUAL_INT(3, o[3]);
}

void test_cam_find_board_by_name(void) {
    TEST_ASSERT_EQUAL_INT(1, camFindBoard(CAM_NAMES, 4, "ESP-EYE"));
    TEST_ASSERT_EQUAL_INT(-1, camFindBoard(CAM_NAMES, 4, "nope"));
    TEST_ASSERT_EQUAL_INT(-1, camFindBoard(CAM_NAMES, 4, ""));
    TEST_ASSERT_EQUAL_INT(-1, camFindBoard(CAM_NAMES, 4, nullptr));
}


// ------------------------------------------------------------ SD dir listing
// nong #67 froze for ~40 min on GET /api/files?dir=/moves (2026-12-19). These
// run the real paging logic against a fake directory with a fake clock whose
// cost model is the bad one: every entry read costs time, so a walk that does
// unbounded work cannot finish inside the budget.
struct FakeDir {
    std::vector<std::string> names;   // "d:" prefix = folder
    size_t pos = 0;
    uint32_t* clock;
    uint32_t msPerEntry;
    std::string cur;
    bool next(dirlist::Entry& e) {
        if (pos >= names.size()) return false;
        *clock += msPerEntry;
        cur = names[pos++];
        e.isDir = cur.rfind("d:", 0) == 0;
        if (e.isDir) cur = cur.substr(2);
        e.name = cur.c_str();
        e.size = 100 + (unsigned long)pos;
        return true;
    }
};
struct StdOut {
    std::string s;
    size_t length() const { return s.size(); }
    void operator+=(char c) { s += c; }
    void operator+=(const char* c) { s += c; }
};
static FakeDir makeDir(uint32_t* clk, uint32_t ms, int files, int folders = 0) {
    FakeDir d; d.clock = clk; d.msPerEntry = ms;
    for (int i = 0; i < files; i++) d.names.push_back("dance_" + std::to_string(i) + ".yaml");
    for (int i = 0; i < folders; i++) d.names.push_back("d:sub" + std::to_string(i));
    return d;
}
static dirlist::Result runPage(FakeDir& d, uint32_t* clk, const dirlist::Limits& lim, StdOut& out, int* yields = nullptr) {
    return dirlist::page(out, d, [&] { return *clk; }, [&] { if (yields) (*yields)++; }, lim);
}

void test_dirlist_small_folder_is_complete(void) {
    uint32_t clk = 0; FakeDir d = makeDir(&clk, 1, 3); StdOut o;
    auto r = runPage(d, &clk, dirlist::Limits(), o);
    TEST_ASSERT_FALSE(r.more);
    TEST_ASSERT_EQUAL_UINT32(3, r.count);
    TEST_ASSERT_EQUAL_STRING("[{\"n\":\"dance_0.yaml\",\"s\":101},{\"n\":\"dance_1.yaml\",\"s\":102},{\"n\":\"dance_2.yaml\",\"s\":103}]", o.s.c_str());
}

void test_dirlist_empty_folder_is_an_empty_array(void) {
    uint32_t clk = 0; FakeDir d = makeDir(&clk, 1, 0); StdOut o;
    auto r = runPage(d, &clk, dirlist::Limits(), o);
    TEST_ASSERT_FALSE(r.more);
    TEST_ASSERT_EQUAL_STRING("[]", o.s.c_str());
}

// The freeze: 435 files, every entry slow. The walk must stop at the time
// budget and say "more", not run to the end.
void test_dirlist_slow_folder_stops_at_the_time_budget(void) {
    uint32_t clk = 0; FakeDir d = makeDir(&clk, 30, 435); StdOut o;
    dirlist::Limits lim; lim.limit = 1000;
    auto r = runPage(d, &clk, lim, o);
    TEST_ASSERT_TRUE(r.more);
    TEST_ASSERT_TRUE(clk <= lim.budgetMs + 30);       // overshoots by at most one entry
    TEST_ASSERT_TRUE(r.count > 0 && r.count < 435);
    TEST_ASSERT_EQUAL_UINT32(r.count, r.next);
}

void test_dirlist_file_limit_and_bytes_cap_the_page(void) {
    uint32_t clk = 0; FakeDir d = makeDir(&clk, 0, 500); StdOut o;
    dirlist::Limits lim; lim.limit = 50;
    auto r = runPage(d, &clk, lim, o);
    TEST_ASSERT_EQUAL_UINT32(50, r.count);
    TEST_ASSERT_TRUE(r.more);
    uint32_t clk2 = 0; FakeDir d2 = makeDir(&clk2, 0, 500); StdOut o2;
    dirlist::Limits big; big.limit = 1000; big.maxBytes = 1000;
    auto r2 = runPage(d2, &clk2, big, o2);
    TEST_ASSERT_TRUE(r2.more);
    TEST_ASSERT_TRUE(o2.s.size() <= 1000);
}

// Following X-Next must return every file exactly once, in order.
void test_dirlist_paging_visits_every_file_once(void) {
    uint32_t clk = 0; std::vector<std::string> seen; uint32_t offset = 0; int pages = 0;
    for (;;) {
        FakeDir d = makeDir(&clk, 2, 437, 5);
        StdOut o; dirlist::Limits lim; lim.offset = offset; lim.limit = 100;
        auto r = runPage(d, &clk, lim, o);
        std::string body = o.s; size_t at = 0;
        while ((at = body.find("\"n\":\"", at)) != std::string::npos) {
            at += 5; seen.push_back(body.substr(at, body.find('"', at) - at));
        }
        pages++;
        if (!r.more) break;
        TEST_ASSERT_TRUE(r.next > offset);              // always progresses
        offset = r.next;
        TEST_ASSERT_TRUE(pages < 20);
    }
    TEST_ASSERT_EQUAL_UINT32(437, seen.size());
    for (size_t i = 0; i < seen.size(); i++)
        TEST_ASSERT_EQUAL_STRING(("dance_" + std::to_string(i) + ".yaml").c_str(), seen[i].c_str());
}

// A folder that never ends (damaged FAT chain) and holds only folders: the
// old cap counted files, so it never fired. maxScan must.
void test_dirlist_endless_folder_listing_terminates(void) {
    struct Endless { uint32_t* clk; bool next(dirlist::Entry& e) { *clk += 0; e.name = "loop"; e.isDir = true; return true; } };
    uint32_t clk = 0; Endless en{&clk}; StdOut o; dirlist::Limits lim;
    auto r = dirlist::page(o, en, [&] { return clk; }, [] {}, lim);
    TEST_ASSERT_TRUE(r.more);
    TEST_ASSERT_EQUAL_STRING("[]", o.s.c_str());
}

void test_dirlist_yields_while_walking_and_escapes_names(void) {
    uint32_t clk = 0; FakeDir d = makeDir(&clk, 5, 100); d.names[0] = "a\"b\\c.yaml"; StdOut o; int y = 0;
    dirlist::Limits lim; lim.budgetMs = 100000;
    runPage(d, &clk, lim, o, &y);
    TEST_ASSERT_TRUE(y >= 20);                          // 500 ms of walking, a yield per ~20 ms
    TEST_ASSERT_NOT_NULL(strstr(o.s.c_str(), "{\"n\":\"a\\\"b\\\\c.yaml\""));
}

int main(int, char **) {
    UNITY_BEGIN();
    RUN_TEST(test_cam_auto_keeps_table_order);
    RUN_TEST(test_cam_chosen_board_goes_first_and_is_not_repeated);
    RUN_TEST(test_cam_pick_out_of_range_is_auto);
    RUN_TEST(test_cam_find_board_by_name);
    RUN_TEST(test_home_is_mid_travel_on_any_servo);
    RUN_TEST(test_shoulder_14_19_uses_the_whole_band);
    RUN_TEST(test_same_gear_on_270_falls_short);
    RUN_TEST(test_gear_direction_and_invert);
    RUN_TEST(test_pulse_never_escapes_the_band);
    RUN_TEST(test_time_floor_is_per_joint);
    RUN_TEST(test_time_never_below_the_minimum);
    RUN_TEST(test_duration_scales_with_speed);
    RUN_TEST(test_bad_speed_is_survivable);
    RUN_TEST(test_safe_duration_caps_peak_speed);
    RUN_TEST(test_move_floor_music_pace);
    RUN_TEST(test_ease_is_smooth_and_bounded);
    RUN_TEST(test_pass_curve_matches_studio);
    RUN_TEST(test_pass_needs_its_start_speed_and_limits);
    RUN_TEST(test_online_host_follows_router_channel);
    RUN_TEST(test_online_rule_ignores_name_order_and_old_rule_keeps_it);
    RUN_TEST(test_mesh_reaches_a_board_two_hops_away_and_the_reply_comes_back);
    RUN_TEST(test_mesh_refuses_forged_and_foreign_frames);
    RUN_TEST(test_mesh_drops_a_replayed_old_frame_even_after_the_ring_forgot_it);
    RUN_TEST(test_mesh_drops_repeats_and_respects_ttl_and_suppression);
    RUN_TEST(test_census_slots_never_overlap);
    RUN_TEST(test_wifi_list_walks_saved_networks_in_order);
    RUN_TEST(test_wifi_list_skips_empty_slots);
    RUN_TEST(test_quoted_ssid_keeps_its_spaces);
    RUN_TEST(test_quoted_password_loses_its_quotes);
    RUN_TEST(test_unquoted_still_works);
    RUN_TEST(test_open_network_and_spaced_password);
    RUN_TEST(test_rubbish_is_rejected);
    RUN_TEST(test_a_good_link_is_left_alone);
    RUN_TEST(test_a_weak_link_moves_to_a_stronger_neighbour);
    RUN_TEST(test_no_move_to_an_equally_bad_neighbour);
    RUN_TEST(test_it_cannot_flap);
    RUN_TEST(test_it_returns_when_the_network_is_properly_back);
    RUN_TEST(test_a_known_module_beats_a_stronger_guess);
    RUN_TEST(test_the_pick_does_not_depend_on_scan_order);
    RUN_TEST(test_within_a_kind_the_stronger_signal_wins);
    RUN_TEST(test_an_empty_scan_picks_nothing);
    RUN_TEST(test_fed_names_are_copied_not_borrowed);
    RUN_TEST(test_log_line_starts_with_a_machine_readable_tag);
    RUN_TEST(test_every_tag_has_its_own_name);
    RUN_TEST(test_a_log_line_can_never_look_like_two);
    RUN_TEST(test_an_over_long_line_is_cut_visibly);
    RUN_TEST(test_the_ssid_list_is_one_line);
    RUN_TEST(test_dummy_pot_at_zero_is_ninety);
    RUN_TEST(test_dummy_dir_flips_the_angle);
    RUN_TEST(test_dummy_clamps_to_the_limits);
    RUN_TEST(test_dummy_zero_round_trips);
    RUN_TEST(test_gacha_resting_on_a_magnet_counts_nothing);
    RUN_TEST(test_gacha_one_arrival_is_one_pass_after_debounce);
    RUN_TEST(test_gacha_a_bounce_is_not_a_pass);
    RUN_TEST(test_gacha_passes_per_slot_needs_a_whole_number);
    RUN_TEST(test_gacha_ramp_goes_from_one_speed_to_the_other);
    RUN_TEST(test_gacha_refusals_and_force);
    RUN_TEST(test_a_new_pose_mid_move_keeps_the_speed);
    RUN_TEST(test_a_carried_speed_never_leaves_the_two_poses);
    RUN_TEST(test_dirlist_small_folder_is_complete);
    RUN_TEST(test_dirlist_empty_folder_is_an_empty_array);
    RUN_TEST(test_dirlist_slow_folder_stops_at_the_time_budget);
    RUN_TEST(test_dirlist_file_limit_and_bytes_cap_the_page);
    RUN_TEST(test_dirlist_paging_visits_every_file_once);
    RUN_TEST(test_dirlist_endless_folder_listing_terminates);
    RUN_TEST(test_dirlist_yields_while_walking_and_escapes_names);
    RUN_TEST(test_id3_size_is_four_seven_bit_bytes);
    RUN_TEST(test_id3_v4_footer_is_skipped_too);
    RUN_TEST(test_not_a_tag_skips_nothing);
    RUN_TEST(test_only_one_of_two_group_mates_joins);
    return UNITY_END();
}
