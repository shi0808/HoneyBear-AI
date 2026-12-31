#include "pet.h"
#include <cassert>
using namespace honey;
int main() {
    Pet pet;
    assert(pet.face(1,-1,false,false)==Mood::Idle);
    assert(pet.face(60000,12,false,false)==Mood::Doze);
    assert(pet.face(60001,22,false,false)==Mood::Sleep);
    pet.react(60002,pet.touch(60002,true));
    assert(pet.face(60003,0,false,false)==Mood::Happy);
    assert(pet.touch(63001,true)==Action::None);
    assert(pet.touch(63002,true)==Action::Hold);
    assert(pet.touch(63003,true)==Action::None);
    assert(pet.face(64000,6,false,true)==Mood::Speak);
    assert(pet.face(64001,6,true,false)==Mood::Listen);
    assert(pet.face(64002,7,false,false)==Mood::Idle);
    for (int n=1;n<=4;++n) {
        Motion m;
        Action a=Action::None;
        for(int i=0;i<n;i++) {
            m.update(i*150,0,0,1000);
            a=m.update(i*150+20,0,0,1600);
        }
        if(n==4) {assert(a==Action::Shake); assert(m.update(800,0,0,1000)==Action::None);}
        else assert(m.update(1000,0,0,1000)==(n==1?Action::Pet:n==2?Action::Wake:Action::Triple));
    }
    Motion m;
    for(int i=0;i<4;i++) assert(m.update(i*20,0,0,1200)==Action::None);
    assert(m.update(80,0,0,1200)==Action::Lift);
    assert(m.update(1500,0,0,1000)==Action::Down);
}
