#include "PryorsPings.h"

#include "PryorsHomeMode.h"
#include "Engine/World.h"
#include "PryorsCar.h"
#include "PryorsCity.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsSight.h"
#include "PryorsShot.h"
#include "LotFourAudio.h"
#include "GameFramework/PlayerController.h"

namespace
{
    constexpr double MinInterval = .25;
    constexpr double ToggleRadius = 250.0;
    constexpr double AimRange = 24000.0;
    constexpr double MapLimit = 300000.0;

    bool IsAlly(const APryorsGameState& State, const APryorsPlayerState& A, const APryorsPlayerState& B)
    {
        if (&A == &B || A.bReturning || B.bReturning) return false;
        // A squad is always on one side: its members are allies, thieves included.
        if (A.Squad && A.Squad == B.Squad) return true;
        if (State.bAlpha) return A.RoomTeam && A.RoomTeam == B.RoomTeam;
        return State.bCity && A.Profile==PryorsCity::Police && B.Profile==PryorsCity::Police;
    }

    bool CanMark(const APryorsCharacter& Player)
    {
        const auto* State = Player.GetPlayerState<APryorsPlayerState>();
        return IsValid(State) && !State->bReturning && Player.IsPlayerControlled() && !Player.Out();
    }

    bool IsInMap(const FVector& Point)
    {
        return !Point.ContainsNaN() && FMath::Abs(Point.X) <= MapLimit && FMath::Abs(Point.Y) <= MapLimit;
    }

    bool TraceScenery(const APryorsCharacter& Player, const FVector& Start, const FVector& End, FHitResult& Hit)
    {
        // Ordinary marks and map clicks resolve against static scenery.
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(PryorsPing), true, &Player);
        const FCollisionObjectQueryParams Objects(ECC_WorldStatic);
        return Player.GetWorld()->LineTraceSingleByObjectType(Hit, Start, End, Objects, Query);
    }

    enum class EFocus { Scenery, Hidden, Opponent };

    EFocus Focus(const APryorsCharacter& Player, const FVector& Start, const FVector& End, FVector& Point, bool bLocal)
    {
        // Use the same posed-body ray and concealment checks as the aimed name.
        UWorld* World = Player.GetWorld();
        if (Player.BlindUntil > Player.Clock()) return EFocus::Hidden;
        FHitResult Hit;
        uint8 Kind = 0;
        uint64 Address = 0;
        FCollisionQueryParams Sight(SCENE_QUERY_STAT(PryorsDangerPing), false, &Player);
        PryorsShot::Resolve(World, Start, End, Sight, Hit, Kind, Address);
        const auto* Target = Cast<APryorsCharacter>(Hit.GetActor());
        if (!Target || PryorsPings::AreAllies(Player,*Target)) return EFocus::Scenery;
        const auto* Identity=Target->GetPlayerState<APryorsPlayerState>();
        if (!IsValid(Identity) || Identity->bReturning ||
            !PryorsSight::Aimed(Player,*Target,Start,Hit.ImpactPoint,bLocal)) return EFocus::Hidden;
        Point = Hit.ImpactPoint; // Snapshot only. Never send or follow the target.
        return EFocus::Opponent;
    }

    FVector ResolveMapPoint(const APryorsCharacter& Player, const FVector& Point)
    {
        FHitResult Hit;
        // Keep the requested XY on the map, including charted water beyond the walkable shore.
        const FVector Top(Point.X, Point.Y, 50000.0);
        const FVector Bottom(Point.X, Point.Y, -12000.0);
        return TraceScenery(Player, Top, Bottom, Hit)
            ? Hit.ImpactPoint : FVector(Point.X, Point.Y, 0.0);
    }
}

bool PryorsPings::Aim(APryorsCharacter& Player, const APlayerController& Controller)
{
    if (Player.GetController() != &Controller || !Controller.IsLocalController() || !CanMark(Player))
        return false;
    FVector Origin;
    FRotator Rotation;
    Controller.GetPlayerViewPoint(Origin, Rotation);
    FVector Point;
    const EFocus Local=Focus(Player,Origin,Origin+Rotation.Vector()*AimRange,Point,true);
    if (Local==EFocus::Hidden) return false;
    Player.ServerPryorsPing(false, Origin, Rotation.Vector(), Local==EFocus::Opponent);
    return true;
}

bool PryorsPings::Mark(APryorsCharacter& Player, const FVector& WorldPoint)
{
    if (!Player.IsLocallyControlled() || !CanMark(Player) || !IsInMap(WorldPoint))
        return false;
    Player.ServerPryorsPing(true, FVector(WorldPoint.X, WorldPoint.Y, 0.0), FVector::ZeroVector, false);
    return true;
}

bool PryorsPings::AreAllies(const APryorsCharacter& Observer, const APryorsCharacter& Other)
{
    const auto* State = Observer.GetWorld()->GetGameState<APryorsGameState>();
    const auto* A = Observer.GetPlayerState<APryorsPlayerState>();
    const auto* B = Other.GetPlayerState<APryorsPlayerState>();
    if (Observer.GetWorld() != Other.GetWorld() || !IsValid(State) || !IsValid(A) || !IsValid(B)) return false;
    // The hired guards of My Base are on the player's side.
    if (Observer.GetWorld()->GetAuthGameMode<APryorsHomeMode>()) return !APryorsHomeMode::Raiding(Observer.GetWorld());
    // Bots are never allies, except a bot lent to the squad from the admin menu.
    if (Observer.IsBot() || Other.IsBot()) return A->Squad && A->Squad == B->Squad && !A->bReturning && !B->bReturning;
    return IsAlly(*State, *A, *B);
}

TArray<PryorsPings::FMarker> PryorsPings::Active(const APryorsCharacter& Player)
{
    TArray<FMarker> Result;
    if (Player.ReceivedPings.IsEmpty() || !Player.IsLocallyControlled()) return Result;
    const auto* State = Player.GetWorld()->GetGameState<APryorsGameState>();
    const auto* Local = Player.GetPlayerState<APryorsPlayerState>();
    if (!IsValid(State) || !IsValid(Local) || Local->bReturning) return Result;

    const double Now = State->GetServerWorldTimeSeconds();
    for (const FMarker& Marker : Player.ReceivedPings)
    {
        if (Marker.ExpiresAt <= Now) continue;
        const bool bPresentAlly = !Marker.bOwn && State->PlayerArray.ContainsByPredicate([&](const auto& Entry)
        {
            const auto* Author = Cast<APryorsPlayerState>(Entry.Get());
            return IsValid(Author) && Author->GetPlayerId() == Marker.AuthorId && IsAlly(*State, *Local, *Author);
        });
        if (Marker.bOwn || bPresentAlly) Result.Add(Marker);
    }
    return Result;
}

void APryorsCharacter::ServerPryorsPing_Implementation(bool bFromMap, FVector_NetQuantize Request,
                                                    FVector_NetQuantizeNormal Direction, bool bOpponent)
{
    if (!CanMark(*this) || !IsInMap(Request)) return;
    const auto* State = GetWorld()->GetGameState<APryorsGameState>();
    if (!IsValid(State)) return;

    const double Now = State->GetServerWorldTimeSeconds();
    if (Now < NextPingAt) return;
    NextPingAt = Now + MinInterval;

    FVector Point;
    bool bDanger = false;
    if (bFromMap)
    {
        Point = ResolveMapPoint(*this, Request);
    }
    else
    {
        // A remote server does not run the local chase camera. Accept the submitted
        // view only near the controlled pawn or car, then resolve the ray on the server.
        const FVector Reference = Ride ? Ride->GetActorLocation() + FVector(0, 0, 120) : GetPawnViewLocation();
        const double ViewAllowance = Ride ? 1600.0 : 320.0;
        if (FVector::DistSquared(Request, Reference) > FMath::Square(ViewAllowance) ||
            Direction.ContainsNaN() || !FMath::IsNearlyEqual(Direction.SizeSquared(), 1.0, .02))
            return;

        const FVector End = Request + Direction * AimRange;
        const EFocus Server=Focus(*this,Request,End,Point,false);
        // Neither endpoint may promote a scenery click to an enemy alert.
        if (Server==EFocus::Hidden || bOpponent!=(Server==EFocus::Opponent)) return;
        bDanger=bOpponent;
        if (!bDanger)
        {
            FHitResult Hit;
            Point = TraceScenery(*this, Request, End, Hit)
                ? Hit.ImpactPoint : ResolveMapPoint(*this, End);
        }
    }
    if (!IsInMap(Point)) return;

    const bool bRemove = LastPingExpiresAt > Now &&
        FVector::DistSquared2D(LastPingPoint, Point) <= FMath::Square(ToggleRadius);
    LastPingPoint = Point;
    LastPingExpiresAt = bRemove ? 0.0 : Now + PryorsPings::Lifetime;

    const auto* Author = GetPlayerState<APryorsPlayerState>();
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        const auto* PC = It->Get();
        auto* Recipient = PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (Recipient && (Recipient == this || PryorsPings::AreAllies(*this, *Recipient)))
            Recipient->ClientPryorsPing(Author->GetPlayerId(), Author->GetPlayerName(), Point, LastPingExpiresAt, bDanger);
    }
}

void APryorsCharacter::ClientPryorsPing_Implementation(int32 AuthorId, const FString& Author, FVector_NetQuantize Point,
                                                    double ExpiresAt, bool bDanger)
{
    const double Now = Clock();
    ReceivedPings.RemoveAll([&](const PryorsPings::FMarker& Marker)
    {
        return Marker.AuthorId == AuthorId || Marker.ExpiresAt <= Now;
    });

    const auto* Local = GetPlayerState<APryorsPlayerState>();
    if (ExpiresAt > Now && Local)
    {
        ReceivedPings.Add({Point, Author, AuthorId, ExpiresAt, Local->GetPlayerId() == AuthorId});
        LotFourAudio::Ping(*this, bDanger ? LotFourAudio::Danger : LotFourAudio::Mark, Point);
    }
}
