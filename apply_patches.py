#!/usr/bin/env python3
"""
Apply custom patches to TienHuyIoT/xiaozhi-esp32_vietnam (develop_vn branch)
for YD-ESP32-S3 (N16R8) + Google Home Mini H0A (bread-compact-wifi, no screen):
1. Keep listening for 10s after each answer; after 10s of silence, silently close
   the audio channel and return to Idle without saying goodbye.
2. Disable virtual self.lamp (LampController) in compact_wifi_board.cc.
3. Configure bread-compact-wifi with Vietnamese + Jarvis wake word + no wake greeting.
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


def patch_application_cc(root: Path) -> None:
    path = root / "main" / "application.cc"
    text = path.read_text(encoding="utf-8")

    # 1. Reset 10s silence timer whenever voice activity is detected while listening.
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

    # 2. 10s silent fallback: if no voice is detected for 10s while listening,
    #    silently close the audio channel and return to Idle without goodbye.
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

    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_compact_wifi_board(root: Path) -> None:
    path = root / "main" / "boards" / "bread-compact-wifi" / "compact_wifi_board.cc"
    text = path.read_text(encoding="utf-8")

    old_touch = (
        "        touch_button_.OnPressDown([this]() {\n"
        "            Application::GetInstance().StartListening();\n"
        "        });\n"
        "        touch_button_.OnPressUp([this]() {\n"
        "            Application::GetInstance().StopListening();\n"
        "        });"
    )
    new_touch = (
        "        auto handle_slide_switch = [this]() {\n"
        "            auto& app = Application::GetInstance();\n"
        "            auto state = app.GetDeviceState();\n"
        "            if (state == kDeviceStateIdle || state == kDeviceStateListening || state == kDeviceStateSpeaking) {\n"
        "                app.ToggleChatState();\n"
        "            }\n"
        "        };\n"
        "        touch_button_.OnPressDown(handle_slide_switch);\n"
        "        touch_button_.OnPressUp(handle_slide_switch);"
    )
    text = replace_exact(text, old_touch, new_touch, "compact_wifi_board.cc:SlideSwitch")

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

    patch_application_cc(root)
    patch_compact_wifi_board(root)
    patch_board_config_json(root)
    print("All patches applied cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
