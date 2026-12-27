#pragma once

class AActor;

namespace PryorsJewellerAccess
{
    // The shared TestZone entrance owns the physical key, lock and replication.
    void Build(AActor* Owner);
}
