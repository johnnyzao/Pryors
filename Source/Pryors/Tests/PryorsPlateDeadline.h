#pragma once

#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsTradeRules.h"
#include "PryorsCadence.h"

// Single remote subject in Tests/plate_recovery_network.py. Each case is armed once.
namespace PryorsPlateDeadline
{
    inline TWeakObjectPtr<APryorsCharacter> Subject;
    inline bool Before = false;
    inline TWeakObjectPtr<APryorsCharacter> Shooter;
    inline int32 RoundIndex = 0;
    inline double Lead = 0., Due = 0., End = 0.;

    inline void Arm(APryorsCharacter& Player, int32 Initial, bool HitFirst)
    {
        Shooter.Reset();
        Player.Armor = Initial;
        Player.ForceNetUpdate();
        Before = HitFirst;
        Subject = &Player;
    }

    inline void ArmBurst(APryorsCharacter& Player, APryorsCharacter& Source, double LeadSeconds)
    {
        Player.HP=100;
        Player.ForceNetUpdate();
        Source.SetActorLocation(Player.GetActorLocation()-Player.GetActorForwardVector()*400.,
            false,nullptr,ETeleportType::TeleportPhysics);
        Source.PrimaryDesign=5; // MX7
        Source.bCompact=false;
        Shooter=&Source;
        Lead=LeadSeconds;
        RoundIndex=0;
    }

    inline bool Ready(const APryorsPlayerController& User, double Now)
    {
        if (Shooter.IsValid() && RoundIndex>0) return Now>=Due;
        return User.Applying==PryorsTrade::Plate && Now>=User.ApplyEnd-(Shooter.IsValid() ? Lead : 0.);
    }

    // Use the firearm hit path with a deterministic torso contact, not a utility hit.
    inline void BurstTick(APryorsPlayerController& User, APryorsCharacter& Player, double Now)
    {
        if (!RoundIndex)
        {
            End=User.ApplyEnd;
            Due=Now;
        }
        const auto Fire=[&Player]()
        {
            const FVector Contact=Player.GetActorLocation()+FVector(0,0,20);
            Shooter->HitRunner(&Player,MakeArrayView(&Contact,1),0,0.,0);
        };
        const int32 Initial=Player.Armor;
        if (Before) Fire();
        const int32 Input=Player.Armor;
        User.TradeTick(&Player);
        const int32 Output=Player.Armor;
        if (!Before) Fire();
        ++RoundIndex;
        UE_LOG(LogTemp,Display,TEXT("PLATE_BURST vest=%d shot=%d design=%d initial=%d input=%d output=%d final=%d hp=%d stock=%d applying=%d now=%.6f end=%.6f"),
            int32(Player.PlateVest),RoundIndex,Shooter->DesignIndex(),Initial,Input,Output,int32(Player.Armor),int32(Player.HP),
            int32(PryorsTrade::Amount(User.Wallet.Carry,PryorsTrade::Plate)),int32(User.Applying),Now,End);
        Due=PryorsFps::NextRepeat(Now,Due,PryorsFps::MX7Interval);
        if (RoundIndex==3)
        {
            Subject.Reset();
            Shooter.Reset();
        }
    }

    inline void Tick(APryorsPlayerController& User, APryorsCharacter& Player, double Now)
    {
        if (Shooter.IsValid())
        {
            BurstTick(User,Player,Now);
            return;
        }
        Subject.Reset();
        const auto Stock = [&User]() { return int32(PryorsTrade::Amount(User.Wallet.Carry, PryorsTrade::Plate)); };
        const auto Hit = [&Player]() { Player.UtilityDamage(10, nullptr, Player.GetActorLocation()+FVector(100,0,0)); };
        const int32 Initial = Player.Armor, Count = Stock();
        const double Deadline = User.ApplyEnd;
        if (Before) Hit();
        const int32 Input = Player.Armor;
        User.TradeTick(&Player);
        const int32 Output = Player.Armor;
        if (!Before) Hit();
        UE_LOG(LogTemp, Display, TEXT("PLATE_DEADLINE vest=%d before=%d initial=%d input=%d output=%d final=%d stock=%d left=%d applying=%d now=%.6f end=%.6f"),
            int32(Player.PlateVest), int32(Before), Initial, Input, Output, int32(Player.Armor),
            Count, Stock(), int32(User.Applying), Now, Deadline);
    }
}
