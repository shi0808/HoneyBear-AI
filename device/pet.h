#pragma once
#include <cmath>
#include <cstdint>

namespace honey {
enum class Mood { Idle, Happy, Blush, Surprise, Dizzy, Angry, Doze, Sleep, Listen, Speak };
enum class Action { None, Pet, Hold, Lift, Down, Shake, Wake, Triple };

// Input in milligravity, sampled at 50 Hz. Group impulses before deciding between
// a tap and repeated shaking. All elapsed times use a monotonic millisecond clock.
struct Motion {
    int64_t last_peak = -1000, last_move = 0, cooldown = 0;
    int peaks = 0, strong = 0, moving = 0;
    bool raised = false, armed = true;

    Action update(int64_t now, int x, int y, int z) {
        const int delta =
            std::abs(int(std::sqrt(float(x) * x + float(y) * y + float(z) * z)) - 1000);
        if (now < cooldown)
            return Action::None;
        if (delta < 200)
            armed = true;
        if (delta > 90)
            last_move = now;
        if (delta > 420 && armed && now - last_peak >= 85) {
            armed = false;
            last_peak = now;
            ++peaks;
            if (delta > 800)
                ++strong;
        }
        if (peaks >= 4 || strong >= 3) {
            peaks = strong = moving = 0;
            cooldown = now + 2500;
            return Action::Shake;
        }
        if (peaks && now - last_peak > 370) {
            const int count = peaks;
            peaks = strong = moving = 0;
            return count == 1 ? Action::Pet : count == 2 ? Action::Wake : Action::Triple;
        }
        moving = delta > 110 && delta < 420 ? moving + 1 : 0;
        if (!peaks && !raised && moving >= 5) {
            raised = true;
            return Action::Lift;
        }
        if (raised && now - last_move > 1200) {
            raised = false;
            return Action::Down;
        }
        return Action::None;
    }
};

struct Pet {
    int64_t last = 0, until = 0, press = -1;
    Mood reaction = Mood::Idle;
    bool held = false;

    Action touch(int64_t now, bool down) {
        if (!down) {
            press = -1;
            held = false;
        } else if (press < 0) {
            press = now;
            return Action::Pet;
        } else if (now - press >= 3000 && !held) {
            held = true;
            return Action::Hold;
        }
        return Action::None;
    }

    void react(int64_t now, Action action) {
        if (action == Action::None || (reaction == Mood::Dizzy && now < until))
            return;
        last = now;
        until = now + 2200;
        switch (action) {
            case Action::Shake:
                reaction = Mood::Dizzy;
                until = now + 3000;
                break;
            case Action::Lift:
                reaction = Mood::Surprise;
                break;
            case Action::Triple:
                reaction = Mood::Angry;
                break;
            case Action::Wake:
                reaction = Mood::Listen;
                break;
            case Action::Hold:
                reaction = Mood::Blush;
                break;
            default:
                reaction = Mood::Happy;
                break;
        }
    }

    Mood face(int64_t now, int hour, bool listening, bool speaking) {
        if (speaking || listening) {
            last = now;
            until = 0;
            return speaking ? Mood::Speak : Mood::Listen;
        }
        if (now < until)
            return reaction;
        if (hour >= 22 || (hour >= 0 && hour < 7))
            return Mood::Sleep;
        return now - last >= 60000 ? Mood::Doze : Mood::Idle;
    }
};
}  // namespace honey
