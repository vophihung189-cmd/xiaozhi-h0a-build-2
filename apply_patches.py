#!/usr/bin/env python3
"""
Apply custom patches to TienHuyIoT/xiaozhi-esp32_vietnam (develop_vn branch)
for YD-ESP32-S3 (N16R8) + Google Home Mini H0A + 1.8" TFT ST7735 160x128 (bread-compact-wifi-lcd):
1. Configure bread-compact-wifi-lcd pins (SPI2_HOST IOMUX: GPIO 8/9/10/11/12/13, Mic Switch: GPIO 47, Vol: GPIO 39/40).
2. Configure ST7735 160x128 landscape BGR at 10MHz with full ST7735 init sequence, disable virtual LampController.
3. Keep 10s post-answer follow-up listening + silent idle timeout.
4. Replace Weather Idle UI with 2-in-1 CO2 Cute (Mochi-Cat) + Temp/Hum/Clock + Bambu A1 Mini
   fetching from local HAOS add-on (http://192.168.1.29:8109/api/screen_status) + smart PC backlight.
5. Configure Vietnamese + Jarvis wake word + no wake greeting.
"""

from __future__ import annotations

import json
import shutil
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
        "#define DISPLAY_SPI_HOST      SPI2_HOST\n"
        "#define DISPLAY_BACKLIGHT_PIN GPIO_NUM_13\n"
        "#define DISPLAY_MOSI_PIN      GPIO_NUM_11\n"
        "#define DISPLAY_MISO_PIN      GPIO_NUM_NC\n"
        "#define DISPLAY_CLK_PIN       GPIO_NUM_12\n"
        "#define DISPLAY_DC_PIN        GPIO_NUM_8\n"
        "#define DISPLAY_RST_PIN       GPIO_NUM_9\n"
        "#define DISPLAY_CS_PIN        GPIO_NUM_10\n"
        "\n"
        "#define RF433_TX_GPIO         GPIO_NUM_17\n"
        "#define RF433_RX_GPIO         GPIO_NUM_18"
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
        "#define DISPLAY_MIRROR_X false\n"
        "#define DISPLAY_MIRROR_Y false\n"
        "#define DISPLAY_SWAP_XY false\n"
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

    old_inc = "#include <driver/spi_common.h>"
    new_inc = (
        "#include <driver/spi_common.h>\n"
        "#include <driver/spi_master.h>\n"
        "#include <driver/gpio.h>\n"
        "#include <esp_heap_caps.h>\n"
        "#include <esp_rom_sys.h>\n"
        "#include <esp_lcd_panel_interface.h>\n"
        "#include <esp_lcd_panel_io_interface.h>\n"
        "#include <freertos/FreeRTOS.h>\n"
        "#include <freertos/task.h>\n"
        "#include <algorithm>\n"
        "#include <cstring>"
    )
    text = replace_exact(text, old_inc, new_inc, "compact_wifi_board_lcd.cc:freertos_inc")

    old_class = "class CompactWifiBoardLCD : public WifiBoard {"
    new_class = r"""namespace {
struct St7735EsphomeIo {
    esp_lcd_panel_io_t base;
    spi_device_handle_t spi;
    gpio_num_t cs_pin;
    gpio_num_t dc_pin;
    uint8_t* dma_buf;
    esp_lcd_panel_io_color_trans_done_cb_t on_color_trans_done;
    void* user_ctx;
};

struct St7735EsphomePanel {
    esp_lcd_panel_t base;
    St7735EsphomeIo* io;
    gpio_num_t rst_pin;
};

static void st7735_spi_write(St7735EsphomeIo* io, const uint8_t* data, size_t len) {
    while (len > 0) {
        spi_transaction_t t = {};
        if (len <= 4) {
            t.flags = SPI_TRANS_USE_TXDATA;
            t.length = len * 8;
            memcpy(t.tx_data, data, len);
            ESP_ERROR_CHECK(spi_device_polling_start(io->spi, &t, portMAX_DELAY));
            ESP_ERROR_CHECK(spi_device_polling_end(io->spi, portMAX_DELAY));
            break;
        }
        size_t chunk = std::min<size_t>(len, 4092);
        if (data != io->dma_buf) {
            memcpy(io->dma_buf, data, chunk);
        }
        t.length = chunk * 8;
        t.tx_buffer = io->dma_buf;
        ESP_ERROR_CHECK(spi_device_polling_start(io->spi, &t, portMAX_DELAY));
        ESP_ERROR_CHECK(spi_device_polling_end(io->spi, portMAX_DELAY));
        data += chunk;
        len -= chunk;
    }
}

static void st7735_cmd(St7735EsphomeIo* io, uint8_t cmd) {
    gpio_set_level(io->dc_pin, 0);
    esp_rom_delay_us(2);
    gpio_set_level(io->cs_pin, 0);
    esp_rom_delay_us(2);
    st7735_spi_write(io, &cmd, 1);
    esp_rom_delay_us(3);
    gpio_set_level(io->cs_pin, 1);
    esp_rom_delay_us(2);
    gpio_set_level(io->dc_pin, 1);
}

static void st7735_data(St7735EsphomeIo* io, const uint8_t* data, size_t len) {
    if (!data || len == 0) return;
    gpio_set_level(io->dc_pin, 1);
    esp_rom_delay_us(2);
    gpio_set_level(io->cs_pin, 0);
    esp_rom_delay_us(2);
    st7735_spi_write(io, data, len);
    esp_rom_delay_us(3);
    gpio_set_level(io->cs_pin, 1);
    esp_rom_delay_us(2);
}

static void st7735_send_cmd(St7735EsphomeIo* io, uint8_t cmd, const uint8_t* data, size_t len) {
    st7735_cmd(io, cmd);
    if (data && len > 0) {
        st7735_data(io, data, len);
    }
}

static esp_err_t st7735_io_rx_param(esp_lcd_panel_io_t* io, int lcd_cmd, void* param, size_t param_size) {
    (void)io; (void)lcd_cmd; (void)param; (void)param_size;
    return ESP_ERR_NOT_SUPPORTED;
}

static esp_err_t st7735_io_tx_param(esp_lcd_panel_io_t* io_h, int lcd_cmd, const void* param, size_t param_size) {
    auto* io = reinterpret_cast<St7735EsphomeIo*>(io_h);
    ESP_ERROR_CHECK(spi_device_acquire_bus(io->spi, portMAX_DELAY));
    if (lcd_cmd >= 0) {
        st7735_cmd(io, static_cast<uint8_t>(lcd_cmd));
    }
    if (param && param_size > 0) {
        st7735_data(io, static_cast<const uint8_t*>(param), param_size);
    }
    spi_device_release_bus(io->spi);
    return ESP_OK;
}

static esp_err_t st7735_io_tx_color(esp_lcd_panel_io_t* io_h, int lcd_cmd, const void* color, size_t color_size) {
    auto* io = reinterpret_cast<St7735EsphomeIo*>(io_h);
    ESP_ERROR_CHECK(spi_device_acquire_bus(io->spi, portMAX_DELAY));
    if (lcd_cmd >= 0) {
        st7735_cmd(io, static_cast<uint8_t>(lcd_cmd));
    }
    if (color && color_size > 0) {
        st7735_data(io, static_cast<const uint8_t*>(color), color_size);
    }
    spi_device_release_bus(io->spi);
    if (io->on_color_trans_done) {
        io->on_color_trans_done(&io->base, nullptr, io->user_ctx);
    }
    return ESP_OK;
}

static esp_err_t st7735_io_register_cbs(esp_lcd_panel_io_t* io_h, const esp_lcd_panel_io_callbacks_t* cbs, void* user_ctx) {
    auto* io = reinterpret_cast<St7735EsphomeIo*>(io_h);
    io->on_color_trans_done = cbs ? cbs->on_color_trans_done : nullptr;
    io->user_ctx = user_ctx;
    return ESP_OK;
}

static esp_err_t st7735_io_del(esp_lcd_panel_io_t* io_h) {
    auto* io = reinterpret_cast<St7735EsphomeIo*>(io_h);
    if (io->spi) {
        spi_bus_remove_device(io->spi);
    }
    if (io->dma_buf) {
        heap_caps_free(io->dma_buf);
    }
    heap_caps_free(io);
    return ESP_OK;
}

static esp_err_t st7735_panel_reset(esp_lcd_panel_t* panel_h) {
    auto* p = reinterpret_cast<St7735EsphomePanel*>(panel_h);
    if (p->rst_pin != GPIO_NUM_NC) {
        gpio_set_level(p->rst_pin, 0);
        vTaskDelay(pdMS_TO_TICKS(20));
        gpio_set_level(p->rst_pin, 1);
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    return ESP_OK;
}

static esp_err_t st7735_panel_init(esp_lcd_panel_t* panel_h) {
    auto* p = reinterpret_cast<St7735EsphomePanel*>(panel_h);
    auto* io = p->io;
    ESP_ERROR_CHECK(spi_device_acquire_bus(io->spi, portMAX_DELAY));

    // Exact INITCMD_ST7735 from man-hinh-co2-cute (no 0xB0 RAMCTRL!)
    st7735_send_cmd(io, 0x01, nullptr, 0); // SWRESET
    vTaskDelay(pdMS_TO_TICKS(10));
    st7735_send_cmd(io, 0x11, nullptr, 0); // SLPOUT
    vTaskDelay(pdMS_TO_TICKS(10));

    const uint8_t pixfmt[]  = {0x05};
    const uint8_t frmctr1[] = {0x01, 0x2C, 0x2D};
    const uint8_t frmctr2[] = {0x01, 0x2C, 0x2D};
    const uint8_t frmctr3[] = {0x01, 0x2C, 0x2D, 0x01, 0x2C, 0x2D};
    const uint8_t invctr[]  = {0x07};
    const uint8_t pwctr1[]  = {0xA2, 0x02, 0x84};
    const uint8_t pwctr2[]  = {0xC5};
    const uint8_t pwctr3[]  = {0x0A, 0x00};
    const uint8_t pwctr4[]  = {0x8A, 0x2A};
    const uint8_t pwctr5[]  = {0x8A, 0xEE};
    const uint8_t vmctr1[]  = {0x0E};
    const uint8_t gmctrp1[] = {0x02, 0x1C, 0x07, 0x12, 0x37, 0x32, 0x29, 0x2D,
                               0x29, 0x25, 0x2B, 0x39, 0x00, 0x01, 0x03, 0x10};
    const uint8_t gmctrn1[] = {0x03, 0x1D, 0x07, 0x06, 0x2E, 0x2C, 0x29, 0x2D,
                               0x2E, 0x2E, 0x37, 0x3F, 0x00, 0x00, 0x02, 0x10};
    const uint8_t madctl_rgb[] = {0x00}; // RGB, MV=0, MX=0, MY=0 (SW 90-deg rotation)

    st7735_send_cmd(io, 0x3A, pixfmt, sizeof(pixfmt));
    st7735_send_cmd(io, 0xB1, frmctr1, sizeof(frmctr1));
    st7735_send_cmd(io, 0xB2, frmctr2, sizeof(frmctr2));
    st7735_send_cmd(io, 0xB3, frmctr3, sizeof(frmctr3));
    st7735_send_cmd(io, 0xB4, invctr, sizeof(invctr));
    st7735_send_cmd(io, 0xC0, pwctr1, sizeof(pwctr1));
    st7735_send_cmd(io, 0xC1, pwctr2, sizeof(pwctr2));
    st7735_send_cmd(io, 0xC2, pwctr3, sizeof(pwctr3));
    st7735_send_cmd(io, 0xC3, pwctr4, sizeof(pwctr4));
    st7735_send_cmd(io, 0xC4, pwctr5, sizeof(pwctr5));
    st7735_send_cmd(io, 0xC5, vmctr1, sizeof(vmctr1));
    st7735_send_cmd(io, 0xE0, gmctrp1, sizeof(gmctrp1));
    st7735_send_cmd(io, 0xE1, gmctrn1, sizeof(gmctrn1));
    st7735_send_cmd(io, 0x36, madctl_rgb, sizeof(madctl_rgb));
    st7735_send_cmd(io, 0x13, nullptr, 0); // NORON
    vTaskDelay(pdMS_TO_TICKS(10));
    st7735_send_cmd(io, 0x29, nullptr, 0); // DISPON
    vTaskDelay(pdMS_TO_TICKS(10));
    st7735_send_cmd(io, 0x36, madctl_rgb, sizeof(madctl_rgb));
    st7735_send_cmd(io, 0x20, nullptr, 0); // INVOFF

    spi_device_release_bus(io->spi);
    return ESP_OK;
}

static esp_err_t st7735_panel_draw_bitmap(esp_lcd_panel_t* panel_h, int x_start, int y_start, int x_end, int y_end, const void* color_data) {
    auto* p = reinterpret_cast<St7735EsphomePanel*>(panel_h);
    auto* io = p->io;
    int src_x0 = x_start;
    int src_y0 = y_start;
    int orig_w = x_end - x_start;

    if (x_start < 0) x_start = 0;
    if (y_start < 0) y_start = 0;
    if (x_end > 160) x_end = 160;
    if (y_end > 128) y_end = 128;

    if (x_start >= x_end || y_start >= y_end || orig_w <= 0 || !color_data || !io->dma_buf) {
        if (io->on_color_trans_done) {
            io->on_color_trans_done(&io->base, nullptr, io->user_ctx);
        }
        return ESP_OK;
    }

    int lh = y_end - y_start;
    int max_cols = std::max(1, 1920 / lh); // <= 3840 bytes per strip -> always 1 single DMA transfer per CS pulse
    const uint16_t* src = static_cast<const uint16_t*>(color_data);
    uint16_t* rot_buf = reinterpret_cast<uint16_t*>(io->dma_buf);

    ESP_ERROR_CHECK(spi_device_acquire_bus(io->spi, portMAX_DELAY));
    for (int cx = x_start; cx < x_end; cx += max_cols) {
        int cx_end = std::min(x_end, cx + max_cols);
        int pw = lh;
        int ph = cx_end - cx;
        uint8_t px1 = static_cast<uint8_t>(128 - y_end);
        uint8_t px2 = static_cast<uint8_t>(127 - y_start);
        uint8_t py1 = static_cast<uint8_t>(cx);
        uint8_t py2 = static_cast<uint8_t>(cx_end - 1);

        // Exact ESPHome rotation: 90 (px = 127 - ly, py = lx)
        for (int ry = 0; ry < ph; ++ry) {
            int lx = cx + ry;
            uint16_t* dst_row = rot_buf + ry * pw;
            for (int rx = 0; rx < pw; ++rx) {
                int ly = (y_end - 1) - rx;
                dst_row[rx] = src[(ly - src_y0) * orig_w + (lx - src_x0)];
            }
        }

        const uint8_t caset[4] = {0, px1, 0, px2};
        const uint8_t paset[4] = {0, py1, 0, py2};
        st7735_send_cmd(io, 0x2A, caset, 4);
        st7735_send_cmd(io, 0x2B, paset, 4);
        st7735_send_cmd(io, 0x2C, io->dma_buf, static_cast<size_t>(pw * ph * 2));
    }
    spi_device_release_bus(io->spi);

    if (io->on_color_trans_done) {
        io->on_color_trans_done(&io->base, nullptr, io->user_ctx);
    }
    return ESP_OK;
}

static esp_err_t st7735_panel_invert_color(esp_lcd_panel_t* panel_h, bool invert) {
    auto* p = reinterpret_cast<St7735EsphomePanel*>(panel_h);
    ESP_ERROR_CHECK(spi_device_acquire_bus(p->io->spi, portMAX_DELAY));
    st7735_send_cmd(p->io, invert ? 0x21 : 0x20, nullptr, 0);
    spi_device_release_bus(p->io->spi);
    return ESP_OK;
}

static esp_err_t st7735_panel_disp_on_off(esp_lcd_panel_t* panel_h, bool on) {
    auto* p = reinterpret_cast<St7735EsphomePanel*>(panel_h);
    ESP_ERROR_CHECK(spi_device_acquire_bus(p->io->spi, portMAX_DELAY));
    st7735_send_cmd(p->io, on ? 0x29 : 0x28, nullptr, 0);
    spi_device_release_bus(p->io->spi);
    return ESP_OK;
}

static esp_err_t st7735_panel_disp_sleep(esp_lcd_panel_t* panel_h, bool sleep) {
    auto* p = reinterpret_cast<St7735EsphomePanel*>(panel_h);
    ESP_ERROR_CHECK(spi_device_acquire_bus(p->io->spi, portMAX_DELAY));
    st7735_send_cmd(p->io, sleep ? 0x10 : 0x11, nullptr, 0);
    spi_device_release_bus(p->io->spi);
    vTaskDelay(pdMS_TO_TICKS(120));
    return ESP_OK;
}

static esp_err_t st7735_panel_noop_mirror(esp_lcd_panel_t*, bool, bool) { return ESP_OK; }
static esp_err_t st7735_panel_noop_swap(esp_lcd_panel_t*, bool) { return ESP_OK; }
static esp_err_t st7735_panel_noop_gap(esp_lcd_panel_t*, int, int) { return ESP_OK; }

static esp_err_t st7735_panel_del(esp_lcd_panel_t* panel_h) {
    auto* p = reinterpret_cast<St7735EsphomePanel*>(panel_h);
    heap_caps_free(p);
    return ESP_OK;
}
} // namespace

class CompactWifiBoardLCD : public WifiBoard {"""
    text = replace_exact(text, old_class, new_class, "compact_wifi_board_lcd.cc:st7735_driver")

    old_tx = "        buscfg.max_transfer_sz = DISPLAY_WIDTH * DISPLAY_HEIGHT * sizeof(uint16_t);"
    new_tx = "        buscfg.max_transfer_sz = 4092;"
    text = replace_exact(text, old_tx, new_tx, "compact_wifi_board_lcd.cc:max_transfer_sz")

    old_init_lcd = (
        "    void InitializeLcdDisplay() {\n"
        "        esp_lcd_panel_io_handle_t panel_io = nullptr;\n"
        "        esp_lcd_panel_handle_t panel = nullptr;\n"
        "        // LCD screen control IO initialization\n"
        "        ESP_LOGD(TAG, \"Install panel IO\");\n"
        "        esp_lcd_panel_io_spi_config_t io_config = {};\n"
        "        io_config.cs_gpio_num = DISPLAY_CS_PIN;\n"
        "        io_config.dc_gpio_num = DISPLAY_DC_PIN;\n"
        "        io_config.spi_mode = DISPLAY_SPI_MODE;\n"
        "        io_config.pclk_hz = 40 * 1000 * 1000;\n"
        "        io_config.trans_queue_depth = 10;\n"
        "        io_config.lcd_cmd_bits = 8;\n"
        "        io_config.lcd_param_bits = 8;\n"
        "        ESP_ERROR_CHECK(esp_lcd_new_panel_io_spi(DISPLAY_SPI_HOST, &io_config, &panel_io));\n"
        "\n"
        "        // Initialize LCD driver chip\n"
        "        ESP_LOGD(TAG, \"Install LCD driver\");\n"
        "        esp_lcd_panel_dev_config_t panel_config = {};\n"
        "        panel_config.reset_gpio_num = DISPLAY_RST_PIN;\n"
        "        panel_config.rgb_ele_order = DISPLAY_RGB_ORDER;\n"
        "        panel_config.bits_per_pixel = 16;\n"
        "#if defined(LCD_TYPE_ILI9341_SERIAL)\n"
        "        ESP_ERROR_CHECK(esp_lcd_new_panel_ili9341(panel_io, &panel_config, &panel));\n"
        "#elif defined(LCD_TYPE_ILI9488_SERIAL)\n"
        "        // https://github.com/atanisoft/esp_lcd_ili9488/blob/main/examples/lvgl/main/main.c#L67\n"
        "        constexpr size_t LV_BUFFER_SIZE = DISPLAY_WIDTH * 25;\n"
        "        ESP_ERROR_CHECK(esp_lcd_new_panel_ili9488(panel_io, &panel_config, LV_BUFFER_SIZE, &panel));\n"
        "#elif defined(LCD_TYPE_GC9A01_SERIAL)\n"
        "        ESP_ERROR_CHECK(esp_lcd_new_panel_gc9a01(panel_io, &panel_config, &panel));\n"
        "        gc9a01_vendor_config_t gc9107_vendor_config = {\n"
        "            .init_cmds = gc9107_lcd_init_cmds,\n"
        "            .init_cmds_size = sizeof(gc9107_lcd_init_cmds) / sizeof(gc9a01_lcd_init_cmd_t),\n"
        "        };        \n"
        "#else\n"
        "        ESP_ERROR_CHECK(esp_lcd_new_panel_st7789(panel_io, &panel_config, &panel));\n"
        "#endif\n"
        "        \n"
        "        esp_lcd_panel_reset(panel);\n"
        "\n"
        "        esp_lcd_panel_init(panel);\n"
        "        esp_lcd_panel_invert_color(panel, DISPLAY_INVERT_COLOR);\n"
        "        esp_lcd_panel_swap_xy(panel, DISPLAY_SWAP_XY);\n"
        "        esp_lcd_panel_mirror(panel, DISPLAY_MIRROR_X, DISPLAY_MIRROR_Y);\n"
        "#ifdef  LCD_TYPE_GC9A01_SERIAL\n"
        "        panel_config.vendor_config = &gc9107_vendor_config;\n"
        "#endif\n"
        "        display_ = new SpiLcdDisplay(panel_io, panel,\n"
        "                                    DISPLAY_WIDTH, DISPLAY_HEIGHT, DISPLAY_OFFSET_X, DISPLAY_OFFSET_Y, DISPLAY_MIRROR_X, DISPLAY_MIRROR_Y, DISPLAY_SWAP_XY);\n"
        "    }"
    )
    new_init_lcd = (
        "    void InitializeLcdDisplay() {\n"
        "        // Exact port of man-hinh-co2-cute ESPHome ST7735 polling SPI driver\n"
        "        auto cfg_out = [](gpio_num_t pin, int level) {\n"
        "            if (pin == GPIO_NUM_NC) return;\n"
        "            gpio_config_t io_conf = {};\n"
        "            io_conf.intr_type = GPIO_INTR_DISABLE;\n"
        "            io_conf.mode = GPIO_MODE_OUTPUT;\n"
        "            io_conf.pin_bit_mask = (1ULL << pin);\n"
        "            gpio_config(&io_conf);\n"
        "            gpio_set_drive_capability(pin, GPIO_DRIVE_CAP_0);\n"
        "            gpio_set_level(pin, level);\n"
        "        };\n"
        "        cfg_out(DISPLAY_CS_PIN, 1);\n"
        "        cfg_out(DISPLAY_DC_PIN, 1);\n"
        "        cfg_out(DISPLAY_RST_PIN, 1);\n"
        "\n"
        "        spi_device_interface_config_t devcfg = {};\n"
        "        devcfg.mode = DISPLAY_SPI_MODE;\n"
        "        devcfg.clock_speed_hz = 4 * 1000 * 1000;\n"
        "        devcfg.spics_io_num = -1;\n"
        "        devcfg.flags = 0;\n"
        "        devcfg.queue_size = 1;\n"
        "        spi_device_handle_t spi_dev = nullptr;\n"
        "        ESP_ERROR_CHECK(spi_bus_add_device(DISPLAY_SPI_HOST, &devcfg, &spi_dev));\n"
        "        // Dampen SCLK & MOSI slew rate (internal ~70-ohm series termination) after SPI init\n"
        "        gpio_set_drive_capability(DISPLAY_CLK_PIN, GPIO_DRIVE_CAP_0);\n"
        "        gpio_set_drive_capability(DISPLAY_MOSI_PIN, GPIO_DRIVE_CAP_0);\n"
        "\n"
        "        auto* io = static_cast<St7735EsphomeIo*>(heap_caps_calloc(1, sizeof(St7735EsphomeIo), MALLOC_CAP_8BIT));\n"
        "        io->spi = spi_dev;\n"
        "        io->cs_pin = DISPLAY_CS_PIN;\n"
        "        io->dc_pin = DISPLAY_DC_PIN;\n"
        "        io->dma_buf = static_cast<uint8_t*>(heap_caps_malloc(4092, MALLOC_CAP_DMA));\n"
        "        io->base.rx_param = st7735_io_rx_param;\n"
        "        io->base.tx_param = st7735_io_tx_param;\n"
        "        io->base.tx_color = st7735_io_tx_color;\n"
        "        io->base.del = st7735_io_del;\n"
        "        io->base.register_event_callbacks = st7735_io_register_cbs;\n"
        "\n"
        "        auto* p = static_cast<St7735EsphomePanel*>(heap_caps_calloc(1, sizeof(St7735EsphomePanel), MALLOC_CAP_8BIT));\n"
        "        p->io = io;\n"
        "        p->rst_pin = DISPLAY_RST_PIN;\n"
        "        p->base.reset = st7735_panel_reset;\n"
        "        p->base.init = st7735_panel_init;\n"
        "        p->base.del = st7735_panel_del;\n"
        "        p->base.draw_bitmap = st7735_panel_draw_bitmap;\n"
        "        p->base.mirror = st7735_panel_noop_mirror;\n"
        "        p->base.swap_xy = st7735_panel_noop_swap;\n"
        "        p->base.set_gap = st7735_panel_noop_gap;\n"
        "        p->base.invert_color = st7735_panel_invert_color;\n"
        "        p->base.disp_on_off = st7735_panel_disp_on_off;\n"
        "        p->base.disp_sleep = st7735_panel_disp_sleep;\n"
        "\n"
        "        esp_lcd_panel_io_handle_t panel_io = &io->base;\n"
        "        esp_lcd_panel_handle_t panel = &p->base;\n"
        "        esp_lcd_panel_reset(panel);\n"
        "        esp_lcd_panel_init(panel);\n"
        "        ESP_LOGI(TAG, \"ST7735 damped full-duplex driver initialized (160x128 RGB 4MHz DRIVE_CAP_0)\");\n"
        "        display_ = new SpiLcdDisplay(panel_io, panel,\n"
        "                                    DISPLAY_WIDTH, DISPLAY_HEIGHT, 0, 0, false, false, false);\n"
        "    }"
    )
    text = replace_exact(text, old_init_lcd, new_init_lcd, "compact_wifi_board_lcd.cc:InitializeLcdDisplay")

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
                    "CONFIG_LV_DRAW_BUF_STRIDE_ALIGN=1",
                    "CONFIG_BT_ENABLED=y",
                    "CONFIG_BT_NIMBLE_ENABLED=y",
                    "CONFIG_BT_BLUEDROID_ENABLED=n",
                    "CONFIG_BT_CONTROLLER_ENABLED=y",
                    "CONFIG_BT_NIMBLE_MAX_CONNECTIONS=1",
                    "CONFIG_BT_NIMBLE_ROLE_PERIPHERAL=y",
                    "CONFIG_BT_NIMBLE_ROLE_BROADCASTER=y",
                    "CONFIG_BT_NIMBLE_ROLE_CENTRAL=y",
                    "CONFIG_BT_NIMBLE_ROLE_OBSERVER=y",
                    "CONFIG_BT_NIMBLE_SM_LEGACY=n",
                    "CONFIG_BT_NIMBLE_SM_SC=y",
                    "CONFIG_BT_NIMBLE_NVS_PERSIST=y",
                    "CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU=247",
                    "CONFIG_BT_NIMBLE_MEM_ALLOC_MODE_EXTERNAL=y",
                    "CONFIG_BT_NIMBLE_HOST_TASK_STACK_SIZE=4096",
                    "CONFIG_BT_NIMBLE_MSYS_1_BLOCK_COUNT=8",
                    "CONFIG_BT_NIMBLE_MSYS_2_BLOCK_COUNT=8",
                    "CONFIG_BT_NIMBLE_MAX_BONDS=2",
                    "CONFIG_BT_NIMBLE_MAX_CCCDS=8",
                    "CONFIG_MBEDTLS_CCM_C=y",
                    "CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=64",
                    "CONFIG_SPIRAM_TRY_ALLOCATE_WIFI_LWIP=y",
                    "CONFIG_ESP_COEX_SW_COEXIST_ENABLE=y",
                    "CONFIG_BT_NIMBLE_LOG_LEVEL_WARNING=y",
                ],
            }
        ],
    }
    path.write_text(json.dumps(config, indent=4) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {path}")


def patch_main_cmakelists(root: Path) -> None:
    path = root / "main" / "CMakeLists.txt"
    text = path.read_text(encoding="utf-8")

    old_sources = (
        '            "features/weather/weather_service.cc"\n'
        '            "features/weather/weather_ui.cc"'
    )
    new_sources = (
        '            "features/weather/weather_service.cc"\n'
        '            "features/weather/weather_ui.cc"\n'
        '            "features/cuktech/cuktech_ble.cpp"\n'
        '            "features/cuktech/usbids_helper.c"\n'
        '            "features/cuktech/cuktech_bridge.cc"\n'
        '            "features/rf/rf433_service.cc"'
    )
    text = replace_exact(text, old_sources, new_sources, "main/CMakeLists.txt:cuktech_sources")

    old_inc = 'set(INCLUDE_DIRS "." "display" "display/lvgl_display" "display/lvgl_display/jpg" "audio" "protocols" "features/music" "features/video" "features/mp4" "features/weather" "features/spectrum" "features/QRCode")'
    new_inc = 'set(INCLUDE_DIRS "." "display" "display/lvgl_display" "display/lvgl_display/jpg" "audio" "protocols" "features/music" "features/video" "features/mp4" "features/weather" "features/spectrum" "features/QRCode" "features/cuktech" "features/rf")'
    text = replace_exact(text, old_inc, new_inc, "main/CMakeLists.txt:cuktech_include")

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
#include <esp_timer.h>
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

    // Cached mood/state for timer animation & differential redraws
    int cur_mood_ = 0;
    bool cur_a1_active_ = false;
    bool cur_a1_paused_ = false;
    float cur_a1_prog_ = 0.0f;
    int last_view_mode_ = -1;
    uint32_t last_accent_ = 0;
    uint32_t last_mood_col_ = 0;
    int last_wifi_ok_ = -1;
    int32_t last_co2_bar_ = -1;
    int32_t last_a1_bar_ = -1;
    uint32_t last_noz_col_ = 0;
    uint32_t last_bed_col_ = 0;
    uint32_t last_a1_co2_col_ = 0;
    uint32_t last_temp_col_ = 0;
    uint32_t last_hum_col_ = 0;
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
#include <cstring>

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
void SetLabelIfChanged(lv_obj_t* lbl, const char* txt) {
    if (!lbl || !txt) return;
    const char* cur = lv_label_get_text(lbl);
    if (!cur || strcmp(cur, txt) != 0) {
        lv_label_set_text(lbl, txt);
    }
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
    }, 500, this);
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

    if (lv_obj_has_flag(container_, LV_OBJ_FLAG_HIDDEN)) {
        lv_obj_remove_flag(container_, LV_OBJ_FLAG_HIDDEN);
    }
    if (anim_timer_) lv_timer_resume(anim_timer_);

    cur_a1_active_ = info.a1_active;

    if (info.a1_active) {
        if (last_view_mode_ != 1) {
            lv_obj_add_flag(view_co2_, LV_OBJ_FLAG_HIDDEN);
            lv_obj_remove_flag(view_a1_, LV_OBJ_FLAG_HIDDEN);
            last_view_mode_ = 1;
        }

        bool is_pause = (info.a1_status == "pause");
        bool is_prep  = (info.a1_status == "prepare" || info.a1_status == "slicing");
        cur_a1_paused_ = is_pause;
        cur_a1_prog_ = info.a1_prog;

        uint32_t accent = is_pause ? COL_STUFFY : (is_prep ? COL_OK : COL_BAMBU);
        const char* st_txt = is_pause ? "TẠM DỪNG" : (is_prep ? "CHUẨN BỊ" : "ĐANG IN");

        if (accent != last_accent_) {
            last_accent_ = accent;
            lv_obj_set_style_border_color(a1_top_card_, lv_color_hex(accent), 0);
            lv_obj_set_style_bg_color(a1_badge_, lv_color_hex(accent), 0);
            lv_obj_set_style_border_color(a1_anim_card_, lv_color_hex(accent), 0);
            lv_obj_set_style_text_color(lbl_a1_status_, lv_color_hex(accent), 0);
            lv_obj_set_style_text_color(lbl_a1_prog_, lv_color_hex(accent), 0);
            lv_obj_set_style_bg_color(bar_a1_, lv_color_hex(accent), LV_PART_INDICATOR);
        }

        std::string next_t = info.a1_task.empty() ? "Bambu Lab A1 Mini" : info.a1_task;
        SetLabelIfChanged(lbl_a1_task_, next_t.c_str());
        SetLabelIfChanged(lbl_a1_status_, st_txt);

        char buf[24];
        snprintf(buf, sizeof(buf), "%.0f%%", info.a1_prog);
        SetLabelIfChanged(lbl_a1_prog_, buf);
        int32_t prog_val = (int32_t)lroundf(info.a1_prog);
        if (prog_val != last_a1_bar_) {
            last_a1_bar_ = prog_val;
            lv_bar_set_value(bar_a1_, prog_val, LV_ANIM_OFF);
        }

        if (info.a1_rem_min >= 60) {
            snprintf(buf, sizeof(buf), "%dh%02dm", info.a1_rem_min / 60, info.a1_rem_min % 60);
        } else if (info.a1_rem_min > 0) {
            snprintf(buf, sizeof(buf), "%dm", info.a1_rem_min);
        } else {
            snprintf(buf, sizeof(buf), "--m");
        }
        SetLabelIfChanged(lbl_a1_rem_, buf);

        if (info.a1_tot_l > 0) {
            snprintf(buf, sizeof(buf), "%d/%d", info.a1_cur_l, info.a1_tot_l);
        } else {
            snprintf(buf, sizeof(buf), "-/-");
        }
        SetLabelIfChanged(lbl_a1_layer_, buf);

        uint32_t nc = COL_TEXT_DIM;
        if (info.has_a1_noz) {
            snprintf(buf, sizeof(buf), "%.0f°", info.a1_noz);
            nc = (info.a1_noz >= 150.0f) ? COL_BAD : ((info.a1_noz >= 50.0f) ? COL_TEMP : COL_TEXT_MAIN);
        } else {
            snprintf(buf, sizeof(buf), "--");
        }
        if (nc != last_noz_col_) {
            last_noz_col_ = nc;
            lv_obj_set_style_text_color(lbl_a1_noz_, lv_color_hex(nc), 0);
        }
        SetLabelIfChanged(lbl_a1_noz_, buf);

        uint32_t bc = COL_TEXT_DIM;
        if (info.has_a1_bed) {
            snprintf(buf, sizeof(buf), "%.0f°", info.a1_bed);
            bc = (info.a1_bed >= 50.0f) ? COL_OK : COL_TEXT_MAIN;
        } else {
            snprintf(buf, sizeof(buf), "--");
        }
        if (bc != last_bed_col_) {
            last_bed_col_ = bc;
            lv_obj_set_style_text_color(lbl_a1_bed_, lv_color_hex(bc), 0);
        }
        SetLabelIfChanged(lbl_a1_bed_, buf);

        uint32_t cc = COL_TEXT_DIM;
        if (info.has_co2) {
            snprintf(buf, sizeof(buf), "%.0f", info.co2);
            cc = (info.co2 < 800.0f) ? COL_FRESH : ((info.co2 < 1200.0f) ? COL_OK : ((info.co2 < 1800.0f) ? COL_STUFFY : COL_BAD));
        } else {
            snprintf(buf, sizeof(buf), "---");
        }
        if (cc != last_a1_co2_col_) {
            last_a1_co2_col_ = cc;
            lv_obj_set_style_text_color(lbl_a1_co2_, lv_color_hex(cc), 0);
        }
        SetLabelIfChanged(lbl_a1_co2_, buf);
        return;
    }

    // Show CO2 Mochi-Cat View
    if (last_view_mode_ != 0) {
        lv_obj_add_flag(view_a1_, LV_OBJ_FLAG_HIDDEN);
        lv_obj_remove_flag(view_co2_, LV_OBJ_FLAG_HIDDEN);
        last_view_mode_ = 0;
    }

    int wifi_ok = WifiStation::GetInstance().IsConnected() ? 1 : 0;
    if (wifi_ok != last_wifi_ok_) {
        last_wifi_ok_ = wifi_ok;
        lv_obj_set_style_bg_color(wifi_dot_, lv_color_hex(wifi_ok ? COL_FRESH : COL_WAIT), 0);
    }
    SetLabelIfChanged(lbl_time_, info.time_str.empty() ? "--:--" : info.time_str.c_str());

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
    bool mood_changed = (mood != cur_mood_);
    cur_mood_ = mood;

    if (mood_col != last_mood_col_) {
        last_mood_col_ = mood_col;
        lv_obj_set_style_border_color(co2_left_card_, lv_color_hex(mood_col), 0);
        lv_obj_set_style_bg_color(mood_pill_, lv_color_hex(mood_col), 0);
        lv_obj_set_style_text_color(lbl_co2_val_, lv_color_hex(mood_col), 0);
        lv_obj_set_style_bg_color(bar_co2_, lv_color_hex(mood_col), LV_PART_INDICATOR);
    }
    SetLabelIfChanged(lbl_mood_, mood_txt);

    if (mood_changed) {
        if (mood == 4) {
            lv_obj_remove_flag(mask_, LV_OBJ_FLAG_HIDDEN);
            lv_obj_add_flag(mouth_, LV_OBJ_FLAG_HIDDEN);
        } else {
            lv_obj_add_flag(mask_, LV_OBJ_FLAG_HIDDEN);
            lv_obj_remove_flag(mouth_, LV_OBJ_FLAG_HIDDEN);
        }
    }

    char buf[24];
    int32_t bar_val = 400;
    if (info.has_co2) {
        snprintf(buf, sizeof(buf), "%.0f", info.co2);
        bar_val = (int32_t)lroundf(info.co2);
        if (bar_val < 480) bar_val = 480;
        if (bar_val > 2200) bar_val = 2200;
    } else {
        snprintf(buf, sizeof(buf), "---");
    }
    SetLabelIfChanged(lbl_co2_val_, buf);
    if (bar_val != last_co2_bar_) {
        last_co2_bar_ = bar_val;
        lv_bar_set_value(bar_co2_, bar_val, LV_ANIM_OFF);
    }

    uint32_t tc = COL_TEXT_DIM;
    if (info.has_temp) {
        snprintf(buf, sizeof(buf), "%.1f°", info.ha_temp);
        tc = (info.ha_temp < 22.0f) ? COL_COOL : ((info.ha_temp > 30.0f) ? COL_BAD : COL_TEMP);
    } else {
        snprintf(buf, sizeof(buf), "--.-");
    }
    if (tc != last_temp_col_) {
        last_temp_col_ = tc;
        lv_obj_set_style_text_color(lbl_temp_val_, lv_color_hex(tc), 0);
    }
    SetLabelIfChanged(lbl_temp_val_, buf);

    uint32_t hc = COL_TEXT_DIM;
    if (info.has_hum) {
        snprintf(buf, sizeof(buf), "%.0f%%", info.ha_hum);
        hc = COL_HUM;
    } else {
        snprintf(buf, sizeof(buf), "--%%");
    }
    if (hc != last_hum_col_) {
        last_hum_col_ = hc;
        lv_obj_set_style_text_color(lbl_hum_val_, lv_color_hex(hc), 0);
    }
    SetLabelIfChanged(lbl_hum_val_, buf);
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

    # 0. Include cuktech_bridge.h and start CuktechBridge
    old_inc = '#include "features/QRCode/qrcode_display.h"'
    new_inc = (
        '#include "features/QRCode/qrcode_display.h"\n'
        '#include "features/cuktech/cuktech_bridge.h"\n'
        '#include "features/rf/rf433_service.h"'
    )
    text = replace_exact(text, old_inc, new_inc, "application.cc:include_cuktech")

    old_start_idle = (
        "#ifdef CONFIG_WEATHER_IDLE_DISPLAY_ENABLE\n"
        "    // Start the independent weather idle display task after network is ready\n"
        "    StartWeatherIdleTask();\n"
        "#endif"
    )
    new_start_idle = (
        "#ifdef CONFIG_WEATHER_IDLE_DISPLAY_ENABLE\n"
        "    // Start the independent weather idle display task after network is ready\n"
        "    StartWeatherIdleTask();\n"
        "#endif\n"
        "    CuktechBridge::GetInstance().Start();"
    )
    text = replace_exact(text, old_start_idle, new_start_idle, "application.cc:start_cuktech")

    old_radio = "    InitMusic();\n    InitRadio();"
    new_radio = "    InitMusic();\n    InitRadio();\n    Rf433Service::GetInstance().RegisterMcpTools();"
    text = replace_exact(text, old_radio, new_radio, "application.cc:register_rf_mcp")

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
        "    xTaskCreatePinnedToCore([](void* arg) {\n"
        "        Application* app = static_cast<Application*>(arg);\n"
        "        int tick_count = 0;\n"
        "        while (true) {\n"
        "            vTaskDelay(pdMS_TO_TICKS(1000));\n"
        "            tick_count++;\n"
        "\n"
        "            auto& weather_service = WeatherService::GetInstance();\n"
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
        "            if (tick_count == 2 || tick_count % 5 == 0) {\n"
        "                weather_service.FetchWeatherData();\n"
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
        '    }, "weather_idle_task", 4096, this, 2, &weather_idle_task_handle_, 0);\n'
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


def install_cuktech_ble(root: Path, cuktech_root: Path) -> None:
    comp_dir = cuktech_root / "components" / "cuktech_ble"
    if not comp_dir.is_dir():
        raise RuntimeError(f"cuktech_ble component dir not found: {comp_dir}")

    dst_dir = root / "main" / "features" / "cuktech"
    dst_dir.mkdir(parents=True, exist_ok=True)

    files = [
        "cuktech_ble.h",
        "cuktech_ble.cpp",
        "miot_auth.h",
        "miot_protocol.h",
        "miot_protocol_shared.h",
        "queue_msg.h",
        "usbids.h",
        "usbids_helper.c",
    ]
    for fname in files:
        shutil.copy2(comp_dir / fname, dst_dir / fname)

    # Enable ESPHome feature macros in cuktech_ble.h
    hdr_path = dst_dir / "cuktech_ble.h"
    hdr_text = hdr_path.read_text(encoding="utf-8")
    defines = (
        "#pragma once\n"
        "#define USE_ESP32\n"
        "#define USE_SENSOR\n"
        "#define USE_BINARY_SENSOR\n"
        "#define USE_SWITCH\n"
        "#define USE_NUMBER\n"
        "#define USE_SELECT\n"
        "#define USE_TEXT_SENSOR\n"
    )
    hdr_text = replace_exact(hdr_text, "#pragma once\n", defines, "cuktech_ble.h:defines")
    hdr_path.write_text(hdr_text, encoding="utf-8")

    # Ensure USE_ESP32 and USE_* macros are active before #ifdef USE_ESP32 in cuktech_ble.cpp
    cpp_path = dst_dir / "cuktech_ble.cpp"
    cpp_text = cpp_path.read_text(encoding="utf-8")
    cpp_defines = (
        "#define USE_ESP32\n"
        "#define USE_SENSOR\n"
        "#define USE_BINARY_SENSOR\n"
        "#define USE_SWITCH\n"
        "#define USE_NUMBER\n"
        "#define USE_SELECT\n"
        "#define USE_TEXT_SENSOR\n"
        "#include <freertos/FreeRTOS.h>\n"
        "#include <freertos/queue.h>\n"
        "#include <freertos/semphr.h>\n"
    )
    cpp_text = replace_exact(cpp_text, "#ifdef USE_ESP32\n", cpp_defines + "#ifdef USE_ESP32\n", "cuktech_ble.cpp:defines")
    cpp_path.write_text(cpp_text, encoding="utf-8")

    # Minimal ESPHome C++ shims
    shims: dict[str, str] = {
        "esphome/core/log.h": (
            "#pragma once\n"
            "#include <esp_log.h>\n"
            "#ifndef ESP_LOGCONFIG\n"
            "#define ESP_LOGCONFIG(tag, ...) ESP_LOGI(tag, __VA_ARGS__)\n"
            "#endif\n"
        ),
        "esphome/core/helpers.h": (
            "#pragma once\n"
            "#include <cmath>\n"
            "#include <cstdint>\n"
            "#include <cstring>\n"
            "#include <string>\n"
            "#include <vector>\n"
        ),
        "esphome/core/application.h": (
            "#pragma once\n"
            "#include <freertos/FreeRTOS.h>\n"
            "#include <freertos/task.h>\n"
            "#include <freertos/queue.h>\n"
            "#include <freertos/semphr.h>\n"
            "namespace esphome {\n"
            "struct AppShim {\n"
            "    void feed_wdt() {}\n"
            "};\n"
            "inline AppShim App;\n"
            "} // namespace esphome\n"
        ),
        "esphome/core/component.h": (
            "#pragma once\n"
            "namespace esphome {\n"
            "namespace setup_priority {\n"
            "constexpr float AFTER_WIFI = 250.0f;\n"
            "} // namespace setup_priority\n"
            "class Component {\n"
            "public:\n"
            "    virtual ~Component() = default;\n"
            "    virtual void setup() {}\n"
            "    virtual void loop() {}\n"
            "    virtual void dump_config() {}\n"
            "    virtual float get_setup_priority() const { return 0.0f; }\n"
            "    virtual void on_shutdown() {}\n"
            "    void mark_failed() {}\n"
            "};\n"
            "} // namespace esphome\n"
        ),
        "esphome/components/sensor/sensor.h": (
            "#pragma once\n"
            "namespace esphome { namespace sensor {\n"
            "class Sensor {\n"
            "public:\n"
            "    float state = 0.0f;\n"
            "    bool has_val = false;\n"
            "    void publish_state(float v) { state = v; has_val = true; }\n"
            "};\n"
            "} }\n"
            "#define SUB_SENSOR(name) \\\n"
            "protected: esphome::sensor::Sensor *name##_sensor_{nullptr}; \\\n"
            "public: void set_##name##_sensor(esphome::sensor::Sensor *s) { this->name##_sensor_ = s; }\n"
        ),
        "esphome/components/binary_sensor/binary_sensor.h": (
            "#pragma once\n"
            "namespace esphome { namespace binary_sensor {\n"
            "class BinarySensor {\n"
            "public:\n"
            "    bool state = false;\n"
            "    void publish_state(bool v) { state = v; }\n"
            "};\n"
            "} }\n"
            "#define SUB_BINARY_SENSOR(name) \\\n"
            "protected: esphome::binary_sensor::BinarySensor *name##_binary_sensor_{nullptr}; \\\n"
            "public: void set_##name##_binary_sensor(esphome::binary_sensor::BinarySensor *s) { this->name##_binary_sensor_ = s; }\n"
        ),
        "esphome/components/switch/switch.h": (
            "#pragma once\n"
            "namespace esphome { namespace switch_ {\n"
            "class Switch {\n"
            "public:\n"
            "    bool state = false;\n"
            "    void publish_state(bool v) { state = v; }\n"
            "};\n"
            "} }\n"
            "#define SUB_SWITCH(name) \\\n"
            "protected: esphome::switch_::Switch *name##_switch_{nullptr}; \\\n"
            "public: void set_##name##_switch(esphome::switch_::Switch *s) { this->name##_switch_ = s; }\n"
        ),
        "esphome/components/number/number.h": (
            "#pragma once\n"
            "namespace esphome { namespace number {\n"
            "class Number {\n"
            "public:\n"
            "    float state = 0.0f;\n"
            "    void publish_state(float v) { state = v; }\n"
            "};\n"
            "} }\n"
            "#define SUB_NUMBER(name) \\\n"
            "protected: esphome::number::Number *name##_number_{nullptr}; \\\n"
            "public: void set_##name##_number(esphome::number::Number *s) { this->name##_number_ = s; }\n"
        ),
        "esphome/components/select/select.h": (
            "#pragma once\n"
            "#include <cstddef>\n"
            "#include <string>\n"
            "#include <utility>\n"
            "#include <vector>\n"
            "namespace esphome { namespace select {\n"
            "class Select {\n"
            "public:\n"
            "    std::string state;\n"
            "    std::vector<std::string> options_;\n"
            "    void set_options(std::vector<std::string> opts) { options_ = std::move(opts); }\n"
            "    void publish_state(const std::string &v) { state = v; }\n"
            "    void publish_state(size_t idx) { if (idx < options_.size()) state = options_[idx]; }\n"
            "};\n"
            "} }\n"
            "#define SUB_SELECT(name) \\\n"
            "protected: esphome::select::Select *name##_select_{nullptr}; \\\n"
            "public: void set_##name##_select(esphome::select::Select *s) { this->name##_select_ = s; }\n"
        ),
        "esphome/components/text_sensor/text_sensor.h": (
            "#pragma once\n"
            "#include <string>\n"
            "namespace esphome { namespace text_sensor {\n"
            "class TextSensor {\n"
            "public:\n"
            "    std::string state;\n"
            "    void publish_state(const std::string &v) { state = v; }\n"
            "    void publish_state(const char *v) { state = v ? v : \"\"; }\n"
            "};\n"
            "} }\n"
            "#define SUB_TEXT_SENSOR(name) \\\n"
            "protected: esphome::text_sensor::TextSensor *name##_text_sensor_{nullptr}; \\\n"
            "public: void set_##name##_text_sensor(esphome::text_sensor::TextSensor *s) { this->name##_text_sensor_ = s; }\n"
        ),
        "esphome/components/button/button.h": (
            "#pragma once\n"
            "namespace esphome { namespace button {\n"
            "class Button {};\n"
            "} }\n"
            "#define SUB_BUTTON(name) \\\n"
            "protected: esphome::button::Button *name##_button_{nullptr}; \\\n"
            "public: void set_##name##_button(esphome::button::Button *s) { this->name##_button_ = s; }\n"
        ),
    }
    for rel, content in shims.items():
        p = dst_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    (dst_dir / "cuktech_bridge.h").write_text(
        "#ifndef CUKTECH_BRIDGE_H\n"
        "#define CUKTECH_BRIDGE_H\n\n"
        "class CuktechBridge {\n"
        "public:\n"
        "    static CuktechBridge& GetInstance() {\n"
        "        static CuktechBridge instance;\n"
        "        return instance;\n"
        "    }\n"
        "    void Start();\n"
        "private:\n"
        "    CuktechBridge() = default;\n"
        "    bool started_ = false;\n"
        "};\n\n"
        "#endif // CUKTECH_BRIDGE_H\n",
        encoding="utf-8",
    )

    bridge_cc = r"""#include "cuktech_bridge.h"
#include "cuktech_ble.h"
#include "settings.h"
#include "wifi_station.h"
#include "application.h"

#include <esp_log.h>
#include <esp_http_client.h>
#include <esp_timer.h>
#include <cJSON.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <string>

#define TAG "CuktechBridge"
#define CUKTECH_SYNC_URL "http://192.168.1.29:8110/api/bridge/sync"

namespace {
struct BridgeEntities {
    esphome::binary_sensor::BinarySensor connected;
    esphome::binary_sensor::BinarySensor c1_active;
    esphome::binary_sensor::BinarySensor c2_active;
    esphome::binary_sensor::BinarySensor c3_active;
    esphome::binary_sensor::BinarySensor a_active;

    esphome::sensor::Sensor total_power;
    esphome::sensor::Sensor c1_power, c2_power, c3_power, a_power;
    esphome::sensor::Sensor c1_current, c2_current, c3_current, a_current;
    esphome::sensor::Sensor c1_voltage, c2_voltage, c3_voltage, a_voltage;

    esphome::text_sensor::TextSensor chipset;
    esphome::text_sensor::TextSensor protocol;
    esphome::text_sensor::TextSensor version;
    esphome::text_sensor::TextSensor ble_status;
    esphome::text_sensor::TextSensor c1_protocol, c2_protocol, c3_protocol, a_protocol;

    esphome::switch_::Switch enable_controlling;
    esphome::switch_::Switch screen_dir_lock;
    esphome::switch_::Switch screen_saver;
    esphome::switch_::Switch c1_port, c2_port, c3_port, a_port;
    esphome::switch_::Switch c1_pd, c1_pps, c1_ufcs;
    esphome::switch_::Switch c2_pd, c2_pps, c2_ufcs;
    esphome::switch_::Switch c3_scp, c3_ufcs;
    esphome::switch_::Switch a_scp, a_ufcs, a_always_on;

    esphome::number::Number c1_countdown, c2_countdown, c3_countdown, a_countdown;
    esphome::select::Select scene_mode, language, screen_saver_timeout;
};

void AttachEntities(esphome::cuktech_ble::CuktechBle& ble, BridgeEntities& e) {
    ble.set_connected_binary_sensor(&e.connected);
    ble.set_c1_active_binary_sensor(&e.c1_active);
    ble.set_c2_active_binary_sensor(&e.c2_active);
    ble.set_c3_active_binary_sensor(&e.c3_active);
    ble.set_a_active_binary_sensor(&e.a_active);

    ble.set_total_power_sensor(&e.total_power);
    ble.set_c1_power_sensor(&e.c1_power);
    ble.set_c2_power_sensor(&e.c2_power);
    ble.set_c3_power_sensor(&e.c3_power);
    ble.set_a_power_sensor(&e.a_power);
    ble.set_c1_current_sensor(&e.c1_current);
    ble.set_c2_current_sensor(&e.c2_current);
    ble.set_c3_current_sensor(&e.c3_current);
    ble.set_a_current_sensor(&e.a_current);
    ble.set_c1_voltage_sensor(&e.c1_voltage);
    ble.set_c2_voltage_sensor(&e.c2_voltage);
    ble.set_c3_voltage_sensor(&e.c3_voltage);
    ble.set_a_voltage_sensor(&e.a_voltage);

    ble.set_chipset_text_sensor(&e.chipset);
    ble.set_protocol_text_sensor(&e.protocol);
    ble.set_version_text_sensor(&e.version);
    ble.set_ble_status_text_sensor(&e.ble_status);
    ble.set_c1_protocol_text_sensor(&e.c1_protocol);
    ble.set_c2_protocol_text_sensor(&e.c2_protocol);
    ble.set_c3_protocol_text_sensor(&e.c3_protocol);
    ble.set_a_protocol_text_sensor(&e.a_protocol);

    ble.set_enable_controlling_switch(&e.enable_controlling);
    ble.set_screen_dir_lock_switch(&e.screen_dir_lock);
    ble.set_screen_saver_switch(&e.screen_saver);
    ble.set_c1_port_switch(&e.c1_port);
    ble.set_c2_port_switch(&e.c2_port);
    ble.set_c3_port_switch(&e.c3_port);
    ble.set_a_port_switch(&e.a_port);
    ble.set_c1_pd_switch(&e.c1_pd);
    ble.set_c1_pps_switch(&e.c1_pps);
    ble.set_c1_ufcs_switch(&e.c1_ufcs);
    ble.set_c2_pd_switch(&e.c2_pd);
    ble.set_c2_pps_switch(&e.c2_pps);
    ble.set_c2_ufcs_switch(&e.c2_ufcs);
    ble.set_c3_scp_switch(&e.c3_scp);
    ble.set_c3_ufcs_switch(&e.c3_ufcs);
    ble.set_a_scp_switch(&e.a_scp);
    ble.set_a_ufcs_switch(&e.a_ufcs);
    ble.set_a_always_on_switch(&e.a_always_on);

    ble.set_c1_countdown_number(&e.c1_countdown);
    ble.set_c2_countdown_number(&e.c2_countdown);
    ble.set_c3_countdown_number(&e.c3_countdown);
    ble.set_a_countdown_number(&e.a_countdown);

    e.scene_mode.set_options({"AI Mode", "Digital Mode", "Single Port Mode", "Balance Mode"});
    e.language.set_options({"English", "Simplified Chinese"});
    e.screen_saver_timeout.set_options({"5 Min", "10 Min", "30 Min", "OFF", "1 Min"});
    ble.set_scene_mode_select(&e.scene_mode);
    ble.set_language_select(&e.language);
    ble.set_screen_saver_timeout_select(&e.screen_saver_timeout);
}

cJSON* MakePortJson(
    const esphome::binary_sensor::BinarySensor& active,
    const esphome::sensor::Sensor& p,
    const esphome::sensor::Sensor& v,
    const esphome::sensor::Sensor& c,
    const esphome::text_sensor::TextSensor& proto,
    const esphome::switch_::Switch& sw,
    const esphome::number::Number& cd,
    cJSON* sw_map
) {
    cJSON* obj = cJSON_CreateObject();
    cJSON_AddBoolToObject(obj, "active", active.state);
    cJSON_AddNumberToObject(obj, "power", p.state);
    cJSON_AddNumberToObject(obj, "voltage", v.state);
    cJSON_AddNumberToObject(obj, "current", c.state);
    cJSON_AddStringToObject(obj, "protocol", proto.state.empty() ? "idle" : proto.state.c_str());
    cJSON_AddBoolToObject(obj, "switch", sw.state);
    cJSON_AddNumberToObject(obj, "countdown", (int)cd.state);
    cJSON_AddItemToObject(obj, "switches", sw_map);
    return obj;
}

void DispatchCommand(esphome::cuktech_ble::CuktechBle& ble, cJSON* cmd) {
    cJSON* act_item = cJSON_GetObjectItem(cmd, "action");
    if (!cJSON_IsString(act_item) || !act_item->valuestring) return;
    std::string action = act_item->valuestring;

    if (action == "toggle_controlling") {
        cJSON* v = cJSON_GetObjectItem(cmd, "value");
        ble.set_enable_controlling(cJSON_IsTrue(v));
    } else if (action == "set_port_switch") {
        cJSON* p = cJSON_GetObjectItem(cmd, "port");
        cJSON* v = cJSON_GetObjectItem(cmd, "value");
        if (!cJSON_IsString(p) || !p->valuestring) return;
        std::string port = p->valuestring;
        bool val = cJSON_IsTrue(v);
        if (port == "c1") ble.set_c1_port(val);
        else if (port == "c2") ble.set_c2_port(val);
        else if (port == "c3") ble.set_c3_port(val);
        else if (port == "a") ble.set_a_port(val);
    } else if (action == "set_protocol_switch") {
        cJSON* p = cJSON_GetObjectItem(cmd, "port");
        cJSON* pr = cJSON_GetObjectItem(cmd, "protocol");
        cJSON* v = cJSON_GetObjectItem(cmd, "value");
        if (!cJSON_IsString(p) || !cJSON_IsString(pr)) return;
        std::string port = p->valuestring;
        std::string proto = pr->valuestring;
        bool val = cJSON_IsTrue(v);
        if (port == "c1") {
            if (proto == "pd") ble.set_c1_pd(val);
            else if (proto == "pps") ble.set_c1_pps(val);
            else if (proto == "ufcs") ble.set_c1_ufcs(val);
        } else if (port == "c2") {
            if (proto == "pd") ble.set_c2_pd(val);
            else if (proto == "pps") ble.set_c2_pps(val);
            else if (proto == "ufcs") ble.set_c2_ufcs(val);
        } else if (port == "c3") {
            if (proto == "scp") ble.set_c3_scp(val);
            else if (proto == "ufcs") ble.set_c3_ufcs(val);
        } else if (port == "a") {
            if (proto == "scp") ble.set_a_scp(val);
            else if (proto == "ufcs") ble.set_a_ufcs(val);
            else if (proto == "always_on") ble.set_a_always_on(val);
        }
    } else if (action == "set_countdown") {
        cJSON* p = cJSON_GetObjectItem(cmd, "port");
        cJSON* m = cJSON_GetObjectItem(cmd, "minutes");
        if (!cJSON_IsString(p) || !cJSON_IsNumber(m)) return;
        std::string port = p->valuestring;
        float mins = (float)m->valuedouble;
        if (port == "c1") ble.set_c1_countdown(mins);
        else if (port == "c2") ble.set_c2_countdown(mins);
        else if (port == "c3") ble.set_c3_countdown(mins);
        else if (port == "a") ble.set_a_countdown(mins);
    } else if (action == "set_select") {
        cJSON* k = cJSON_GetObjectItem(cmd, "key");
        cJSON* o = cJSON_GetObjectItem(cmd, "option");
        if (!cJSON_IsString(k) || !cJSON_IsString(o)) return;
        std::string key = k->valuestring;
        if (key == "scene_mode") ble.set_scene_mode(o->valuestring);
        else if (key == "language") ble.set_language(o->valuestring);
        else if (key == "screen_saver_timeout") ble.set_screen_saver_timeout(o->valuestring);
    } else if (action == "set_setting_switch") {
        cJSON* k = cJSON_GetObjectItem(cmd, "key");
        cJSON* v = cJSON_GetObjectItem(cmd, "value");
        if (!cJSON_IsString(k)) return;
        std::string key = k->valuestring;
        bool val = cJSON_IsTrue(v);
        if (key == "screen_saver") ble.set_screen_saver(val);
        else if (key == "screen_dir_lock") ble.set_screen_dir_lock(val);
    }
}

void CuktechBridgeTask(void* arg) {
    (void)arg;
    static esphome::cuktech_ble::CuktechBle ble;
    static BridgeEntities ent;
    AttachEntities(ble, ent);

    std::string mac;
    std::string token;
    std::string key;
    bool controlling = true;
    {
        Settings s("cuktech", false);
        mac = s.GetString("mac", "");
        token = s.GetString("token", "");
        key = s.GetString("key", "");
        controlling = s.GetInt("controlling", 1) != 0;
    }

    ble.set_device_name("CUKTECH 10 Ultra");
    ble.set_model("ad1204");
    ble.set_ble_mac(mac);
    ble.set_ble_token(token);
    ble.set_ble_key(key);
    ble.setup();
    ble.check_config();

    vTaskDelay(pdMS_TO_TICKS(8000));
    if (mac.size() == 17 && token.size() >= 24 && controlling) {
        ble.set_enable_controlling(true);
    }

    int64_t last_sync_ms = 0;
    int sync_count = 0;
    while (true) {
        ble.loop();
        vTaskDelay(pdMS_TO_TICKS(50));

        int64_t now_ms = esp_timer_get_time() / 1000;
        if (last_sync_ms != 0 && (now_ms - last_sync_ms) < 4000) continue;
        if (!WifiStation::GetInstance().IsConnected()) continue;
        if (Application::GetInstance().GetDeviceState() != kDeviceStateIdle) continue;
        last_sync_ms = now_ms;
        sync_count++;

        cJSON* root = cJSON_CreateObject();
        cJSON_AddBoolToObject(root, "connected", ent.connected.state);
        cJSON_AddBoolToObject(root, "controlling", ble.controlling_enabled());
        cJSON_AddStringToObject(root, "ble_status", ent.ble_status.state.empty() ? "idle" : ent.ble_status.state.c_str());
        cJSON_AddStringToObject(root, "chipset", ent.chipset.state.c_str());
        cJSON_AddStringToObject(root, "protocol", ent.protocol.state.c_str());
        cJSON_AddStringToObject(root, "version", ent.version.state.c_str());
        cJSON_AddNumberToObject(root, "total_power", ent.total_power.state);
        cJSON_AddStringToObject(root, "scene_mode", ent.scene_mode.state.c_str());
        cJSON_AddStringToObject(root, "language", ent.language.state.c_str());
        cJSON_AddStringToObject(root, "screen_saver_timeout", ent.screen_saver_timeout.state.c_str());
        cJSON_AddBoolToObject(root, "screen_saver", ent.screen_saver.state);
        cJSON_AddBoolToObject(root, "screen_dir_lock", ent.screen_dir_lock.state);

        cJSON* ports = cJSON_CreateObject();
        cJSON* sw_c1 = cJSON_CreateObject();
        cJSON_AddBoolToObject(sw_c1, "pd", ent.c1_pd.state);
        cJSON_AddBoolToObject(sw_c1, "pps", ent.c1_pps.state);
        cJSON_AddBoolToObject(sw_c1, "ufcs", ent.c1_ufcs.state);
        cJSON_AddItemToObject(ports, "c1", MakePortJson(ent.c1_active, ent.c1_power, ent.c1_voltage, ent.c1_current, ent.c1_protocol, ent.c1_port, ent.c1_countdown, sw_c1));

        cJSON* sw_c2 = cJSON_CreateObject();
        cJSON_AddBoolToObject(sw_c2, "pd", ent.c2_pd.state);
        cJSON_AddBoolToObject(sw_c2, "pps", ent.c2_pps.state);
        cJSON_AddBoolToObject(sw_c2, "ufcs", ent.c2_ufcs.state);
        cJSON_AddItemToObject(ports, "c2", MakePortJson(ent.c2_active, ent.c2_power, ent.c2_voltage, ent.c2_current, ent.c2_protocol, ent.c2_port, ent.c2_countdown, sw_c2));

        cJSON* sw_c3 = cJSON_CreateObject();
        cJSON_AddBoolToObject(sw_c3, "scp", ent.c3_scp.state);
        cJSON_AddBoolToObject(sw_c3, "ufcs", ent.c3_ufcs.state);
        cJSON_AddItemToObject(ports, "c3", MakePortJson(ent.c3_active, ent.c3_power, ent.c3_voltage, ent.c3_current, ent.c3_protocol, ent.c3_port, ent.c3_countdown, sw_c3));

        cJSON* sw_a = cJSON_CreateObject();
        cJSON_AddBoolToObject(sw_a, "scp", ent.a_scp.state);
        cJSON_AddBoolToObject(sw_a, "ufcs", ent.a_ufcs.state);
        cJSON_AddBoolToObject(sw_a, "always_on", ent.a_always_on.state);
        cJSON_AddItemToObject(ports, "a", MakePortJson(ent.a_active, ent.a_power, ent.a_voltage, ent.a_current, ent.a_protocol, ent.a_port, ent.a_countdown, sw_a));

        cJSON_AddItemToObject(root, "ports", ports);
        char* json_str = cJSON_PrintUnformatted(root);
        cJSON_Delete(root);
        if (!json_str) continue;

        esp_http_client_config_t cfg = {};
        cfg.url = CUKTECH_SYNC_URL;
        cfg.timeout_ms = 2500;
        cfg.method = HTTP_METHOD_POST;
        esp_http_client_handle_t client = esp_http_client_init(&cfg);
        if (client) {
            esp_http_client_set_header(client, "Content-Type", "application/json");
            size_t len = strlen(json_str);
            if (esp_http_client_open(client, len) == ESP_OK) {
                esp_http_client_write(client, json_str, len);
                esp_http_client_fetch_headers(client);
                if (esp_http_client_get_status_code(client) == 200) {
                    std::string resp;
                    char buf[512];
                    int rlen = 0;
                    while ((rlen = esp_http_client_read(client, buf, sizeof(buf))) > 0) {
                        resp.append(buf, rlen);
                        if (resp.size() >= 4096) break;
                    }
                    if (!resp.empty()) {
                        cJSON* rjson = cJSON_Parse(resp.c_str());
                        if (rjson) {
                            cJSON* rcfg = cJSON_GetObjectItem(rjson, "config");
                            if (cJSON_IsObject(rcfg)) {
                                cJSON* cmac = cJSON_GetObjectItem(rcfg, "mac");
                                cJSON* ctok = cJSON_GetObjectItem(rcfg, "token");
                                cJSON* ckey = cJSON_GetObjectItem(rcfg, "key");
                                cJSON* cctl = cJSON_GetObjectItem(rcfg, "controlling");
                                std::string nmac = (cJSON_IsString(cmac) && cmac->valuestring) ? cmac->valuestring : "";
                                std::string ntok = (cJSON_IsString(ctok) && ctok->valuestring) ? ctok->valuestring : "";
                                std::string nkey = (cJSON_IsString(ckey) && ckey->valuestring) ? ckey->valuestring : "";
                                bool nctl = cJSON_IsBool(cctl) ? cJSON_IsTrue(cctl) : controlling;

                                bool cred_changed = (nmac != mac || ntok != token || nkey != key);
                                if (cred_changed || nctl != controlling) {
                                    mac = nmac;
                                    token = ntok;
                                    key = nkey;
                                    controlling = nctl;
                                    {
                                        Settings s("cuktech", true);
                                        s.SetString("mac", mac);
                                        s.SetString("token", token);
                                        s.SetString("key", key);
                                        s.SetInt("controlling", controlling ? 1 : 0);
                                    }
                                    ble.set_ble_mac(mac);
                                    ble.set_ble_token(token);
                                    ble.set_ble_key(key);
                                    ble.check_config();
                                    if (mac.size() == 17 && token.size() >= 24) {
                                        ble.set_enable_controlling(controlling);
                                    } else {
                                        ble.set_enable_controlling(false);
                                    }
                                }
                            }
                            cJSON* cmds = cJSON_GetObjectItem(rjson, "commands");
                            if (cJSON_IsArray(cmds)) {
                                cJSON* item = nullptr;
                                cJSON_ArrayForEach(item, cmds) {
                                    DispatchCommand(ble, item);
                                }
                            }
                            cJSON_Delete(rjson);
                        }
                    }
                    if (sync_count == 1 || sync_count % 4 == 0) {
                        ESP_LOGI(TAG, "Synced HA: conn=%d power=%.1fW status=%s",
                                 ent.connected.state ? 1 : 0,
                                 ent.total_power.state,
                                 ent.ble_status.state.empty() ? "idle" : ent.ble_status.state.c_str());
                    }
                }
                esp_http_client_close(client);
            }
            esp_http_client_cleanup(client);
        }
        cJSON_free(json_str);
    }
    vTaskDelete(NULL);
}
} // namespace

void CuktechBridge::Start() {
    if (started_) return;
    started_ = true;
    xTaskCreatePinnedToCore(CuktechBridgeTask, "cuktech_bridge", 8192, nullptr, 2, nullptr, 0);
    ESP_LOGI(TAG, "CuktechBridge task started");
}
"""
    (dst_dir / "cuktech_bridge.cc").write_text(bridge_cc, encoding="utf-8")
    print(f"[OK] Installed Cuktech BLE + Bridge into {dst_dir}")


def patch_lcd_display_cc(root: Path) -> None:
    path = root / "main" / "display" / "lcd_display.cc"
    text = path.read_text(encoding="utf-8")

    old_port = (
        "    lvgl_port_cfg_t port_cfg = ESP_LVGL_PORT_INIT_CONFIG();\n"
        "    port_cfg.task_priority = 1;\n"
        "#if CONFIG_SOC_CPU_CORES_NUM > 1"
    )
    new_port = (
        "    lvgl_port_cfg_t port_cfg = ESP_LVGL_PORT_INIT_CONFIG();\n"
        "    port_cfg.task_priority = 1;\n"
        "    port_cfg.timer_period_ms = 20;\n"
        "#if CONFIG_SOC_CPU_CORES_NUM > 1"
    )
    text = replace_exact(text, old_port, new_port, "lcd_display.cc:timer_period")

    old_disp = (
        "        .buffer_size = static_cast<uint32_t>(width_ * 40),\n"
        "        .double_buffer = true,\n"
        "        .trans_size = 40,\n"
        "        .hres = static_cast<uint32_t>(width_),\n"
        "        .vres = static_cast<uint32_t>(height_),\n"
        "        .monochrome = false,\n"
        "        .rotation = {\n"
        "            .swap_xy = swap_xy,\n"
        "            .mirror_x = mirror_x,\n"
        "            .mirror_y = mirror_y,\n"
        "        },\n"
        "        .color_format = LV_COLOR_FORMAT_RGB565,\n"
        "        .flags = {\n"
        "            .buff_dma = 1,\n"
        "            .buff_spiram = 1,"
    )
    new_disp = (
        "        .buffer_size = static_cast<uint32_t>(width_ * height_),\n"
        "        .double_buffer = false,\n"
        "        .trans_size = 0,\n"
        "        .hres = static_cast<uint32_t>(width_),\n"
        "        .vres = static_cast<uint32_t>(height_),\n"
        "        .monochrome = false,\n"
        "        .rotation = {\n"
        "            .swap_xy = swap_xy,\n"
        "            .mirror_x = mirror_x,\n"
        "            .mirror_y = mirror_y,\n"
        "        },\n"
        "        .color_format = LV_COLOR_FORMAT_RGB565,\n"
        "        .flags = {\n"
        "            .buff_dma = 0,\n"
        "            .buff_spiram = 1,"
    )
    text = replace_exact(text, old_disp, new_disp, "lcd_display.cc:dma_buffer")
    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def install_rf433_service(root: Path) -> None:
    dst_dir = root / "main" / "features" / "rf"
    dst_dir.mkdir(parents=True, exist_ok=True)

    rf_h = """#ifndef RF433_SERVICE_H
#define RF433_SERVICE_H

#include <esp_http_server.h>
#include <cstdint>
#include <vector>

struct RfCode {
    int protocol = 1;       // 1 = EV1527/PT2262, 2 = HT6P20, 0 = Raw
    uint32_t code = 0;
    int bits = 24;
    int pulse_us = 350;
    std::vector<uint16_t> raw;
};

class Rf433Service {
public:
    static Rf433Service& GetInstance();

    bool Send(const RfCode& rf, int repeat = 8);
    bool Learn(int timeout_ms, RfCode& out_rf);
    bool HoldStart(const RfCode& rf, int timeout_ms = 1500);
    bool HoldPing(int timeout_ms = 1500);
    void StopHold();

    void RegisterHttpHandlers(httpd_handle_t server);
    void RegisterMcpTools();

private:
    Rf433Service();
    Rf433Service(const Rf433Service&) = delete;
    Rf433Service& operator=(const Rf433Service&) = delete;

    void StopHoldLocked();

    void* mutex_ = nullptr;
    volatile bool learning_ = false;
    void* hold_tx_chan_ = nullptr;
    void* hold_enc_ = nullptr;
    void* hold_timer_ = nullptr;
    bool holding_ = false;
    std::vector<uint32_t> hold_syms_raw_;
};

#endif // RF433_SERVICE_H
"""
    (dst_dir / "rf433_service.h").write_text(rf_h, encoding="utf-8")

    rf_cc = r"""#include "rf433_service.h"
#include "mcp_server.h"
#include "wifi_station.h"
#include "board.h"

#include <driver/rmt_tx.h>
#include <driver/rmt_rx.h>
#include <driver/rmt_encoder.h>
#include <driver/gpio.h>
#include <esp_heap_caps.h>
#include <esp_http_client.h>
#include <esp_log.h>
#include <esp_timer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>
#include <cJSON.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#ifndef RF433_TX_GPIO
#define RF433_TX_GPIO GPIO_NUM_17
#endif

#ifndef RF433_RX_GPIO
#define RF433_RX_GPIO GPIO_NUM_18
#endif

#define TAG "Rf433Service"
#define RF_ADDON_BASE_URL "http://192.168.1.29:8109"

namespace {

static uint16_t clamp_us(int v) {
    if (v < 10) return 10;
    if (v > 32000) return 32000;
    return static_cast<uint16_t>(v);
}

static bool IRAM_ATTR rf_rx_done_cb(rmt_channel_handle_t rx_chan,
                                    const rmt_rx_done_event_data_t* edata,
                                    void* user_ctx) {
    (void)rx_chan;
    QueueHandle_t q = static_cast<QueueHandle_t>(user_ctx);
    size_t n = edata->num_symbols;
    BaseType_t woken = pdFALSE;
    xQueueSendFromISR(q, &n, &woken);
    return woken == pdTRUE;
}

static std::string UrlEncode(const std::string& s) {
    std::string out;
    out.reserve(s.size() * 3);
    const char* hex = "0123456789ABCDEF";
    for (unsigned char c : s) {
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
            (c >= '0' && c <= '9') || c == '-' || c == '_' || c == '.' || c == '~') {
            out.push_back(static_cast<char>(c));
        } else if (c == ' ') {
            out.append("%20");
        } else {
            out.push_back('%');
            out.push_back(hex[(c >> 4) & 0x0F]);
            out.push_back(hex[c & 0x0F]);
        }
    }
    return out;
}

static bool HttpGetText(const std::string& url, std::string& out_body, int timeout_ms = 3500) {
    esp_http_client_config_t cfg = {};
    cfg.url = url.c_str();
    cfg.timeout_ms = timeout_ms;
    cfg.method = HTTP_METHOD_GET;
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) return false;
    bool ok = false;
    if (esp_http_client_open(client, 0) == ESP_OK) {
        esp_http_client_fetch_headers(client);
        int code = esp_http_client_get_status_code(client);
        char buf[512];
        int r = 0;
        out_body.clear();
        while ((r = esp_http_client_read(client, buf, sizeof(buf))) > 0) {
            out_body.append(buf, r);
            if (out_body.size() >= 16384) break;
        }
        ok = (code >= 200 && code < 300);
        esp_http_client_close(client);
    }
    esp_http_client_cleanup(client);
    return ok;
}

static std::string FormatHex(uint32_t code, int bits) {
    int digits = std::max(2, (bits + 3) / 4);
    char buf[24];
    snprintf(buf, sizeof(buf), "0x%0*lX", digits, static_cast<unsigned long>(code));
    return std::string(buf);
}

static uint32_t ParseCodeJson(cJSON* root) {
    cJSON* jc = cJSON_GetObjectItem(root, "code");
    if (cJSON_IsNumber(jc)) {
        return static_cast<uint32_t>(jc->valuedouble);
    }
    if (cJSON_IsString(jc) && jc->valuestring) {
        return static_cast<uint32_t>(strtoul(jc->valuestring, nullptr, 0));
    }
    cJSON* jh = cJSON_GetObjectItem(root, "hex");
    if (cJSON_IsString(jh) && jh->valuestring) {
        return static_cast<uint32_t>(strtoul(jh->valuestring, nullptr, 16));
    }
    return 0;
}

static bool ParseRfJson(cJSON* root, RfCode& rf, int& repeat) {
    if (!root) return false;
    cJSON* jp = cJSON_GetObjectItem(root, "protocol");
    rf.protocol = cJSON_IsNumber(jp) ? jp->valueint : 1;
    cJSON* jr = cJSON_GetObjectItem(root, "repeat");
    repeat = cJSON_IsNumber(jr) ? std::clamp(jr->valueint, 1, 20) : 8;

    if (rf.protocol == 0) {
        cJSON* jraw = cJSON_GetObjectItem(root, "raw");
        if (!cJSON_IsArray(jraw) || cJSON_GetArraySize(jraw) < 4) return false;
        rf.raw.clear();
        cJSON* item = nullptr;
        cJSON_ArrayForEach(item, jraw) {
            if (cJSON_IsNumber(item)) {
                rf.raw.push_back(clamp_us(item->valueint));
                if (rf.raw.size() >= 256) break;
            }
        }
        return rf.raw.size() >= 4;
    }

    rf.code = ParseCodeJson(root);
    cJSON* jb = cJSON_GetObjectItem(root, "bits");
    rf.bits = cJSON_IsNumber(jb) ? std::clamp(jb->valueint, 4, 32) : 24;
    cJSON* jpu = cJSON_GetObjectItem(root, "pulse_us");
    rf.pulse_us = cJSON_IsNumber(jpu) ? std::clamp(jpu->valueint, 80, 3000) : 350;
    return true;
}

struct PulsePair {
    uint16_t hi;
    uint16_t lo;
};

static bool DecodeFramePairs(const std::vector<PulsePair>& pairs, RfCode& out) {
    if (pairs.size() < 12 || pairs.size() > 32) return false;

    uint32_t min_d = 100000;
    uint32_t max_d = 0;
    for (size_t i = 0; i < pairs.size(); ++i) {
        uint16_t h = pairs[i].hi;
        uint16_t l = pairs[i].lo;
        if (h < 80 || h > 5000) return false;
        if (i + 1 < pairs.size() && (l < 80 || l > 5000)) return false;
        min_d = std::min<uint32_t>(min_d, h);
        max_d = std::max<uint32_t>(max_d, h);
        if (i + 1 < pairs.size()) {
            min_d = std::min<uint32_t>(min_d, l);
            max_d = std::max<uint32_t>(max_d, l);
        }
    }
    if (min_d < 80 || min_d > 1200) return false;

    // Classify each pulse into short vs long using midpoint threshold
    uint32_t sum_short = 0, cnt_short = 0;
    uint32_t sum_long = 0, cnt_long = 0;
    uint32_t rough_mid = (min_d + max_d) / 2;
    for (size_t i = 0; i < pairs.size(); ++i) {
        uint16_t h = pairs[i].hi;
        if (h < rough_mid) { sum_short += h; cnt_short++; } else { sum_long += h; cnt_long++; }
        if (i + 1 < pairs.size()) {
            uint16_t l = pairs[i].lo;
            if (l < rough_mid) { sum_short += l; cnt_short++; } else { sum_long += l; cnt_long++; }
        }
    }
    if (cnt_short == 0 || cnt_long == 0) return false;
    float avg_s = static_cast<float>(sum_short) / cnt_short;
    float avg_l = static_cast<float>(sum_long) / cnt_long;
    float ratio = avg_l / avg_s;
    if (ratio < 1.65f || ratio > 4.8f) return false;

    float mid = (avg_s + avg_l) * 0.5f;
    uint32_t code = 0;
    for (size_t i = 0; i < pairs.size(); ++i) {
        bool h_long = pairs[i].hi > mid;
        bool l_long = (i + 1 < pairs.size()) ? (pairs[i].lo > mid) : !h_long;
        if (h_long == l_long) return false;
        code = (code << 1) | (h_long ? 1U : 0U);
    }

    int bits = static_cast<int>(pairs.size());
    uint32_t mask = (bits == 32) ? 0xFFFFFFFFU : ((1U << bits) - 1U);
    if (code == 0 || code == mask) return false;

    out.protocol = (ratio >= 2.4f) ? 1 : 2;
    out.bits = bits;
    out.code = code;
    out.pulse_us = static_cast<int>(std::lround(avg_s));
    out.raw.clear();
    return true;
}

static bool MatchRawPairs(const std::vector<PulsePair>& a, const std::vector<PulsePair>& b) {
    if (a.size() != b.size() || a.size() < 16) return false;
    for (size_t i = 0; i < a.size(); ++i) {
        int dh = std::abs(static_cast<int>(a[i].hi) - static_cast<int>(b[i].hi));
        if (dh > std::max(60, static_cast<int>(a[i].hi) / 4)) return false;
        if (i + 1 < a.size()) {
            int dl = std::abs(static_cast<int>(a[i].lo) - static_cast<int>(b[i].lo));
            if (dl > std::max(60, static_cast<int>(a[i].lo) / 4)) return false;
        }
    }
    return true;
}

static esp_err_t ReadBodyJson(httpd_req_t* req, std::string& out_str) {
    if (req->content_len <= 0 || req->content_len > 8192) {
        return ESP_FAIL;
    }
    out_str.resize(req->content_len);
    int recvd = 0;
    while (recvd < req->content_len) {
        int r = httpd_req_recv(req, &out_str[recvd], req->content_len - recvd);
        if (r <= 0) {
            if (r == HTTPD_SOCK_ERR_TIMEOUT) continue;
            return ESP_FAIL;
        }
        recvd += r;
    }
    return ESP_OK;
}

static esp_err_t HandleRfStatus(httpd_req_t* req) {
    char buf[160];
    snprintf(buf, sizeof(buf),
             "{\"ok\":true,\"tx_gpio\":%d,\"rx_gpio\":%d,\"learning\":false}",
             static_cast<int>(RF433_TX_GPIO), static_cast<int>(RF433_RX_GPIO));
    httpd_resp_set_type(req, "application/json");
    httpd_resp_sendstr(req, buf);
    return ESP_OK;
}

static esp_err_t HandleRfSend(httpd_req_t* req) {
    std::string body;
    if (ReadBodyJson(req, body) != ESP_OK) {
        httpd_resp_set_status(req, "400 Bad Request");
        httpd_resp_set_type(req, "application/json");
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"invalid_body\"}");
        return ESP_OK;
    }
    cJSON* root = cJSON_Parse(body.c_str());
    RfCode rf;
    int repeat = 8;
    bool parsed = ParseRfJson(root, rf, repeat);
    if (root) cJSON_Delete(root);

    if (!parsed) {
        httpd_resp_set_status(req, "400 Bad Request");
        httpd_resp_set_type(req, "application/json");
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"invalid_rf_payload\"}");
        return ESP_OK;
    }

    bool ok = Rf433Service::GetInstance().Send(rf, repeat);
    httpd_resp_set_type(req, "application/json");
    httpd_resp_sendstr(req, ok ? "{\"ok\":true}" : "{\"ok\":false,\"error\":\"tx_failed\"}");
    return ESP_OK;
}

static esp_err_t HandleRfHold(httpd_req_t* req) {
    std::string body;
    if (ReadBodyJson(req, body) != ESP_OK) {
        httpd_resp_set_status(req, "400 Bad Request");
        httpd_resp_set_type(req, "application/json");
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"invalid_body\"}");
        return ESP_OK;
    }
    cJSON* root = cJSON_Parse(body.c_str());
    if (!root) {
        httpd_resp_set_status(req, "400 Bad Request");
        httpd_resp_set_type(req, "application/json");
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"invalid_json\"}");
        return ESP_OK;
    }
    cJSON* ja = cJSON_GetObjectItem(root, "action");
    std::string action = (cJSON_IsString(ja) && ja->valuestring) ? ja->valuestring : "";
    cJSON* jt = cJSON_GetObjectItem(root, "timeout_ms");
    int timeout_ms = cJSON_IsNumber(jt) ? std::clamp(jt->valueint, 500, 15000) : 1500;

    httpd_resp_set_type(req, "application/json");
    if (action == "stop") {
        cJSON_Delete(root);
        Rf433Service::GetInstance().StopHold();
        httpd_resp_sendstr(req, "{\"ok\":true,\"holding\":false}");
        return ESP_OK;
    }
    if (action == "ping") {
        cJSON_Delete(root);
        bool holding = Rf433Service::GetInstance().HoldPing(timeout_ms);
        httpd_resp_sendstr(req, holding ? "{\"ok\":true,\"holding\":true}" : "{\"ok\":true,\"holding\":false}");
        return ESP_OK;
    }
    if (action == "start") {
        RfCode rf;
        int dummy_rep = 1;
        bool parsed = ParseRfJson(root, rf, dummy_rep);
        cJSON_Delete(root);
        if (!parsed) {
            httpd_resp_set_status(req, "400 Bad Request");
            httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"invalid_rf_payload\"}");
            return ESP_OK;
        }
        bool ok = Rf433Service::GetInstance().HoldStart(rf, timeout_ms);
        httpd_resp_sendstr(req, ok ? "{\"ok\":true,\"holding\":true}" : "{\"ok\":false,\"error\":\"hold_failed\"}");
        return ESP_OK;
    }
    cJSON_Delete(root);
    httpd_resp_set_status(req, "400 Bad Request");
    httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"invalid_action\"}");
    return ESP_OK;
}

static esp_err_t HandleRfLearn(httpd_req_t* req) {
    int timeout_ms = 12000;
    if (req->content_len > 0 && req->content_len <= 1024) {
        std::string body;
        if (ReadBodyJson(req, body) == ESP_OK) {
            cJSON* root = cJSON_Parse(body.c_str());
            if (root) {
                cJSON* jt = cJSON_GetObjectItem(root, "timeout_ms");
                if (cJSON_IsNumber(jt)) {
                    timeout_ms = std::clamp(jt->valueint, 2000, 15000);
                }
                cJSON_Delete(root);
            }
        }
    }

    RfCode learned;
    bool ok = Rf433Service::GetInstance().Learn(timeout_ms, learned);
    httpd_resp_set_type(req, "application/json");
    if (!ok) {
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"timeout_no_rf_signal\"}");
        return ESP_OK;
    }

    cJSON* resp = cJSON_CreateObject();
    cJSON_AddBoolToObject(resp, "ok", true);
    cJSON_AddNumberToObject(resp, "protocol", learned.protocol);
    if (learned.protocol == 0) {
        cJSON* arr = cJSON_CreateArray();
        for (uint16_t v : learned.raw) {
            cJSON_AddItemToArray(arr, cJSON_CreateNumber(v));
        }
        cJSON_AddItemToObject(resp, "raw", arr);
        cJSON_AddStringToObject(resp, "hex", "RAW");
        cJSON_AddNumberToObject(resp, "bits", 0);
        cJSON_AddNumberToObject(resp, "pulse_us", 0);
    } else {
        cJSON_AddNumberToObject(resp, "bits", learned.bits);
        cJSON_AddNumberToObject(resp, "code", static_cast<double>(learned.code));
        cJSON_AddStringToObject(resp, "hex", FormatHex(learned.code, learned.bits).c_str());
        cJSON_AddNumberToObject(resp, "pulse_us", learned.pulse_us);
    }
    char* out = cJSON_PrintUnformatted(resp);
    cJSON_Delete(resp);
    if (out) {
        httpd_resp_sendstr(req, out);
        cJSON_free(out);
    } else {
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"oom\"}");
    }
    return ESP_OK;
}

} // namespace

Rf433Service& Rf433Service::GetInstance() {
    static Rf433Service instance;
    return instance;
}

Rf433Service::Rf433Service() {
    mutex_ = xSemaphoreCreateMutex();
    gpio_config_t tx_io = {};
    tx_io.pin_bit_mask = (1ULL << RF433_TX_GPIO);
    tx_io.mode = GPIO_MODE_OUTPUT;
    tx_io.pull_up_en = GPIO_PULLUP_DISABLE;
    tx_io.pull_down_en = GPIO_PULLDOWN_ENABLE;
    gpio_config(&tx_io);
    gpio_set_level(RF433_TX_GPIO, 0);

    gpio_config_t rx_io = {};
    rx_io.pin_bit_mask = (1ULL << RF433_RX_GPIO);
    rx_io.mode = GPIO_MODE_INPUT;
    rx_io.pull_up_en = GPIO_PULLUP_DISABLE;
    rx_io.pull_down_en = GPIO_PULLDOWN_ENABLE;
    gpio_config(&rx_io);

    esp_timer_create_args_t targs = {};
    targs.callback = [](void* /*arg*/) {
        Rf433Service::GetInstance().StopHold();
    };
    targs.name = "rf_hold_wd";
    esp_timer_handle_t th = nullptr;
    if (esp_timer_create(&targs, &th) == ESP_OK) {
        hold_timer_ = th;
    }
}

static bool BuildFrameSymbols(const RfCode& rf, std::vector<rmt_symbol_word_t>& frame) {
    frame.clear();
    if (rf.protocol == 0) {
        if (rf.raw.size() < 4) return false;
        for (size_t i = 0; i + 1 < rf.raw.size(); i += 2) {
            rmt_symbol_word_t sym = {};
            sym.level0 = 1;
            sym.duration0 = clamp_us(rf.raw[i]);
            sym.level1 = 0;
            sym.duration1 = clamp_us(rf.raw[i + 1]);
            frame.push_back(sym);
        }
        if (rf.raw.size() % 2 == 1) {
            rmt_symbol_word_t sym = {};
            sym.level0 = 1;
            sym.duration0 = clamp_us(rf.raw.back());
            sym.level1 = 0;
            sym.duration1 = 9500;
            frame.push_back(sym);
        }
        return !frame.empty();
    }
    int T = std::clamp(rf.pulse_us, 80, 3000);
    int bits = std::clamp(rf.bits, 4, 32);
    int long_mul = (rf.protocol == 2) ? 2 : 3;
    int sync_mul = (rf.protocol == 2) ? 10 : 31;
    for (int i = bits - 1; i >= 0; --i) {
        bool bit = ((rf.code >> i) & 1U) != 0;
        rmt_symbol_word_t sym = {};
        sym.level0 = 1;
        sym.duration0 = clamp_us(bit ? (long_mul * T) : T);
        sym.level1 = 0;
        sym.duration1 = clamp_us(bit ? T : (long_mul * T));
        frame.push_back(sym);
    }
    rmt_symbol_word_t sync = {};
    sync.level0 = 1;
    sync.duration0 = clamp_us(T);
    sync.level1 = 0;
    sync.duration1 = clamp_us(sync_mul * T);
    frame.push_back(sync);
    return !frame.empty();
}

void Rf433Service::StopHoldLocked() {
    if (hold_timer_) {
        esp_timer_stop(static_cast<esp_timer_handle_t>(hold_timer_));
    }
    if (hold_tx_chan_) {
        rmt_disable(static_cast<rmt_channel_handle_t>(hold_tx_chan_));
    }
    if (hold_enc_) {
        rmt_del_encoder(static_cast<rmt_encoder_handle_t>(hold_enc_));
        hold_enc_ = nullptr;
    }
    if (hold_tx_chan_) {
        rmt_del_channel(static_cast<rmt_channel_handle_t>(hold_tx_chan_));
        hold_tx_chan_ = nullptr;
    }
    holding_ = false;
    hold_syms_raw_.clear();
    gpio_set_direction(RF433_TX_GPIO, GPIO_MODE_OUTPUT);
    gpio_set_level(RF433_TX_GPIO, 0);
}

void Rf433Service::StopHold() {
    SemaphoreHandle_t mtx = static_cast<SemaphoreHandle_t>(mutex_);
    if (mtx && xSemaphoreTake(mtx, pdMS_TO_TICKS(2000)) != pdTRUE) {
        return;
    }
    StopHoldLocked();
    if (mtx) xSemaphoreGive(mtx);
}

bool Rf433Service::HoldStart(const RfCode& rf, int timeout_ms) {
    SemaphoreHandle_t mtx = static_cast<SemaphoreHandle_t>(mutex_);
    if (mtx && xSemaphoreTake(mtx, pdMS_TO_TICKS(2000)) != pdTRUE) {
        return false;
    }
    StopHoldLocked();

    std::vector<rmt_symbol_word_t> frame;
    if (!BuildFrameSymbols(rf, frame) || frame.size() > 96) {
        if (mtx) xSemaphoreGive(mtx);
        return false;
    }
    hold_syms_raw_.resize(frame.size());
    static_assert(sizeof(rmt_symbol_word_t) == sizeof(uint32_t), "rmt_symbol_word_t size");
    memcpy(hold_syms_raw_.data(), frame.data(), frame.size() * sizeof(uint32_t));

    rmt_tx_channel_config_t tx_cfg = {};
    tx_cfg.gpio_num = RF433_TX_GPIO;
    tx_cfg.clk_src = RMT_CLK_SRC_DEFAULT;
    tx_cfg.resolution_hz = 1000000;
    tx_cfg.mem_block_symbols = 96;
    tx_cfg.trans_queue_depth = 4;

    rmt_channel_handle_t tx_chan = nullptr;
    rmt_encoder_handle_t copy_enc = nullptr;
    bool ok = false;

    if (rmt_new_tx_channel(&tx_cfg, &tx_chan) == ESP_OK) {
        rmt_copy_encoder_config_t enc_cfg = {};
        if (rmt_new_copy_encoder(&enc_cfg, &copy_enc) == ESP_OK) {
            if (rmt_enable(tx_chan) == ESP_OK) {
                rmt_transmit_config_t trans_cfg = {};
                trans_cfg.loop_count = -1;
                trans_cfg.flags.eot_level = 0;
                if (rmt_transmit(tx_chan, copy_enc, hold_syms_raw_.data(),
                                 hold_syms_raw_.size() * sizeof(rmt_symbol_word_t), &trans_cfg) == ESP_OK) {
                    hold_tx_chan_ = tx_chan;
                    hold_enc_ = copy_enc;
                    holding_ = true;
                    ok = true;
                    if (hold_timer_) {
                        int ms = std::clamp(timeout_ms, 500, 15000);
                        esp_timer_start_once(static_cast<esp_timer_handle_t>(hold_timer_),
                                             static_cast<uint64_t>(ms) * 1000ULL);
                    }
                } else {
                    rmt_disable(tx_chan);
                    rmt_del_encoder(copy_enc);
                    rmt_del_channel(tx_chan);
                }
            } else {
                rmt_del_encoder(copy_enc);
                rmt_del_channel(tx_chan);
            }
        } else {
            rmt_del_channel(tx_chan);
        }
    }
    if (!ok) {
        hold_syms_raw_.clear();
        gpio_set_direction(RF433_TX_GPIO, GPIO_MODE_OUTPUT);
        gpio_set_level(RF433_TX_GPIO, 0);
    }
    if (mtx) xSemaphoreGive(mtx);
    return ok;
}

bool Rf433Service::HoldPing(int timeout_ms) {
    SemaphoreHandle_t mtx = static_cast<SemaphoreHandle_t>(mutex_);
    if (mtx && xSemaphoreTake(mtx, pdMS_TO_TICKS(1000)) != pdTRUE) {
        return false;
    }
    bool res = holding_;
    if (holding_ && hold_timer_) {
        esp_timer_stop(static_cast<esp_timer_handle_t>(hold_timer_));
        int ms = std::clamp(timeout_ms, 500, 15000);
        esp_timer_start_once(static_cast<esp_timer_handle_t>(hold_timer_),
                             static_cast<uint64_t>(ms) * 1000ULL);
    }
    if (mtx) xSemaphoreGive(mtx);
    return res;
}

bool Rf433Service::Send(const RfCode& rf, int repeat) {
    SemaphoreHandle_t mtx = static_cast<SemaphoreHandle_t>(mutex_);
    if (mtx && xSemaphoreTake(mtx, pdMS_TO_TICKS(5000)) != pdTRUE) {
        return false;
    }
    StopHoldLocked();

    std::vector<rmt_symbol_word_t> frame;
    if (!BuildFrameSymbols(rf, frame)) {
        if (mtx) xSemaphoreGive(mtx);
        return false;
    }

    std::vector<rmt_symbol_word_t> tx_syms;
    int reps = std::clamp(repeat, 1, 20);
    tx_syms.reserve(frame.size() * reps);
    for (int r = 0; r < reps; ++r) {
        tx_syms.insert(tx_syms.end(), frame.begin(), frame.end());
    }

    rmt_tx_channel_config_t tx_cfg = {};
    tx_cfg.gpio_num = RF433_TX_GPIO;
    tx_cfg.clk_src = RMT_CLK_SRC_DEFAULT;
    tx_cfg.resolution_hz = 1000000;
    tx_cfg.mem_block_symbols = 48;
    tx_cfg.trans_queue_depth = 4;

    rmt_channel_handle_t tx_chan = nullptr;
    rmt_encoder_handle_t copy_enc = nullptr;
    bool ok = false;

    if (rmt_new_tx_channel(&tx_cfg, &tx_chan) == ESP_OK) {
        rmt_copy_encoder_config_t enc_cfg = {};
        if (rmt_new_copy_encoder(&enc_cfg, &copy_enc) == ESP_OK) {
            if (rmt_enable(tx_chan) == ESP_OK) {
                rmt_transmit_config_t trans_cfg = {};
                trans_cfg.loop_count = 0;
                trans_cfg.flags.eot_level = 0;
                if (rmt_transmit(tx_chan, copy_enc, tx_syms.data(),
                                 tx_syms.size() * sizeof(rmt_symbol_word_t), &trans_cfg) == ESP_OK) {
                    if (rmt_tx_wait_all_done(tx_chan, 5000) == ESP_OK) {
                        ok = true;
                    }
                }
                rmt_disable(tx_chan);
            }
            rmt_del_encoder(copy_enc);
        }
        rmt_del_channel(tx_chan);
    }

    gpio_set_direction(RF433_TX_GPIO, GPIO_MODE_OUTPUT);
    gpio_set_level(RF433_TX_GPIO, 0);
    ESP_LOGI(TAG, "RF TX proto=%d bits=%d code=0x%lX rep=%d ok=%d",
             rf.protocol, rf.bits, static_cast<unsigned long>(rf.code), reps, ok ? 1 : 0);

    if (mtx) xSemaphoreGive(mtx);
    return ok;
}

bool Rf433Service::Learn(int timeout_ms, RfCode& out_rf) {
    SemaphoreHandle_t mtx = static_cast<SemaphoreHandle_t>(mutex_);
    if (mtx && xSemaphoreTake(mtx, pdMS_TO_TICKS(2000)) != pdTRUE) {
        return false;
    }
    StopHoldLocked();

    learning_ = true;
    const size_t kMaxSyms = 256;
    auto* rx_buf = static_cast<rmt_symbol_word_t*>(
        heap_caps_malloc(kMaxSyms * sizeof(rmt_symbol_word_t), MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    QueueHandle_t rx_q = xQueueCreate(4, sizeof(size_t));

    rmt_channel_handle_t rx_chan = nullptr;
    bool found = false;

    if (rx_buf && rx_q) {
        rmt_rx_channel_config_t rx_cfg = {};
        rx_cfg.gpio_num = RF433_RX_GPIO;
        rx_cfg.clk_src = RMT_CLK_SRC_DEFAULT;
        rx_cfg.resolution_hz = 1000000;
        rx_cfg.mem_block_symbols = 96;

        if (rmt_new_rx_channel(&rx_cfg, &rx_chan) == ESP_OK) {
            rmt_rx_event_callbacks_t cbs = {};
            cbs.on_recv_done = rf_rx_done_cb;
            if (rmt_rx_register_event_callbacks(rx_chan, &cbs, rx_q) == ESP_OK &&
                rmt_enable(rx_chan) == ESP_OK) {
                rmt_receive_config_t rec_cfg = {};
                rec_cfg.signal_range_min_ns = 2500;
                rec_cfg.signal_range_max_ns = 6000000;

                int64_t deadline = esp_timer_get_time() + static_cast<int64_t>(timeout_ms) * 1000LL;
                struct SeenCode {
                    int protocol;
                    int bits;
                    uint32_t code;
                    int count;
                };
                std::vector<SeenCode> seen_codes;
                seen_codes.reserve(16);
                std::vector<std::vector<PulsePair>> seen_raws;
                seen_raws.reserve(8);
                bool rx_armed = false;

                while (esp_timer_get_time() < deadline && !found) {
                    if (!rx_armed) {
                        xQueueReset(rx_q);
                        if (rmt_receive(rx_chan, rx_buf, kMaxSyms * sizeof(rmt_symbol_word_t), &rec_cfg) == ESP_OK) {
                            rx_armed = true;
                        } else {
                            vTaskDelay(pdMS_TO_TICKS(30));
                            continue;
                        }
                    }
                    int64_t rem_ms = (deadline - esp_timer_get_time()) / 1000LL;
                    if (rem_ms <= 0) break;
                    int wait_ms = static_cast<int>(std::min<int64_t>(rem_ms, 250));
                    size_t num_syms = 0;
                    if (xQueueReceive(rx_q, &num_syms, pdMS_TO_TICKS(wait_ms)) != pdTRUE) {
                        continue;
                    }
                    rx_armed = false;
                    if (num_syms < 10) {
                        continue;
                    }

                    // Flatten RMT symbol edges chronologically and pair each HIGH with its following LOW
                    std::vector<PulsePair> current;
                    current.reserve(48);
                    bool have_hi = false;
                    uint16_t pending_hi = 0;

                    auto flush_frame = [&]() {
                        if (current.size() < 12) {
                            current.clear();
                            return;
                        }
                        RfCode dec;
                        bool ok_dec = false;
                        if (current.size() >= 13 &&
                            (current.back().lo <= 50 || current.back().lo >= 3500)) {
                            std::vector<PulsePair> trimmed(current.begin(), current.end() - 1);
                            ok_dec = DecodeFramePairs(trimmed, dec);
                        }
                        if (!ok_dec) {
                            ok_dec = DecodeFramePairs(current, dec);
                        }
                        if (ok_dec) {
                            bool matched = false;
                            for (auto& sc : seen_codes) {
                                if (sc.protocol == dec.protocol && sc.bits == dec.bits && sc.code == dec.code) {
                                    sc.count++;
                                    matched = true;
                                    if (sc.count >= 2) {
                                        out_rf = dec;
                                        found = true;
                                    }
                                    break;
                                }
                            }
                            if (!matched) {
                                ESP_LOGI(TAG, "RF candidate: proto=%d bits=%d code=0x%lX T=%d",
                                         dec.protocol, dec.bits, static_cast<unsigned long>(dec.code), dec.pulse_us);
                                if (seen_codes.size() >= 16) seen_codes.erase(seen_codes.begin());
                                seen_codes.push_back({dec.protocol, dec.bits, dec.code, 1});
                            }
                        } else if (current.size() >= 16 && current.size() <= 80) {
                            bool clean = true;
                            for (size_t k = 0; k < current.size(); ++k) {
                                if (current[k].hi < 80 || (k + 1 < current.size() && current[k].lo < 80)) {
                                    clean = false;
                                    break;
                                }
                            }
                            if (clean) {
                                bool raw_matched = false;
                                for (const auto& prev : seen_raws) {
                                    if (MatchRawPairs(current, prev)) {
                                        out_rf.protocol = 0;
                                        out_rf.bits = 0;
                                        out_rf.code = 0;
                                        out_rf.pulse_us = 0;
                                        out_rf.raw.clear();
                                        for (size_t k = 0; k < current.size(); ++k) {
                                            out_rf.raw.push_back(clamp_us(current[k].hi));
                                            uint16_t lo_val = current[k].lo;
                                            if (k + 1 == current.size() && lo_val <= 50) {
                                                lo_val = 9500;
                                            }
                                            out_rf.raw.push_back(clamp_us(lo_val));
                                        }
                                        raw_matched = true;
                                        found = true;
                                        break;
                                    }
                                }
                                if (!raw_matched) {
                                    if (seen_raws.size() >= 8) seen_raws.erase(seen_raws.begin());
                                    seen_raws.push_back(current);
                                }
                            }
                        }
                        current.clear();
                    };

                    auto push_edge = [&](uint16_t level, uint16_t dur) {
                        if (found) return;
                        if (dur == 0) {
                            if (have_hi) {
                                current.push_back({pending_hi, 0});
                                have_hi = false;
                            }
                            flush_frame();
                            return;
                        }
                        if (level == 1) {
                            if (have_hi) {
                                // Merge consecutive high edge
                                pending_hi = static_cast<uint16_t>(std::min<uint32_t>(32000, pending_hi + dur));
                            } else {
                                pending_hi = dur;
                                have_hi = true;
                            }
                        } else {
                            if (have_hi) {
                                current.push_back({pending_hi, dur});
                                have_hi = false;
                                if (dur >= 3500) {
                                    flush_frame();
                                }
                            } else if (dur >= 3500) {
                                flush_frame();
                            }
                        }
                    };

                    for (size_t i = 0; i < num_syms && !found; ++i) {
                        const rmt_symbol_word_t& s = rx_buf[i];
                        push_edge(s.level0, s.duration0);
                        push_edge(s.level1, s.duration1);
                    }
                    if (!found) {
                        if (have_hi) {
                            current.push_back({pending_hi, 0});
                            have_hi = false;
                        }
                        flush_frame();
                    }
                }
                rmt_disable(rx_chan);
            }
            rmt_del_channel(rx_chan);
        }
    }

    if (rx_q) vQueueDelete(rx_q);
    if (rx_buf) heap_caps_free(rx_buf);
    learning_ = false;
    if (mtx) xSemaphoreGive(mtx);

    ESP_LOGI(TAG, "RF Learn finished: found=%d proto=%d code=0x%lX",
             found ? 1 : 0, out_rf.protocol, static_cast<unsigned long>(out_rf.code));
    return found;
}

void Rf433Service::RegisterHttpHandlers(httpd_handle_t server) {
    if (!server) return;
    httpd_uri_t rf_status = {
        .uri = "/api/rf/status",
        .method = HTTP_GET,
        .handler = HandleRfStatus,
        .user_ctx = nullptr,
    };
    httpd_uri_t rf_send = {
        .uri = "/api/rf/send",
        .method = HTTP_POST,
        .handler = HandleRfSend,
        .user_ctx = nullptr,
    };
    httpd_uri_t rf_learn = {
        .uri = "/api/rf/learn",
        .method = HTTP_POST,
        .handler = HandleRfLearn,
        .user_ctx = nullptr,
    };
    httpd_uri_t rf_hold = {
        .uri = "/api/rf/hold",
        .method = HTTP_POST,
        .handler = HandleRfHold,
        .user_ctx = nullptr,
    };
    httpd_register_uri_handler(server, &rf_status);
    httpd_register_uri_handler(server, &rf_send);
    httpd_register_uri_handler(server, &rf_learn);
    httpd_register_uri_handler(server, &rf_hold);
    ESP_LOGI(TAG, "Registered HTTP RF handlers on OTA server");
}

void Rf433Service::RegisterMcpTools() {
    auto& mcp = McpServer::GetInstance();

    mcp.AddTool("self.rf.list_buttons",
        "List all saved 433MHz RF remote buttons (fan, light, gate, curtain) configured in Home Assistant.",
        PropertyList(),
        [](const PropertyList& /*props*/) -> ReturnValue {
            if (!WifiStation::GetInstance().IsConnected()) {
                return std::string("{\"ok\":false,\"error\":\"wifi_disconnected\"}");
            }
            std::string body;
            if (!HttpGetText(std::string(RF_ADDON_BASE_URL) + "/api/rf/buttons", body)) {
                return std::string("{\"ok\":false,\"error\":\"haos_addon_unreachable\"}");
            }
            cJSON* root = cJSON_Parse(body.c_str());
            if (!root) return std::string("{\"ok\":false,\"error\":\"invalid_json\"}");
            cJSON* out = cJSON_CreateObject();
            cJSON* arr = cJSON_CreateArray();
            cJSON* btns = cJSON_GetObjectItem(root, "buttons");
            if (cJSON_IsArray(btns)) {
                cJSON* b = nullptr;
                cJSON_ArrayForEach(b, btns) {
                    cJSON* item = cJSON_CreateObject();
                    cJSON* jid = cJSON_GetObjectItem(b, "id");
                    cJSON* jname = cJSON_GetObjectItem(b, "name");
                    cJSON* jaliases = cJSON_GetObjectItem(b, "aliases");
                    if (cJSON_IsString(jid)) cJSON_AddStringToObject(item, "id", jid->valuestring);
                    if (cJSON_IsString(jname)) cJSON_AddStringToObject(item, "name", jname->valuestring);
                    if (cJSON_IsArray(jaliases)) cJSON_AddItemToObject(item, "aliases", cJSON_Duplicate(jaliases, true));
                    cJSON_AddItemToArray(arr, item);
                }
            }
            cJSON_AddBoolToObject(out, "ok", true);
            cJSON_AddItemToObject(out, "buttons", arr);
            cJSON_Delete(root);
            return out;
        });

    mcp.AddTool("self.rf.send_button",
        "Transmit a saved 433MHz RF remote button by Vietnamese name or alias (e.g. 'bat quat', 'mo cong').",
        PropertyList({
            Property("name", kPropertyTypeString)
        }),
        [](const PropertyList& props) -> ReturnValue {
            if (!WifiStation::GetInstance().IsConnected()) {
                return std::string("{\"ok\":false,\"error\":\"wifi_disconnected\"}");
            }
            std::string name = props["name"].value<std::string>();
            std::string body;
            std::string url = std::string(RF_ADDON_BASE_URL) + "/api/rf/lookup?name=" + UrlEncode(name);
            if (!HttpGetText(url, body)) {
                return std::string("{\"ok\":false,\"error\":\"rf_button_not_found\"}");
            }
            cJSON* root = cJSON_Parse(body.c_str());
            if (!root) return std::string("{\"ok\":false,\"error\":\"invalid_json\"}");
            cJSON* btn = cJSON_GetObjectItem(root, "button");
            RfCode rf;
            int repeat = 8;
            bool parsed = ParseRfJson(btn, rf, repeat);
            std::string bname = name;
            cJSON* jn = btn ? cJSON_GetObjectItem(btn, "name") : nullptr;
            if (cJSON_IsString(jn) && jn->valuestring) bname = jn->valuestring;
            cJSON_Delete(root);

            if (!parsed) {
                return std::string("{\"ok\":false,\"error\":\"invalid_rf_button_data\"}");
            }
            bool sent = Rf433Service::GetInstance().Send(rf, repeat);
            cJSON* out = cJSON_CreateObject();
            cJSON_AddBoolToObject(out, "ok", sent);
            cJSON_AddStringToObject(out, "button", bname.c_str());
            return out;
        });
}
"""
    (dst_dir / "rf433_service.cc").write_text(rf_cc, encoding="utf-8")
    print(f"[OK] Installed RF433Service into {dst_dir}")


def patch_ota_server_cc(root: Path) -> None:
    path = root / "main" / "ota_server.cc"
    text = path.read_text(encoding="utf-8")

    old_inc = '#include "display.h"'
    new_inc = (
        '#include "display.h"\n'
        '#include "features/rf/rf433_service.h"'
    )
    text = replace_exact(text, old_inc, new_inc, "ota_server.cc:include_rf433")

    old_cfg = (
        "  httpd_config_t config = HTTPD_DEFAULT_CONFIG();\n"
        "  config.server_port = port;"
    )
    new_cfg = (
        "  httpd_config_t config = HTTPD_DEFAULT_CONFIG();\n"
        "  config.server_port = port;\n"
        "  config.max_uri_handlers = 12;\n"
        "  config.lru_purge_enable = true;\n"
        "  config.recv_wait_timeout = 15;\n"
        "  config.send_wait_timeout = 15;"
    )
    text = replace_exact(text, old_cfg, new_cfg, "ota_server.cc:httpd_config")

    old_started = '  ESP_LOGI(kTag, "OTA Webserver started");'
    new_started = (
        '  Rf433Service::GetInstance().RegisterHttpHandlers(server_handle_);\n'
        '  ESP_LOGI(kTag, "OTA Webserver started");'
    )
    text = replace_exact(text, old_started, new_started, "ota_server.cc:register_rf_handlers")

    path.write_text(text, encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_audio_mic(root: Path) -> None:
    codec_path = root / "main" / "audio" / "codecs" / "no_audio_codec.cc"
    codec_text = codec_path.read_text(encoding="utf-8")
    old_read = (
        "    for (int i = 0; i < samples; i++) {\n"
        "        int32_t value = bit32_buffer[i] >> 12;\n"
        "        dest[i] = (value > INT16_MAX) ? INT16_MAX : (value < -INT16_MAX) ? -INT16_MAX : (int16_t)value;\n"
        "    }"
    )
    new_read = (
        "    for (int i = 0; i < samples; i++) {\n"
        "        int32_t value = bit32_buffer[i] >> 11; // +6 dB mic gain for INMP441\n"
        "        dest[i] = (value > INT16_MAX) ? INT16_MAX : (value < -INT16_MAX) ? -INT16_MAX : (int16_t)value;\n"
        "    }"
    )
    codec_text = replace_exact(codec_text, old_read, new_read, "no_audio_codec.cc:mic_gain")
    codec_path.write_text(codec_text, encoding="utf-8")
    print(f"[OK] Patched {codec_path}")

    afe_path = root / "main" / "audio" / "processors" / "afe_audio_processor.cc"
    afe_text = afe_path.read_text(encoding="utf-8")
    old_agc = (
        "    afe_config->agc_init = false;\n"
        "    afe_config->memory_alloc_mode = AFE_MEMORY_ALLOC_MORE_PSRAM;"
    )
    new_agc = (
        "    afe_config->agc_init = true;\n"
        "    afe_config->agc_mode = AFE_AGC_MODE_WEBRTC;\n"
        "    afe_config->agc_compression_gain_db = 9;\n"
        "    afe_config->agc_target_level_dbfs = 3;\n"
        "    afe_config->memory_alloc_mode = AFE_MEMORY_ALLOC_MORE_PSRAM;"
    )
    afe_text = replace_exact(afe_text, old_agc, new_agc, "afe_audio_processor.cc:agc")
    afe_path.write_text(afe_text, encoding="utf-8")
    print(f"[OK] Patched {afe_path}")


def main() -> int:
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print("Usage: python3 apply_patches.py <path-to-xiaozhi-src> [<path-to-cuktech-repo>]", file=sys.stderr)
        return 1

    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        print(f"Error: directory not found: {root}", file=sys.stderr)
        return 1

    cuktech_root = Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else (root.parent / "cuktech_src")
    if not cuktech_root.is_dir():
        print(f"Error: cuktech repo not found: {cuktech_root}", file=sys.stderr)
        return 1

    install_cuktech_ble(root, cuktech_root)
    install_rf433_service(root)
    patch_board_config_h(root)
    patch_compact_wifi_board_lcd(root)
    patch_lcd_display_cc(root)
    patch_board_config_json(root)
    patch_main_cmakelists(root)
    patch_weather_model_h(root)
    patch_weather_service_cc(root)
    patch_weather_ui(root)
    patch_ota_server_cc(root)
    patch_application_cc(root)
    patch_audio_mic(root)
    print("All patches applied cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
