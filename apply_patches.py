#!/usr/bin/env python3
"""
Apply custom patches to TienHuyIoT/xiaozhi-esp32_vietnam (develop_vn branch)
for YD-ESP32-S3 (N16R8) + Google Home Mini H0A (bread-compact-wifi, no screen):
1. Option B (Google Home style) + 10s silent fallback in Application.
2. Disable virtual self.lamp (LampController) in compact_wifi_board.cc.
3. Configure bread-compact-wifi with Vietnamese + Jarvis wake word.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def replace_exact(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        raise RuntimeError(
            f"Patch '{label}' failed: expected 1 occurrence of anchor, found {count}."
        )
    return content.replace(old, new, 1)


def patch_application_h(root: Path) -> None:
    path = root / "main" / "application.h"
    text = path.read_text(encoding="utf-8")
    old = (
        "    bool has_server_time_ = false;\n"
        "    bool aborted_ = false;\n"
        "    int clock_ticks_ = 0;"
    )
    new = (
        "    bool has_server_time_ = false;\n"
        "    bool aborted_ = false;\n"
        "    bool has_user_speech_ = false;\n"
        "    int clock_ticks_ = 0;"
    )
    text = replace_exact(text, old, new, "application.h:has_user_speech_")
    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_application_cc(root: Path) -> None:
    path = root / "main" / "application.cc"
    text = path.read_text(encoding="utf-8")

    # 1. Option B: after TTS stops for a user command, silently close audio channel and go idle.
    old_tts_stop = (
        '            } else if (strcmp(state->valuestring, "stop") == 0) {\n'
        "                Schedule([this]() {\n"
        "                    if (device_state_ == kDeviceStateSpeaking) {\n"
        "                        if (listening_mode_ == kListeningModeManualStop) {\n"
        "                            SetDeviceState(kDeviceStateIdle);\n"
        "                        } else {\n"
        "                            SetDeviceState(kDeviceStateListening);\n"
        "                        }\n"
        "                    }\n"
        "                });"
    )
    new_tts_stop = (
        '            } else if (strcmp(state->valuestring, "stop") == 0) {\n'
        "                Schedule([this]() {\n"
        "                    if (device_state_ == kDeviceStateSpeaking) {\n"
        "                        if (listening_mode_ == kListeningModeManualStop || has_user_speech_) {\n"
        "                            has_user_speech_ = false;\n"
        "                            if (protocol_ && protocol_->IsAudioChannelOpened()) {\n"
        "                                protocol_->CloseAudioChannel();\n"
        "                            }\n"
        "                            SetDeviceState(kDeviceStateIdle);\n"
        "                        } else {\n"
        "                            SetDeviceState(kDeviceStateListening);\n"
        "                        }\n"
        "                    }\n"
        "                });"
    )
    text = replace_exact(text, old_tts_stop, new_tts_stop, "application.cc:tts_stop")

    # 2. Mark has_user_speech_ = true when STT returns non-wake-word user text.
    old_stt = (
        '        } else if (strcmp(type->valuestring, "stt") == 0) {\n'
        '            auto text = cJSON_GetObjectItem(root, "text");\n'
        "            if (cJSON_IsString(text)) {\n"
        '                ESP_LOGI(TAG, ">> %s", text->valuestring);\n'
        "                Schedule([this, display, message = std::string(text->valuestring)]() {\n"
        '                    display->SetChatMessage("user", message.c_str());\n'
        "                });\n"
        "            }"
    )
    new_stt = (
        '        } else if (strcmp(type->valuestring, "stt") == 0) {\n'
        '            auto text = cJSON_GetObjectItem(root, "text");\n'
        "            if (cJSON_IsString(text)) {\n"
        '                ESP_LOGI(TAG, ">> %s", text->valuestring);\n'
        "                std::string stt_lower;\n"
        "                for (const char* p = text->valuestring; *p != '\\0'; ++p) {\n"
        "                    char c = *p;\n"
        "                    if (c >= 'A' && c <= 'Z') {\n"
        "                        c = static_cast<char>(c - 'A' + 'a');\n"
        "                    }\n"
        "                    stt_lower.push_back(c);\n"
        "                }\n"
        "                while (!stt_lower.empty() && (stt_lower.front() == ' ' || stt_lower.front() == '\\t' || stt_lower.front() == '\\r' || stt_lower.front() == '\\n')) {\n"
        "                    stt_lower.erase(stt_lower.begin());\n"
        "                }\n"
        "                while (!stt_lower.empty() && (stt_lower.back() == ' ' || stt_lower.back() == '\\t' || stt_lower.back() == '\\r' || stt_lower.back() == '\\n' || stt_lower.back() == '.' || stt_lower.back() == ',' || stt_lower.back() == '!' || stt_lower.back() == '?')) {\n"
        "                    stt_lower.pop_back();\n"
        "                }\n"
        '                if (!stt_lower.empty() && stt_lower != "jarvis" && stt_lower != "hi jarvis") {\n'
        "                    has_user_speech_ = true;\n"
        "                }\n"
        "                Schedule([this, display, message = std::string(text->valuestring)]() {\n"
        '                    display->SetChatMessage("user", message.c_str());\n'
        "                });\n"
        "            }"
    )
    text = replace_exact(text, old_stt, new_stt, "application.cc:stt")

    # 3. Reset 10s silence timer whenever voice activity is detected while listening.
    old_vad = (
        "        if (bits & MAIN_EVENT_VAD_CHANGE) {\n"
        "            if (device_state_ == kDeviceStateListening) {\n"
        "                auto led = Board::GetInstance().GetLed();\n"
        "                led->OnStateChanged();\n"
        "            }\n"
        "        }"
    )
    new_vad = (
        "        if (bits & MAIN_EVENT_VAD_CHANGE) {\n"
        "            if (device_state_ == kDeviceStateListening) {\n"
        "                if (audio_service_.IsVoiceDetected()) {\n"
        "                    clock_ticks_ = 0;\n"
        "                }\n"
        "                auto led = Board::GetInstance().GetLed();\n"
        "                led->OnStateChanged();\n"
        "            }\n"
        "        }"
    )
    text = replace_exact(text, old_vad, new_vad, "application.cc:vad_change")

    # 4. 10s silent fallback if user wakes Jarvis and says nothing.
    old_tick = (
        "        if (bits & MAIN_EVENT_CLOCK_TICK) {\n"
        "            clock_ticks_++;\n"
        "            auto display = Board::GetInstance().GetDisplay();\n"
        "            display->UpdateStatusBar();\n"
        "        \n"
        "            // Print the debug info every 10 seconds\n"
        "            if (clock_ticks_ % 10 == 0) {\n"
        "                // SystemInfo::PrintTaskCpuUsage(pdMS_TO_TICKS(1000));\n"
        "                // SystemInfo::PrintTaskList();\n"
        "                SystemInfo::PrintHeapStats();\n"
        "            }\n"
        "\n"
        "        }"
    )
    new_tick = (
        "        if (bits & MAIN_EVENT_CLOCK_TICK) {\n"
        "            clock_ticks_++;\n"
        "            auto display = Board::GetInstance().GetDisplay();\n"
        "            display->UpdateStatusBar();\n"
        "\n"
        "            if (device_state_ == kDeviceStateListening && !audio_service_.IsVoiceDetected() && clock_ticks_ >= 10) {\n"
        '                ESP_LOGI(TAG, "Listening timeout after 10s silence, returning silently to idle");\n'
        "                has_user_speech_ = false;\n"
        "                if (protocol_ && protocol_->IsAudioChannelOpened()) {\n"
        "                    protocol_->CloseAudioChannel();\n"
        "                }\n"
        "                SetDeviceState(kDeviceStateIdle);\n"
        "            }\n"
        "\n"
        "            // Print the debug info every 10 seconds\n"
        "            if (clock_ticks_ % 10 == 0) {\n"
        "                // SystemInfo::PrintTaskCpuUsage(pdMS_TO_TICKS(1000));\n"
        "                // SystemInfo::PrintTaskList();\n"
        "                SystemInfo::PrintHeapStats();\n"
        "            }\n"
        "\n"
        "        }"
    )
    text = replace_exact(text, old_tick, new_tick, "application.cc:clock_tick")

    # 5. Reset has_user_speech_ on Idle / Connecting transitions.
    old_set_state = (
        "void Application::SetDeviceState(DeviceState state) {\n"
        "    if (device_state_ == state) {\n"
        '        ESP_LOGI(TAG, "Device state already in %s, no need to change", STATE_STRINGS[state]);\n'
        "        return;\n"
        "    }\n"
        "    \n"
        "    clock_ticks_ = 0;"
    )
    new_set_state = (
        "void Application::SetDeviceState(DeviceState state) {\n"
        "    if (device_state_ == state) {\n"
        '        ESP_LOGI(TAG, "Device state already in %s, no need to change", STATE_STRINGS[state]);\n'
        "        return;\n"
        "    }\n"
        "    \n"
        "    clock_ticks_ = 0;\n"
        "    if (state == kDeviceStateIdle || state == kDeviceStateConnecting) {\n"
        "        has_user_speech_ = false;\n"
        "    }"
    )
    text = replace_exact(text, old_set_state, new_set_state, "application.cc:set_device_state")

    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_compact_wifi_board(root: Path) -> None:
    path = root / "main" / "boards" / "bread-compact-wifi" / "compact_wifi_board.cc"
    text = path.read_text(encoding="utf-8")
    old = (
        "    void InitializeTools() {\n"
        "        static LampController lamp(LAMP_GPIO);\n"
        "    }"
    )
    new = (
        "    void InitializeTools() {\n"
        "        // Disabled virtual self.lamp so Jarvis controls real Home Assistant lights instead\n"
        "        // static LampController lamp(LAMP_GPIO);\n"
        "    }"
    )
    text = replace_exact(text, old, new, "compact_wifi_board.cc:InitializeTools")
    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_board_config_json(root: Path) -> None:
    path = root / "main" / "boards" / "bread-compact-wifi" / "config.json"
    config = {
        "target": "esp32s3",
        "builds": [
            {
                "name": "bread-compact-wifi",
                "sdkconfig_append": [
                    "CONFIG_OLED_SSD1306_128X32=y",
                    "CONFIG_LANGUAGE_VI_VN=y",
                    "CONFIG_USE_AFE_WAKE_WORD=y",
                    "CONFIG_SEND_WAKE_WORD_DATA=n",
                    "CONFIG_SR_WN_WN9_JARVIS_TTS=y",
                    "CONFIG_SR_WN_WN9_NIHAOXIAOZHI_TTS=n",
                    "CONFIG_SR_WN_WN9_HIESP=n",
                ],
            }
        ],
    }
    path.write_text(json.dumps(config, indent=4) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {path}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 apply_patches.py <path-to-xiaozhi-src>", file=sys.stderr)
        return 1

    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        print(f"Error: directory not found: {root}", file=sys.stderr)
        return 1

    patch_application_h(root)
    patch_application_cc(root)
    patch_compact_wifi_board(root)
    patch_board_config_json(root)
    print("All patches applied cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
