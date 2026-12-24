#pragma once
// The only way this firmware reads YAML. YAMLDuino THROWS when libyaml cannot
// load the text; uncaught, that aborts the board mid-show (lab crash
// 2026-12-23: one bad step, std::terminate, reboot). Here it is just an error.
#include <ArduinoJson.h>
#include <YAMLDuino.h>
#include <exception>

template <typename Src>
bool yamlLoad(JsonDocument& doc, Src&& src, String& why) {
    try {
        DeserializationError err = deserializeYml(doc, src);
        if (!err) return true;
        why = err.c_str();
    } catch (const std::exception& e) {
        why = e.what();
    }
    doc.clear();
    return false;
}
