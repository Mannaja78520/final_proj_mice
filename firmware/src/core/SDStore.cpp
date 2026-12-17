#include "core/SDStore.h"
#include "core/Log.h"
#include "core/HwConfig.h"
#include <SPI.h>
#include <YAMLDuino.h>
#include <config.h>
#if MICE_HAS_LIFT && !MICE_HAS_NONG
#include <LittleFS.h>
#endif

bool SDStore::begin() {
    mtx_ = xSemaphoreCreateRecursiveMutex();
    // A pin set to -1 means "this board has no SPI card", and it must be taken
    // literally: SPI.begin() with -1, or on pins that belong to something else,
    // still CLAIMS those pins. On an ESP32-CAM the default SD pins (5, 18, 19,
    // 23) are the camera's own data lines — the mount failed, the SPI bus kept
    // them, the camera initialised on top, and the first malloc after a capture
    // faulted with a valid frame in hand. Two hours of "the camera is broken"
    // that were never about the camera.
    if (hw.pins.sdCs < 0 || hw.pins.sdSck < 0 ||
        hw.pins.sdMiso < 0 || hw.pins.sdMosi < 0) {
#if MICE_HAS_LIFT && !MICE_HAS_NONG
        if (LittleFS.begin(true)) {
            fs_ = &LittleFS;
            ok_ = true;
            const char* dirs[] = {"/music", "/moves", "/data"};
            for (auto d : dirs) {
                if (!fs_->exists(d)) fs_->mkdir(d);
            }
            LOGF(sd, "no SD card; using internal LittleFS (%u KB)",
                 (unsigned)(LittleFS.totalBytes() / 1024));
            return true;
        }
#endif
        LOGF(sd, "no SPI card on this board (pins disabled)");
        ok_ = false;
        return false;
    }
    SPI.begin(hw.pins.sdSck, hw.pins.sdMiso, hw.pins.sdMosi, hw.pins.sdCs);
    ok_ = SD.begin(hw.pins.sdCs);
    if (!ok_) {
        LOGF(sd, "no card found, SD features disabled");
        return false;
    }
    fs_ = &SD;
    const char* dirs[] = {"/music", "/moves", "/data"};
    for (auto d : dirs) {
        if (!fs_->exists(d)) fs_->mkdir(d);
    }
    LOGF(sd, "ok, %llu MB", (unsigned long long)(SD.cardSize() / (1024ULL * 1024ULL)));
    return true;
}

void SDStore::lock() {
    if (mtx_) xSemaphoreTakeRecursive(mtx_, portMAX_DELAY);
}

bool SDStore::tryLock(uint32_t ms) {
    return mtx_ && xSemaphoreTakeRecursive(mtx_, pdMS_TO_TICKS(ms)) == pdTRUE;
}

void SDStore::unlock() {
    if (mtx_) xSemaphoreGiveRecursive(mtx_);
}

bool SDStore::parseYaml(const String& text, JsonDocument& doc) {
    // No card, no lock, no file — just the text. Nothing here touches SD, so
    // it works on a board that has none.
    DeserializationError err = deserializeYml(doc, text.c_str());
    if (err) {
        LOGF(seq, "yaml parse (memory): %s", err.c_str());
        return false;
    }
    return true;
}

bool SDStore::loadYaml(const char* path, JsonDocument& doc) {
    if (!ok_ || !fs_) return false;
    lock();
    File f = fs_->open(path, FILE_READ);
    if (!f) {
        unlock();
        return false;
    }
    DeserializationError err = deserializeYml(doc, f);
    f.close();
    unlock();
    if (err) {
        LOGF(sd, "yaml parse %s: %s", path, err.c_str());
        return false;
    }
    return true;
}

bool SDStore::saveText(const char* path, const String& text) {
    if (!ok_ || !fs_) return false;
    lock();
    gen_++;
    File f = fs_->open(path, FILE_WRITE);
    bool ok = false;
    if (f) {
        ok = f.print(text) == text.length();
        f.close();
    }
    unlock();
    return ok;
}

String SDStore::listJson(const char* dirPath) {
    // Cap entry count and payload size so a huge or damaged FAT directory
    // cannot exhaust ESP32 heap or hang indefinitely, and yield to FreeRTOS
    // (vTaskDelay(1), not taskYIELD) every ~20 ms so the IDLE task feeds the
    // Task Watchdog when /moves or /data scans take seconds (2026-12-16:
    // nong #67 hit >12 s and reset=WATCHDOG on GET /api/files?dir=/moves).
    static const uint16_t MAX_LIST_ENTRIES = 512;
    static const size_t   MAX_LIST_BYTES   = 16384;

    String out;
    out.reserve(512);
    out += '[';
    if (!ok_ || !fs_) { out += ']'; return out; }
    lock();
    File dir = fs_->open(dirPath);
    if (dir && dir.isDirectory()) {
        bool first = true;
        uint16_t entries = 0;
        uint32_t lastYield = millis();
        File f;
        while ((f = dir.openNextFile())) {
            if (entries >= MAX_LIST_ENTRIES || out.length() >= MAX_LIST_BYTES) {
                f.close();
                break;
            }
            if (!f.isDirectory()) {
                if (!first) out += ',';
                first = false;
                // escape the filename so one odd name can't break the whole listing
                out += "{\"n\":\"";
                for (const char* p = f.name(); *p; p++) {
                    if (*p == '"' || *p == '\\') out += '\\';
                    if ((uint8_t)*p >= 0x20) out += *p;
                }
                out += "\",\"s\":";
                out += (unsigned long)f.size();
                out += '}';
                entries++;
            }
            f.close();
            if (millis() - lastYield >= 20) {
                vTaskDelay(1);
                lastYield = millis();
            }
        }
    }
    if (dir) dir.close();
    unlock();
    out += ']';
    return out;
}

bool SDStore::remove(const char* path) {
    if (!ok_ || !fs_) return false;
    lock();
    gen_++;
    bool ok = fs_->remove(path);
    unlock();
    return ok;
}

// Write BESIDE the target, then swap on success.
//
// FILE_WRITE is "w": SD.open truncates the destination the moment it opens,
// before a single byte of the new file has arrived. An upload that then stops
// part way — RS485 frame lost, USB pulled, the board browning out mid-move, a
// WiFi POST timing out — destroyed the sequence that was already on the card
// AND failed to deliver the new one. Uploading over an existing name is the
// normal "Send to robot" flow, and the card is often the only copy at a venue.
//
// With a .part file, an interrupted upload leaves the old sequence untouched
// and only a stray temporary behind.
bool SDStore::openWrite(const char* path) {
    if (!ok_ || !fs_) return false;
    lock();
    if (wtx_) { wtx_.close(); fs_->remove(wtxTmp_.c_str()); }   // abort previous
    wtxPath_ = path;
    wtxTmp_ = wtxPath_ + ".part";
    fs_->remove(wtxTmp_.c_str());          // a leftover from a dead upload
    wtx_ = fs_->open(wtxTmp_.c_str(), FILE_WRITE);
    if (!wtx_) { wtxPath_ = ""; wtxTmp_ = ""; }
    unlock();
    return (bool)wtx_;
}

bool SDStore::writeChunk(const uint8_t* data, size_t len) {
    if (!wtx_) return false;
    lock();
    bool ok = wtx_.write(data, len) == len;
    unlock();
    return ok;
}

bool SDStore::closeWrite(bool keep) {
    if (!wtx_) return false;
    lock();
    wtx_.close();
    gen_++;
    bool ok = true;
    if (!keep) {
        // aborted: the old file was never touched, so only the temp goes
        fs_->remove(wtxTmp_.c_str());
    } else if (hasSdCard()) {
        // the whole file arrived — NOW replace the old one
        SD.remove(wtxPath_.c_str());
        ok = SD.rename(wtxTmp_.c_str(), wtxPath_.c_str());
        if (!ok) SD.remove(wtxTmp_.c_str());   // do not leave a half-named file
    } else {
        fs_->remove(wtxPath_.c_str());
        ok = fs_->rename(wtxTmp_.c_str(), wtxPath_.c_str());
        if (!ok) fs_->remove(wtxTmp_.c_str());
    }
    wtxPath_ = "";
    wtxTmp_ = "";
    unlock();
    return ok;
}

int SDStore::readAt(Reader& r, const char* path, uint32_t offset, uint8_t* buf, size_t len) {
    if (!ok_ || !fs_) return -1;
    lock();
    if (r.f && r.gen != gen_) r.f.close();
    if (!r.f) {
        r.f = fs_->open(path, FILE_READ);
        r.gen = gen_;
        if (!r.f) { unlock(); return -1; }
    }
    int n = 0;
    if (r.f.seek(offset)) n = r.f.read(buf, len);
    unlock();
    return n < 0 ? -1 : n;
}

void SDStore::closeReader(Reader& r) {
    if (!r.f) return;
    lock();          // closing is SPI traffic
    r.f.close();
    unlock();
}

int SDStore::readChunk(const char* path, uint32_t offset, uint8_t* buf, size_t len) {
    if (!ok_ || !fs_) return -1;
    lock();
    File f = fs_->open(path, FILE_READ);
    if (!f) { unlock(); return -1; }
    int n = 0;
    if (f.seek(offset)) n = f.read(buf, len);
    f.close();
    unlock();
    return n < 0 ? -1 : n;
}
