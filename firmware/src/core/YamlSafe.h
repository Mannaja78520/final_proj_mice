#pragma once
// The only way this firmware reads YAML. YAMLDuino fails in two ways, and both
// rebooted the board:
//  * text libyaml cannot load: it THROWS; uncaught = abort mid-show (lab crash
//    2026-12-23, loopTask, CRASH? backtrace through SequencePlayer::loop);
//  * text with no content (empty, only a comment, a bare "-" step): it walks a
//    NULL root node = LoadProhibited panic, which no catch can stop.
// No content is an empty document here; unreadable text is just an error.
#include <ArduinoJson.h>
#include <YAMLDuino.h>
#include <exception>

inline bool yamlLoad(JsonDocument& doc, const char* text, String& why) {
    try {
        if (!YAMLNode::loadString(text, strlen(text)).getNode()) {
            doc.to<JsonObject>();
            return true;
        }
        DeserializationError err = deserializeYml(doc, text);
        if (!err) return true;
        why = err.c_str();
    } catch (const std::exception& e) {
        why = e.what();
    }
    doc.clear();
    return false;
}
