#pragma once

#if !UE_BUILD_SHIPPING
class APryorsCar;
namespace PryorsPoleTest
{
    inline const APryorsCar* Front=nullptr;
    inline const APryorsCar* Back=nullptr;
    inline int Sequence=0,Post=0,Bumper=0,Pit=0;
    inline void Track(const APryorsCar* Leader,const APryorsCar* Pursuer)
    {
        Front=Leader;
        Back=Pursuer;
        Sequence=Post=Bumper=Pit=0;
    }
}
#endif
