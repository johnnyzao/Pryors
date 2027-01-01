#pragma once
#include "CoreMinimal.h"
#include "PryorsWorkshopBuild.generated.h"

USTRUCT()
struct FKoukiAxle
{
    GENERATED_BODY()
    UPROPERTY() int32 Height=0;
    UPROPERTY() int32 Width=0;
    UPROPERTY() int32 Diameter=0;
    UPROPERTY() int32 Camber=0;

    // Millimetres, tenths of an inch and tenths of a degree.
    int32 MinimumHeight() const { return -20+(Camber<0 ? (-Camber*3+49)/50 : (Camber+9)/10); }
    bool Valid() const
    {
        return Camber>=-50 && Camber<=20 && Height>=MinimumHeight() && Height<=45 &&
            Width>=-20 && Width<=30 && Diameter>=-10 && Diameter<=20;
    }
};

USTRUCT()
struct FKoukiBuild
{
    GENERATED_BODY()
    UPROPERTY() FKoukiAxle Front;
    UPROPERTY() FKoukiAxle Rear;
    UPROPERTY() int32 Rim=0;
    UPROPERTY() int32 Tire=0;
    UPROPERTY() bool bSpoiler=false;
    UPROPERTY() bool bSkirts=false;
    UPROPERTY() bool bLip=false;
    UPROPERTY() int32 Paint=0;
    UPROPERTY() int32 Finish=0;
    UPROPERTY() FColor Body=FColor(247,234,213);
    UPROPERTY() FColor Secondary=FColor(247,234,213);
    UPROPERTY() FColor Side=FColor(138,92,255);
    UPROPERTY() FColor Trim=FColor(173,59,64);
    UPROPERTY() FColor Rims=FColor(160,164,170);
    UPROPERTY() FColor Interior=FColor(65,77,89);
    UPROPERTY() bool bMetal=true;
    bool Valid() const
    {
        return Front.Valid() && Rear.Valid() && Rim>=0 && Rim<=2 && Tire>=0 && Tire<=1 &&
            Paint>=0 && Paint<=6 && Finish>=0 && Finish<=4 &&
            Body.A==255 && Secondary.A==255 && Side.A==255 && Trim.A==255 && Rims.A==255 && Interior.A==255;
    }
    static int32 MaxLift(int32 Model,bool FrontAxle);
    static int32 MinWidth(int32 Model,bool FrontAxle);
    static int32 MaxWidth(int32 Model,bool FrontAxle);
    static int32 MaxCamber(int32 Model,bool FrontAxle);
    static int32 MaxDiameter(int32 Model,bool FrontAxle);
    static int32 MinHeight(int32 Model,bool FrontAxle,int32 Camber);
    static bool HasWing(int32 Model) { return Model!=17 && Model!=18; }
    static bool CanPaint(int32 Model) { return Model<19; }
    bool Tuned() const
    {
        return Rim || Tire || Front.Height || Rear.Height || Front.Width || Rear.Width ||
            Front.Camber || Rear.Camber || Front.Diameter || Rear.Diameter;
    }
    void RestoreFactoryPaint()
    {
        const FKoukiBuild Original;
        Paint=Finish=0;
        Body=Original.Body;
        Secondary=Original.Secondary;
        Side=Original.Side;
        Trim=Original.Trim;
        Rims=Original.Rims;
        Interior=Original.Interior;
        bMetal=Original.bMetal;
    }
    bool ValidFor(int32 Model) const;
    void Preset(int32 Index);
};
