#include "PryorsWorldMap.h"
#include "PryorsMenuPen.h"
#include "PryorsKeyArt.h"
#include "PryorsMaps.h"
#include "PryorsMenu.h"

namespace PryorsWorldMap
{
bool Shown(int32 Place) { return Place != Marina || PryorsMaps::bMarinaOpen; }

namespace
{
    using PryorsMenuPen::Part;
    using PryorsMenuPen::Smooth;
    using ESound = PryorsSfx::EMenu;

    struct FPlace { const TCHAR* Name; const TCHAR* Going; EResult Result; };
    const FPlace Places[PlaceCount] = {
        {TEXT("Porto"), TEXT("Entering Porto"), EResult::EnterTwin},
        {TEXT("Marina"), TEXT("Entering the Marina"), EResult::EnterMarina},
        {TEXT("My Base"), TEXT("Entering base"), EResult::EnterHome},
        {TEXT("TestZone"), TEXT("Entering TestZone"), EResult::EnterTestZone},
        {TEXT("FFA"), TEXT("Entering FFA"), EResult::EnterFFA},
    };

    constexpr float Edge = PryorsMenu::Edge, EscMid = 676, NameDrop = 31, NamePx = 14.6f, SaysDrop = 48, AgainDrop = 67, Patience = 12;

    const TCHAR* const NoAnswer = TEXT("The city is not answering");

    FString Capitals(const TCHAR* Source) { return PryorsType::Upper(PryorsText::Show(Source)); }

    int32 Next(int32 Place, int32 Step)
    {
        do Place = (Place + Step) % PlaceCount; while (!Shown(Place));
        return Place;
    }
    void Choose(FMap& M, int32 Place)
    {
        if (Place == M.Focus || !Shown(Place)) return;
        M.Focus = Place;
        M.Search = ESearch::Calm;
        M.Since = 0;
        M.Cue = ESound::Move;
    }
    bool City(int32 Place) { return Place == Twin || Place == Marina; }
    void Go(FMap& M, const FString& Address)
    {
        M.Search = ESearch::Calm;
        M.Address = Address;
        M.Entering = M.Focus;
        M.Enter = 0;
        M.bSent = false;
    }
    EResult Confirmed(FMap& M)
    {
        if (!M.There()) { M.Fly = Length; return EResult::None; }   // a second press skips the shot
        M.Cue = ESound::Fire;
        if (M.bOnline && City(M.Focus))
        {
            M.Search = ESearch::Finding;
            M.Looking = 0;
            ++M.Asked;
            return EResult::Find;
        }
        Go(M, FString());
        return EResult::None;
    }
    EResult Leave(FMap& M)
    {
        M.Cue = ESound::Back;
        // Esc first gives up the search or the refusal, and only then the map.
        if (M.Search != ESearch::Calm) { M.Search = ESearch::Calm; return EResult::None; }
        return EResult::Close;
    }
    // Destination under the pointer: the nearest round, with its name.
    int32 PlaceAt(const FMap& M, FVector2D At)
    {
        int32 Best = INDEX_NONE;
        double Near = 50;
        for (int32 I = 0; I < PlaceCount && M.bSpots; ++I)
            if (!Shown(I)) continue;
            else if (const double D = FVector2D::Distance(M.Spot[I] + FVector2D(0, 12), At); D < Near) { Near = D; Best = I; }
        return Best;
    }
    // Destination that lies that way on the map. Without a picture the order of the keys decides.
    int32 Towards(const FMap& M, FVector2D Way)
    {
        if (!M.bSpots) return Next(M.Focus, Way.X + Way.Y > 0 ? 1 : PlaceCount - 1);
        int32 Best = M.Focus;
        double Least = MAX_dbl;
        for (int32 I = 0; I < PlaceCount; ++I)
        {
            const FVector2D To = M.Spot[I] - M.Spot[M.Focus];
            const double Along = FVector2D::DotProduct(To, Way), Aside = FMath::Abs(FVector2D::CrossProduct(To, Way));
            if (I == M.Focus || !Shown(I) || Along <= 4) continue;
            if (const double Cost = Along + 2 * Aside; Cost < Least) { Least = Cost; Best = I; }
        }
        return Best;
    }
}

int32 HitDestination(const FMap& M,FVector2D At) { return PlaceAt(M,At); }

void Found(FMap& M, int32 Asked, const FString& Address)
{
    if (M.Search == ESearch::Finding && M.Asked == Asked) Go(M, Address);
}

void Failed(FMap& M, int32 Asked, const TCHAR* Why)
{
    if (M.Search == ESearch::Finding && M.Asked == Asked) Fail(M, M.Focus, Why);
}

void Fail(FMap& M, int32 Place, const TCHAR* Why)
{
    M.Focus = Place;
    M.Entering = INDEX_NONE;
    M.Address.Reset();
    M.Search = ESearch::Failed;
    M.Fault = Why;
}

float Strike(float T) { return T < 0 ? 0 : T < .035f ? .7f : T < .085f ? .08f : T < .12f ? 1.15f : 1; }

void Open(FMap& M, bool bAtOnce)
{
    // Turning back to the map before the camera reached the menu goes on from where it is.
    if (M.Fly <= 0 || bAtOnce) M = FMap();
    M.Entering = INDEX_NONE;
    M.Search = ESearch::Calm;
    M.Enter = 0;
    if (bAtOnce) { M.Fly = Length; M.Rows = 0; M.Back = M.Names = 1; }
}

EResult Tick(FMap& M, bool bOpen, float Dt)
{
    const float Before = M.Fly;
    // A long frame must not swallow the shot.
    const float Step = FMath::Min(Dt, .05f);
    M.Fly = FMath::Clamp(M.Fly + (bOpen ? Step : -1.2f * Step), 0.f, Length);
    M.Since += Dt;
    if (bOpen && Before < SpotAt && M.Fly >= SpotAt) M.Cue = ESound::Place;
    else if (bOpen && Before < LampAt && M.Fly >= LampAt) M.Cue = ESound::Value;

    const auto Ease = [Dt](float& Value, bool bIn, float In, float Out) { Value = FMath::Clamp(Value + (bIn ? Dt / In : -Dt / Out), 0.f, 1.f); };
    Ease(M.Rows, !bOpen && M.Fly < NearMenu, .42f, .31f);
    Ease(M.Back, bOpen && M.Fly >= LampAt, .3f, .14f);
    Ease(M.Names, bOpen && M.There(), .25f, .14f);
    if (M.Search == ESearch::Finding && (M.Looking += Dt) > Patience) Failed(M, M.Asked, NoAnswer);
    if (M.Entering == INDEX_NONE) return EResult::None;
    M.Enter += Dt;
    // The picture stays black until the level changes. If it does not change, the map comes back.
    // A server takes longer to answer than a level of this computer.
    if (M.bSent && M.Enter > Confirm + (M.Address.IsEmpty() ? 4 : 40))
    {
        if (!M.Address.IsEmpty()) Fail(M, M.Entering, NoAnswer);
        M.Entering = INDEX_NONE;
        M.Enter = 0;
        return EResult::None;
    }
    if (M.bSent || M.Enter < Confirm) return EResult::None;
    M.bSent = true;
    return Places[M.Entering].Result;
}

int32 Paint(const FMap& M, const FGeometry& G, FSlateWindowElementList& Out, int32 Layer)
{
    using namespace PryorsPaper;
    const FVector2f View(G.GetLocalSize());
    const float S = FMath::Max(.01f, FMath::Min(View.X / 1280.f, View.Y / 720.f));
    const PryorsMenuPen::FPen P(G, Out, Layer, S, nullptr);
    const float Stay = M.Entering == INDEX_NONE ? 1 : 1 - Part(M.Enter, 0, .3f);
    const auto Tint = [](FLinearColor C, float A) { return C.CopyWithNewOpacity(C.A * A); };

    if (const float A = M.Back * Stay; A > .005f)
    {
        constexpr float Px = 12.8f, High = Px * 1.6f;
        const float Wide = FMath::Max(High, PryorsMenuPen::FPen::Width(TEXT("Esc"), Px) + Px * .7f);
        PryorsKeyArt::Key(P, Edge, EscMid, Wide, High, Px, TEXT("Esc"), A);
        P.Label(Edge + Wide + 7, EscMid, 14.25f, M.Search == ESearch::Finding ? TEXT("Cancel") : TEXT("Back"), Tint(PryorsInk::Bone, A), 0, false, true);
    }

    // The chosen name lies on lit paper: dark ink.
    if (const float A = M.Names * Stay; M.bSpots && A > .005f)
        for (int32 I = 0; I < PlaceCount; ++I) if (Shown(I) && (M.Search == ESearch::Calm || I == M.Focus))
            P.Label(M.Spot[I].X, M.Spot[I].Y + NameDrop, NamePx, Capitals(Places[I].Name), I == M.Focus ? RGB(0x160F06, A) : Tint(Ivory, .88f * A), 0, true, I != M.Focus);

    // The answer of the servers, written on the chart under the name.
    if (const float A = M.Names; M.bSpots && M.Search != ESearch::Calm && A > .005f)
    {
        const FVector2f At(M.Spot[M.Focus]);
        const FLinearColor Ink = RGB(0x160F06, A), Red = RGB(0xB3301F, .9f * A);
        const bool bFinding = M.Search == ESearch::Finding;
        P.Label(At.X, At.Y + SaysDrop, 13.4f, bFinding ? FString(TEXT("Finding a place…")) : M.Fault, Ink, 0, true);
        if (bFinding)
        {
            // A red pencil that goes round the destination.
            TArray<FVector2f> Ring;
            for (int32 I = 0; I <= 40; ++I)
            {
                const float Turn = 3.4f * M.Looking + I / 40.f * 3.9f;
                Ring.Add(At + FVector2f(FMath::Cos(Turn) * 25, FMath::Sin(Turn) * 17));
            }
            P.Line(MoveTemp(Ring), Red, 2.6f);
        }
        else
        {
            P.Line({At + FVector2f(-15, -10), At + FVector2f(15, 10)}, Red, 2.6f);
            P.Line({At + FVector2f(14, -11), At + FVector2f(-13, 11)}, Red, 2.6f);
            const float Key = PryorsMenuPen::FPen::Width(TEXT("Enter"), 11.4f) + 10, Text = PryorsMenuPen::FPen::Width(TEXT("Try again"), 13.4f);
            const float Left = At.X - (Key + 6 + Text) / 2, Mid = At.Y + AgainDrop;
            PryorsKeyArt::Key(P, Left, Mid, Key, 16, 11.4f, TEXT("Enter"), A);
            P.Label(Left + Key + 6, Mid, 13.4f, TEXT("Try again"), Ink);
        }
    }

    if (M.Entering != INDEX_NONE)
    {
        if (const float Veil = Smooth(M.Enter, .45f, .95f); Veil > .005f)
            FSlateDrawElement::MakeBox(Out, ++Layer, G.ToPaintGeometry(View, FSlateLayoutTransform()), FCoreStyle::Get().GetBrush("WhiteBrush"),
                ESlateDrawEffect::None, FLinearColor(0, 0, 0, Veil));
        P.Label(640, 360, 34.2f, Capitals(Places[M.Entering].Going), Tint(Ivory, Part(M.Enter, .8f, 1.1f)), 0, true);
    }
    return Layer;
}

EResult Key(FMap& M, const FKey& K)
{
    if (M.Entering != INDEX_NONE) return EResult::None;
    if (K == EKeys::Escape) return Leave(M);
    if (M.Search == ESearch::Finding) return EResult::None;
    if (K == EKeys::Enter || K == EKeys::SpaceBar) return Confirmed(M);
    if (K == EKeys::One || K == EKeys::NumPadOne) Choose(M, 0);
    else if (K == EKeys::Two || K == EKeys::NumPadTwo) Choose(M, 1);
    else if (K == EKeys::Three || K == EKeys::NumPadThree) Choose(M, 2);
    else if (K == EKeys::Four || K == EKeys::NumPadFour) Choose(M, 3);
    else if (K == EKeys::Five || K == EKeys::NumPadFive) Choose(M, FFA);
    else if (!M.There()) return EResult::None;
    else if (K == EKeys::Tab) Choose(M, Next(M.Focus, 1));
    else if (K == EKeys::Right) Choose(M, Towards(M, {1, 0}));
    else if (K == EKeys::Left) Choose(M, Towards(M, {-1, 0}));
    else if (K == EKeys::Down) Choose(M, Towards(M, {0, 1}));
    else if (K == EKeys::Up) Choose(M, Towards(M, {0, -1}));
    return EResult::None;
}

void MouseMove(FMap& M, FVector2D At)
{
    if (!M.There() || M.Entering != INDEX_NONE || M.Search != ESearch::Calm) return;
    if (const int32 Place = PlaceAt(M, At); Place != INDEX_NONE) Choose(M, Place);
}

EResult MouseDown(FMap& M, FVector2D At)
{
    if (!M.There() || M.Entering != INDEX_NONE) return EResult::None;
    if (PryorsPaper::In(At, Edge - 12, EscMid - 16, 110, 32)) return Leave(M);
    if (M.Search == ESearch::Finding) return EResult::None;
    if (M.Search == ESearch::Failed && M.bSpots &&
        PryorsPaper::In(At, M.Spot[M.Focus].X - 70, M.Spot[M.Focus].Y + AgainDrop - 12, 140, 24)) return Confirmed(M);
    const int32 Place = PlaceAt(M, At);
    if (Place == INDEX_NONE) return EResult::None;
    if (Place == M.Focus) return Confirmed(M);
    Choose(M, Place);
    return EResult::None;
}
}
