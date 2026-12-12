#include "PryPings.h"

#include "Engine/World.h"
#include "PryCar.h"
#include "PryCity.h"
#include "PryGame.h"
#include "GameFramework/PlayerController.h"

namespace
{
    constexpr double MinInterval = .25;
    constexpr double ToggleRadius = 250.0;
    constexpr double AimRange = 24000.0;
    constexpr double MapLimit = 300000.0;

    bool IsAlly(const APryGameState& State, const APryPlayerState& A, const APryPlayerState& B)
    {
        if (&A == &B || A.bReturning || B.bReturning) return false;
        // Patrol is a shared role. Away from the training teams, other visits are independent.
        if (State.bCity) return A.Profile == PryCity::Police && B.Profile == PryCity::Police;
        return A.Seat >= 0 && A.Seat < PryTeams::Capacity &&
            B.Seat >= 0 && B.Seat < PryTeams::Capacity && A.bEast == B.bEast;
    }

    bool CanMark(const APryCharacter& Player)
    {
        const auto* State = Player.GetPlayerState<APryPlayerState>();
        return IsValid(State) && !State->bReturning && Player.IsPlayerControlled() && !Player.Out();
    }

    bool IsInMap(const FVector& Point)
    {
        return !Point.ContainsNaN() && FMath::Abs(Point.X) <= MapLimit && FMath::Abs(Point.Y) <= MapLimit;
    }

    bool TraceScenery(const APryCharacter& Player, const FVector& Start, const FVector& End, FHitResult& Hit)
    {
        // A ping marks a fixed point in the scenery. It never acquires or tracks another player.
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(PryPing), true, &Player);
        const FCollisionObjectQueryParams Objects(ECC_WorldStatic);
        return Player.GetWorld()->LineTraceSingleByObjectType(Hit, Start, End, Objects, Query);
    }

    FVector ResolveMapPoint(const APryCharacter& Player, const FVector& Point)
    {
        FHitResult Hit;
        // Keep the requested XY on the map, including charted water beyond the walkable shore.
        const FVector Top(Point.X, Point.Y, 50000.0);
        const FVector Bottom(Point.X, Point.Y, -12000.0);
        return TraceScenery(Player, Top, Bottom, Hit)
            ? Hit.ImpactPoint : FVector(Point.X, Point.Y, 0.0);
    }
}

bool PryPings::Aim(APryCharacter& Player, const APlayerController& Controller)
{
    if (Player.GetController() != &Controller || !Controller.IsLocalController() || !CanMark(Player))
        return false;
    FVector Origin;
    FRotator Rotation;
    Controller.GetPlayerViewPoint(Origin, Rotation);
    Player.ServerPryPing(false, Origin, Rotation.Vector());
    return true;
}

bool PryPings::Mark(APryCharacter& Player, const FVector& WorldPoint)
{
    if (!Player.IsLocallyControlled() || !CanMark(Player) || !IsInMap(WorldPoint))
        return false;
    Player.ServerPryPing(true, FVector(WorldPoint.X, WorldPoint.Y, 0.0), FVector::ZeroVector);
    return true;
}

bool PryPings::AreAllies(const APryCharacter& Observer, const APryCharacter& Other)
{
    const auto* State = Observer.GetWorld()->GetGameState<APryGameState>();
    const auto* A = Observer.GetPlayerState<APryPlayerState>();
    const auto* B = Other.GetPlayerState<APryPlayerState>();
    return Observer.GetWorld() == Other.GetWorld() && IsValid(State) && IsValid(A) && IsValid(B) &&
        !Observer.IsBot() && !Other.IsBot() && IsAlly(*State, *A, *B);
}

TArray<PryPings::FMarker> PryPings::Active(const APryCharacter& Player)
{
    TArray<FMarker> Result;
    if (Player.ReceivedPings.IsEmpty() || !Player.IsLocallyControlled()) return Result;
    const auto* State = Player.GetWorld()->GetGameState<APryGameState>();
    const auto* Local = Player.GetPlayerState<APryPlayerState>();
    if (!IsValid(State) || !IsValid(Local) || Local->bReturning) return Result;

    const double Now = State->GetServerWorldTimeSeconds();
    for (const FMarker& Marker : Player.ReceivedPings)
    {
        if (Marker.ExpiresAt <= Now) continue;
        const bool bPresentAlly = !Marker.bOwn && State->PlayerArray.ContainsByPredicate([&](const auto& Entry)
        {
            const auto* Author = Cast<APryPlayerState>(Entry.Get());
            return IsValid(Author) && Author->GetPlayerId() == Marker.AuthorId && IsAlly(*State, *Local, *Author);
        });
        if (Marker.bOwn || bPresentAlly) Result.Add(Marker);
    }
    return Result;
}

void APryCharacter::ServerPryPing_Implementation(bool bFromMap, FVector_NetQuantize Request,
                                                    FVector_NetQuantizeNormal Direction)
{
    if (!CanMark(*this) || !IsInMap(Request)) return;
    const auto* State = GetWorld()->GetGameState<APryGameState>();
    if (!IsValid(State)) return;

    const double Now = State->GetServerWorldTimeSeconds();
    if (Now < NextPingAt) return;
    NextPingAt = Now + MinInterval;

    FVector Point;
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
        FHitResult Hit;
        Point = TraceScenery(*this, Request, End, Hit)
            ? Hit.ImpactPoint : ResolveMapPoint(*this, End);
    }
    if (!IsInMap(Point)) return;

    const bool bRemove = LastPingExpiresAt > Now &&
        FVector::DistSquared2D(LastPingPoint, Point) <= FMath::Square(ToggleRadius);
    LastPingPoint = Point;
    LastPingExpiresAt = bRemove ? 0.0 : Now + PryPings::Lifetime;

    const auto* Author = GetPlayerState<APryPlayerState>();
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        const auto* PC = It->Get();
        auto* Recipient = PC ? Cast<APryCharacter>(PC->GetPawn()) : nullptr;
        if (Recipient && (Recipient == this || PryPings::AreAllies(*this, *Recipient)))
            Recipient->ClientPryPing(Author->GetPlayerId(), Author->GetPlayerName(), Point, LastPingExpiresAt);
    }
}

void APryCharacter::ClientPryPing_Implementation(int32 AuthorId, const FString& Author, FVector_NetQuantize Point,
                                                    double ExpiresAt)
{
    const double Now = Clock();
    ReceivedPings.RemoveAll([&](const PryPings::FMarker& Marker)
    {
        return Marker.AuthorId == AuthorId || Marker.ExpiresAt <= Now;
    });

    const auto* Local = GetPlayerState<APryPlayerState>();
    if (ExpiresAt > Now && Local)
        ReceivedPings.Add({Point, Author, AuthorId, ExpiresAt, Local->GetPlayerId() == AuthorId});
}
