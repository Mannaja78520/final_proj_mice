#pragma once
// The only way this firmware reads YAML. YAMLDuino fails in three ways, and all
// of them rebooted the board:
//  * text libyaml cannot load: it THROWS; uncaught = abort mid-show (lab crash
//    2026-12-23, loopTask, CRASH? backtrace through SequencePlayer::loop);
//  * text with no content (empty, only a comment, a bare "-" step): it walks a
//    NULL root node = LoadProhibited panic, which no catch can stop;
//  * very deep nesting, or an alias that holds itself: its converter recurses
//    until the stack is gone. So the tree is measured before it is converted.
// No content is an empty document here; unreadable text is just an error.
#include <ArduinoJson.h>
#include <YAMLDuino.h>
#include <exception>

// Shows and settings nest 3-4 deep. `budget` caps the total work, so aliases
// that repeat each other cannot fill the heap either.
inline bool yamlTreeOk(yaml_document_t* d, yaml_node_t* n, int depth, int& budget) {
    if (!n || depth > 8 || --budget < 0) return false;
    if (n->type == YAML_SEQUENCE_NODE) {
        for (auto* i = n->data.sequence.items.start; i < n->data.sequence.items.top; ++i)
            if (!yamlTreeOk(d, yaml_document_get_node(d, *i), depth + 1, budget)) return false;
    } else if (n->type == YAML_MAPPING_NODE) {
        for (auto* p = n->data.mapping.pairs.start; p < n->data.mapping.pairs.top; ++p) {
            yaml_node_t* key = yaml_document_get_node(d, p->key);
            if (!key || key->type != YAML_SCALAR_NODE) return false;   // the library mis-reads these
            if (!yamlTreeOk(d, yaml_document_get_node(d, p->value), depth + 1, budget)) return false;
        }
    }
    return true;
}

inline bool yamlLoad(JsonDocument& doc, const char* text, String& why) {
    try {
        YAMLNode node = YAMLNode::loadString(text, strlen(text));   // parsed once
        JsonObject out = doc.to<JsonObject>();
        if (!node.getNode()) return true;
        int budget = 4000;
        if (!yamlTreeOk(node.getDocument(), node.getNode(), 0, budget)) {
            why = "too deeply nested or too complex";
            return false;
        }
        DeserializationError err = deserializeYml_JsonObject(node.getDocument(), node.getNode(), out);
        if (!err) return true;
        why = err.c_str();
    } catch (const std::exception& e) {
        why = e.what();
    }
    doc.clear();
    return false;
}
