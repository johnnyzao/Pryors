#pragma once

#include "PryorsFieldGrid.h"

// A city counter supplies zero for Home. The safe is never a payment source.
namespace PryorsNotes
{
    inline int32 Total(int32 Pack,int32 Pouch,int32 Home)
    {
        return Pack+Pouch+Home;
    }

    inline bool Pay(int32 Price,int32& Pack,int32& Pouch,int32& Home)
    {
        if (Price<0 || Price>Total(Pack,Pouch,Home)) return false;
        const int32 Loose=FMath::Min(Price,Pack);
        Pack-=Loose;
        Price-=Loose;
        const int32 Secured=FMath::Min(Price,Pouch);
        Pouch-=Secured;
        Home-=Price-Secured;
        return true;
    }

    using FItems=TArray<FPryorsFieldItem>;
    inline int32 Total(const FItems& Pack,const FItems& Pouch,int32 Home)
    {
        using namespace PryorsFieldGrid;
        return Total(Units(Pack,Cash),Units(Pouch,Cash),Home);
    }

    inline bool Pay(int32 Price,FItems& Pack,FItems& Pouch,int32& Home)
    {
        using namespace PryorsFieldGrid;
        int32 Loose=Units(Pack,Cash),Secured=Units(Pouch,Cash);
        const int32 Before=Loose,Inside=Secured;
        if (!Pay(Price,Loose,Secured,Home)) return false;
        TakeUnits(Pack,Cash,Before-Loose);
        TakeUnits(Pouch,Cash,Inside-Secured);
        return true;
    }
}
