#pragma once
#include "CoreMinimal.h"

namespace PryorsRiver
{
    struct FStation
    {
        double X,Y,Z,Yaw;
        FVector Point() const { return FVector(X,Y,Z)*100.; }
        FVector Inward() const { return FRotator(0,Yaw,0).Vector(); }
    };
    #include "PryorsRiverData.inl"

    inline bool Crossed(const FVector& From,const FVector& To)
    {
        if (From.ContainsNaN() || To.ContainsNaN() || FVector::DistSquared(From,To)>FMath::Square(4000.)) return false;
        for (const auto& Gate:Gates)
        {
            const FVector Normal=Gate.Inward();
            const FVector A=From-Gate.Point(),B=To-Gate.Point();
            const double Start=A|Normal,End=B|Normal;
            if (Start<=0. || End>0.) continue;
            const FVector Hit=A+(B-A)*(Start/(Start-End));
            if (FMath::Abs(Hit.Z)<240. && Hit.Z>=-20. && Hit.SizeSquared2D()<=FMath::Square(960.)) return true;
        }
        return false;
    }
}
