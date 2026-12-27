#include "PryorsZingut.h"
#include "PryorsFpsRules.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/ConfigCacheIni.h"

namespace PryorsZingut
{
    namespace
    {
        constexpr float StepSeconds=1.f/120;
        constexpr int32 Capacity=PryorsFps::Magazine(Design);
        constexpr float Seat=float(PryorsFps::ReloadCommitPhase(Design,false));
        constexpr TCHAR Section[]=TEXT("PRYORS.WeaponSkins");
        TOptional<bool> Choice;
        FVector3f Chamber(FVector V)
        {
            const float X=V.X-.166*V.Z;
            return FVector3f(X,.103*X-V.Z,V.Y);
        }
    }

    bool Selected()
    {
        if (!Choice.IsSet() && GConfig && !GGameUserSettingsIni.IsEmpty())
        {
            bool bWear=false;
            GConfig->GetBool(Section,TEXT("VX9Zingut"),bWear,GGameUserSettingsIni);
            Choice=bWear;
        }
        return Choice.Get(false);
    }

    void Select(bool bWear)
    {
        Choice=bWear;
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("ZingutTest")) ||
            FParse::Param(FCommandLine::Get(),TEXT("ZingutPlayTest"))) return;
#endif
        if (!GConfig || GGameUserSettingsIni.IsEmpty()) return;
        GConfig->SetBool(Section,TEXT("VX9Zingut"),bWear,GGameUserSettingsIni);
        GConfig->Flush(false,GGameUserSettingsIni);
    }
}

bool FPryorsZingut::Bind(UStaticMeshComponent& Model,UStaticMeshComponent& Body,UStaticMeshComponent& Piece,UStaticMeshComponent& Loose)
{
    auto* Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/VX9/Zingut/M_Zingut"));
    auto* Shell=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/VX9/Zingut/M_ZingutGlass"));
    auto* Sweet=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/VX9/Zingut/SM_ZingutCharm"));
    if (!Ink || !Shell || !Sweet) return false;
    auto* Window=UMaterialInstanceDynamic::Create(Shell,&Piece);
    if (!Window) return false;
    for (int32 I=0;I<20;++I)
    {
        const FName Key(*FString::Printf(TEXT("%s%d"),I<16 ? TEXT("Slice") : TEXT("Spin"),I<16 ? I : I-16));
        if (!Window->InitializeVectorParameterAndGetIndex(Key,FLinearColor::Transparent,Indices[I])) return false;
    }
    Paint=Ink;
    Body.SetMaterial(0,Ink);
    Glass=Window;
    Piece.SetMaterial(0,Window);
    Loose.SetMaterial(0,Shell);
    auto* Drop=NewObject<UStaticMeshComponent>(Model.GetOwner());
    Drop->SetupAttachment(&Model);
    Drop->SetStaticMesh(Sweet);
    Drop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Drop->SetCanEverAffectNavigation(false);
    Drop->SetCastShadow(false);
    Drop->SetOnlyOwnerSee(Model.bOnlyOwnerSee);
    Drop->SetOwnerNoSee(Model.bOwnerNoSee);
    Drop->SetVisibility(Model.GetVisibleFlag());
    Drop->SetRelativeLocation(FVector(-1.35,3.4,8.62));
    Drop->RegisterComponent();
    Charm=Drop;
    return true;
}

void FPryorsZingut::Remove(UStaticMeshComponent& Model)
{
    if (Charm.IsValid()) Charm->DestroyComponent();
    if (Paint.IsValid() && Model.GetMaterial(0)==Paint.Get()) Model.SetMaterial(0,nullptr);
}

void FPryorsZingut::Fill()
{
    constexpr float Layout[16][3]={
        {14,15,10},{36,13,9},{33,35,11},{12,38,8},{18,57,10},{41,54,8},{36,74,10},{12,76,7},
        {19,12,9},{40,20,9},{15,34,11},{36,43,10},{11,56,8},{30,63,10},{43,77,7},{13,76,9}};
    for (int32 I=0;I<16;++I)
        Fruit[I]={FVector3f(Layout[I][0],Layout[I][1],I<8 ? 7.9f : -7.9f),FVector3f::ZeroVector,Layout[I][2]};
    Count=16;
    Quiet=Still=Debt=0;
    Shots=Burst=0;
    for (int32 Pass=0;Pass<12;++Pass) Contacts();
}

void FPryorsZingut::Contacts()
{
    for (int32 I=0;I<16;++I)
    {
        auto& A=Fruit[I];
        if (!A.R) continue;
        for (int32 J=I+1;J<(I<8 ? 8 : 16);++J)
        {
            auto& B=Fruit[J];
            if (!B.R) continue;
            const float X=B.P.X-A.P.X,Y=B.P.Y-A.P.Y,R=A.R+B.R,D2=X*X+Y*Y;
            if (D2>=R*R) continue;
            const float D=FMath::Sqrt(D2);
            const FVector3f N=D>0 ? FVector3f(X/D,Y/D,0) : FVector3f(1,0,0);
            const FVector3f Offset=N*((R-D)*.5f);
            A.P-=Offset;
            B.P+=Offset;
            const float V=FVector3f::DotProduct(A.V-B.V,N);
            if (V<=0) continue;
            const FVector3f Impulse=N*(V*(V>36 ? .64f : .5f));
            A.V-=Impulse;
            B.V+=Impulse;
        }
        // Later pairs cannot push this slice again during this pass.
        for (int32 Axis=0;Axis<2;++Axis)
        {
            const float Limit=FMath::Clamp(A.P[Axis],(Axis ? 3.f : 2.f)+A.R,(Axis ? 85.f : 51.f)-A.R);
            if ((A.P[Axis]-Limit)*A.V[Axis]>0) A.V[Axis]*=FMath::Abs(A.V[Axis])>40 ? -.32f : 0.f;
            A.P[Axis]=Limit;
        }
    }
}

void FPryorsZingut::Kick(bool bSeat)
{
    Quiet=Still=0;
    for (int32 I=0;I<16;++I)
    {
        auto& A=Fruit[I];
        if (!A.R) continue;
        const float P=I*2.4f+Shots*1.77f;
        const float Power=bSeat ? 260.f : 175.f+Burst*11.f;
        A.V.X=FMath::Clamp(A.V.X*.42f+FMath::Sin(P)*(bSeat ? 98 : 65+20*Burst),-290.f,290.f);
        A.V.Y=FMath::Clamp(A.V.Y*.33f-Power*(.83f+.32f*FMath::Cos(P))+Burst*47*FMath::Sin(2.1f*P),-335.f,335.f);
        A.V.Z=39*FMath::Sin(P*.76f);
        A.Spin=(bSeat ? 8 : 5+Burst)*FMath::Cos(P*1.4f);
    }
}

void FPryorsZingut::Step()
{
    constexpr float H=PryorsZingut::StepSeconds;
    FVector3f Old[16];
    for (int32 I=0;I<16;++I)
    {
        auto& A=Fruit[I];
        if (!A.R) continue;
        Old[I]=A.P;
        A.V=(A.V+Gravity*FVector3f(3350,3350,1200)*H)*FVector3f(.97f,.97f,.922f);
        A.P+=A.V*H;
        const float Z=I<8 ? 7.9f : -7.9f;
        if (FMath::Abs(A.P.Z-Z)>.52f)
        {
            A.P.Z=FMath::Clamp(A.P.Z,Z-.52f,Z+.52f);
            A.V.Z*=FMath::Abs(A.V.Z)>20 ? -.2f : 0.f;
        }
    }
    for (int32 Pass=0;Pass<7;++Pass) Contacts();
    float Motion=0;
    for (int32 I=0;I<16;++I)
    {
        auto& A=Fruit[I];
        if (!A.R) continue;
        const auto Travel=A.P-Old[I];
        A.Angle+=A.Spin*H+.019f*Travel.X;
        A.Spin*=.94f;
        Motion=FMath::Max3(Motion,Travel.GetAbsMax(),FMath::Abs(A.Spin)*10*H);
    }
    // At steep angles a stack can keep exchanging sub-pixel contact impulses.
    // Bound the settling time after the last external acceleration.
    Still+=H;
    Quiet=Still>=1.5f ? .12f : Motion<5*H ? Quiet+H : 0;
}

void FPryorsZingut::Write()
{
    for (int32 I=0;I<16;++I)
    {
        const auto& A=Fruit[I];
        Glass->SetVectorParameterByIndex(Indices[I],FLinearColor(A.P.X,A.P.Y,A.P.Z,A.R));
    }
    for (int32 I=0;I<16;I+=4)
        Glass->SetVectorParameterByIndex(Indices[16+I/4],
            FLinearColor(Fruit[I].Angle,Fruit[I+1].Angle,Fruit[I+2].Angle,Fruit[I+3].Angle));
}

void FPryorsZingut::Tick(UStaticMeshComponent& Model,UStaticMeshComponent& Piece,UStaticMeshComponent& Loose,
    float Phase,float Dt,int32 Rounds,double Shot,bool bNear)
{
    using namespace PryorsZingut;
    if (!Glass.IsValid() || !Charm.IsValid()) return;
    if (!bNear || !bNearLast)
    {
        // Distant models keep the single opaque weapon. No fruit updates or charm draws.
        if (Model.GetMaterial(0)!=Paint.Get()) Model.SetMaterial(0,Paint.Get());
        Charm->SetHiddenInGame(!bNear);
        bNearLast=bNear;
        if (!bNear) { bStarted=false; return; }
    }
    // The full model is hidden to draw the two reload layers in its place.
    // Only the visibility flag represents holstering the whole assembly.
    if (!Model.GetVisibleFlag()) { bStarted=false; return; }
    const float D=FMath::Clamp(Dt,0.f,.06667f);
    const bool bSeat=Phase>=Seat && Previous<Seat;
    const bool bFire=bStarted && Shot>LastShot && Phase<0;
    if (!bStarted)
    {
        Speed=FVector::ZeroVector;
        SeenRounds=Capacity;
        Fill();
    }
    if (bFire)
    {
        Burst=Shot-LastShot<.15 ? FMath::Min(5,Burst+1) : 0;
        ++Shots;
        SeenRounds=FMath::Max(0,SeenRounds-1);
    }
    LastShot=Shot;
    if (bSeat) SeenRounds=Capacity;
    // Observers estimate only from visible shots. Never replicate the owner's ammo.
    const int32 Loaded=Rounds<0 ? SeenRounds : Rounds;
    const int32 Wanted=Phase>=.45f && Phase<Seat ? 0 : FMath::Clamp((Loaded*16+Capacity-1)/Capacity,0,16);
    const bool bChanged=Count!=Wanted || !bStarted || bSeat;
    if (Wanted>Count || bSeat) Fill();
    while (Count>Wanted)
    {
        const int32 Start=Count%2 ? 8 : 0;
        int32 First=INDEX_NONE;
        for (int32 I=Start;I<Start+8;++I)
            if (Fruit[I].R && (First<0 || Fruit[I].P.Y<Fruit[First].P.Y)) First=I;
        check(First!=INDEX_NONE);
        Fruit[First].R=0;
        --Count;
    }
    if (bFire || bSeat) Kick(bSeat);
    if (!bStarted || Previous!=Phase)
        Glass->SetScalarParameterValue(TEXT("ReloadPhase"),Phase<0 ? 1.f : Phase);
    Previous=Phase;

    const auto& T=Piece.GetComponentTransform();
    const FVector Point=T.TransformPosition(FVector(11.755,-.07,-5.747));
    const FVector3f Down=Chamber(T.InverseTransformVectorNoScale(-FVector::UpVector));
    const FVector Velocity=bStarted && D>.0001f ? (Point-Centre)*(10./(D*FMath::Max(.01,T.GetMaximumAxisScale()))) : FVector::ZeroVector;
    const FVector Change=T.InverseTransformVectorNoScale((Speed-Velocity)*.55).GetClampedToMaxSize(170);
    Centre=Point;
    Speed=Velocity;
    if (Change.SizeSquared()>.36 || !Down.Equals(Gravity,.001f) || bChanged)
    {
        Quiet=Still=0;
        Gravity=Down;
    }
    bStarted=true;
    bool bWrite=bChanged;
    if (Count && Quiet<.12f)
    {
        const FVector3f Delta=Chamber(Change);
        for (auto& A:Fruit)
        {
            A.V.X=FMath::Clamp(A.V.X+Delta.X,-380.f,380.f);
            A.V.Y=FMath::Clamp(A.V.Y+Delta.Y,-380.f,380.f);
            A.V.Z=FMath::Clamp(A.V.Z+Delta.Z,-65.f,65.f);
        }
        Debt+=D;
        while (Debt>=StepSeconds && Quiet<.12f)
        {
            Step();
            Debt-=StepSeconds;
            bWrite=true;
        }
        if (Quiet>=.12f) Debt=0;
    }
    if (bWrite) Write();
    // Freeze the outgoing load once, before the replacement magazine clears and refills.
    if (!Loose.bHiddenInGame && !bWasLoose)
    {
        auto* Snapshot=Cast<UMaterialInstanceDynamic>(Loose.GetMaterial(0));
        if (!Snapshot) Snapshot=Loose.CreateDynamicMaterialInstance(0);
        if (Snapshot) Snapshot->CopyInterpParameters(Glass.Get());
    }
    bWasLoose=!Loose.bHiddenInGame;

    const FVector G=Model.GetComponentTransform().InverseTransformVectorNoScale(-FVector::UpVector);
    for (int32 N=0;N<4;++N)
    {
        const float Torque=G.X*FMath::Cos(Angle)+G.Z*FMath::Sin(Angle);
        Swing+=(132*Torque-4.5f*Swing)*D*.25f;
        Angle+=Swing*D*.25f;
    }
    Charm->SetRelativeRotation(FRotator(FMath::RadiansToDegrees(Angle),0,-35.5*FMath::Max(0.,G.Y)));
}
