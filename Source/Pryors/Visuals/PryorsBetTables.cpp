#include "PryorsBetTables.h"

#include "PryorsCharacter.h"
#include "PryorsBout.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsInk.h"
#include "PryorsKeyArt.h"
#include "PryorsKeys.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "PryorsNotice.h"
#include "PryorsOnline.h"
#include "PryorsPrompt.h"
#include "PryorsText.h"
#include "../Gameplay/Plantation/PryorsPlantationStore.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "EngineUtils.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
    namespace Layout=PryorsBetLayout;
    namespace Wheels=PryorsCasino::Roulette;
    namespace Jack=PryorsCasino::Blackjack;
    // One unit of the approved page is 11 cm. A dot of the drawing is .015 of it.
    constexpr double Unit=11,Dot=.015*Unit,Deck=91,WheelAt=88,StepUp=.088;
    constexpr int32 PerStake=10000;
    constexpr int32 Grey=5;
    constexpr double BetTime=20,DealTime=12,GlideTime=1.25;
    // Where the one stake of blackjack lies.
    constexpr Layout::FPlace Circle{Layout::EBet::Number,0,170,360};
    const TCHAR* const Folder=TEXT("/Game/Pryors/Environments/Pipas/Tables/");

    uint32 Roll() { return FGuid::NewGuid().A; }

    FString Money(int64 Sum)
    {
        FString Out=FString::Printf(TEXT("%lld"),FMath::Abs(Sum));
        for (int32 I=Out.Len()-3;I>0;I-=3) Out.InsertAt(I,TEXT(' '));
        return Out;
    }

    FString Said(const TCHAR* Word,int64 Sum) { return PryorsText::Show(Word)+TEXT(" ")+Money(Sum); }

    // "Hit" already means damage in the admin menu, so the cards have their own entry.
    FString CardWord(const FString& Word)
    {
        const FString Shown=PryorsText::Show(Word);
        return Shown==TEXT("Hit (card)") ? FString(TEXT("Hit")) : Shown;
    }

    template <class T> T* Part(AActor& Owner,const FTransform& Where)
    {
        auto* Out=NewObject<T>(&Owner);
        Out->SetMobility(EComponentMobility::Movable);
        Out->SetupAttachment(Owner.GetRootComponent());
        Out->SetRelativeTransform(Where);
        return Out;
    }

    template <class T> T* Mesh(AActor& Owner,const TCHAR* Name,const FTransform& Where,bool bShadow)
    {
        T* Out=Part<T>(Owner,Where);
        Out->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*(FString(Folder)+Name+TEXT(".")+Name),nullptr,LOAD_NoWarn));
        Out->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Out->SetGenerateOverlapEvents(false);
        Out->SetCanEverAffectNavigation(false);
        Out->SetCastShadow(bShadow);
        return Out;
    }

    // Chips and cards take their cell of the sheet from two numbers of the instance.
    UInstancedStaticMeshComponent* Batch(AActor& Owner,const TCHAR* Name,const FTransform& Where,bool bShadow,float Reach)
    {
        auto* Out=Mesh<UInstancedStaticMeshComponent>(Owner,Name,Where,bShadow);
        Out->SetNumCustomDataFloats(2);
        Out->SetCullDistances(int32(Reach*85),int32(Reach*100));
        Out->RegisterComponent();
        return Out;
    }

    FVector2f CellOf(bool bCard,int32 Cell)
    {
        return bCard ? FVector2f(Cell%13*146/2048.f,Cell/13*256/2048.f) : FVector2f(Cell*256/2048.f,0);
    }

    // Pen for the paper, in units of the drawing. Only ink: the paper is multiplied by what this draws over white.
    struct FQuill
    {
        const PryorsHUDCanvas::FHUDText& B;
        FRandomStream Shake{7304};

        void Path(const TArray<FVector2D>& Points,float Width,float Share=1) const
        {
            FCanvasTriangleItem Item(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture);
            Item.TriangleList.Reset();
            Item.BlendMode=SE_BLEND_Translucent;
            const FLinearColor Tone=PryorsInk::Ink.CopyWithNewOpacity(Share);
            const auto Corner=[&](FCanvasUVTri& T,const FVector2D& A,const FVector2D& C,const FVector2D& D)
            {
                T.V0_Pos=A*B.Scale; T.V1_Pos=C*B.Scale; T.V2_Pos=D*B.Scale;
                T.V0_UV=T.V1_UV=T.V2_UV=FVector2D::ZeroVector;
                T.V0_Color=T.V1_Color=T.V2_Color=Tone;
            };
            TArray<FVector2D> Side;
            for (int32 I=0;I<Points.Num();++I)
            {
                const FVector2D Way=(Points[FMath::Min(I+1,Points.Num()-1)]-Points[FMath::Max(I-1,0)]).GetSafeNormal();
                Side.Add(FVector2D(-Way.Y,Way.X)*Width*.5);
            }
            for (int32 I=0;I+1<Points.Num();++I)
            {
                Corner(Item.TriangleList.AddDefaulted_GetRef(),Points[I]-Side[I],Points[I]+Side[I],Points[I+1]+Side[I+1]);
                Corner(Item.TriangleList.AddDefaulted_GetRef(),Points[I]-Side[I],Points[I+1]+Side[I+1],Points[I+1]-Side[I+1]);
            }
            B.Canvas.DrawItem(Item);
        }
        void Frame(const Layout::FRect& R,double In) const
        {
            const FVector2D A(R.X+In,R.Y+In),C(R.X+R.W-In,R.Y+R.H-In);
            Path({A,{C.X,A.Y}},5); Path({{C.X,A.Y-2.5},{C.X,C.Y+2.5}},5); Path({C,{A.X,C.Y}},5); Path({{A.X,C.Y+2.5},{A.X,A.Y-2.5}},5);
        }
        void Hatch(const Layout::FRect& R) const
        {
            const double L=R.X+3,T=R.Y+3,X=R.X+R.W-3,D=R.Y+R.H-3;
            for (double At=L-R.H*.7;At<X;At+=11)
            {
                // From the lower left to the upper right, kept inside the cell.
                double X0=At,Y0=D,X1=At+(D-T)*.7,Y1=T;
                if (X0<L) { Y0-=(L-X0)/.7; X0=L; }
                if (X1>X) { Y1+=(X1-X)/.7; X1=X; }
                if (X1>X0) Path({{X0,Y0},{X1,Y1}},2.2f,.5f);
            }
        }
        void Loop(double X,double Y,double RX,double RY,float Done,float Width) const
        {
            TArray<FVector2D> Way;
            for (int32 I=0;I<=int32(64*Done);++I)
            {
                const double A=-2.2+I*6.9/64,K=1+.05*FMath::Sin(A*2)+I*.0012;
                Way.Add({X+FMath::Cos(A)*RX*K,Y+FMath::Sin(A)*RY*K});
            }
            if (Way.Num()>1) Path(Way,Width);
        }
        void Say(const FString& Text,double X,double Y,float Px,PryorsType::EFace Face) const
        {
            B.DrawLabel(Text,X,Y,Px/PryorsType::Fit(Face),PryorsInk::Ink,0,1,Face,0);
        }
    };

    enum ETouch : int32 { TouchChip=0,TouchHint=20,TouchRow=100,TouchTab=110,TouchAll=120,TouchSheet=130 };
    enum EView : int32 { AtPaper,AtWheel };
}

void FPryorsBetTables::Start(UWorld& Level)
{
    using namespace PryorsMatinePlan;
    World=&Level;
    AActor* Yard=nullptr;
    for (TActorIterator<AActor> It(&Level);It && !Yard;++It) if (It->ActorHasTag(TEXT("Matine"))) Yard=*It;
    if (!Yard) return;
    for (int32 I=0;I<Count;++I)
    {
        FTable& T=Tables[I];
        const auto& Plan=PryorsMatinePlan::Tables[I];
        // The front of the mesh is +X, towards whoever comes from the arrival, and the wheel is on the left of that side.
        T.Frame=FTransform(FRotator(0,180-FMath::RadiansToDegrees(Plan.Frame.Turn),0),PryorsMatine::Point(Plan.Frame.X,Plan.Frame.Y));
        const TCHAR* Names[]={TEXT("SM_RouletteTable"),TEXT("SM_PaperTable")};
        const FString Name=Names[I!=Wheel];
        auto* Body=Mesh<UStaticMeshComponent>(*Yard,*Name,T.Frame,true);
        Body->SetCollisionProfileName(TEXT("BlockAll"));
        Body->RegisterComponent();
        auto* Lens=Mesh<UStaticMeshComponent>(*Yard,*(Name+TEXT("Lens")),T.Frame,false);
        Lens->SetCullDistance(6000);
        Lens->RegisterComponent();
        const TCHAR* Papers[]={TEXT("SM_BetPaperRoulette"),TEXT("SM_BetPaperBlackjack"),TEXT("SM_BetPaperFight")};
        auto* Paper=Mesh<UStaticMeshComponent>(*Yard,Papers[I],FTransform(FVector(0,-Plan.Paper*100,Deck))*T.Frame,false);
        Paper->SetCullDistance(6000);
        Paper->RegisterComponent();
        T.Paper=Paper;
        auto* Lamp=Part<USpotLightComponent>(*Yard,FTransform(FRotator(-90,0,0),FVector(0,0,Deck+94))*T.Frame);
        Lamp->SetIntensityUnits(ELightUnits::Candelas);
        Lamp->SetIntensity(2.5f);
        Lamp->SetLightColor(FLinearColor(1.f,.88f,.72f));
        Lamp->SetAttenuationRadius(320);
        Lamp->SetInnerConeAngle(20);
        Lamp->SetOuterConeAngle(66);
        Lamp->SetSourceRadius(9);
        // A highlight here would wash the ink out.
        Lamp->SetSpecularScale(0);
        Lamp->SetCastShadows(false);
        Lamp->MaxDrawDistance=3000;
        Lamp->MaxDistanceFadeRange=800;
        Lamp->RegisterComponent();
        T.Lamp=Lamp;
        if (I!=Fight) T.Chips=Batch(*Yard,TEXT("SM_BetChip"),T.Frame,true,25);
        if (I==Cards) T.Cards=Batch(*Yard,TEXT("SM_BetCard"),T.Frame,true,25);
        // Chips on their edge in the hollows of the trays, as drawn. They belong to nobody.
        struct FTray { int32 Table; double X; int32 Side,Chips[4]; };
        static constexpr FTray Trays[]={{Wheel,-5.09,-1,{7,4,9,3}},{Wheel,0,-1,{3,8,2,5}},{Wheel,5.09,1,{5,5,6,1}},{Fight,-5.09,-1,{2,6,4,3}},{Cards,5.09,-1,{4,3,7,2}}};
        auto* Rest=Batch(*Yard,TEXT("SM_BetChip"),T.Frame,false,15);
        for (const FTray& Tray : Trays) if (Tray.Table==I)
            for (int32 K=0;K<4;++K) for (int32 N=0;N<Tray.Chips[K];++N)
            {
                const double X=Tray.X+(K-1.5)*.7,Z=Tray.Side*4.909-.42+N*.09;
                const FQuat Turn=FQuat(FVector::YAxisVector,PI/2)*FQuat(FVector::ZAxisVector,FMath::Sin(N*7.)*.8);
                const FVector2f Shift=CellOf(false,K);
                const float Data[]={Shift.X,Shift.Y};
                Rest->SetCustomData(Rest->AddInstance(FTransform(Turn,FVector(Z*Unit,-Plan.Paper*100-X*Unit,Deck+.24*Unit))),MakeArrayView(Data));
            }
    }
    const FTable& Main=Tables[Wheel];
    auto* Turning=Mesh<UStaticMeshComponent>(*Yard,TEXT("SM_RouletteTableRotor"),FTransform(FVector(0,WheelAt,Deck))*Main.Frame,false);
    Turning->SetCullDistance(5000);
    Turning->RegisterComponent();
    Rotor=Turning;
    auto* Round1=Mesh<UStaticMeshComponent>(*Yard,TEXT("SM_BetChip"),FTransform(FQuat::Identity,FVector::ZeroVector,FVector(.115*Unit/50))*Main.Frame,false);
    Round1->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
    if (auto* Bone=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Pipas/M_Popcorn.M_Popcorn")))
    {
        auto* Look=UMaterialInstanceDynamic::Create(Bone,Yard);
        Look->SetVectorParameterValue(TEXT("Tint"),FLinearColor::FromSRGBColor(FColor(0xEF,0xEA,0xE0)));
        Round1->SetMaterial(0,Look);
    }
    Round1->SetVisibility(false);
    Round1->RegisterComponent();
    Ball=Round1;
    Plates=Batch(*Yard,TEXT("SM_BetNumber"),Main.Frame,false,18);
    for (int32 I=0;I<8;++I) Past.Add(int32(PryorsCasino::Draw(Roll,Wheels::Pockets)));
    Numbers();
    FActorSpawnParameters Spawn;
    Spawn.ObjectFlags|=RF_Transient;
    if (auto* Eye=Level.SpawnActor<ACameraActor>(FVector::ZeroVector,FRotator::ZeroRotator,Spawn))
    {
        Eye->GetCameraComponent()->bConstrainAspectRatio=false;
        Camera=Eye;
    }
    OpenWheel();
    OpenCards();
}

void FPryorsBetTables::Quit()
{
    if (bLive)
    {
        while (Round.Playing()) Round.Stand(Shoe);
        bLive=false;
        Give(0,Round.Return());
    }
    for (int32 I=0;I<10 && (OwedNotes || OwedChips);++I) Give(0,0);
    Later.Reset();
    Seat=INDEX_NONE;
}

FVector FPryorsBetTables::On(int32 Table,double PX,double PY,double High) const
{
    return {(PY-Layout::High/2)*Dot,-PryorsMatinePlan::Tables[Table].Paper*100-(PX-Layout::Wide/2)*Dot,Deck+High*Unit};
}
FVector FPryorsBetTables::House(int32 Table) const { return {-5.6*Unit,-PryorsMatinePlan::Tables[Table].Paper*100,Deck+Unit}; }
FVector FPryorsBetTables::Mine(int32 Table) const { return {6.2*Unit,-PryorsMatinePlan::Tables[Table].Paper*100,Deck+.6*Unit}; }

int32 FPryorsBetTables::Add(int32 Table,bool bCard,int32 Cell,const FVector& From)
{
    FPiece& P=Tables[Table].Pieces.AddDefaulted_GetRef();
    P.Id=NextId++;
    P.bCard=bCard;
    P.Cell=Cell;
    P.Pos=P.From=P.To=From;
    // A chip never lies quite straight.
    if (!bCard) P.Yaw=FMath::FRandRange(-20.f,20.f);
    Tables[Table].bMoved=true;
    return P.Id;
}

FPryorsBetTables::FPiece* FPryorsBetTables::Piece(int32 Table,int32 Id)
{
    return Tables[Table].Pieces.FindByPredicate([Id](const FPiece& P){ return P.Id==Id; });
}

void FPryorsBetTables::Send(int32 Table,int32 Id,const FVector& To,float Take,float Wait,float Lift,bool bGone,float Face)
{
    FPiece* P=Piece(Table,Id);
    if (!P) return;
    P->From=P->Pos;
    P->To=To;
    P->Take=Take;
    P->Time=-Wait/FMath::Max(.01f,Take);
    P->Lift=Lift;
    P->bGone=bGone;
    P->FaceFrom=P->Face;
    P->FaceTo=Face<0 ? P->Face : Face;
}

void FPryorsBetTables::Upload(FTable& Table)
{
    if (!Table.bMoved) return;
    Table.bMoved=false;
    TArray<FTransform> Where[2];
    TArray<FVector2f> Cells[2];
    for (const FPiece& P : Table.Pieces)
    {
        const FQuat Turn=P.bCard ? FQuat(FVector::XAxisVector,(1-P.Face)*PI) : FQuat(FVector::ZAxisVector,FMath::DegreesToRadians(P.Yaw));
        Where[P.bCard].Emplace(Turn,P.Pos);
        Cells[P.bCard].Add(CellOf(P.bCard,P.Cell));
    }
    UInstancedStaticMeshComponent* Batches[]={Table.Chips.Get(),Table.Cards.Get()};
    for (int32 K=0;K<2;++K)
    {
        auto* Batch=Batches[K];
        if (!Batch) continue;
        if (Batch->GetInstanceCount()!=Where[K].Num())
        {
            Batch->ClearInstances();
            if (Where[K].Num()) Batch->AddInstances(Where[K],false,false,false);
        }
        else if (Where[K].Num()) Batch->BatchUpdateInstancesTransforms(0,Where[K],false,false,true);
        for (int32 I=0;I<Cells[K].Num();++I)
        {
            const float Data[]={Cells[K][I].X,Cells[K][I].Y};
            Batch->SetCustomData(I,MakeArrayView(Data),false);
        }
        Batch->MarkRenderStateDirty();
    }
}

// The last eight, newest first from the left of whoever reads them, on both faces of the plates.
void FPryorsBetTables::Numbers()
{
    auto* Batch=Plates.Get();
    if (!Batch) return;
    Batch->ClearInstances();
    for (const double Side : {1.,-1.}) for (int32 I=0;I<8 && Past.IsValidIndex(I);++I)
    {
        const FTransform At(FRotator(0,Side>0 ? 0 : 180,0),FVector(Side*.7,Side*(3.5-I)*14,193.6));
        const float Data[]={Past[I]%16*128/2048.f,Past[I]/16*128/2048.f};
        Batch->SetCustomData(Batch->AddInstance(At),MakeArrayView(Data),true);
    }
}

int64 FPryorsBetTables::Held() const
{
    int64 Sum=ChangeLeft;
    for (int32 I=0;I<Values;++I) Sum+=int64(Have[I])*Worths[I];
    return Sum;
}

FPryorsBetTables::FChips FPryorsBetTables::Split(int64 Worth)
{
    FChips Out(InPlace,0);
    for (int32 I=Values-1;I>=0;--I) { Out[I]=int32(Worth/Worths[I]); Worth%=Worths[I]; }
    return Out;
}

FPryorsBetTables::FChips FPryorsBetTables::Mix(int64 Worth)
{
    static constexpr int32 First[Values]={6,7,6,5,0};
    FChips Out(InPlace,0);
    for (int32 I=0;I<Values;++I)
    {
        Out[I]=int32(FMath::Min<int64>(First[I],Worth/Worths[I]));
        Worth-=int64(Out[I])*Worths[I];
    }
    const FChips Rest=Split(Worth);
    for (int32 I=0;I<Values;++I) Out[I]+=Rest[I];
    return Out;
}

void FPryorsBetTables::Regroup(int64 Change) { Have=Mix(FMath::Max<int64>(0,Held()+Change)); }

int64 FPryorsBetTables::Staked() const
{
    if (Seat==Fight) return MyStake;
    if (Seat==Cards) return Base.Worth;
    int64 Sum=0;
    for (const FStake& S : Bets) Sum+=S.Worth;
    return Sum;
}

FPryorsBetTables::FStake* FPryorsBetTables::StakeAt(const Layout::FPlace& Place,bool bMake)
{
    if (Seat==Cards) return &Base;
    FStake* Found=Bets.FindByPredicate([&](const FStake& S){ return S.Place.Kind==Place.Kind && S.Place.At==Place.At; });
    if (!Found && bMake) { Found=&Bets.AddDefaulted_GetRef(); Found->Place=Place; }
    return Found;
}

void FPryorsBetTables::Put(FStake& Stake,int32 Value)
{
    const int32 Id=Add(Seat,false,Value,Mine(Seat));
    const double Jitter=.02/.015;
    Send(Seat,Id,On(Seat,Stake.Place.X+FMath::FRandRange(-Jitter,Jitter),Stake.Place.Y+FMath::FRandRange(-Jitter,Jitter),.075+Stake.Chips.Num()*StepUp),.26f);
    Stake.Chips.Emplace(Value,Id);
    Stake.Worth+=Worths[Value];
}

void FPryorsBetTables::TakeBack(FStake& Stake)
{
    if (Stake.Chips.IsEmpty()) return;
    const auto Top=Stake.Chips.Pop();
    Stake.Worth-=Worths[Top.Key];
    ++Have[Top.Key];
    Send(Seat,Top.Value,Mine(Seat),.24f,0,7.7f,true);
}

void FPryorsBetTables::Sweep(FStake& Stake,bool bWin)
{
    const int32 Table=&Stake==&Base ? Cards : Wheel;
    for (const auto& Chip : Stake.Chips)
    {
        if (bWin) ++Have[Chip.Key];
        Send(Table,Chip.Value,bWin ? Mine(Table) : House(Table),.5f,FMath::FRandRange(0.f,.15f),7.7f,true);
    }
    Stake.Chips.Reset();
    Stake.Worth=0;
}

void FPryorsBetTables::Pay(const FStake& Stake,int64 Worth)
{
    const int32 Table=&Stake==&Base ? Cards : Wheel;
    const FChips Chips=Split(Worth);
    int32 N=0;
    for (int32 I=Values-1;I>=0;--I)
    {
        Have[I]+=Chips[I];
        // A very large win shows its first chips.
        for (int32 K=0;K<Chips[I] && N<60;++K,++N)
        {
            const int32 Id=Add(Table,false,I,House(Table));
            Send(Table,Id,On(Table,Stake.Place.X+46,Stake.Place.Y,.075+FMath::Min(N,14)*StepUp),.45f,.25f+FMath::Min(N,20)*.05f);
            After(1.8+FMath::Min(N,20)*.05,[this,Table,Id]{ Send(Table,Id,Mine(Table),.45f,0,7.7f,true); });
        }
    }
}

void FPryorsBetTables::ClearBets()
{
    if (Seat==Cards) while (!Base.Chips.IsEmpty()) TakeBack(Base);
    else for (FStake& S : Bets) while (!S.Chips.IsEmpty()) TakeBack(S);
    if (Seat==Wheel) Bets.Reset();
}

bool FPryorsBetTables::Save(int64 Notes,int64 Chips)
{
    PryorsCity::FBase Account;
    if (PryorsOnline::On() || !Account.Load()) return false;
    const int64 Worth=Account.Chips+Chips;
    if (Notes<0 && (Notes<-int64(Account.AvailableNotes()) || !Account.PayNotes(int32(-Notes)))) return false;
    int64 Kept=Account.Pouch+FMath::Max<int64>(Notes,0);
    if (Worth<0 || Worth>PryorsTrade::Limit || Kept<0) return false;
    // The change of a blackjack goes home when the pouch is full.
    if (const int64 Rest=Kept-Account.PouchMost; Rest>0 && Notes>0)
    {
        Kept-=Rest;
        if (Account.Credits+Rest>PryorsTrade::Limit) return false;
        Account.Credits+=int32(Rest);
    }
    Account.Chips=int32(Worth);
    Account.Pouch=int32(Kept);
    if (!PryorsPlantation::WithVaultWrite([&]{ return Account.Save(); })) return false;
    Pouch=Account.AvailableNotes();
    InPouch=Account.Pouch;
    return true;
}

void FPryorsBetTables::Give(int64 Notes,int64 Chips)
{
    OwedNotes+=Notes;
    OwedChips+=Chips;
    TryAt=Clock+.5;
    if (!OwedNotes && !OwedChips) return;
    if (Save(OwedNotes,OwedChips)) OwedNotes=OwedChips=0;
    else UE_LOG(LogTemp,Warning,TEXT("PIPAS_TABLE still owes %lld"),OwedNotes+OwedChips);
}

// ---------------------------------------------------------------- the seat

bool FPryorsBetTables::JoinBoard(APryorsPlayerController& PC,APryorsBout& Bout,int32 Index)
{
    if (Seated() || Index<0 || Index>2) return false;
    World=PC.GetWorld();
    if (!Camera.IsValid())
    {
        Camera=PC.GetWorld()->SpawnActor<ACameraActor>();
        if (!Camera.IsValid()) return false;
        Camera->GetCameraComponent()->bConstrainAspectRatio=false;
    }
    BoardIndex=Index;
    Tables[Fight].Paper=Bout.Boards[Index].Get();
    Tables[Fight].Frame=FTransform(FVector(0,0,-Deck))*Bout.Boards[Index]->GetComponentTransform();
    return Join(PC,Fight);
}

void FPryorsBetTables::Balance(const APryorsFightDesk& Desk,const FString& Message)
{
    ChangeLeft=Desk.Available%Worths[0];
    Have=Mix(Desk.Available);
    Pouch=Desk.Purse;
    // The network sale limit is per order. The server checks room in the actual backpack.
    InPouch=0;
    MyStake=Desk.OwnStake;
    MyPick=Desk.OwnPick;
    Tables[Fight].bInk=true;
    if (!Message.IsEmpty()) Tell(Message);
}

bool FPryorsBetTables::Join(APryorsPlayerController& PC,int32 Table)
{
    auto* Player=Cast<APryorsCharacter>(PC.GetPawn());
    if (Seated() || !Player || !Camera.IsValid()) return false;
    const bool Network=PC.GetNetMode()!=NM_Standalone;
    if (Table==Fight)
    {
        Venue=APryorsBout::Find(PC.GetWorld());
        Counter=APryorsFightDesk::For(PC);
        if (!Venue.IsValid() || (Network && !Counter.IsValid())) return false;
        MyStake=0;
        MyPick=-1;
    }
    PryorsCity::FBase Account;
    if (Table!=Fight && (PryorsOnline::On() || Network)) { PC.CityNotice(TEXT("Only in practice for now"),true); return false; }
    if (OwedNotes || OwedChips) Give(0,0);
    if (OwedNotes || OwedChips || (!Network && !Account.Load())) { PC.CityNotice(TEXT("Could not read your money"),true); return false; }
    ChangeLeft=0;
    bServerWallet=Network;
    Seat=Table;
    SeatedFor=0;
    ShowIn=0;
    Pouch=Account.AvailableNotes();
    InPouch=Account.Pouch;
    if (Held()!=Account.Chips) Have=Mix(Account.Chips);
    bExchange=Table!=Fight && Account.Chips==0;
    Tab=0;
    Over.Reset();
    Told.Reset();
    if (Network && Counter.IsValid()) Counter->Visit();
    Player->SuspendMatchInput();
    // Exactly in the place, facing the table. Nothing moves the body beyond that.
    if (BoardIndex<0)
    {
        const FVector Here=Player->GetActorLocation();
        const auto Place=PryorsMatinePlan::TablePlace(Table,{Here.Y/100,Here.X/100});
        const FVector Stand=PryorsMatine::Point(Place.X,Place.Y);
        const FVector Middle=Tables[Table].Frame.GetLocation();
        const FVector Along=Tables[Table].Frame.GetUnitAxis(EAxis::X);
        const double Yaw=((FVector::DotProduct(Stand-Middle,Along)>0 ? -1. : 1.)*Along).Rotation().Yaw;
        Player->TeleportTo(FVector(Stand.X,Stand.Y,Here.Z),FRotator(0,Yaw,0));
        PC.SetControlRotation(FRotator(-10,Yaw,0));
    }
    PC.SetIgnoreMoveInput(true);
    PC.SetIgnoreLookInput(true);
    Player->DisableInput(&PC);
    PC.bShowMouseCursor=true;
    PC.SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    PryorsInk::Warm();
    if (FApp::CanEverRender())
    {
        auto* Ink=NewObject<UTextureRenderTarget2D>(GetTransientPackage());
        Ink->ClearColor=FLinearColor::White;
        Ink->RenderTargetFormat=RTF_RGBA8_SRGB;
        Ink->InitAutoFormat(1464,708);
        Ink->UpdateResourceImmediate(true);
        if (auto* Paper=Tables[Table].Paper.Get())
            if (auto* Page=Paper->CreateDynamicMaterialInstance(0,Paper->GetMaterial(0))) Page->SetTextureParameterValue(TEXT("Ink"),Ink);
        Tables[Table].Ink=Ink;
        Tables[Table].bInk=true;
    }
    if (auto* Lamp=Tables[Table].Lamp.Get()) Lamp->SetCastShadows(true);
    Glide=1;
    Look(Table==Wheel && WheelPhase==EPhase::Spin ? AtWheel : AtPaper);
    Glide=1;
    PC.SetViewTargetWithBlend(Camera.Get(),GlideTime,VTBlend_EaseInOut,2.f);
    UE_LOG(LogTemp,Display,TEXT("PIPAS_TABLE join=%d chips=%lld pouch=%d"),Table,Held(),Pouch);
    return true;
}

bool FPryorsBetTables::Leave(APryorsPlayerController& PC,bool bForce)
{
    if (!Seated()) return true;
    const bool bBetting=Seat==Wheel ? WheelPhase==EPhase::Bet : CardPhase==EPhase::Bet;
    if (!bBetting && !bForce && (Seat==Cards || Staked()>0))
    {
        Tell(TEXT("Finish this round"));
        return false;
    }
    if (bBetting) ClearBets();
    else if (Seat==Cards)
    {
        if (bLive)
        {
            while (Round.Playing()) Round.Stand(Shoe);
            bLive=false;
            Give(0,Round.Return());
        }
        Tables[Cards].Pieces.Reset();
        Tables[Cards].bMoved=true;
        Base={};
        Later.Reset();
        OpenCards();
    }
    // The wheel was already saved when the bets closed. The hands are read again from the profile.
    if (!bBetting && Seat==Wheel)
    {
        Bets.Reset();
        Tables[Wheel].Pieces.Reset();
        Tables[Wheel].bMoved=true;
        Later.Reset();
    }
    if (!bBetting) Have=FChips(InPlace,0);
    FTable& T=Tables[Seat];
    if (auto* Paper=T.Paper.Get()) Paper->SetMaterial(0,Paper->GetStaticMesh() ? Paper->GetStaticMesh()->GetMaterial(0) : nullptr);
    if (auto* Lamp=T.Lamp.Get()) Lamp->SetCastShadows(false);
    T.Ink.Reset();
    UE_LOG(LogTemp,Display,TEXT("PIPAS_TABLE leave=%d"),Seat);
    Seat=INDEX_NONE;
    bExchange=false;
    Over.Reset();
    ShowIn=.55;
    PC.FlushPressedKeys();
    PC.SetIgnoreMoveInput(false);
    PC.SetIgnoreLookInput(false);
    PC.bShowMouseCursor=false;
    PC.SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    if (APawn* Pawn=PC.GetPawn())
    {
        Pawn->EnableInput(&PC);
        PC.SetViewTargetWithBlend(Pawn,.9f,VTBlend_EaseInOut,2.f);
    }
    return true;
}

// The camera sits where the head of the player would be, so the body leaves the picture for this screen only.
void FPryorsBetTables::Show(APryorsPlayerController& PC,bool bShow)
{
    for (const auto& Each : Hidden) if (Each.IsValid()) PC.HiddenActors.Remove(Each.Get());
    Hidden.Reset();
    APawn* Pawn=PC.GetPawn();
    if (bShow || !Pawn) return;
    TArray<AActor*> All;
    Pawn->GetAttachedActors(All,true,true);
    All.Add(Pawn);
    for (AActor* Each : All) { PC.HiddenActors.AddUnique(Each); Hidden.Add(Each); }
}

void FPryorsBetTables::Look(int32 View)
{
    const double Paper=-PryorsMatinePlan::Tables[Seat].Paper*100;
    const float K=Glide*Glide*(3-2*Glide);
    EyeFrom=FMath::Lerp(EyeFrom,EyeTo,double(K));
    LookFrom=FMath::Lerp(LookFrom,LookTo,double(K));
    if (BoardIndex>=0)
    {
        EyeTo={76,0,Deck+186};
        LookTo={-62,0,Deck+6};
    }
    else if (View==AtWheel)
    {
        EyeTo={6.8*Unit,WheelAt,Deck+7.6*Unit};
        LookTo={.1*Unit,WheelAt,Deck+.2*Unit};
    }
    else
    {
        EyeTo={7.3*Unit,Paper,Deck+11.4*Unit};
        LookTo={.35*Unit,Paper,Deck};
    }
    Glide=0;
}

void FPryorsBetTables::Tell(const FString& Message,double Seconds)
{
    Told=Message;
    ToldAt=Clock;
    ToldUntil=Clock+Seconds;
}

// ---------------------------------------------------------------- roulette

void FPryorsBetTables::OpenWheel()
{
    WheelPhase=EPhase::Bet;
    WheelLeft=BetTime;
    WheelTime=0;
    Bets.Reset();
    Result=INDEX_NONE;
    Ring=0;
    bPaid=false;
    Tables[Wheel].bInk=true;
    if (Ball.IsValid()) Ball->SetVisibility(false);
}

void FPryorsBetTables::CloseWheel()
{
    Over.Reset();
    WheelPhase=EPhase::Spin;
    WheelTime=0;
    Spin=-1.2;
    Result=int32(PryorsCasino::Draw(Roll,Wheels::Pockets));
    bPaid=false;
    Tables[Wheel].bInk=true;
    if (Ball.IsValid()) Ball->SetVisibility(true);
    if (Seat!=Wheel) return;
    int64 Change=0;
    for (const FStake& S : Bets) if (S.Worth) Change+=Wheels::Return({S.Place.Kind,S.Place.At,S.Worth},Result)-S.Worth;
    if (Staked() && !Save(0,Change))
    {
        ClearBets();
        Tell(TEXT("Could not save / Bets returned"));
    }
    else Tell(TEXT("All bets set"));
    After(.7,[this]{ if (Seat==Wheel) Look(AtWheel); });
}

void FPryorsBetTables::TickWheel(float Dt)
{
    const bool bRolling=WheelPhase!=EPhase::Bet;
    Angle=FMath::Fmod(Angle+Dt*(bRolling ? .9 : .28),2*PI);
    if (WheelPhase==EPhase::Bet)
    {
        WheelLeft-=Dt;
        if (WheelLeft<=0) CloseWheel();
    }
    else if (WheelPhase==EPhase::Spin && Spin>8.3)
    {
        WheelPhase=EPhase::Pay;
        WheelTime=0;
        Past.Insert(Result,0);
        Past.SetNum(8);
        Numbers();
        if (Seat==Wheel) Tell(FString::FromInt(Result));
        After(.9,[this]{ if (Seat==Wheel) Look(AtPaper); });
    }
    else if (WheelPhase==EPhase::Pay)
    {
        WheelTime+=Dt;
        if (WheelTime>1.9 && Ring<1)
        {
            Ring=FMath::Min(1.f,float((WheelTime-1.9)/.6));
            Tables[Wheel].bInk=true;
        }
        if (WheelTime>2.9 && !bPaid)
        {
            bPaid=true;
            int64 Up=0,Lost=0;
            for (FStake& S : Bets)
            {
                if (!S.Worth) continue;
                if (Wheels::Wins({S.Place.Kind,S.Place.At,S.Worth},Result))
                {
                    const int64 Win=S.Worth*Wheels::Pays(S.Place.Kind);
                    S.bWon=true;
                    Up+=Win;
                    Pay(S,Win);
                }
                else { Lost+=S.Worth; Sweep(S,false); }
            }
            if (Up || Lost) Tell(FString::FromInt(Result)+TEXT(" / ")+(Up ? Said(TEXT("Won"),Up) : Said(TEXT("Lost"),Lost)));
        }
        if (WheelTime>4.6) for (FStake& S : Bets) if (S.bWon) { S.bWon=false; Sweep(S,true); }
        if (WheelTime>5.8) OpenWheel();
    }
    if (bRolling) Spin+=Dt;
    auto* Turning=Rotor.Get();
    if (!Turning || !Turning->WasRecentlyRendered(.5f)) return;
    Turning->SetRelativeTransform(FTransform(FRotator(0,-FMath::RadiansToDegrees(Angle),0),FVector(0,WheelAt,Deck))*Tables[Wheel].Frame);
    if (!bRolling || !Ball.IsValid() || Result<0) return;
    int32 Slot=0;
    while (Layout::Pocket[Slot]!=Result) ++Slot;
    const double U=FMath::Clamp(Spin/7.2,0.,1.),Turn=Slot*2*PI/37-Angle+FMath::Pow(1-U,2.3)*46;
    const double Fall=U<.68 ? 0 : FMath::Min(1.,(U-.68)/.24),Ease=Fall*Fall*(3-2*Fall),R=(3.55-Ease*1.34)*Unit;
    const double High=.72-Ease*.3+(Fall>.3 && Fall<1 ? FMath::Abs(FMath::Sin(Fall*15))*.24*(1-Fall) : 0);
    Ball->SetRelativeLocation(Tables[Wheel].Frame.TransformPosition(FVector(-FMath::Cos(Turn)*R,WheelAt-FMath::Sin(Turn)*R,Deck+High*Unit)));
}

// ---------------------------------------------------------------- blackjack

void FPryorsBetTables::OpenCards()
{
    CardPhase=EPhase::Bet;
    CardLeft=DealTime;
    Base.Place=Circle;
    Round={};
    bLive=bBusy=bShown=false;
    HouseCards.Reset();
    for (auto& Hand : HandCards) Hand.Reset();
    Tables[Cards].bInk=true;
}

void FPryorsBetTables::Busy(double Seconds)
{
    bBusy=true;
    After(Seconds,[this]{ bBusy=false; Next(); });
}

void FPryorsBetTables::Deal()
{
    if (CardPhase!=EPhase::Bet || !Base.Worth || Seat!=Cards) return;
    // The stake leaves the profile before the first card.
    if (!Save(0,-Base.Worth)) { ClearBets(); Tell(TEXT("Could not save / Bets returned")); return; }
    if (Shoe.Cards.empty() || Shoe.Low()) Shoe.Shuffle(Roll);
    Over.Reset();
    bExchange=false;
    CardPhase=EPhase::Play;
    Round.Deal(Shoe,Base.Worth);
    bLive=true;
    bShown=false;
    Sync();
    Busy(.95);
}

// Every card of the round that is not on the table yet comes from the house, and the others go to their place.
void FPryorsBetTables::Sync(double FirstWait)
{
    const bool bFirst=HouseCards.IsEmpty(),bTwo=Round.Hands.size()>1;
    double Wait=FirstWait;
    for (int32 H=0;H<int32(Round.Hands.size());++H)
    {
        const auto& Hand=Round.Hands[H];
        for (int32 I=0;I<int32(Hand.Cards.size());++I)
        {
            const FVector At=On(Cards,(bTwo ? H ? 700 : 400 : 480)+I*42,362,.09+(I+1)*.024);
            if (HandCards[H].IsValidIndex(I)) { Send(Cards,HandCards[H][I],At,.3f); continue; }
            const int32 Id=Add(Cards,true,Hand.Cards[I],House(Cards));
            HandCards[H].Add(Id);
            Send(Cards,Id,At,.34f,bFirst ? I*.36f : float(Wait));
            if (!bFirst) Wait+=.2;
        }
    }
    const int32 Shown=bShown ? int32(Round.House.Cards.size()) : FMath::Min(2,int32(Round.House.Cards.size()));
    double Late=.5;
    for (int32 I=HouseCards.Num();I<Shown;++I)
    {
        const int32 Id=Add(Cards,true,Round.House.Cards[I],House(Cards));
        const bool bDown=I==1 && !bShown;
        if (FPiece* P=Piece(Cards,Id)) P->Face=bDown ? 0 : 1;
        HouseCards.Add(Id);
        Send(Cards,Id,On(Cards,480+I*108,112,.09+(I+1)*.024),.34f,bFirst ? .18f+I*.36f : float(Late));
        if (!bFirst) Late+=.35;
    }
}

void FPryorsBetTables::Next()
{
    Tables[Cards].bInk=true;
    if (Round.Playing()) return;
    bShown=true;
    CardPhase=EPhase::Pay;
    if (HouseCards.IsValidIndex(1))
        if (const FPiece* Second=Piece(Cards,HouseCards[1])) Send(Cards,HouseCards[1],Second->To,.4f,0,14.3f,false,1);
    Sync();
    After(.6+Round.House.Cards.size()*.3,[this]{ Settle(); });
}

void FPryorsBetTables::Settle()
{
    if (!bLive) return;
    bLive=false;
    int64 Stake=0;
    for (const auto& Hand : Round.Hands) Stake+=Hand.Stake;
    const int64 Back=Round.Return(),Plus=Back-Stake;
    // What is smaller than a chip goes to the pouch as notes.
    const int64 Notes=Plus>0 ? Plus%Worths[0] : 0;
    Give(Notes,Back-Notes);
    const FStake Was=Base;
    Sweep(Base,Back>0);
    if (Back && Plus>=0) Pay(Base,Plus-Notes);
    else if (Back) Regroup(Plus);
    Tell(Plus>0 ? Said(TEXT("Won"),Plus) : Plus==0 ? FString(TEXT("Stake back")) : Back ? Said(TEXT("Returned"),Back) : FString(TEXT("House wins")));
    Tables[Cards].bInk=true;
    UE_LOG(LogTemp,Display,TEXT("PIPAS_TABLE cards stake=%lld back=%lld"),Stake,Back);
    After(2.9,[this]
    {
        for (const FPiece& P : TArray<FPiece>(Tables[Cards].Pieces)) if (P.bCard) Send(Cards,P.Id,House(Cards),.4f,0,7.7f,true);
        OpenCards();
    });
}

bool FPryorsBetTables::Can(EAct Act) const
{
    if (CardPhase!=EPhase::Play || bBusy || !bLive) return false;
    auto Copy=Round;
    return Act==EAct::Double ? Copy.CanDouble(Held()) : Act==EAct::Split ? Copy.CanSplit(Held()) : Copy.Playing()!=nullptr;
}

void FPryorsBetTables::Act(EAct Act)
{
    if (!Can(Act)) return;
    if (Act==EAct::Stand) { Round.Stand(Shoe); Next(); return; }
    if (Act==EAct::Hit) { Round.Hit(Shoe); Sync(); Busy(.38); return; }
    const int64 More=Round.Playing()->Stake,Money=Held();
    if (!Save(0,-More)) { Tell(TEXT("Could not save")); return; }
    if (Act==EAct::Split)
    {
        Round.Split(Shoe,Money);
        // The second card starts the other hand.
        HandCards[1]={HandCards[0].Pop()};
    }
    else Round.Double(Shoe,Money);
    Regroup(-More);
    const FChips Chips=Split(More);
    for (int32 I=Values-1;I>=0;--I) for (int32 K=0;K<Chips[I];++K) Put(Base,I);
    Sync(Act==EAct::Split ? .3 : 0);
    Busy(Act==EAct::Split ? .85 : .42);
}

// ---------------------------------------------------------------- each frame

void FPryorsBetTables::Tick(APryorsPlayerController& PC,float Delta)
{
    const float Dt=FMath::Min(Delta,.1f);
    Clock+=Dt;
    for (int32 I=0;I<Later.Num();)
    {
        if (Later[I].Key>Clock) { ++I; continue; }
        const TFunction<void()> Do=MoveTemp(Later[I].Value);
        Later.RemoveAt(I);
        Do();
        I=0;
    }
    if ((OwedNotes || OwedChips) && Clock>=TryAt) Give(0,0);
    if (Rotor.IsValid()) TickWheel(Dt);
    if (Seat==Cards && CardPhase==EPhase::Bet && Base.Worth && !bExchange)
    {
        CardLeft-=Dt;
        if (CardLeft<=0) Deal();
    }
    for (FTable& T : Tables)
    {
        for (int32 I=T.Pieces.Num()-1;I>=0;--I)
        {
            FPiece& P=T.Pieces[I];
            if (P.Time>=1) continue;
            P.Time=FMath::Min(1.f,P.Time+Dt/FMath::Max(.01f,P.Take));
            if (P.Time<0) continue;
            const float K=1-FMath::Cube(1-P.Time);
            P.Pos=FMath::Lerp(P.From,P.To,double(K));
            P.Pos.Z+=FMath::Sin(P.Time*PI)*P.Lift;
            P.Face=FMath::Lerp(P.FaceFrom,P.FaceTo,P.Time);
            T.bMoved=true;
            if (P.Time>=1 && P.bGone) T.Pieces.RemoveAt(I);
        }
        Upload(T);
    }
    if (ShowIn>0 && (ShowIn-=Dt)<=0) Show(PC,true);
    if (!Seated()) return;
    const double Before=SeatedFor;
    SeatedFor+=Dt;
    if (Before<.45 && SeatedFor>=.45) Show(PC,false);
    Glide=FMath::Min(1.f,Glide+Dt/float(GlideTime));
    if (auto* Eye=Camera.Get())
    {
        const double K=Glide*Glide*(3-2*Glide);
        const FTransform& Frame=Tables[Seat].Frame;
        const FVector At=Frame.TransformPosition(FMath::Lerp(EyeFrom,EyeTo,K)),To=Frame.TransformPosition(FMath::Lerp(LookFrom,LookTo,K));
        Eye->SetActorLocationAndRotation(At,(To-At).Rotation());
        int32 X=0,Y=0;
        PC.GetViewportSize(X,Y);
        // The page fixes the height of the picture, and on narrow screens its width.
        const double Wide=Y>0 ? double(X)/Y : 16./9,Half=FMath::Tan(FMath::DegreesToRadians(Wide<1.6 ? 20*1.6/Wide : 20.));
        Eye->GetCameraComponent()->SetFieldOfView(float(FMath::RadiansToDegrees(2*FMath::Atan((BoardIndex>=0 ? .58 : Half)*Wide))));
    }
    if (Seat==Fight && Clock>=RedrawAt) { Tables[Fight].bInk=true; RedrawAt=Clock+.25; }
    Point(PC);
    if (Tables[Seat].bInk) DrawInk(PC);
}

bool FPryorsBetTables::Mouse(const APryorsPlayerController& PC,float& X,float& Y) const
{
    if (!Pointer) return PC.GetMousePosition(X,Y);
    X=Pointer->X;
    Y=Pointer->Y;
    return true;
}

void FPryorsBetTables::Point(APryorsPlayerController& PC)
{
    TOptional<Layout::FPlace> Now;
    const bool bBetting=Seat==Wheel ? WheelPhase==EPhase::Bet : CardPhase==EPhase::Bet;
    float X=0,Y=0;
    FVector At,Way;
    if (bBetting && !bExchange && Glide>=1 && SeatedFor>GlideTime && Mouse(PC,X,Y) &&
        !Touches.ContainsByPredicate([&](const FTouch& T){ return T.Box.IsInside(FVector2f(X,Y)); }) && PC.DeprojectScreenPositionToWorld(X,Y,At,Way))
    {
        const FTransform& Frame=Tables[Seat].Frame;
        const FVector From=Frame.InverseTransformPosition(At),Down=Frame.InverseTransformVector(Way);
        if (Down.Z<0)
        {
            const FVector Hit=From+Down*((Deck+.05*Unit-From.Z)/Down.Z);
            const double PX=Layout::Wide/2-(Hit.Y+PryorsMatinePlan::Tables[Seat].Paper*100)/Dot,PY=Hit.X/Dot+Layout::High/2;
            Layout::FPlace Found;
            if (Seat==Fight)
            {
                if (PX>30 && PX<946 && PY>34 && PY<360)
                    Now=Layout::FPlace{Layout::EBet::Number,int(PX>=488),PX,PY};
            }
            else if (Seat==Wheel ? Layout::Find(PX,PY,Found) : FMath::Square(PX-Circle.X)+FMath::Square(PY-Circle.Y)<78*78)
                Now=Seat==Wheel ? Found : Circle;
        }
    }
    const bool bSame=Now.IsSet()==Over.IsSet() && (!Now || (Now->Kind==Over->Kind && Now->At==Over->At));
    if (bSame) return;
    Over=Now;
    if (Seat!=Cards) Tables[Seat].bInk=true;
    PC.CurrentMouseCursor=Over ? EMouseCursor::Hand : EMouseCursor::Default;
}

void FPryorsBetTables::Click(APryorsPlayerController& PC,bool bBack)
{
    float X=0,Y=0;
    if (!bBack && Mouse(PC,X,Y))
        for (int32 I=Touches.Num()-1;I>=0;--I) if (Touches[I].Box.IsInside(FVector2f(X,Y))) { Touch(PC,Touches[I].Id); return; }
    if (!Over || bExchange) return;
    if (Seat==Fight)
    {
        if (bBack || !Venue.IsValid()) return;
        if (!Venue->Taking()) { Tell(Venue->Phase ? TEXT("Bets closed") : TEXT("No fights yet")); return; }
        if (Counter.IsValid()) Counter->ServerOrder(Venue->Serial,Over->At,Worths[Pick]);
        return;
    }
    if (bBack) { if (FStake* Old=StakeAt(*Over,false)) TakeBack(*Old); return; }
    if (Have[Pick]<=0) { Tell(Held()+Pouch>=Worths[0] ? TEXT("No chips / Exchange") : TEXT("Out of money")); return; }
    FStake* Stake=StakeAt(*Over,true);
    if (Stake->Worth+Worths[Pick]>PerStake) { Tell(TEXT("Table limit")); return; }
    --Have[Pick];
    Put(*Stake,Pick);
}

void FPryorsBetTables::Touch(APryorsPlayerController& PC,int32 Id)
{
    if (Id<Values) Pick=Id;
    else if (Id>=TouchHint && Id<TouchRow)
    {
        const TArray<FHint> All=Hints();
        if (All.IsValidIndex(Id-TouchHint) && All[Id-TouchHint].bOn) Key(PC,All[Id-TouchHint].Key);
    }
    else if (Id>=TouchRow && Id<TouchTab) Exchange(Id-TouchRow);
    else if (Id>=TouchTab && Id<TouchAll) Tab=Id-TouchTab;
    else if (Id==TouchAll) ExchangeAll();
}

void FPryorsBetTables::Exchange(int32 Value)
{
    const int32 Worth=Worths[Value];
    if (Tab ? Have[Value]<=0 || InPouch+Worth>PryorsCity::FBase::PouchMost : Pouch<Worth)
    {
        if (Tab && Have[Value]>0) Tell(TEXT("Pouch full"));
        return;
    }
    if (bServerWallet)
    {
        if (!Counter.IsValid()) { Tell(TEXT("Could not save")); return; }
        Counter->ServerOrder(Counter->Revision,-1,Tab ? -Worth : Worth);
        return;
    }
    if (!Save(Tab ? Worth : -Worth,Tab ? -Worth : Worth)) { Tell(TEXT("Could not save")); return; }
    Have[Value]+=Tab ? -1 : 1;
}

void FPryorsBetTables::ExchangeAll()
{
    FChips Moved(InPlace,0);
    int64 Sum=0;
    if (!Tab) { Moved=Mix(Pouch); for (int32 I=0;I<Values;++I) Sum+=int64(Moved[I])*Worths[I]; }
    else for (int32 I=Values-1;I>=0;--I)
    {
        // Only what the pouch still holds. The rest stays in chips.
        Moved[I]=FMath::Min<int64>(Have[I],(PryorsCity::FBase::PouchMost-InPouch-Sum)/Worths[I]);
        Sum+=int64(Moved[I])*Worths[I];
    }
    if (bServerWallet && Tab) Sum=FMath::Min<int64>(50000,Held());
    if (!Sum) { if (Tab && Held()) Tell(TEXT("Pouch full")); return; }
    if (bServerWallet)
    {
        if (!Counter.IsValid()) { Tell(TEXT("Could not save")); return; }
        Counter->ServerOrder(Counter->Revision,-1,int32(Tab ? -Sum : Sum));
        return;
    }
    if (!Save(Tab ? Sum : -Sum,Tab ? -Sum : Sum)) { Tell(TEXT("Could not save")); return; }
    for (int32 I=0;I<Values;++I) Have[I]+=Tab ? -Moved[I] : Moved[I];
    if (Tab && Held()) Tell(TEXT("Pouch full"));
}

TArray<FPryorsBetTables::FHint> FPryorsBetTables::Hints() const
{
    TArray<FHint> Out;
    const auto Row=[&](FKey Key,const TCHAR* Name,const TCHAR* What,bool bOn,bool bRight=false) { Out.Add({Key,Name,What,bOn,bRight}); };
    const bool bCards=Seat==Cards,bBetting=bCards ? CardPhase==EPhase::Bet : WheelPhase==EPhase::Bet;
    if (Seat==Fight)
    {
        Row(EKeys::Tab,TEXT("Tab"),TEXT("Exchange"),true,true);
        Row(EKeys::BackSpace,TEXT("Backspace"),TEXT("Leave"),true,true);
        return Out;
    }
    if (bCards && !bBetting)
    {
        Row(EKeys::E,TEXT("E"),TEXT("Hit (card)"),Can(EAct::Hit));
        Row(EKeys::Q,TEXT("Q"),TEXT("Stand"),Can(EAct::Stand));
        Row(EKeys::F,TEXT("F"),TEXT("Double"),Can(EAct::Double));
        Row(EKeys::G,TEXT("G"),TEXT("Split"),Can(EAct::Split));
    }
    else
    {
        const bool bAny=bBetting && Staked()>0;
        if (bCards) Row(EKeys::E,TEXT("E"),TEXT("Deal"),bAny);
        Row(EKeys::R,TEXT("R"),TEXT("Clear bets"),bAny);
        Row(EKeys::RightMouseButton,TEXT("RMB"),TEXT("Take back"),bAny);
    }
    Row(EKeys::Tab,TEXT("Tab"),TEXT("Exchange"),!bCards || bBetting,true);
    Row(EKeys::BackSpace,TEXT("Backspace"),TEXT("Leave"),bBetting || (!bCards && !Staked()),true);
    return Out;
}

void FPryorsBetTables::Key(APryorsPlayerController& PC,const FKey& Pressed)
{
    if (!Seated()) return;
    const bool bCards=Seat==Cards,bBetting=bCards ? CardPhase==EPhase::Bet : WheelPhase==EPhase::Bet;
    if (Pressed==EKeys::LeftMouseButton || Pressed==EKeys::RightMouseButton) { Click(PC,Pressed==EKeys::RightMouseButton); return; }
    if (Pressed==EKeys::Escape && bExchange) { bExchange=false; return; }
    if (Pressed==EKeys::BackSpace || Pressed==EKeys::Escape) { Leave(PC); return; }
    if (Pressed==EKeys::Tab) { if (!bCards || bBetting) bExchange=!bExchange; return; }
    const FKey Digits[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five};
    for (int32 I=0;I<Values;++I) if (Pressed==Digits[I]) { Pick=I; return; }
    if (Seat==Fight) return;
    if (Pressed==EKeys::R && bBetting) ClearBets();
    if (!bCards) return;
    if (Pressed==EKeys::E) { if (bBetting) Deal(); else Act(EAct::Hit); }
    if (Pressed==EKeys::Q) Act(EAct::Stand);
    if (Pressed==EKeys::F) Act(EAct::Double);
    if (Pressed==EKeys::G) Act(EAct::Split);
}

// ---------------------------------------------------------------- ink on the paper

void FPryorsBetTables::DrawInk(APryorsPlayerController& PC)
{
    FTable& T=Tables[Seat];
    auto* Page=T.Ink.Get();
    AHUD* HUD=PC.GetHUD();
    T.bInk=false;
    if (!Page || !HUD) return;
    UCanvas* Canvas=nullptr;
    FVector2D Size;
    FDrawToRenderTargetContext Context;
    UKismetRenderingLibrary::ClearRenderTarget2D(&PC,Page,FLinearColor::White);
    UKismetRenderingLibrary::BeginDrawCanvasToRenderTarget(&PC,Page,Canvas,Size,Context);
    if (Canvas)
    {
        const PryorsHUDCanvas::FHUDText Board{{*HUD,*Canvas,float(Size.X/Layout::Wide)},nullptr};
        const FQuill Pen{Board};
        using PryorsType::EFace;
        if (Seat==Wheel)
        {
            if (WheelPhase==EPhase::Pay && Ring>0)
            {
                const auto C=Layout::Cell(Result);
                Pen.Loop(C.X+C.W/2,C.Y+C.H/2,C.W*.62,FMath::Min(C.H*.6,60.),Ring,6);
            }
            if (Over)
            {
                for (int32 N=0;N<Wheels::Pockets;++N) if (Wheels::Wins({Over->Kind,Over->At,1},N))
                {
                    Pen.Hatch(Layout::Cell(N));
                    Pen.Frame(Layout::Cell(N),3);
                }
                Layout::FRect Words;
                if (Layout::Box(*Over,Words)) Pen.Frame(Words,4);
            }
        }
        else if (Seat==Fight)
        {
            const auto* Bout=Venue.Get();
            if (!Bout || !Bout->Phase) Pen.Say(TEXT("No fights yet"),246,188,42,EFace::Name);
            else
            {
                for (int I=0;I<2;++I)
                {
                    const double X=244+488*I;
                    const int64 Total=Bout->Pool[0]+Bout->Pool[1];
                    const double Odds=FMath::Max(1.,.95*Total/Bout->Pool[I]);
                    Pen.Say(Bout->NamesOnPaper[I],X,84,38,EFace::Name);
                    Pen.Say(FString::Printf(TEXT("%s  %.2fx"),*PryorsText::Show(TEXT("Pays")),Odds),X,157,44,EFace::Label);
                    Pen.Say(Said(TEXT("On table"),Bout->Pool[I]-PryorsCasino::FFightBook::Float),X,219,34,EFace::Label);
                    if (MyPick==I && MyStake) Pen.Say(Said(TEXT("Your bet"),MyStake),X,296,36,EFace::Label);
                    Pen.Say(FString::FromInt(Bout->Wins[I]),X,405,42,EFace::Label);
                    if (Over && Over->At==I && Bout->Taking()) Pen.Frame({30.+458*I,34,458,326},5);
                }
                Pen.Say(Said(Bout->Taking() ? TEXT("Bet now") : TEXT("Time"),Bout->Seconds),870,409,26,EFace::Label);
            }
        }
        else if (CardPhase!=EPhase::Bet && !Round.Hands.empty())
        {
            const bool bDone=!bLive;
            Jack::FHand First;
            First.Cards={Round.House.Cards[0]};
            Pen.Say(FString::FromInt(bDone ? Round.House.Total() : First.Total()),398,112,40,EFace::Label);
            for (int32 H=0;H<int32(Round.Hands.size());++H)
            {
                const auto& Hand=Round.Hands[H];
                const bool bTwo=Round.Hands.size()>1;
                const double X=(bTwo ? H ? 700 : 400 : 480)-80;
                Pen.Say(FString::FromInt(Hand.Total()),X,350,40,EFace::Label);
                if (bDone)
                {
                    const int32 Mine1=Hand.Total(),Theirs=Round.House.Total();
                    const bool bHouse=Round.House.Natural();
                    const TCHAR* Word=Hand.Bust() ? TEXT("Bust") : Hand.Natural() && !bHouse ? TEXT("Blackjack") : bHouse && !Hand.Natural() ? TEXT("Lost") :
                        Theirs>21 || Mine1>Theirs ? TEXT("Won") : Mine1==Theirs ? TEXT("Push") : TEXT("Lost");
                    Pen.Say(Word,X,388,24,EFace::Name);
                }
                else if (bTwo && Round.Turn==std::size_t(H)) Pen.Loop(X,350,32,28,1,4);
            }
        }
    }
    UKismetRenderingLibrary::EndDrawCanvasToRenderTarget(&PC,Context);
}

// ---------------------------------------------------------------- the screen

void FPryorsBetTables::Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsHUDCanvas;
    using PryorsType::EFace;
    Touches.Reset();
    if (!Seated()) return;
    FHUDPen B{{{{HUD,Canvas,FMath::Min(Canvas.SizeX/1600.f,Canvas.SizeY/900.f)}}}};
    const float W=Canvas.SizeX/B.Scale,H=Canvas.SizeY/B.Scale;
    const float Alpha=FMath::Clamp(float((SeatedFor-.5)/.5),0.f,1.f);
    if (Alpha<=0) return;
    float MX=-1,MY=-1;
    Mouse(PC,MX,MY);
    const auto Zone=[&](int32 Id,float X,float Y,float Wide,float High)
    {
        const FBox2f Box(FVector2f(X,Y)*B.Scale,FVector2f(X+Wide,Y+High)*B.Scale);
        Touches.Add({Box,Id});
        return Box.IsInside(FVector2f(MX,MY));
    };
    const auto Label=[&](const FString& Text,float X,float Y,float Px,FLinearColor Tone,int32 Align,EFace Face=EFace::Label)
    {
        PryorsPrompt::Ink(B,Text,X,Y,Px/PryorsType::Fit(Face),Tone.CopyWithNewOpacity(Tone.A*Alpha),0,Align,Face);
    };
    UTexture2D* Sheet=LoadObject<UTexture2D>(nullptr,*(FString(Folder)+TEXT("T_BetPieces.T_BetPieces")),nullptr,LOAD_NoWarn);
    const auto Chip=[&](float X,float Y,float R,int32 Value,float Share)
    {
        if (!Sheet || !Sheet->GetResource()) return;
        FCanvasTriangleItem Item(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,Sheet->GetResource());
        Item.TriangleList.Reset();
        Item.BlendMode=SE_BLEND_Translucent;
        const auto At=[&](double A,double K,FVector2D& Pos,FVector2D& UV)
        {
            Pos=FVector2D(X+FMath::Cos(A)*R*K,Y+FMath::Sin(A)*R*K)*B.Scale;
            UV=FVector2D(Value*256+128+FMath::Cos(A)*126*K,1152+FMath::Sin(A)*126*K)/2048;
        };
        for (int32 I=0;I<40;++I)
        {
            auto& T=Item.TriangleList.AddDefaulted_GetRef();
            At(0,0,T.V0_Pos,T.V0_UV);
            At(I*2*PI/40,1,T.V1_Pos,T.V1_UV);
            At((I+1)*2*PI/40,1,T.V2_Pos,T.V2_UV);
            T.V0_Color=T.V1_Color=T.V2_Color=FLinearColor(1,1,1,Share);
        }
        Canvas.DrawItem(Item);
    };
    const auto Mark=[&](PryorsInk::EMark Which,float X,float Y,float Wide,float High,FLinearColor Tone)
    {
        if (UTexture2D* Art=PryorsInk::Texture(Which))
            HUD.DrawTexture(Art,X*B.Scale,Y*B.Scale,Wide*B.Scale,High*B.Scale,0,0,1,1,Tone,BLEND_Translucent);
    };
    const bool bCards=Seat==Cards,bBetting=bCards ? CardPhase==EPhase::Bet : WheelPhase==EPhase::Bet;

    // What is left to bet, what happened, and what is on the table.
    if (Seat!=Fight && bBetting && (!bCards || Base.Worth))
        Label(FString::FromInt(FMath::Max(0,FMath::CeilToInt32(bCards ? CardLeft : WheelLeft))),W*.5f,45,54,PryorsInk::Bone,1);
    if (Clock<ToldUntil && !Told.IsEmpty())
        PryorsNotice::Show(B,PryorsNotice::EKind::Info,Told,W*.5f,105,Alpha*FMath::Clamp(float(FMath::Min(Clock-ToldAt,ToldUntil-Clock)/.16),0.f,1.f));
    Label(PryorsText::Show(TEXT("On table")),W-36,36,20,PryorsInk::Steel,2);
    Label(Money(Staked()),W-36,68,40,PryorsInk::Bone,2);
    if (bServerWallet && ChangeLeft) Label(PryorsText::Show(TEXT("Chips"))+TEXT(" ")+Money(Held()),W-36,106,22,PryorsInk::Bone,2);
    if (Over && Seat==Wheel) Label(FString::Printf(TEXT("%s %d %s 1"),*PryorsText::Show(TEXT("Pays")),Wheels::Pays(Over->Kind),*PryorsText::Show(TEXT("to"))),W-36,102,20,PryorsInk::Bone,2);

    if (bBetting || Seat==Fight) for (int32 I=0;I<Values;++I)
    {
        const float X=BoardIndex>=0 ? 70 : W*.5f+(I-2)*90,Y=(BoardIndex>=0 ? H*.5f+(I-2)*111 : H-118)-(I==Pick ? 10 : 0);
        const bool bHot=Zone(TouchChip+I,X-39,Y-34,78,92);
        Chip(X,Y,31,I,Alpha*(!Have[I] ? .22f : I==Pick || bHot ? 1.f : .6f));
        Label(FString::FromInt(Have[I]),X,Y+46,20,PryorsInk::Bone.CopyWithNewOpacity(I==Pick ? 1.f : .7f),1);
    }

    const TArray<FHint> All=Hints();
    float LeftX=32,RightX=W-36;
    for (int32 Step=0;Step<All.Num();++Step)
    {
        // Those on the right are placed from the edge inwards.
        constexpr float Px=20,High=32;
        const int32 I=Step;
        const FHint& Hint=All[I];
        const FString Name=PryorsText::Show(Hint.Name),What=CardWord(Hint.What);
        const float Cap=FMath::Max(High,PryorsPrompt::Wide(B,Name,Px)+Px*.7f),Wide=Cap+10+PryorsPrompt::Wide(B,What,Px);
        const float X=Hint.bRight ? RightX-Wide : LeftX,Share=Alpha*(Hint.bOn ? 1.f : .3f);
        PryorsKeyArt::Key(B,X,H-32,Cap,High,Px,Name,Share);
        PryorsPrompt::Ink(B,What,X+Cap+10,H-32,Px,PryorsInk::Bone.CopyWithNewOpacity(Share));
        Zone(TouchHint+I,X,H-52,Wide,40);
        if (Hint.bRight) RightX-=Wide+26; else LeftX+=Wide+26;
    }

    if (!bExchange) return;
    // The exchange, a torn sheet: notes for chips on one side, chips for notes on the other.
    constexpr float Size=560,Pad=44;
    const float L=W*.5f-Size*.5f,T=H*.5f-Size*.5f;
    const FVector2D Edge[]={{0,.6},{13,0},{31,.7},{55,.1},{78,.8},{100,.2},{99.3,27},{100,52},{99.2,78},{100,99.5},{74,100},{51,99.3},{26,100},{.5,99.4},{0,71},{.8,40}};
    TArray<FVector2D> Torn;
    for (const FVector2D& P : Edge) Torn.Add({L+P.X*Size/100,T+P.Y*Size/100});
    const FLinearColor Page=PryorsPaper::RGB(0xCFC6B3),Dark=PryorsInk::Ink,Soft=PryorsPaper::RGB(0x4C463E);
    B.Fan(Torn,Page,Page);
    Zone(TouchSheet,L,T,Size,Size);
    const auto Write=[&](const FString& Text,float X,float Y,float Px,FLinearColor Tone,int32 Align,EFace Face) { B.DrawLabel(Text,X,Y,Px/PryorsType::Fit(Face),Tone,0,Align,Face,0); };
    const auto WideOf=[&](const FString& Text,float Px,EFace Face) { return PryorsPrompt::Wide(B,Text,Px/PryorsType::Fit(Face),Face); };
    Write(TEXT("Exchange"),L+Pad,T+54,44,Dark,0,EFace::Name);
    float TabX=L+Pad;
    const TCHAR* Tabs[]={TEXT("Chips"),TEXT("Money")};
    for (int32 I=0;I<2;++I)
    {
        const float Wide=WideOf(PryorsText::Show(Tabs[I]),27,EFace::Name)+28;
        if (I==Tab) Mark(PryorsInk::EMark::Dab,TabX-6,T+76,Wide+12,82,Dark);
        Write(Tabs[I],TabX+Wide*.5f,T+104,27,I==Tab ? PryorsInk::Bone : Dark,1,EFace::Name);
        Zone(TouchTab+I,TabX,T+86,Wide,38);
        TabX+=Wide+18;
    }
    for (int32 I=0;I<Values;++I)
    {
        const float Y=T+134+I*62;
        const bool bCan=Tab ? Have[I]>0 && InPouch+Worths[I]<=PryorsCity::FBase::PouchMost : Pouch>=Worths[I];
        const float Share=bCan ? 1.f : .32f;
        if (Zone(TouchRow+I,L+Pad,Y,Size-2*Pad,62) && bCan) B.Box(L+Pad,Y,Size-2*Pad,62,Dark.CopyWithNewOpacity(.08f));
        B.Box(L+Pad,Y,Size-2*Pad,2,Dark.CopyWithNewOpacity(.27f*Share));
        const auto Note=[&](float X)
        {
            const FLinearColor Green=PryorsPaper::RGB(0xA9A892),Line=PryorsPaper::RGB(0x4A4F3F);
            B.Box(X,Y+10,96,42,Green.CopyWithNewOpacity(Share));
            for (const FVector4f R : {FVector4f(3,13,90,1),FVector4f(3,48,90,1),FVector4f(3,13,1,36),FVector4f(92,13,1,36)}) B.Box(X+R.X,Y+R.Y,R.Z,R.W,Line.CopyWithNewOpacity(Share));
            Write(Money(Worths[I]),X+48,Y+31,20,Dark.CopyWithNewOpacity(Share),1,EFace::Label);
        };
        const float First=L+Pad,Second=First+190;
        if (Tab) { Chip(First+48,Y+31,25,I,Share); Note(Second); }
        else { Note(First); Chip(Second+48,Y+31,25,I,Share); }
        const float AX=First+136;
        B.Line(AX-14,Y+31,AX+14,Y+31,Dark.CopyWithNewOpacity(Share),3);
        for (const float Way : {-1.f,1.f}) B.Line(AX+14,Y+31,AX+5,Y+31+8*Way,Dark.CopyWithNewOpacity(Share),3);
        Write(FString::FromInt(Have[I])+TEXT(" ")+PryorsText::Show(TEXT("held")),L+Size-Pad,Y+31,20,Soft.CopyWithNewOpacity(Share),2,EFace::Label);
    }
    const FString Every=PryorsText::Show(Tab ? TEXT("Cash out all") : TEXT("Buy with all"));
    const float Wide=WideOf(Every,25,EFace::Name)+40;
    Mark(PryorsInk::EMark::Dab,L+Pad-6,T+457,Wide+12,104,Dark);
    Write(Every,L+Pad+Wide*.5f,T+492,25,PryorsInk::Bone,1,EFace::Name);
    Zone(TouchAll,L+Pad,T+470,Wide,46);
    Write(PryorsText::Show(TEXT("Balance"))+TEXT(" ")+Money(bServerWallet && Tab ? Held() : Pouch),L+Size-Pad,T+492,24,Dark,2,EFace::Label);
}
