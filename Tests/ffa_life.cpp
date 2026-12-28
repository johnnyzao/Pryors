#include "../Source/Pryors/Gameplay/Modes/PryorsFFA.h"
#include <cassert>

int main()
{
    using namespace PryorsFFA;
    FLife A, B;
    int Deliveries = 0;
    FSelection Given;
    auto Issue = [&](FSelection Choice) { ++Deliveries; Given = Choice; return true; };
    assert(!A.CanTakeDamage(100) && !A.Died(0) && !A.Deploy(0, Issue));
    assert(!A.Select({10,-1},10,true) && !A.Select({0,7},10,false));
    assert(A.Select({9,7},10,true));
    assert(!A.Deploy(1, [](FSelection){ return false; }) && A.Last().Kit == -1);
    assert(A.Deploy(2, Issue) && Given.Car == 7 && Given.Kit == 9);
    assert(!A.CanTakeDamage(4.99) && A.CanTakeDamage(5));
    assert(!A.Select({1,-1},10,true) && !A.Deploy(6,Issue));
    assert(A.Died(7) && !A.Died(8) && !A.VisitShop(9) && !A.Deploy(9.99,Issue));
    assert(A.Deploy(10,Issue) && Given.Kit == 9 && Given.Car == -1);
    assert(!A.CanTakeDamage(10));
    A.Fired();
    assert(A.CanTakeDamage(10) && A.Died(11) && A.VisitShop(14));
    assert(!A.Deploy(14,Issue) && A.Select({2,-1},10,false) && A.Deploy(15,Issue));
    assert(A.Died(16) && A.Deploy(19,Issue) && Given.Kit == 2);
    assert(Deliveries == 4 && B.Last().Kit == -1 && !B.Deploy(20,Issue));
}
