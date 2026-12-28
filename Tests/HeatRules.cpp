#include "../Source/Pryors/Online/PryorsHeatRules.h"
#include <cstdio>
#include <initializer_list>

// Prints the share of sales all over the scale, for Tests/progress_rules.py to compare with the service.
int main()
{
    for (long long Sold=0;Sold<4000000;Sold+=99991)
        for (long long Sale : {1LL,99LL,1388LL,30000LL,700001LL,2000000000LL})
            std::printf("%lld %lld %lld\n",Sold,Sale,static_cast<long long>(PryorsHeat::Kept(Sold,Sale)));
}
