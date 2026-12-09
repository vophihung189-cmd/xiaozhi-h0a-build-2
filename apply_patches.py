#!/usr/bin/env python3
"""
Apply custom patches to TienHuyIoT/xiaozhi-esp32_vietnam (develop_vn branch)
for YD-ESP32-S3 (N16R8) + Google Home Mini H0A + 1.8" TFT ST7735 160x128 (bread-compact-wifi-lcd):
1. Configure bread-compact-wifi-lcd pins (SPI: GPIO 8/9/10/11/12/13, Mic Switch: GPIO 47, Vol: GPIO 39/40).
2. Configure ST7735 160x128 landscape BGR at 20MHz, disable virtual LampController.
3. Keep 10s post-answer follow-up listening + silent idle timeout.
4. Replace Weather Idle UI with 2-in-1 CO2 Cute (Mochi-Cat) + Temp/Hum/Clock + Bambu A1 Mini
   fetching from local HAOS add-on (http://192.168.1.29:8109/api/screen_status) + smart PC backlight.
5. Configure Vietnamese + Jarvis wake word + no wake greeting.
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


def patch_board_config_h(root: Path) -> None:
    path = root / "main" / "boards" / "bread-compact-wifi-lcd" / "config.h"
    text = path.read_text(encoding="utf-8")

    old_pins = (
        "#define BUILTIN_LED_GPIO        GPIO_NUM_48\n"
        "#define BOOT_BUTTON_GPIO        GPIO_NUM_0\n"
        "#define TOUCH_BUTTON_GPIO       GPIO_NUM_NC\n"
        "#define VOLUME_UP_BUTTON_GPIO   GPIO_NUM_NC\n"
        "#define VOLUME_DOWN_BUTTON_GPIO GPIO_NUM_NC\n"
        "\n"
        "#define DISPLAY_SPI_HOST      SPI3_HOST\n"
        "#define DISPLAY_BACKLIGHT_PIN GPIO_NUM_42\n"
        "#define DISPLAY_MOSI_PIN      GPIO_NUM_47\n"
        "#define DISPLAY_MISO_PIN      GPIO_NUM_NC\n"
        "#define DISPLAY_CLK_PIN       GPIO_NUM_21\n"
        "#define DISPLAY_DC_PIN        GPIO_NUM_40\n"
        "#define DISPLAY_RST_PIN       GPIO_NUM_45\n"
        "#define DISPLAY_CS_PIN        GPIO_NUM_41"
    )
    new_pins = (
        "#define BUILTIN_LED_GPIO        GPIO_NUM_48\n"
        "#define BOOT_BUTTON_GPIO        GPIO_NUM_0\n"
        "#define TOUCH_BUTTON_GPIO       GPIO_NUM_47\n"
        "#define VOLUME_UP_BUTTON_GPIO   GPIO_NUM_40\n"
        "#define VOLUME_DOWN_BUTTON_GPIO GPIO_NUM_39\n"
        "\n"
        "#define DISPLAY_SPI_HOST      SPI3_HOST\n"
        "#define DISPLAY_BACKLIGHT_PIN GPIO_NUM_13\n"
        "#define DISPLAY_MOSI_PIN      GPIO_NUM_11\n"
        "#define DISPLAY_MISO_PIN      GPIO_NUM_NC\n"
        "#define DISPLAY_CLK_PIN       GPIO_NUM_12\n"
        "#define DISPLAY_DC_PIN        GPIO_NUM_8\n"
        "#define DISPLAY_RST_PIN       GPIO_NUM_9\n"
        "#define DISPLAY_CS_PIN        GPIO_NUM_10"
    )
    text = replace_exact(text, old_pins, new_pins, "bread-compact-wifi-lcd/config.h:pins")

    old_st7735 = (
        "#ifdef CONFIG_LCD_ST7735_128X160\n"
        "#define LCD_TYPE_ST7789_SERIAL\n"
        "#define DISPLAY_WIDTH   128\n"
        "#define DISPLAY_HEIGHT  160\n"
        "#define DISPLAY_MIRROR_X true\n"
        "#define DISPLAY_MIRROR_Y true\n"
        "#define DISPLAY_SWAP_XY false\n"
        "#define DISPLAY_INVERT_COLOR    false\n"
        "#define DISPLAY_RGB_ORDER  LCD_RGB_ELEMENT_ORDER_RGB\n"
        "#define DISPLAY_OFFSET_X  0\n"
        "#define DISPLAY_OFFSET_Y  0\n"
        "#define DISPLAY_BACKLIGHT_OUTPUT_INVERT false\n"
        "#define DISPLAY_SPI_MODE 0\n"
        "#endif"
    )
    new_st7735 = (
        "#ifdef CONFIG_LCD_ST7735_128X160\n"
        "#define LCD_TYPE_ST7789_SERIAL\n"
        "#define DISPLAY_WIDTH   160\n"
        "#define DISPLAY_HEIGHT  128\n"
        "#define DISPLAY_MIRROR_X true\n"
        "#define DISPLAY_MIRROR_Y false\n"
        "#define DISPLAY_SWAP_XY true\n"
        "#define DISPLAY_INVERT_COLOR    false\n"
        "#define DISPLAY_RGB_ORDER  LCD_RGB_ELEMENT_ORDER_BGR\n"
        "#define DISPLAY_OFFSET_X  0\n"
        "#define DISPLAY_OFFSET_Y  0\n"
        "#define DISPLAY_BACKLIGHT_OUTPUT_INVERT false\n"
        "#define DISPLAY_SPI_MODE 0\n"
        "#endif"
    )
    text = replace_exact(text, old_st7735, new_st7735, "bread-compact-wifi-lcd/config.h:st7735")

    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_compact_wifi_board_lcd(root: Path) -> None:
    path = root / "main" / "boards" / "bread-compact-wifi-lcd" / "compact_wifi_board_lcd.cc"
    text = path.read_text(encoding="utf-8")

    old_members = (
        "    Button boot_button_;\n"
        "    LcdDisplay* display_;"
    )
    new_members = (
        "    Button boot_button_;\n"
        "    Button touch_button_;\n"
        "    Button volume_up_button_;\n"
        "    Button volume_down_button_;\n"
        "    LcdDisplay* display_;"
    )
    text = replace_exact(text, old_members, new_members, "compact_wifi_board_lcd.cc:members")

    old_pclk = "        io_config.pclk_hz = 40 * 1000 * 1000;"
    new_pclk = "        io_config.pclk_hz = 20 * 1000 * 1000;"
    text = replace_exact(text, old_pclk, new_pclk, "compact_wifi_board_lcd.cc:pclk")

    old_btns = (
        "    void InitializeButtons() {\n"
        "        boot_button_.OnMultipleClick([this]() {\n"
        "            ResetWifiConfiguration();\n"
        "        }, 5);\n"
        "\n"
        "        boot_button_.OnClick([this]() {\n"
        "            auto& app = Application::GetInstance();\n"
        "            if (app.GetDeviceState() == kDeviceStateStarting && !WifiStation::GetInstance().IsConnected()) {\n"
        "                ResetWifiConfiguration();\n"
        "            }\n"
        "            app.ToggleChatState();\n"
        "        });\n"
        "    }"
    )
    new_btns = (
        "    void InitializeButtons() {\n"
        "        boot_button_.OnMultipleClick([this]() {\n"
        "            ResetWifiConfiguration();\n"
        "        }, 5);\n"
        "\n"
        "        boot_button_.OnClick([this]() {\n"
        "            auto& app = Application::GetInstance();\n"
        "            if (app.GetDeviceState() == kDeviceStateStarting && !WifiStation::GetInstance().IsConnected()) {\n"
        "                ResetWifiConfiguration();\n"
        "            }\n"
        "            app.ToggleChatState();\n"
        "        });\n"
        "\n"
        "        auto handle_slide_switch = [this]() {\n"
        "            auto& app = Application::GetInstance();\n"
        "            auto state = app.GetDeviceState();\n"
        "            if (state == kDeviceStateIdle || state == kDeviceStateListening || state == kDeviceStateSpeaking) {\n"
        "                app.ToggleChatState();\n"
        "            }\n"
        "        };\n"
        "        touch_button_.OnPressDown(handle_slide_switch);\n"
        "        touch_button_.OnPressUp(handle_slide_switch);\n"
        "\n"
        "        volume_up_button_.OnClick([this]() {\n"
        "            auto codec = GetAudioCodec();\n"
        "            auto volume = codec->output_volume() + 10;\n"
        "            if (volume > 100) volume = 100;\n"
        "            codec->SetOutputVolume(volume);\n"
        "            GetDisplay()->ShowNotification(Lang::Strings::VOLUME + std::to_string(volume));\n"
        "        });\n"
        "\n"
        "        volume_down_button_.OnClick([this]() {\n"
        "            auto codec = GetAudioCodec();\n"
        "            auto volume = codec->output_volume() - 10;\n"
        "            if (volume < 0) volume = 0;\n"
        "            codec->SetOutputVolume(volume);\n"
        "            GetDisplay()->ShowNotification(Lang::Strings::VOLUME + std::to_string(volume));\n"
        "        });\n"
        "    }"
    )
    text = replace_exact(text, old_btns, new_btns, "compact_wifi_board_lcd.cc:InitializeButtons")

    old_tools = (
        "    void InitializeTools() {\n"
        "        static LampController lamp(LAMP_GPIO);\n"
        "    }"
    )
    new_tools = (
        "    void InitializeTools() {\n"
        "        // Disabled virtual self.lamp so Jarvis controls real Home Assistant lights instead\n"
        "        // static LampController lamp(LAMP_GPIO);\n"
        "    }"
    )
    text = replace_exact(text, old_tools, new_tools, "compact_wifi_board_lcd.cc:InitializeTools")

    old_ctor = (
        "    CompactWifiBoardLCD() :\n"
        "        boot_button_(BOOT_BUTTON_GPIO) {"
    )
    new_ctor = (
        "    CompactWifiBoardLCD() :\n"
        "        boot_button_(BOOT_BUTTON_GPIO),\n"
        "        touch_button_(TOUCH_BUTTON_GPIO),\n"
        "        volume_up_button_(VOLUME_UP_BUTTON_GPIO),\n"
        "        volume_down_button_(VOLUME_DOWN_BUTTON_GPIO) {"
    )
    text = replace_exact(text, old_ctor, new_ctor, "compact_wifi_board_lcd.cc:ctor")

    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_board_config_json(root: Path) -> None:
    path = root / "main" / "boards" / "bread-compact-wifi-lcd" / "config.json"
    config = {
        "target": "esp32s3",
        "builds": [
            {
                "name": "bread-compact-wifi-lcd",
                "sdkconfig_append": [
                    "CONFIG_LCD_ST7735_128X160=y",
                    "CONFIG_WEATHER_IDLE_DISPLAY_ENABLE=y",
                    "CONFIG_LANGUAGE_VI_VN=y",
                    "CONFIG_USE_AFE_WAKE_WORD=y",
                    "CONFIG_SEND_WAKE_WORD_DATA=n",
                    "CONFIG_SR_WN_WN9_JARVIS_TTS=y",
                    "CONFIG_SR_WN_WN9_NIHAOXIAOZHI_TTS=n",
                    "CONFIG_SR_WN_WN9_HIESP=n",
                    "CONFIG_LV_FONT_MONTSERRAT_10=y",
                    "CONFIG_LV_FONT_MONTSERRAT_12=y",
                    "CONFIG_LV_FONT_MONTSERRAT_14=y",
                    "CONFIG_LV_FONT_MONTSERRAT_20=y",
                    "CONFIG_LV_FONT_MONTSERRAT_22=y",
                ],
            }
        ],
    }
    path.write_text(json.dumps(config, indent=4) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {path}")


def patch_main_cmakelists(root: Path) -> None:
    path = root / "main" / "CMakeLists.txt"
    text = path.read_text(encoding="utf-8")

    old_cmake = (
        "elseif(CONFIG_BOARD_TYPE_BREAD_COMPACT_WIFI_LCD)\n"
        '    set(BOARD_TYPE "bread-compact-wifi-lcd")\n'
        "    set(BUILTIN_TEXT_FONT font_puhui_basic_16_4)\n"
        "    set(BUILTIN_ICON_FONT font_awesome_16_4)\n"
        "    set(DEFAULT_EMOJI_COLLECTION twemoji_32)"
    )
    new_cmake = (
        "elseif(CONFIG_BOARD_TYPE_BREAD_COMPACT_WIFI_LCD)\n"
        '    set(BOARD_TYPE "bread-compact-wifi-lcd")\n'
        "    set(BUILTIN_TEXT_FONT font_puhui_basic_14_1)\n"
        "    set(BUILTIN_ICON_FONT font_awesome_14_1)\n"
        "    set(DEFAULT_EMOJI_COLLECTION twemoji_32)"
    )
    text = replace_exact(text, old_cmake, new_cmake, "main/CMakeLists.txt:lcd_fonts")
    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_weather_model_h(root: Path) -> None:
    path = root / "main" / "features" / "weather" / "weather_model.h"
    content = """// --- [H0A 1.8" ST7735 CO2 CUTE + A1 MINI] ---
#ifndef WEATHER_MODEL_H
#define WEATHER_MODEL_H

#include <string>
#include <vector>

struct ForecastItem {
    std::string day_name;
    std::string icon_code;
    float temp;
};

struct WeatherInfo {
    std::string city;
    std::string description;
    std::string icon_code;
    float temp = 0.0f;
    int humidity = 0;
    float feels_like = 0.0f;
    int pressure = 0;
    float wind_speed = 0.0f;
    bool valid = false;
    std::vector<ForecastItem> forecast;

    // Home Assistant 2-in-1 Screen Data
    bool ha_valid = false;
    bool pc_on = true;
    std::string time_str;
    bool has_co2 = false;
    float co2 = 0.0f;
    bool has_temp = false;
    float ha_temp = 0.0f;
    bool has_hum = false;
    float ha_hum = 0.0f;
    bool a1_active = false;
    std::string a1_status;
    float a1_prog = 0.0f;
    int a1_rem_min = -1;
    int a1_cur_l = 0;
    int a1_tot_l = 0;
    bool has_a1_noz = false;
    float a1_noz = 0.0f;
    bool has_a1_bed = false;
    float a1_bed = 0.0f;
    std::string a1_task;
};

struct IdleCardInfo {
    std::string city;
    std::string time_text;
    std::string date_text;
    std::string day_text;
    std::string temperature_text;
    std::string humidity_text;
    std::string description_text;
    std::string feels_like_text;
    std::string wind_text;
    std::string pressure_text;
    std::string battery_icon;
    std::string network_icon;
    const char* icon = nullptr;

    int battery_level = 100;
    bool is_charging = false;
    int8_t rssi = 0;
    std::vector<ForecastItem> forecast;

    // Home Assistant 2-in-1 Screen Data
    bool ha_valid = false;
    bool pc_on = true;
    std::string time_str;
    bool has_co2 = false;
    float co2 = 0.0f;
    bool has_temp = false;
    float ha_temp = 0.0f;
    bool has_hum = false;
    float ha_hum = 0.0f;
    bool a1_active = false;
    std::string a1_status;
    float a1_prog = 0.0f;
    int a1_rem_min = -1;
    int a1_cur_l = 0;
    int a1_tot_l = 0;
    bool has_a1_noz = false;
    float a1_noz = 0.0f;
    bool has_a1_bed = false;
    float a1_bed = 0.0f;
    std::string a1_task;
};

#endif // WEATHER_MODEL_H
"""
    path.write_text(content, encoding="utf-8")
    print(f"[OK] Wrote {path}")


def patch_weather_service_cc(root: Path) -> None:
    path = root / "main" / "features" / "weather" / "weather_service.cc"
    content = r"""#include "weather_service.h"
#include "wifi_station.h"

#include <esp_log.h>
#include <esp_http_client.h>
#include <cJSON.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <sstream>
#include <iomanip>
#include <cctype>
#include <cstring>

#define TAG "WeatherService"
#define HA_SCREEN_STATUS_URL "http://192.168.1.29:8109/api/screen_status"

WeatherService::WeatherService()
    : api_key_(OPEN_WEATHERMAP_API_KEY_DEFAULT)
    , last_update_time_(0) {
    weather_info_.valid = false;
    weather_info_.ha_valid = false;
    weather_info_.pc_on = true;
}

bool WeatherService::NeedsUpdate() const {
    uint32_t current_time = xTaskGetTickCount() * portTICK_PERIOD_MS;
    return (current_time - last_update_time_) >= 3000;
}

std::string WeatherService::UrlEncode(const std::string& value) {
    std::ostringstream escaped;
    escaped.fill('0');
    escaped << std::hex;
    for (char c : value) {
        if (isalnum((unsigned char)c) || c == '-' || c == '_' || c == '.' || c == '~') {
            escaped << c;
        } else {
            escaped << std::uppercase << '%' << std::setw(2) << int((unsigned char)c) << std::nouppercase;
        }
    }
    return escaped.str();
}

std::string WeatherService::CapitalizeWords(std::string str) {
    bool newWord = true;
    for (size_t i = 0; i < str.length(); ++i) {
        if (std::isspace((unsigned char)str[i])) {
            newWord = true;
        } else if (newWord) {
            str[i] = std::toupper((unsigned char)str[i]);
            newWord = false;
        }
    }
    return str;
}

std::string WeatherService::GetDayNameFromTime(time_t timestamp) {
    struct tm* timeinfo = localtime(&timestamp);
    const char* wdays[] = {"CN", "T2", "T3", "T4", "T5", "T6", "T7"};
    return timeinfo ? wdays[timeinfo->tm_wday % 7] : "";
}

std::string WeatherService::GetCityFromIP() {
    return "Ho Chi Minh";
}

bool WeatherService::FetchCurrentWeatherData(const std::string& city, const std::string& api_key) {
    (void)city;
    (void)api_key;
    return FetchWeatherData();
}

bool WeatherService::FetchForecastData(const std::string& city, const std::string& api_key) {
    (void)city;
    (void)api_key;
    return true;
}

bool WeatherService::FetchWeatherData() {
    if (!WifiStation::GetInstance().IsConnected()) {
        return false;
    }

    esp_http_client_config_t config = {};
    config.url = HA_SCREEN_STATUS_URL;
    config.timeout_ms = 2500;
    config.method = HTTP_METHOD_GET;

    esp_http_client_handle_t client = esp_http_client_init(&config);
    if (!client) {
        ESP_LOGW(TAG, "esp_http_client_init failed");
        return false;
    }

    esp_err_t err = esp_http_client_open(client, 0);
    if (err != ESP_OK) {
        ESP_LOGD(TAG, "HTTP open failed: %s", esp_err_to_name(err));
        esp_http_client_cleanup(client);
        return false;
    }

    int content_length = esp_http_client_fetch_headers(client);
    int status_code = esp_http_client_get_status_code(client);
    if (status_code != 200) {
        ESP_LOGW(TAG, "HTTP status %d from %s", status_code, HA_SCREEN_STATUS_URL);
        esp_http_client_close(client);
        esp_http_client_cleanup(client);
        return false;
    }

    std::string body;
    if (content_length > 0 && content_length < 4096) {
        body.reserve(content_length + 1);
    }
    char buf[512];
    int read_len = 0;
    while ((read_len = esp_http_client_read(client, buf, sizeof(buf))) > 0) {
        body.append(buf, read_len);
        if (body.size() >= 4096) break;
    }

    esp_http_client_close(client);
    esp_http_client_cleanup(client);

    if (body.empty()) {
        return false;
    }

    cJSON* root = cJSON_Parse(body.c_str());
    if (!root) {
        ESP_LOGW(TAG, "Failed to parse screen_status JSON");
        return false;
    }

    WeatherInfo next = weather_info_;
    next.ha_valid = true;

    cJSON* pc_item = cJSON_GetObjectItem(root, "pc");
    if (cJSON_IsBool(pc_item)) {
        next.pc_on = cJSON_IsTrue(pc_item);
    }

    cJSON* time_item = cJSON_GetObjectItem(root, "time");
    if (cJSON_IsString(time_item) && time_item->valuestring) {
        next.time_str = time_item->valuestring;
    }

    cJSON* co2_item = cJSON_GetObjectItem(root, "co2");
    if (cJSON_IsNumber(co2_item)) {
        next.has_co2 = true;
        next.co2 = (float)co2_item->valuedouble;
    } else {
        next.has_co2 = false;
    }

    cJSON* temp_item = cJSON_GetObjectItem(root, "temp");
    if (cJSON_IsNumber(temp_item)) {
        next.has_temp = true;
        next.ha_temp = (float)temp_item->valuedouble;
    } else {
        next.has_temp = false;
    }

    cJSON* hum_item = cJSON_GetObjectItem(root, "hum");
    if (cJSON_IsNumber(hum_item)) {
        next.has_hum = true;
        next.ha_hum = (float)hum_item->valuedouble;
    } else {
        next.has_hum = false;
    }

    cJSON* a1_act = cJSON_GetObjectItem(root, "a1_active");
    next.a1_active = cJSON_IsBool(a1_act) && cJSON_IsTrue(a1_act);

    cJSON* a1_st = cJSON_GetObjectItem(root, "a1_status");
    next.a1_status = (cJSON_IsString(a1_st) && a1_st->valuestring) ? a1_st->valuestring : "";

    cJSON* a1_pr = cJSON_GetObjectItem(root, "a1_prog");
    next.a1_prog = cJSON_IsNumber(a1_pr) ? (float)a1_pr->valuedouble : 0.0f;

    cJSON* a1_rm = cJSON_GetObjectItem(root, "a1_rem_min");
    next.a1_rem_min = cJSON_IsNumber(a1_rm) ? a1_rm->valueint : -1;

    cJSON* a1_cl = cJSON_GetObjectItem(root, "a1_cur_l");
    next.a1_cur_l = cJSON_IsNumber(a1_cl) ? a1_cl->valueint : 0;

    cJSON* a1_tl = cJSON_GetObjectItem(root, "a1_tot_l");
    next.a1_tot_l = cJSON_IsNumber(a1_tl) ? a1_tl->valueint : 0;

    cJSON* a1_nz = cJSON_GetObjectItem(root, "a1_noz");
    if (cJSON_IsNumber(a1_nz)) {
        next.has_a1_noz = true;
        next.a1_noz = (float)a1_nz->valuedouble;
    } else {
        next.has_a1_noz = false;
    }

    cJSON* a1_bd = cJSON_GetObjectItem(root, "a1_bed");
    if (cJSON_IsNumber(a1_bd)) {
        next.has_a1_bed = true;
        next.a1_bed = (float)a1_bd->valuedouble;
    } else {
        next.has_a1_bed = false;
    }

    cJSON* a1_tk = cJSON_GetObjectItem(root, "a1_task");
    next.a1_task = (cJSON_IsString(a1_tk) && a1_tk->valuestring) ? a1_tk->valuestring : "Bambu Lab A1 Mini";

    cJSON_Delete(root);

    weather_info_ = next;
    last_update_time_ = xTaskGetTickCount() * portTICK_PERIOD_MS;
    return true;
}
"""
    path.write_text(content, encoding="utf-8")
    print(f"[OK] Wrote {path}")


def patch_weather_ui(root: Path) -> None:
    h_path = root / "main" / "features" / "weather" / "weather_ui.h"
    h_content = """#ifndef WEATHER_UI_H
#define WEATHER_UI_H

#include "weather_model.h"
#include "lvgl_display.h"
#if HAVE_LVGL
#include <lvgl.h>
#endif
#include <string>

class WeatherUI {
public:
    WeatherUI();
    ~WeatherUI();

    void SetupIdleUI(lv_obj_t* parent, int screen_width, int screen_height);
    void ShowIdleCard(const IdleCardInfo& info);
    void HideIdleCard();

    static const char* GetWeatherIcon(const std::string& code);

    bool IsInitialized() const { return container_ != nullptr; }

private:
    void OnAnimTick();

    lv_obj_t* container_ = nullptr;
    lv_timer_t* anim_timer_ = nullptr;
    int screen_width_ = 160;
    int screen_height_ = 128;
    int anim_frame_ = 0;

    // Views
    lv_obj_t* view_co2_ = nullptr;
    lv_obj_t* view_a1_ = nullptr;

    // CO2 View widgets
    lv_obj_t* co2_left_card_ = nullptr;
    lv_obj_t* wifi_dot_ = nullptr;
    lv_obj_t* lbl_time_ = nullptr;
    lv_obj_t* mascot_box_ = nullptr;
    lv_obj_t* ear_l_ = nullptr;
    lv_obj_t* ear_r_ = nullptr;
    lv_obj_t* head_ = nullptr;
    lv_obj_t* eye_l_ = nullptr;
    lv_obj_t* eye_r_ = nullptr;
    lv_obj_t* cheek_l_ = nullptr;
    lv_obj_t* cheek_r_ = nullptr;
    lv_obj_t* mouth_ = nullptr;
    lv_obj_t* mask_ = nullptr;
    lv_obj_t* sweat_ = nullptr;
    lv_obj_t* mood_pill_ = nullptr;
    lv_obj_t* lbl_mood_ = nullptr;

    lv_obj_t* lbl_co2_val_ = nullptr;
    lv_obj_t* bar_co2_ = nullptr;
    lv_obj_t* lbl_temp_val_ = nullptr;
    lv_obj_t* lbl_hum_val_ = nullptr;

    // Bambu A1 Mini View widgets
    lv_obj_t* a1_top_card_ = nullptr;
    lv_obj_t* a1_badge_ = nullptr;
    lv_obj_t* lbl_a1_task_ = nullptr;
    lv_obj_t* a1_anim_card_ = nullptr;
    lv_obj_t* a1_obj_fill_ = nullptr;
    lv_obj_t* a1_arm_ = nullptr;
    lv_obj_t* a1_head_ = nullptr;
    lv_obj_t* lbl_a1_status_ = nullptr;
    lv_obj_t* lbl_a1_prog_ = nullptr;
    lv_obj_t* bar_a1_ = nullptr;
    lv_obj_t* lbl_a1_rem_ = nullptr;
    lv_obj_t* lbl_a1_layer_ = nullptr;
    lv_obj_t* lbl_a1_noz_ = nullptr;
    lv_obj_t* lbl_a1_bed_ = nullptr;
    lv_obj_t* lbl_a1_co2_ = nullptr;

    // Cached mood/state for timer animation
    int cur_mood_ = 0;
    bool cur_a1_active_ = false;
    bool cur_a1_paused_ = false;
    float cur_a1_prog_ = 0.0f;
};

#endif // WEATHER_UI_H
"""
    h_path.write_text(h_content, encoding="utf-8")
    print(f"[OK] Wrote {h_path}")

    cc_path = root / "main" / "features" / "weather" / "weather_ui.cc"
    cc_content = r"""#include "weather_ui.h"
#include "wifi_station.h"
#include <cmath>
#include <cstdio>

LV_FONT_DECLARE(lv_font_montserrat_10);
LV_FONT_DECLARE(lv_font_montserrat_12);
LV_FONT_DECLARE(lv_font_montserrat_14);
LV_FONT_DECLARE(lv_font_montserrat_20);
LV_FONT_DECLARE(lv_font_montserrat_22);
LV_FONT_DECLARE(font_puhui_basic_14_1);

namespace {
constexpr uint32_t COL_BG        = 0x0D1220;
constexpr uint32_t COL_CARD      = 0x182036;
constexpr uint32_t COL_CARD_IN   = 0x1F2944;
constexpr uint32_t COL_BORDER    = 0x2C3A5E;
constexpr uint32_t COL_TEXT_MAIN = 0xF2F6FF;
constexpr uint32_t COL_TEXT_DIM  = 0x94A3C2;

constexpr uint32_t COL_FRESH     = 0x2EE59D;
constexpr uint32_t COL_OK        = 0xFFD166;
constexpr uint32_t COL_STUFFY    = 0xFF944D;
constexpr uint32_t COL_BAD       = 0xFF5C77;
constexpr uint32_t COL_WAIT      = 0xA78BFA;
constexpr uint32_t COL_TEMP      = 0xFF8A65;
constexpr uint32_t COL_COOL      = 0x64DFDF;
constexpr uint32_t COL_HUM       = 0x4CC9F0;
constexpr uint32_t COL_CHEEK     = 0xFF8FB1;
constexpr uint32_t COL_MOCHI     = 0xFFF7EE;
constexpr uint32_t COL_INK       = 0x22263A;
constexpr uint32_t COL_BAMBU     = 0x00D67F;
constexpr uint32_t COL_STEEL     = 0xA5B2CA;
constexpr uint32_t COL_PEI       = 0xD6A648;

lv_obj_t* MakeCard(lv_obj_t* parent, int x, int y, int w, int h, uint32_t bg, uint32_t border, int radius = 6) {
    lv_obj_t* c = lv_obj_create(parent);
    lv_obj_set_pos(c, x, y);
    lv_obj_set_size(c, w, h);
    lv_obj_set_style_bg_color(c, lv_color_hex(bg), 0);
    lv_obj_set_style_bg_opa(c, LV_OPA_COVER, 0);
    lv_obj_set_style_border_color(c, lv_color_hex(border), 0);
    lv_obj_set_style_border_width(c, 1, 0);
    lv_obj_set_style_radius(c, radius, 0);
    lv_obj_set_style_pad_all(c, 0, 0);
    lv_obj_set_scrollbar_mode(c, LV_SCROLLBAR_MODE_OFF);
    lv_obj_remove_flag(c, LV_OBJ_FLAG_SCROLLABLE);
    return c;
}

lv_obj_t* MakeRect(lv_obj_t* parent, int x, int y, int w, int h, uint32_t bg, int radius = 0) {
    lv_obj_t* r = lv_obj_create(parent);
    lv_obj_set_pos(r, x, y);
    lv_obj_set_size(r, w, h);
    lv_obj_set_style_bg_color(r, lv_color_hex(bg), 0);
    lv_obj_set_style_bg_opa(r, LV_OPA_COVER, 0);
    lv_obj_set_style_border_width(r, 0, 0);
    lv_obj_set_style_radius(r, radius, 0);
    lv_obj_set_style_pad_all(r, 0, 0);
    lv_obj_set_scrollbar_mode(r, LV_SCROLLBAR_MODE_OFF);
    lv_obj_remove_flag(r, LV_OBJ_FLAG_SCROLLABLE);
    return r;
}
} // namespace

WeatherUI::WeatherUI() = default;

WeatherUI::~WeatherUI() {
    if (anim_timer_) {
        lv_timer_delete(anim_timer_);
        anim_timer_ = nullptr;
    }
    if (container_) {
        lv_obj_delete(container_);
        container_ = nullptr;
    }
}

const char* WeatherUI::GetWeatherIcon(const std::string& code) {
    (void)code;
    return "";
}

void WeatherUI::SetupIdleUI(lv_obj_t* parent, int screen_width, int screen_height) {
    if (container_) return;
    screen_width_ = screen_width;
    screen_height_ = screen_height;

    container_ = MakeRect(parent, 0, 0, screen_width_, screen_height_, COL_BG);
    lv_obj_add_flag(container_, LV_OBJ_FLAG_HIDDEN);

    // =========================================================================
    // VIEW 1: CO2 MOCHI-CAT + TEMP / HUM / CLOCK (160x128)
    // =========================================================================
    view_co2_ = MakeRect(container_, 0, 0, 160, 128, COL_BG);

    // Left Card: Mochi-Cat Mascot (x=4, y=4, w=62, h=120)
    co2_left_card_ = MakeCard(view_co2_, 4, 4, 62, 120, COL_CARD, COL_WAIT, 6);

    wifi_dot_ = MakeRect(co2_left_card_, 6, 7, 6, 6, COL_WAIT, 3);
    lbl_time_ = lv_label_create(co2_left_card_);
    lv_obj_set_style_text_font(lbl_time_, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(lbl_time_, lv_color_hex(COL_TEXT_MAIN), 0);
    lv_label_set_text(lbl_time_, "--:--");
    lv_obj_set_pos(lbl_time_, 16, 4);

    // Mascot bounding box inside left card
    mascot_box_ = MakeRect(co2_left_card_, 6, 28, 50, 56, COL_CARD);
    lv_obj_set_style_bg_opa(mascot_box_, LV_OPA_TRANSP, 0);

    // Cat ears (triangles approximated cleanly with tilted/rounded shapes)
    ear_l_ = MakeRect(mascot_box_, 9, 4, 11, 14, COL_MOCHI, 4);
    ear_r_ = MakeRect(mascot_box_, 30, 4, 11, 14, COL_MOCHI, 4);
    MakeRect(ear_l_, 3, 4, 5, 7, COL_CHEEK, 2);
    MakeRect(ear_r_, 3, 4, 5, 7, COL_CHEEK, 2);

    // Mochi round head/body
    head_ = MakeRect(mascot_box_, 7, 13, 36, 34, COL_MOCHI, 17);

    // Rosy cheeks
    cheek_l_ = MakeRect(head_, 4, 19, 6, 5, COL_CHEEK, 3);
    cheek_r_ = MakeRect(head_, 26, 19, 6, 5, COL_CHEEK, 3);

    // Eyes
    eye_l_ = MakeRect(head_, 9, 12, 5, 5, COL_INK, 3);
    eye_r_ = MakeRect(head_, 22, 12, 5, 5, COL_INK, 3);

    // Mouth
    mouth_ = MakeRect(head_, 15, 22, 6, 3, COL_INK, 2);

    // Medical mask (visible only when CO2 >= 1800)
    mask_ = MakeCard(head_, 8, 17, 20, 12, 0xBAE6FD, COL_HUM, 3);
    lv_obj_add_flag(mask_, LV_OBJ_FLAG_HIDDEN);

    // Sweat drop (visible when CO2 1200..1799)
    sweat_ = MakeRect(mascot_box_, 41, 16, 5, 7, COL_HUM, 3);
    lv_obj_add_flag(sweat_, LV_OBJ_FLAG_HIDDEN);

    // Mood pill at bottom of left card
    mood_pill_ = MakeRect(co2_left_card_, 4, 94, 52, 20, COL_WAIT, 5);
    lbl_mood_ = lv_label_create(mood_pill_);
    lv_obj_set_width(lbl_mood_, 48);
    lv_obj_set_style_text_font(lbl_mood_, &font_puhui_basic_14_1, 0);
    lv_obj_set_style_text_color(lbl_mood_, lv_color_hex(COL_INK), 0);
    lv_obj_set_style_text_align(lbl_mood_, LV_TEXT_ALIGN_CENTER, 0);
    lv_label_set_long_mode(lbl_mood_, LV_LABEL_LONG_SCROLL_CIRCULAR);
    lv_label_set_text(lbl_mood_, "ĐỢI HA");
    lv_obj_center(lbl_mood_);

    // Top-Right Card: CO2 ppm (x=70, y=4, w=86, h=66)
    lv_obj_t* co2_card = MakeCard(view_co2_, 70, 4, 86, 66, COL_CARD, COL_BORDER, 6);
    lv_obj_t* lbl_co2_t = lv_label_create(co2_card);
    lv_obj_set_style_text_font(lbl_co2_t, &lv_font_montserrat_10, 0);
    lv_obj_set_style_text_color(lbl_co2_t, lv_color_hex(COL_TEXT_DIM), 0);
    lv_label_set_text(lbl_co2_t, "CO2");
    lv_obj_set_pos(lbl_co2_t, 7, 5);

    lv_obj_t* lbl_ppm = lv_label_create(co2_card);
    lv_obj_set_style_text_font(lbl_ppm, &lv_font_montserrat_10, 0);
    lv_obj_set_style_text_color(lbl_ppm, lv_color_hex(COL_TEXT_DIM), 0);
    lv_label_set_text(lbl_ppm, "ppm");
    lv_obj_align(lbl_ppm, LV_ALIGN_TOP_RIGHT, -6, 5);

    lbl_co2_val_ = lv_label_create(co2_card);
    lv_obj_set_style_text_font(lbl_co2_val_, &lv_font_montserrat_22, 0);
    lv_obj_set_style_text_color(lbl_co2_val_, lv_color_hex(COL_WAIT), 0);
    lv_label_set_text(lbl_co2_val_, "---");
    lv_obj_align(lbl_co2_val_, LV_ALIGN_CENTER, 0, -1);

    bar_co2_ = lv_bar_create(co2_card);
    lv_obj_set_size(bar_co2_, 74, 6);
    lv_obj_align(bar_co2_, LV_ALIGN_BOTTOM_MID, 0, -7);
    lv_bar_set_range(bar_co2_, 400, 2200);
    lv_bar_set_value(bar_co2_, 400, LV_ANIM_OFF);
    lv_obj_set_style_bg_color(bar_co2_, lv_color_hex(COL_CARD_IN), LV_PART_MAIN);
    lv_obj_set_style_bg_opa(bar_co2_, LV_OPA_COVER, LV_PART_MAIN);
    lv_obj_set_style_radius(bar_co2_, 3, LV_PART_MAIN);
    lv_obj_set_style_bg_color(bar_co2_, lv_color_hex(COL_WAIT), LV_PART_INDICATOR);
    lv_obj_set_style_radius(bar_co2_, 3, LV_PART_INDICATOR);

    // Bottom-Right Left Card: Temperature (x=70, y=74, w=41, h=50)
    lv_obj_t* temp_card = MakeCard(view_co2_, 70, 74, 41, 50, COL_CARD, COL_BORDER, 6);
    lv_obj_t* lbl_t_hdr = lv_label_create(temp_card);
    lv_obj_set_style_text_font(lbl_t_hdr, &lv_font_montserrat_10, 0);
    lv_obj_set_style_text_color(lbl_t_hdr, lv_color_hex(COL_TEXT_DIM), 0);
    lv_label_set_text(lbl_t_hdr, "TEMP");
    lv_obj_align(lbl_t_hdr, LV_ALIGN_TOP_MID, 0, 5);

    lbl_temp_val_ = lv_label_create(temp_card);
    lv_obj_set_style_text_font(lbl_temp_val_, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(lbl_temp_val_, lv_color_hex(COL_TEMP), 0);
    lv_label_set_text(lbl_temp_val_, "--.-");
    lv_obj_align(lbl_temp_val_, LV_ALIGN_CENTER, 0, 6);

    // Bottom-Right Right Card: Humidity (x=115, y=74, w=41, h=50)
    lv_obj_t* hum_card = MakeCard(view_co2_, 115, 74, 41, 50, COL_CARD, COL_BORDER, 6);
    lv_obj_t* lbl_h_hdr = lv_label_create(hum_card);
    lv_obj_set_style_text_font(lbl_h_hdr, &lv_font_montserrat_10, 0);
    lv_obj_set_style_text_color(lbl_h_hdr, lv_color_hex(COL_TEXT_DIM), 0);
    lv_label_set_text(lbl_h_hdr, "HUM");
    lv_obj_align(lbl_h_hdr, LV_ALIGN_TOP_MID, 0, 5);

    lbl_hum_val_ = lv_label_create(hum_card);
    lv_obj_set_style_text_font(lbl_hum_val_, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(lbl_hum_val_, lv_color_hex(COL_HUM), 0);
    lv_label_set_text(lbl_hum_val_, "--%");
    lv_obj_align(lbl_hum_val_, LV_ALIGN_CENTER, 0, 6);

    // =========================================================================
    // VIEW 2: BAMBU LAB A1 MINI 3D PRINTER DASHBOARD (160x128)
    // =========================================================================
    view_a1_ = MakeRect(container_, 0, 0, 160, 128, COL_BG);
    lv_obj_add_flag(view_a1_, LV_OBJ_FLAG_HIDDEN);

    // Row 1: Filename Marquee Bar (x=4, y=4, w=152, h=20)
    a1_top_card_ = MakeCard(view_a1_, 4, 4, 152, 20, COL_CARD, COL_BAMBU, 5);
    a1_badge_ = MakeRect(a1_top_card_, 2, 2, 20, 14, COL_BAMBU, 3);
    lv_obj_t* lbl_a1_b = lv_label_create(a1_badge_);
    lv_obj_set_style_text_font(lbl_a1_b, &lv_font_montserrat_10, 0);
    lv_obj_set_style_text_color(lbl_a1_b, lv_color_hex(COL_INK), 0);
    lv_label_set_text(lbl_a1_b, "A1");
    lv_obj_center(lbl_a1_b);

    lbl_a1_task_ = lv_label_create(a1_top_card_);
    lv_obj_set_pos(lbl_a1_task_, 25, 1);
    lv_obj_set_width(lbl_a1_task_, 122);
    lv_obj_set_style_text_font(lbl_a1_task_, &font_puhui_basic_14_1, 0);
    lv_obj_set_style_text_color(lbl_a1_task_, lv_color_hex(COL_TEXT_MAIN), 0);
    lv_label_set_long_mode(lbl_a1_task_, LV_LABEL_LONG_SCROLL_CIRCULAR);
    lv_label_set_text(lbl_a1_task_, "Bambu Lab A1 Mini");

    // Row 2 Left: Animated A1 Mini (x=4, y=28, w=54, h=66)
    a1_anim_card_ = MakeCard(view_a1_, 4, 28, 54, 66, COL_CARD, COL_BAMBU, 5);
    // Base & PEI bed
    MakeRect(a1_anim_card_, 5, 44, 44, 4, 0x55627C, 1);
    MakeRect(a1_anim_card_, 14, 42, 29, 2, COL_PEI, 0);
    // Z-pillar
    MakeRect(a1_anim_card_, 6, 6, 5, 38, COL_STEEL, 1);
    // Growing 3D printed object
    a1_obj_fill_ = MakeRect(a1_anim_card_, 19, 40, 19, 2, COL_BAMBU, 0);
    // X-axis gantry arm
    a1_arm_ = MakeRect(a1_anim_card_, 11, 28, 37, 3, 0xC3D0E4, 1);
    // Toolhead
    a1_head_ = MakeRect(a1_anim_card_, 25, 25, 9, 9, COL_TEXT_MAIN, 2);
    MakeRect(a1_head_, 3, 3, 3, 3, COL_BAMBU, 1);

    lbl_a1_status_ = lv_label_create(a1_anim_card_);
    lv_obj_set_width(lbl_a1_status_, 50);
    lv_obj_set_style_text_font(lbl_a1_status_, &font_puhui_basic_14_1, 0);
    lv_obj_set_style_text_color(lbl_a1_status_, lv_color_hex(COL_BAMBU), 0);
    lv_obj_set_style_text_align(lbl_a1_status_, LV_TEXT_ALIGN_CENTER, 0);
    lv_label_set_long_mode(lbl_a1_status_, LV_LABEL_LONG_SCROLL_CIRCULAR);
    lv_label_set_text(lbl_a1_status_, "ĐANG IN");
    lv_obj_align(lbl_a1_status_, LV_ALIGN_BOTTOM_MID, 0, -2);

    // Row 2 Right: Progress + Time + Layer (x=62, y=28, w=94, h=66)
    lv_obj_t* a1_prog_card = MakeCard(view_a1_, 62, 28, 94, 66, COL_CARD, COL_BORDER, 5);
    lbl_a1_prog_ = lv_label_create(a1_prog_card);
    lv_obj_set_style_text_font(lbl_a1_prog_, &lv_font_montserrat_22, 0);
    lv_obj_set_style_text_color(lbl_a1_prog_, lv_color_hex(COL_BAMBU), 0);
    lv_label_set_text(lbl_a1_prog_, "0%");
    lv_obj_align(lbl_a1_prog_, LV_ALIGN_TOP_MID, 0, 4);

    bar_a1_ = lv_bar_create(a1_prog_card);
    lv_obj_set_size(bar_a1_, 80, 7);
    lv_obj_align(bar_a1_, LV_ALIGN_CENTER, 0, 2);
    lv_bar_set_range(bar_a1_, 0, 100);
    lv_bar_set_value(bar_a1_, 0, LV_ANIM_OFF);
    lv_obj_set_style_bg_color(bar_a1_, lv_color_hex(COL_CARD_IN), LV_PART_MAIN);
    lv_obj_set_style_bg_opa(bar_a1_, LV_OPA_COVER, LV_PART_MAIN);
    lv_obj_set_style_radius(bar_a1_, 3, LV_PART_MAIN);
    lv_obj_set_style_bg_color(bar_a1_, lv_color_hex(COL_BAMBU), LV_PART_INDICATOR);
    lv_obj_set_style_radius(bar_a1_, 3, LV_PART_INDICATOR);

    lbl_a1_rem_ = lv_label_create(a1_prog_card);
    lv_obj_set_style_text_font(lbl_a1_rem_, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(lbl_a1_rem_, lv_color_hex(COL_OK), 0);
    lv_label_set_text(lbl_a1_rem_, "--m");
    lv_obj_align(lbl_a1_rem_, LV_ALIGN_BOTTOM_LEFT, 6, -6);

    lbl_a1_layer_ = lv_label_create(a1_prog_card);
    lv_obj_set_style_text_font(lbl_a1_layer_, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(lbl_a1_layer_, lv_color_hex(COL_HUM), 0);
    lv_label_set_text(lbl_a1_layer_, "-/-");
    lv_obj_align(lbl_a1_layer_, LV_ALIGN_BOTTOM_RIGHT, -6, -6);

    // Row 3: NOZ | BED | CO2 (3 cards of 48x26)
    auto make_mini_stat = [&](int x, const char* title, lv_obj_t** out_lbl) {
        lv_obj_t* c = MakeCard(view_a1_, x, 98, 48, 26, COL_CARD, COL_BORDER, 5);
        lv_obj_t* t = lv_label_create(c);
        lv_obj_set_style_text_font(t, &lv_font_montserrat_10, 0);
        lv_obj_set_style_text_color(t, lv_color_hex(COL_TEXT_DIM), 0);
        lv_label_set_text(t, title);
        lv_obj_align(t, LV_ALIGN_TOP_MID, 0, 1);

        lv_obj_t* v = lv_label_create(c);
        lv_obj_set_style_text_font(v, &lv_font_montserrat_12, 0);
        lv_obj_set_style_text_color(v, lv_color_hex(COL_TEXT_MAIN), 0);
        lv_label_set_text(v, "--");
        lv_obj_align(v, LV_ALIGN_BOTTOM_MID, 0, -1);
        *out_lbl = v;
    };
    make_mini_stat(4, "NOZ", &lbl_a1_noz_);
    make_mini_stat(56, "BED", &lbl_a1_bed_);
    make_mini_stat(108, "CO2", &lbl_a1_co2_);

    anim_timer_ = lv_timer_create([](lv_timer_t* t) {
        auto* self = static_cast<WeatherUI*>(lv_timer_get_user_data(t));
        if (self) self->OnAnimTick();
    }, 250, this);
    lv_timer_pause(anim_timer_);
}

void WeatherUI::OnAnimTick() {
    if (!container_ || lv_obj_has_flag(container_, LV_OBJ_FLAG_HIDDEN)) {
        return;
    }
    anim_frame_ = (anim_frame_ + 1) % 3600;
    const int f = anim_frame_;

    if (cur_a1_active_) {
        int obj_h = (int)lroundf(22.0f * (cur_a1_prog_ / 100.0f));
        if (obj_h < 2) obj_h = 2;
        if (obj_h > 22) obj_h = 22;
        int obj_top = 42 - obj_h;
        lv_obj_set_pos(a1_obj_fill_, 19, obj_top);
        lv_obj_set_size(a1_obj_fill_, 19, obj_h);

        int y_arm = obj_top - 10;
        if (y_arm < 8) y_arm = 8;
        if (y_arm > 30) y_arm = 30;
        lv_obj_set_pos(a1_arm_, 11, y_arm);

        int hx = 25;
        if (!cur_a1_paused_) {
            float tp = (f % 16) * (2.0f * 3.1415926f / 16.0f);
            hx = 25 + (int)lroundf(sinf(tp) * 8.0f);
        }
        lv_obj_set_pos(a1_head_, hx, y_arm - 3);
        return;
    }

    // Mochi-Cat bobbing & blinking
    float phase = (f % 16) * (2.0f * 3.1415926f / 16.0f);
    int bob = (int)lroundf(sinf(phase) * 2.0f);
    lv_obj_set_pos(mascot_box_, 6, 28 + bob);

    bool blink = (f % 24 >= 22);
    if (blink || cur_mood_ == 1) {
        lv_obj_set_size(eye_l_, 6, 2);
        lv_obj_set_size(eye_r_, 6, 2);
        lv_obj_set_pos(eye_l_, 8, 13);
        lv_obj_set_pos(eye_r_, 22, 13);
    } else {
        int look = (cur_mood_ == 2 || cur_mood_ == 0)
            ? (((f / 12) % 3 == 1) ? 1 : (((f / 12) % 3 == 2) ? -1 : 0))
            : 0;
        lv_obj_set_size(eye_l_, 5, 5);
        lv_obj_set_size(eye_r_, 5, 5);
        lv_obj_set_pos(eye_l_, 9 + look, 12);
        lv_obj_set_pos(eye_r_, 22 + look, 12);
    }

    if (cur_mood_ == 3) {
        lv_obj_remove_flag(sweat_, LV_OBJ_FLAG_HIDDEN);
        lv_obj_set_pos(sweat_, 41, 14 + (f % 8));
    } else {
        lv_obj_add_flag(sweat_, LV_OBJ_FLAG_HIDDEN);
    }
}

void WeatherUI::ShowIdleCard(const IdleCardInfo& info) {
    if (!container_) return;

    lv_obj_remove_flag(container_, LV_OBJ_FLAG_HIDDEN);
    if (anim_timer_) lv_timer_resume(anim_timer_);

    cur_a1_active_ = info.a1_active;

    if (info.a1_active) {
        lv_obj_add_flag(view_co2_, LV_OBJ_FLAG_HIDDEN);
        lv_obj_remove_flag(view_a1_, LV_OBJ_FLAG_HIDDEN);

        bool is_pause = (info.a1_status == "pause");
        bool is_prep  = (info.a1_status == "prepare" || info.a1_status == "slicing");
        cur_a1_paused_ = is_pause;
        cur_a1_prog_ = info.a1_prog;

        uint32_t accent = is_pause ? COL_STUFFY : (is_prep ? COL_OK : COL_BAMBU);
        const char* st_txt = is_pause ? "TẠM DỪNG" : (is_prep ? "CHUẨN BỊ" : "ĐANG IN");

        lv_obj_set_style_border_color(a1_top_card_, lv_color_hex(accent), 0);
        lv_obj_set_style_bg_color(a1_badge_, lv_color_hex(accent), 0);
        lv_obj_set_style_border_color(a1_anim_card_, lv_color_hex(accent), 0);
        lv_obj_set_style_text_color(lbl_a1_status_, lv_color_hex(accent), 0);
        lv_obj_set_style_text_color(lbl_a1_prog_, lv_color_hex(accent), 0);
        lv_obj_set_style_bg_color(bar_a1_, lv_color_hex(accent), LV_PART_INDICATOR);

        const char* cur_t = lv_label_get_text(lbl_a1_task_);
        std::string next_t = info.a1_task.empty() ? "Bambu Lab A1 Mini" : info.a1_task;
        if (!cur_t || next_t != cur_t) {
            lv_label_set_text(lbl_a1_task_, next_t.c_str());
        }
        lv_label_set_text(lbl_a1_status_, st_txt);

        char buf[24];
        snprintf(buf, sizeof(buf), "%.0f%%", info.a1_prog);
        lv_label_set_text(lbl_a1_prog_, buf);
        lv_bar_set_value(bar_a1_, (int32_t)lroundf(info.a1_prog), LV_ANIM_OFF);

        if (info.a1_rem_min >= 60) {
            snprintf(buf, sizeof(buf), "%dh%02dm", info.a1_rem_min / 60, info.a1_rem_min % 60);
        } else if (info.a1_rem_min > 0) {
            snprintf(buf, sizeof(buf), "%dm", info.a1_rem_min);
        } else {
            snprintf(buf, sizeof(buf), "--m");
        }
        lv_label_set_text(lbl_a1_rem_, buf);

        if (info.a1_tot_l > 0) {
            snprintf(buf, sizeof(buf), "%d/%d", info.a1_cur_l, info.a1_tot_l);
        } else {
            snprintf(buf, sizeof(buf), "-/-");
        }
        lv_label_set_text(lbl_a1_layer_, buf);

        if (info.has_a1_noz) {
            snprintf(buf, sizeof(buf), "%.0f°", info.a1_noz);
            uint32_t nc = (info.a1_noz >= 150.0f) ? COL_BAD : ((info.a1_noz >= 50.0f) ? COL_TEMP : COL_TEXT_MAIN);
            lv_obj_set_style_text_color(lbl_a1_noz_, lv_color_hex(nc), 0);
        } else {
            snprintf(buf, sizeof(buf), "--");
            lv_obj_set_style_text_color(lbl_a1_noz_, lv_color_hex(COL_TEXT_DIM), 0);
        }
        lv_label_set_text(lbl_a1_noz_, buf);

        if (info.has_a1_bed) {
            snprintf(buf, sizeof(buf), "%.0f°", info.a1_bed);
            lv_obj_set_style_text_color(lbl_a1_bed_, lv_color_hex((info.a1_bed >= 50.0f) ? COL_OK : COL_TEXT_MAIN), 0);
        } else {
            snprintf(buf, sizeof(buf), "--");
            lv_obj_set_style_text_color(lbl_a1_bed_, lv_color_hex(COL_TEXT_DIM), 0);
        }
        lv_label_set_text(lbl_a1_bed_, buf);

        if (info.has_co2) {
            snprintf(buf, sizeof(buf), "%.0f", info.co2);
            uint32_t cc = (info.co2 < 800.0f) ? COL_FRESH : ((info.co2 < 1200.0f) ? COL_OK : ((info.co2 < 1800.0f) ? COL_STUFFY : COL_BAD));
            lv_obj_set_style_text_color(lbl_a1_co2_, lv_color_hex(cc), 0);
        } else {
            snprintf(buf, sizeof(buf), "---");
            lv_obj_set_style_text_color(lbl_a1_co2_, lv_color_hex(COL_TEXT_DIM), 0);
        }
        lv_label_set_text(lbl_a1_co2_, buf);
        return;
    }

    // Show CO2 Mochi-Cat View
    lv_obj_add_flag(view_a1_, LV_OBJ_FLAG_HIDDEN);
    lv_obj_remove_flag(view_co2_, LV_OBJ_FLAG_HIDDEN);

    bool wifi_ok = WifiStation::GetInstance().IsConnected();
    lv_obj_set_style_bg_color(wifi_dot_, lv_color_hex(wifi_ok ? COL_FRESH : COL_WAIT), 0);
    lv_label_set_text(lbl_time_, info.time_str.empty() ? "--:--" : info.time_str.c_str());

    int mood = 0;
    uint32_t mood_col = COL_WAIT;
    const char* mood_txt = "ĐỢI HA";
    if (!wifi_ok) {
        mood = 0;
        mood_col = COL_WAIT;
        mood_txt = "CHỜ WIFI";
    } else if (!info.ha_valid || !info.has_co2) {
        mood = 0;
        mood_col = COL_WAIT;
        mood_txt = "ĐỢI HA";
    } else if (info.co2 < 800.0f) {
        mood = 1;
        mood_col = COL_FRESH;
        mood_txt = "TƯƠI MÁT";
    } else if (info.co2 < 1200.0f) {
        mood = 2;
        mood_col = COL_OK;
        mood_txt = "ỔN ÁP";
    } else if (info.co2 < 1800.0f) {
        mood = 3;
        mood_col = COL_STUFFY;
        mood_txt = "HƠI BÍ";
    } else {
        mood = 4;
        mood_col = COL_BAD;
        mood_txt = "MỞ CỬA!";
    }
    cur_mood_ = mood;

    lv_obj_set_style_border_color(co2_left_card_, lv_color_hex(mood_col), 0);
    lv_obj_set_style_bg_color(mood_pill_, lv_color_hex(mood_col), 0);
    lv_label_set_text(lbl_mood_, mood_txt);

    if (mood == 4) {
        lv_obj_remove_flag(mask_, LV_OBJ_FLAG_HIDDEN);
        lv_obj_add_flag(mouth_, LV_OBJ_FLAG_HIDDEN);
    } else {
        lv_obj_add_flag(mask_, LV_OBJ_FLAG_HIDDEN);
        lv_obj_remove_flag(mouth_, LV_OBJ_FLAG_HIDDEN);
    }

    char buf[24];
    if (info.has_co2) {
        snprintf(buf, sizeof(buf), "%.0f", info.co2);
        lv_label_set_text(lbl_co2_val_, buf);
        int32_t clamped = (int32_t)lroundf(info.co2);
        if (clamped < 480) clamped = 480;
        if (clamped > 2200) clamped = 2200;
        lv_bar_set_value(bar_co2_, clamped, LV_ANIM_OFF);
    } else {
        lv_label_set_text(lbl_co2_val_, "---");
        lv_bar_set_value(bar_co2_, 400, LV_ANIM_OFF);
    }
    lv_obj_set_style_text_color(lbl_co2_val_, lv_color_hex(mood_col), 0);
    lv_obj_set_style_bg_color(bar_co2_, lv_color_hex(mood_col), LV_PART_INDICATOR);

    if (info.has_temp) {
        snprintf(buf, sizeof(buf), "%.1f°", info.ha_temp);
        uint32_t tc = (info.ha_temp < 22.0f) ? COL_COOL : ((info.ha_temp > 30.0f) ? COL_BAD : COL_TEMP);
        lv_obj_set_style_text_color(lbl_temp_val_, lv_color_hex(tc), 0);
    } else {
        snprintf(buf, sizeof(buf), "--.-");
        lv_obj_set_style_text_color(lbl_temp_val_, lv_color_hex(COL_TEXT_DIM), 0);
    }
    lv_label_set_text(lbl_temp_val_, buf);

    if (info.has_hum) {
        snprintf(buf, sizeof(buf), "%.0f%%", info.ha_hum);
        lv_obj_set_style_text_color(lbl_hum_val_, lv_color_hex(COL_HUM), 0);
    } else {
        snprintf(buf, sizeof(buf), "--%%");
        lv_obj_set_style_text_color(lbl_hum_val_, lv_color_hex(COL_TEXT_DIM), 0);
    }
    lv_label_set_text(lbl_hum_val_, buf);
}

void WeatherUI::HideIdleCard() {
    if (anim_timer_) {
        lv_timer_pause(anim_timer_);
    }
    if (container_) {
        lv_obj_add_flag(container_, LV_OBJ_FLAG_HIDDEN);
    }
}
"""
    cc_path.write_text(cc_content, encoding="utf-8")
    print(f"[OK] Wrote {cc_path}")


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

    # 3. Wake backlight immediately when leaving Idle state.
    old_set_state = (
        "#ifdef CONFIG_WEATHER_IDLE_DISPLAY_ENABLE\n"
        "    // --- [ADD HIDDEN/SHOWABLE LOGIC FOR IDLE SCREEN] ---\n"
        "    if (state != kDeviceStateIdle) {\n"
        "        // If not Idle, hide the idle screen\n"
        '        ESP_LOGI(TAG, "Hiding idle screen due to state change: %s -> %s", \n'
        "                STATE_STRINGS[previous_state], STATE_STRINGS[state]);\n"
        "        display->HideIdleCard();\n"
        "    }\n"
        "    // -----------------------------\n"
        "#endif"
    )
    new_set_state = (
        "#ifdef CONFIG_WEATHER_IDLE_DISPLAY_ENABLE\n"
        "    if (state != kDeviceStateIdle) {\n"
        "        if (auto* bl = board.GetBacklight()) {\n"
        "            if (bl->brightness() == 0) {\n"
        "                bl->SetBrightness(100);\n"
        "            }\n"
        "        }\n"
        "        display->HideIdleCard();\n"
        "    }\n"
        "#endif"
    )
    text = replace_exact(text, old_set_state, new_set_state, "application.cc:set_device_state_backlight")

    # 4. Replace StartWeatherIdleTask & UpdateIdleDisplay for HAOS 3s polling + Smart Backlight
    old_weather_task = (
        "void Application::StartWeatherIdleTask() {\n"
        "    xTaskCreate([](void* arg) {\n"
        "        Application* app = static_cast<Application*>(arg);\n"
        "        int tick_count = 0;\n"
        "        while (true) {\n"
        "            vTaskDelay(pdMS_TO_TICKS(1000));\n"
        "            tick_count++;\n"
        "\n"
        "            if (app->GetDeviceState() == kDeviceStateIdle) {\n"
        "                if (app->IsMediaPlaying()) {\n"
        "                    // When music/radio is playing, hide the idle screen\n"
        "                    auto display = Board::GetInstance().GetDisplay();\n"
        "                    display->HideIdleCard();\n"
        "                } else {\n"
        "                    // Update the clock every second\n"
        "                    app->UpdateIdleDisplay();\n"
        "\n"
        "                    // Weather fetch logic: call at the 5th second after boot OR every 30 minutes (1800 seconds)\n"
        "                    if (tick_count == 5 || tick_count % 1800 == 0) {\n"
        '                        ESP_LOGI(TAG, "Khoi tao Task lay thoi tiet...");\n'
        "                        auto& weather_service = WeatherService::GetInstance();\n"
        "                        if (weather_service.FetchWeatherData()) {\n"
        "                            app->UpdateIdleDisplay();\n"
        "                        }\n"
        "                    }\n"
        "                }\n"
        "            }\n"
        "        }\n"
        "        vTaskDelete(NULL);\n"
        '    }, "weather_idle_task", 1024 * 6, this, 2, &weather_idle_task_handle_);\n'
        "}"
    )
    new_weather_task = (
        "void Application::StartWeatherIdleTask() {\n"
        "    xTaskCreate([](void* arg) {\n"
        "        Application* app = static_cast<Application*>(arg);\n"
        "        int tick_count = 0;\n"
        "        while (true) {\n"
        "            vTaskDelay(pdMS_TO_TICKS(1000));\n"
        "            tick_count++;\n"
        "\n"
        "            auto& weather_service = WeatherService::GetInstance();\n"
        "            if (tick_count == 2 || tick_count % 3 == 0) {\n"
        "                weather_service.FetchWeatherData();\n"
        "            }\n"
        "\n"
        "            auto& board = Board::GetInstance();\n"
        "            auto* bl = board.GetBacklight();\n"
        "            auto display = board.GetDisplay();\n"
        "\n"
        "            if (app->GetDeviceState() != kDeviceStateIdle || app->IsMediaPlaying()) {\n"
        "                if (bl && bl->brightness() == 0) {\n"
        "                    bl->SetBrightness(100);\n"
        "                }\n"
        "                if (app->GetDeviceState() == kDeviceStateIdle && app->IsMediaPlaying()) {\n"
        "                    display->HideIdleCard();\n"
        "                }\n"
        "                continue;\n"
        "            }\n"
        "\n"
        "            const auto& info = weather_service.GetWeatherInfo();\n"
        "            if (info.ha_valid && !info.pc_on) {\n"
        "                if (bl && bl->brightness() > 0) {\n"
        "                    bl->SetBrightness(0);\n"
        "                }\n"
        "            } else {\n"
        "                if (bl && bl->brightness() == 0) {\n"
        "                    bl->SetBrightness(100);\n"
        "                }\n"
        "                app->UpdateIdleDisplay();\n"
        "            }\n"
        "        }\n"
        "        vTaskDelete(NULL);\n"
        '    }, "weather_idle_task", 1024 * 6, this, 2, &weather_idle_task_handle_);\n'
        "}"
    )
    text = replace_exact(text, old_weather_task, new_weather_task, "application.cc:StartWeatherIdleTask")

    old_update_idle_end = (
        "    auto display = Board::GetInstance().GetDisplay();\n"
        "    display->ShowIdleCard(card);\n"
        "}\n"
        "#endif"
    )
    new_update_idle_end = (
        "    card.ha_valid = weather_info.ha_valid;\n"
        "    card.pc_on = weather_info.pc_on;\n"
        "    card.time_str = weather_info.time_str;\n"
        "    card.has_co2 = weather_info.has_co2;\n"
        "    card.co2 = weather_info.co2;\n"
        "    card.has_temp = weather_info.has_temp;\n"
        "    card.ha_temp = weather_info.ha_temp;\n"
        "    card.has_hum = weather_info.has_hum;\n"
        "    card.ha_hum = weather_info.ha_hum;\n"
        "    card.a1_active = weather_info.a1_active;\n"
        "    card.a1_status = weather_info.a1_status;\n"
        "    card.a1_prog = weather_info.a1_prog;\n"
        "    card.a1_rem_min = weather_info.a1_rem_min;\n"
        "    card.a1_cur_l = weather_info.a1_cur_l;\n"
        "    card.a1_tot_l = weather_info.a1_tot_l;\n"
        "    card.has_a1_noz = weather_info.has_a1_noz;\n"
        "    card.a1_noz = weather_info.a1_noz;\n"
        "    card.has_a1_bed = weather_info.has_a1_bed;\n"
        "    card.a1_bed = weather_info.a1_bed;\n"
        "    card.a1_task = weather_info.a1_task;\n"
        "\n"
        "    auto display = Board::GetInstance().GetDisplay();\n"
        "    display->ShowIdleCard(card);\n"
        "}\n"
        "#endif"
    )
    text = replace_exact(text, old_update_idle_end, new_update_idle_end, "application.cc:UpdateIdleDisplay")

    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 apply_patches.py <path-to-xiaozhi-src>", file=sys.stderr)
        return 1

    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        print(f"Error: directory not found: {root}", file=sys.stderr)
        return 1

    patch_board_config_h(root)
    patch_compact_wifi_board_lcd(root)
    patch_board_config_json(root)
    patch_main_cmakelists(root)
    patch_weather_model_h(root)
    patch_weather_service_cc(root)
    patch_weather_ui(root)
    patch_application_cc(root)
    print("All patches applied cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
