// Standalone compile-time checks. No Unreal process or map is required.
#include "../Source/Pryors/Gameplay/PryorsSwimRules.h"
using namespace PryorsSwim;

constexpr FSheet Dry{};
constexpr FSheet Trial{180.,0.,0.,true};
static_assert(Porto.Centre()==-60. && Marina.Centre()==-225.);
static_assert(Trial.Centre()==125. && Speed==180.f);
static_assert(!Dry.Covers(0,0) && Dry.Recover(0,0,-181.,true));
static_assert(!Trial.Covers(0,0) && Trial.Covers(1.,0.));
static_assert(!Trial.Deep(125.,true) && Trial.Deep(123.,true));
static_assert(!Porto.Deep(-59.,false) && Porto.Deep(-60.,false));
static_assert(Porto.Covers(250000.,-250000.) && !Porto.Covers(250001.,0.));
static_assert(!Marina.Recover(0,0,-181.,true) && !Marina.Recover(0,0,-225.,true));
static_assert(Marina.Recover(0,0,-225.,false) && Marina.Recover(0,0,-406.,true));
static_assert(Marina.Covers(0,-1200000.) && !Marina.Covers(0,-1200001.));
static_assert(Marina.Recover(0,-1200001.,-225.,true));
