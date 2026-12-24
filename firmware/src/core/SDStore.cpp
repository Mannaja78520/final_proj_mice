#include "core/SDStore.h"
#include "core/Log.h"
#include "core/HwConfig.h"
#include <SPI.h>
#include "ff.h"
#include "core/YamlSafe.h"    // yamlLoad: never throws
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
    String why;
    if (!yamlLoad(doc, text.c_str(), why)) {
        LOGF(seq, "yaml parse (memory): %s", why.c_str());
        return false;
    }
    return true;
}

bool SDStore::loadYaml(const char* path, JsonDocument& doc) {
    if (!ok_ || !fs_) return false;
    lock();
    File f = fs_->open(path, FILE_READ);
    if (!f || f.isDirectory()) {
        unlock();
        return false;
    }
    String text = f.readString();   // settings files are small
    f.close();
    unlock();
    String why;
    bool ok = yamlLoad(doc, text.c_str(), why);
    if (!ok) {
        LOGF(sd, "yaml parse %s: %s", path, why.c_str());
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

// ---- directory sources for dirlist::page (see core/DirList.h) -------------
// FatFs: f_readdir hands back name AND size in one pass - O(n) for the whole
// folder. File::openNextFile() re-opens every entry by path, which searches
// the folder again each time: O(n^2), the nong #67 freeze (2026-12-19).
namespace {
struct FatSrc {
    FF_DIR d;
    FILINFO fi;
    bool open = false;
    ~FatSrc() { if (open) f_closedir(&d); }
    bool begin(int drive, const char* path) {
        char p[96];
        snprintf(p, sizeof p, "%d:%s", drive, path);
        open = f_opendir(&d, p) == FR_OK;
        return open;
    }
    bool next(dirlist::Entry& e) {
        if (!open) return false;
        for (;;) {
            if (f_readdir(&d, &fi) != FR_OK || fi.fname[0] == 0) return false;
            if (fi.fattrib & (AM_HID | AM_SYS)) continue;   // volume/system noise
            e.name = fi.fname;
            e.isDir = (fi.fattrib & AM_DIR) != 0;
            e.size = (unsigned long)fi.fsize;
            return true;
        }
    }
};
// Any other filesystem (LittleFS fallback with no card): the portable walk.
struct FileSrc {
    File dir, cur;
    String name;
    bool begin(fs::FS* fs, const char* path) {
        dir = fs->open(path);
        return dir && dir.isDirectory();
    }
    bool next(dirlist::Entry& e) {
        if (cur) cur.close();
        cur = dir.openNextFile();
        if (!cur) return false;
        name = cur.name();
        e.name = name.c_str();
        e.isDir = cur.isDirectory();
        e.size = (unsigned long)cur.size();
        return true;
    }
    ~FileSrc() { if (cur) cur.close(); if (dir) dir.close(); }
};
struct StrOut {            // adapter: dirlist writes into an Arduino String
    String& s;
    size_t length() const { return s.length(); }
    void operator+=(char c) { s += c; }
    void operator+=(const char* c) { s += c; }
};
}  // namespace

// Which FatFs drive number the Arduino SD driver mounted. Found by trying
// instead of assuming, and remembered. -1 = none answered: use FileSrc.
static int fatDrive(const char* dir) {
    static int cached = -2;
    if (cached != -2) return cached;
    cached = -1;
    for (int d = 0; d < FF_VOLUMES; d++) {
        FF_DIR probe;
        char p[96];
        snprintf(p, sizeof p, "%d:%s", d, dir);
        if (f_opendir(&probe, p) == FR_OK) { f_closedir(&probe); cached = d; break; }
    }
    return cached;
}

bool SDStore::listPage(const char* dirPath, const dirlist::Limits& lim,
                       String& out, dirlist::Result& res) {
    out = "[]";
    res = dirlist::Result();
    if (!ok_ || !fs_) return true;
    // Never wait forever: the old code held the lock for the whole walk and
    // waited for it with portMAX_DELAY. A caller that cannot get the card in a
    // second tells its client to retry instead of freezing a task.
    if (!tryLock(1000)) return false;
    out = "";
    out.reserve(1024);
    StrOut o{out};
    auto now = [] { return (uint32_t)millis(); };
    auto yield = [] { vTaskDelay(1); };   // not taskYIELD: IDLE must run to feed the watchdog
    int drive = (fs_ == &SD) ? fatDrive(dirPath) : -1;
    FatSrc fat;
    if (drive >= 0 && fat.begin(drive, dirPath)) {
        res = dirlist::page(o, fat, now, yield, lim);
    } else {
        FileSrc fsrc;
        if (fsrc.begin(fs_, dirPath)) res = dirlist::page(o, fsrc, now, yield, lim);
        else out = "[]";
    }
    unlock();
    return true;
}

String SDStore::listJson(const char* dirPath) {
    String out;
    dirlist::Result res;
    dirlist::Limits lim;
    if (!listPage(dirPath, lim, out, res)) return "[]";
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
