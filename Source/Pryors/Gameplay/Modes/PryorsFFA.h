#pragma once

// Server-owned, one per player and match. Only remember catalogue choices,
// never a copy of the player's spent inventory, wallet or vehicle actor.
namespace PryorsFFA
{
    enum class EPhase { Shop, Arena, Dead };
    struct FSelection
    {
        int Kit = -1;
        int Car = -1; // On foot
    };

    class FLife
    {
    public:
        EPhase Phase() const { return State; }
        FSelection Last() const { return Previous; }
        bool CanFight() const { return State == EPhase::Arena; }
        bool CanTakeDamage(double Now) const { return CanFight() && Now >= ProtectedUntil; }
        void Fired() { ProtectedUntil = 0; }

        // Check the physical counter and garage access on the server before calling.
        bool Select(FSelection Choice, int KitCount, bool CarAvailable)
        {
            const bool bKitValid = Choice.Kit >= 0 && (Choice.Kit < KitCount || Choice.Kit >= 1000);
            if (State != EPhase::Shop || !bKitValid ||
                Choice.Car < -1 || (Choice.Car != -1 && !CarAvailable)) return false;
            Pending = Choice;
            return true;
        }

        bool Died(double Now)
        {
            if (!CanFight()) return false;
            State = EPhase::Dead;
            ReturnAt = Now + 3.0;
            Pending = {};
            return true;
        }

        bool VisitShop(double Now)
        {
            if (State != EPhase::Dead || Now < ReturnAt) return false;
            State = EPhase::Shop;
            return true;
        }

        // Repeat uses the last successful kit on foot. A car requires the garage.
        // The caller must validate the spawn and issue fresh supplies atomically.
        template<class TDeploy>
        bool Deploy(double Now, TDeploy TryDeploy)
        {
            if (CanFight() || (State == EPhase::Dead && Now < ReturnAt)) return false;
            const FSelection Choice = State == EPhase::Dead ? FSelection{Previous.Kit, -1} : Pending;
            if (Choice.Kit < 0 || !TryDeploy(Choice)) return false;
            Previous = Choice;
            State = EPhase::Arena;
            ProtectedUntil = Now + 3.0;
            return true;
        }

    private:
        EPhase State = EPhase::Shop;
        FSelection Pending, Previous;
        double ProtectedUntil = 0, ReturnAt = 0;
    };
}
