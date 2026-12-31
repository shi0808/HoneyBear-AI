#pragma once
#include <esp_random.h>
#include <atomic>
#include <ctime>
#include "pet.h"
#include "power_save_timer.h"

namespace honey {
extern const char dizzy_start[] asm("_binary_honeybear_dizzy_ogg_start");
extern const char dizzy_end[] asm("_binary_honeybear_dizzy_ogg_end");

class BearDisplay final : public SpiLcdDisplay {
    Pet pet_;
    PowerSaveTimer* power_ = nullptr;
    i2c_master_dev_handle_t imu_ = nullptr;
    std::atomic<Action> pending_{Action::None};
    bool pressed_ = false;
    lv_obj_t *face_, *eyes_[2], *glints_[2], *cheeks_[2], *mouth_, *nose_, *brows_[2];
    int64_t blink_ = 3500;
    int dim_ = 0;

    static lv_obj_t* oval(lv_obj_t* parent, uint32_t color) {
        auto* o = lv_obj_create(parent);
        lv_obj_remove_style_all(o);
        lv_obj_remove_flag(o, LV_OBJ_FLAG_SCROLLABLE);
        lv_obj_remove_flag(o, LV_OBJ_FLAG_CLICKABLE);
        lv_obj_set_style_radius(o, LV_RADIUS_CIRCLE, 0);
        lv_obj_set_style_bg_color(o, lv_color_hex(color), 0);
        lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
        return o;
    }

    static void place(lv_obj_t* o, int x, int y, int w, int h) {
        lv_obj_set_size(o, w, h);
        lv_obj_set_pos(o, x - w / 2, y - h / 2);
    }

    static void visible(lv_obj_t* o, bool show) {
        if (show)
            lv_obj_remove_flag(o, LV_OBJ_FLAG_HIDDEN);
        else
            lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN);
    }

    void draw(Mood mood, int64_t now) {
        bool sleepy = mood == Mood::Sleep || mood == Mood::Doze;
        bool happy = mood == Mood::Happy || mood == Mood::Blush;
        bool dizzy = mood == Mood::Dizzy;
        bool wide = mood == Mood::Surprise || mood == Mood::Listen;
        if (now > blink_ + 150)
            blink_ = now + 2200 + esp_random() % 3100;
        bool closed = sleepy || happy || (!wide && !dizzy && now >= blink_);
        int bob = int(4 * sinf(now / (sleepy ? 800.f : 460.f)));
        int look = dizzy ? int(11 * sinf(now / 90.f)) : int(4 * sinf(now / 1300.f));
        for (int i = 0; i < 2; ++i) {
            int dir = i ? 1 : -1, x = 120 + 52 * dir + look;
            int y = 122 + bob + (dizzy ? dir * int(10 * cosf(now / 90.f)) : 0);
            place(eyes_[i], x, y, closed ? 36 : wide ? 39 : 29, closed ? 6 : wide ? 56 : 42);
            visible(glints_[i], !closed);
            place(glints_[i], x - 5, y - 9, 9, 10);
            place(cheeks_[i], 120 + 76 * dir, 161 + bob, happy ? 41 : 27, happy ? 22 : 12);
            lv_obj_set_style_bg_color(cheeks_[i], lv_color_hex(happy ? 0xff7380 : 0xfca48c), 0);
            visible(brows_[i], mood == Mood::Angry || wide);
            place(brows_[i], x, 82 + bob, 30, 6);
            lv_obj_set_style_transform_rotation(brows_[i], mood == Mood::Angry ? -dir * 220 : 0, 0);
        }
        place(nose_, 120, 151 + bob, 22, 14);
        int open = mood == Mood::Speak ? 10 + int(18 * std::abs(sinf(now / 95.f)))
                                       : (wide || dizzy ? 20
                                          : happy       ? 15
                                                        : 6);
        place(mouth_, 120, 180 + bob, wide || sleepy ? 14 : 32, open);
    }

    void tick() {
        auto& app = Application::GetInstance();
        auto state = app.GetDeviceState();
        auto now = esp_timer_get_time() / 1000;
        auto event = pending_.exchange(Action::None);
        bool active = state == kDeviceStateIdle || state == kDeviceStateListening ||
                      state == kDeviceStateSpeaking || state == kDeviceStateConnecting;
        visible(face_, active);
        if (!active) {
            pet_.last = now;
            pressed_ = false;
            pet_.touch(now, false);
            if (dim_)
                Board::GetInstance().GetBacklight()->RestoreBrightness();
            dim_ = 0;
            return;
        }
        auto touch = pet_.touch(now, pressed_);
        if (touch != Action::None && event != Action::Shake)
            event = touch;
        if (event != Action::None && state == kDeviceStateIdle) {
            pet_.react(now, event);
            app.Schedule([this, event]() {
                power_->WakeUp();
                auto& app = Application::GetInstance();
                if (event == Action::Wake && app.GetDeviceState() == kDeviceStateIdle)
                    app.ToggleChatState();
            });
        }
        time_t t = time(nullptr);
        struct tm local = {};
        localtime_r(&t, &local);
        auto mood = pet_.face(now, local.tm_year >= 124 ? local.tm_hour : -1,
                              state == kDeviceStateListening || state == kDeviceStateConnecting,
                              state == kDeviceStateSpeaking);
        int dim = mood == Mood::Sleep ? 6 : mood == Mood::Doze ? 20 : 0;
        if (dim_ != dim) {
            dim_ = dim;
            auto* light = Board::GetInstance().GetBacklight();
            if (dim)
                light->SetBrightness(dim);
            else
                light->RestoreBrightness();
        }
        draw(mood, now);
    }

    bool initMotion(i2c_master_bus_handle_t bus) {
        for (uint8_t addr : {0x6a, 0x6b}) {
            if (i2c_master_probe(bus, addr, 40) != ESP_OK)
                continue;
            i2c_device_config_t cfg = {};
            cfg.device_address = addr;
            cfg.scl_speed_hz = 400000;
            if (i2c_master_bus_add_device(bus, &cfg, &imu_) != ESP_OK)
                continue;
            uint8_t reg = 0, id = 0;
            auto write = [this](uint8_t r, uint8_t v) {
                uint8_t data[]{r, v};
                return i2c_master_transmit(imu_, data, 2, 25) == ESP_OK;
            };
            if (i2c_master_transmit_receive(imu_, &reg, 1, &id, 1, 25) == ESP_OK && id == 5 &&
                write(0x02, 0x60) && write(0x03, 0x25) && write(0x08, 1))
                return true;
            i2c_master_bus_rm_device(imu_);
            imu_ = nullptr;
        }
        return false;
    }

    void sample() {
        Motion motion;
        uint8_t reg = 0x35;
        for (;;) {
            vTaskDelay(pdMS_TO_TICKS(20));
            int16_t xyz[3] = {};
            if (i2c_master_transmit_receive(imu_, &reg, 1, reinterpret_cast<uint8_t*>(xyz), 6,
                                            20) != ESP_OK) {
                vTaskDelay(pdMS_TO_TICKS(500));
                continue;
            }
            auto action = motion.update(esp_timer_get_time() / 1000, xyz[0] * 1000 / 4096,
                                        xyz[1] * 1000 / 4096, xyz[2] * 1000 / 4096);
            if (action == Action::None)
                continue;
            pending_.store(action);
            auto& app = Application::GetInstance();
            if (action == Action::Shake && app.GetDeviceState() == kDeviceStateIdle)
                app.PlaySound(std::string_view(dizzy_start, dizzy_end - dizzy_start));
        }
    }

public:
    using SpiLcdDisplay::SpiLcdDisplay;

    void attach(i2c_master_bus_handle_t bus, PowerSaveTimer* power) {
        power_ = power;
        if (!initMotion(bus) ||
            xTaskCreate([](void* ctx) { static_cast<BearDisplay*>(ctx)->sample(); }, "bear_imu",
                        4096, this, 2, nullptr) != pdPASS)
            ESP_LOGW("HoneyBear", "Motion unavailable; using touch only");
    }

    void SetupUI() override {
        if (setup_ui_called_)
            return;
        SpiLcdDisplay::SetupUI();
        DisplayLockGuard guard(this);
        if (!guard)
            return;
        face_ = oval(lv_screen_active(), 0xffdc9e);
        lv_obj_set_style_radius(face_, 0, 0);
        lv_obj_set_size(face_, 240, 284);
        lv_obj_add_flag(face_, LV_OBJ_FLAG_CLICKABLE);
        lv_obj_add_event_cb(
            face_,
            [](lv_event_t* e) {
                auto* self = static_cast<BearDisplay*>(lv_event_get_user_data(e));
                auto code = lv_event_get_code(e);
                if (code == LV_EVENT_PRESSED) {
                    self->pressed_ = true;
                    self->pending_.store(Action::Pet);
                }
                if (code == LV_EVENT_RELEASED || code == LV_EVENT_PRESS_LOST)
                    self->pressed_ = false;
            },
            LV_EVENT_ALL, this);
        place(oval(face_, 0xfff1cb), 120, 171, 98, 75);
        for (int i = 0; i < 2; ++i) {
            eyes_[i] = oval(face_, 0x48291e);
            glints_[i] = oval(face_, 0xfffdf6);
            cheeks_[i] = oval(face_, 0xfca48c);
            brows_[i] = oval(face_, 0x67351f);
        }
        nose_ = oval(face_, 0x593124);
        mouth_ = oval(face_, 0x773f31);
        visible(face_, false);
        lv_timer_create(
            [](lv_timer_t* timer) {
                static_cast<BearDisplay*>(lv_timer_get_user_data(timer))->tick();
            },
            60, this);
    }
};
}  // namespace honey
