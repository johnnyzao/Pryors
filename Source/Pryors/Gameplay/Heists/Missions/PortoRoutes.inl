// Included by HeistMissions.cpp. These bits belong to a route, never to the heist catalogue.
#include "Engine/TargetPoint.h"

namespace PortoRoutes
{
    // Keep every original page (including the journals) and squad slot distinct.
    constexpr uint8 Page=Jobs::Pages(PryorsCity::Thief)+1;
    constexpr int32 FirstSlot=3;
    constexpr bool Supports(int32 Profile)
    {
        return Profile==PryorsCity::Police || Profile==PryorsCity::Civil;
    }

    struct FStop { const TCHAR* Tag; const TCHAR* Name; };
    constexpr FStop Stops[]={
        {TEXT("PortoMission05"),TEXT("São Bento")},
        {TEXT("PortoMission11"),TEXT("Livraria Lello")},
        {TEXT("PortoMission10"),TEXT("Mercado do Bolhão")},
        {TEXT("PortoMission18"),TEXT("Mercado Beira-Rio")},
        {TEXT("PortoMission22"),TEXT("Casa da Música")},
        {TEXT("PortoMission23"),TEXT("Estádio do Dragão")}
    };
    constexpr int32 Count=UE_ARRAY_COUNT(Stops);
    static_assert(Count==6);
    using FMarkers=TArray<TWeakObjectPtr<ATargetPoint>>;

    // The client discovers the extra page on request. The server independently checks
    // the complete set on acceptance. Never offer a half-installed district.
    bool Find(UWorld* World,FMarkers& Markers)
    {
        if (!PryorsMaps::IsTwin(World)) return false;
        Markers.SetNum(Count);
        for (TActorIterator<ATargetPoint> It(World);It;++It)
            for (int32 I=0;I<Count;++I)
                if (It->ActorHasTag(Stops[I].Tag))
                {
                    if (Markers[I].IsValid()) return false;
                    Markers[I]=*It;
                }
        for (int32 I=0;I<Count;++I)
        {
            if (!Markers[I].IsValid()) return false;
            const FVector Point=Markers[I]->GetActorLocation();
            if (Point.IsZero() || Point.ContainsNaN()) return false;
            for (int32 J=0;J<I;++J)
                if (FVector::DistSquared(Point,Markers[J]->GetActorLocation())<=FMath::Square(2.*PryorsCity::Reach))
                    return false;
        }
        return true;
    }

    constexpr uint64 Targets(Jobs::Job Task,int32 Slot)
    {
        using Jobs::Bit;
        if (Task==Jobs::PharmacyRun && Slot>=0 && Slot<3) return Bit(Slot*2)|Bit(Slot*2+1);
        if (Task==Jobs::Patrol && Slot==0) return Bit(0)|Bit(1)|Bit(4)|Bit(5);
        if (Task==Jobs::Patrol && Slot==2) return Bit(0)|Bit(2)|Bit(3)|Bit(4);
        return 0;
    }

    FString Names(uint64 Mask,int32 Nearest=INDEX_NONE)
    {
        TArray<FString> Places;
        if (Nearest!=INDEX_NONE) Places.Add(Stops[Nearest].Name);
        for (int32 I=0;I<Count;++I)
            if (I!=Nearest && (Mask & Jobs::Bit(I))) Places.Add(Stops[I].Name);
        return FString::Join(Places,TEXT(", "));
    }

    FString Detail(Jobs::Job Task,int32 Slot)
    {
        const FString Joiner=TEXT("   ·   ");
        const FString Action=Task==Jobs::Patrol ? FString(TEXT("Enter on foot")) :
            FString(TEXT("Collect medicine on foot at hospital reception."))+Joiner+TEXT("Deliveries");
        return Action+Joiner+Names(Targets(Task,Slot));
    }
}
