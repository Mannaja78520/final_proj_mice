// DirList.h - one bounded PAGE of an SD directory listing, as JSON.
// Pure logic (no Arduino, no SD): SDStore feeds it a real directory, the host
// test (test/test_logic) feeds it a fake one with a fake clock.
//
// Why it exists (nong #67, 2026-12-19): GET /api/files?dir=/moves froze the
// robot - WiFi and RS485 both silent for ~40 min, power cycle needed. The old
// listing walked the folder with File::openNextFile(). In arduino-esp32 that
// opens EVERY entry again by path (stat + open), and each of those searches
// the directory from the start: O(n^2) SD reads, >12 s for ~435 files, all
// while holding the SD lock that the sequence player, uploads and the main
// loop also need. Caps on entries/bytes did not help when the work is spent on
// entries that never reach the output (folders, odd names, a damaged FAT).
//
// This walk is bounded by FOUR things, whichever hits first: files per page,
// bytes per page, wall-clock budget, and raw entries scanned (folders and
// skipped entries included). It never recurses. A client that wants more asks
// again with offset=Result::next.
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

namespace dirlist {

struct Entry {
    const char*   name  = "";
    bool          isDir = false;
    unsigned long size  = 0;
};

struct Limits {
    uint32_t offset   = 0;       // files to skip (folders do not count)
    uint32_t limit    = 200;     // files per page
    size_t   maxBytes = 16384;   // JSON bytes per page
    uint32_t budgetMs = 1500;    // wall clock for the whole walk
    uint32_t maxScan  = 8192;    // raw entries read, folders included
};

struct Result {
    uint32_t count = 0;          // files written
    uint32_t next  = 0;          // offset to ask for next (valid when more)
    bool     more  = false;      // the listing is NOT complete
};

// One filename as a JSON string body: quote, backslash and control bytes can
// not break the array.
template <class Out>
void appendName(Out& out, const char* name) {
    for (const char* p = name; *p; p++) {
        if (*p == '"' || *p == '\\') out += '\\';
        if ((uint8_t)*p >= 0x20) out += *p;
    }
}

template <class Out>
void appendEntry(Out& out, const char* name, unsigned long size) {
    char num[24];
    snprintf(num, sizeof num, "%lu", size);
    out += "{\"n\":\"";
    appendName(out, name);
    out += "\",\"s\":";
    out += num;
    out += '}';
}

// Src : bool next(Entry&)   false = end of directory
// Clock: uint32_t()         milliseconds, wrapping is fine
// Yield: void()             let FreeRTOS run (vTaskDelay(1)); called ~every 20 ms
template <class Out, class Src, class Clock, class Yield>
Result page(Out& out, Src& src, Clock now, Yield yield, const Limits& lim) {
    // a name can be 255 bytes; keep room for one whole entry under the cap
    static const size_t ENTRY_ROOM = 300;
    Result r;
    out += '[';
    const uint32_t t0 = now();
    uint32_t lastYield = t0;
    uint32_t fileIdx = 0;     // files seen so far, in directory order
    uint32_t scanned = 0;
    for (;;) {
        if (scanned >= lim.maxScan || (uint32_t)(now() - t0) >= lim.budgetMs) {
            r.more = true;
            r.next = fileIdx;
            break;
        }
        Entry e;
        if (!src.next(e)) break;                       // end of directory
        scanned++;
        if ((uint32_t)(now() - lastYield) >= 20) { yield(); lastYield = now(); }
        if (e.isDir) continue;
        if (fileIdx < lim.offset) { fileIdx++; continue; }
        if (r.count >= lim.limit || out.length() + ENTRY_ROOM > lim.maxBytes) {
            r.more = true;                             // this file is the next page's first
            r.next = fileIdx;
            break;
        }
        if (r.count) out += ',';
        appendEntry(out, e.name, e.size);
        r.count++;
        fileIdx++;
    }
    out += ']';
    return r;
}

}  // namespace dirlist
