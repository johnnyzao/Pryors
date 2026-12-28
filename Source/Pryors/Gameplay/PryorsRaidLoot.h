#pragma once

#include "PryorsCity.h"
#include "Plantation/PryorsPlantationRules.h"
#include "PryorsNeighbourhoodPlan.h"

// What lies in a test plot and what a raider carries away: the backpack worn and a car boot of 30 spaces.
// Only what fits goes (approved by the player on 2026-12-24). No world and no money of the profile in here.
namespace PryorsRaidLoot
{
    using FItems=TArray<FPryorsFieldItem>;
    using namespace PryorsFieldGrid;

    // Study times for the whole house and the whole plantation, by phase, shared by everything there is to take.
    inline constexpr float HouseSeconds[]={40,60,90}, PlantSeconds[]={30,40,50}, CarHold=3, KeyHold=1;
    // A ready plant gives ten leaves by hand, and five leaves make one bag.
    inline constexpr int32 BagsPerPlant=PryorsPlantation::Rules.Crops[0].ManualYield/PryorsPlantation::Rules.LeavesPerBag;

    inline FPryorsFieldItem Make(uint8 Kind,int32 Count=1,uint8 Rarity=0)
    {
        FPryorsFieldItem Item;
        Item.Kind=Kind;
        Item.Count=Count;
        Item.Rarity=IsWeapon(Kind) ? ClampRarity(Kind-WeaponBase,Rarity) : 0;
        return Item;
    }
    // Only decides what is picked up first. Weapons have no price in the game, so a better one counts for more.
    inline double Worth(const FPryorsFieldItem& Item)
    {
        const auto Look=Describe(Item.Kind);
        const double Value=IsWeapon(Item.Kind) ? 4000.*(1+Item.Rarity) : Item.Kind==PryorsTrade::Cocaine ? PryorsPlantation::Rules.BagPrice : FMath::Max(20,Look.Value);
        return Value*Item.Count/(Look.Width*Look.Height);
    }
    // Open stacks first, then a free place. All of it or nothing.
    inline bool Put(FItems& To,FPryorsFieldItem Item,int32 Cells=Capacity)
    {
        FItems Next=To;
        for (int32 Stack;Item.Count>0 && (Stack=FindStack(Next,Item))!=INDEX_NONE;)
        {
            const int32 Added=FMath::Min(Item.Count,StackLimit(Item.Kind)-Next[Stack].Count);
            if (Added<=0) break;
            Next[Stack].Count+=Added;
            Item.Count-=Added;
        }
        if (Item.Count>0)
        {
            Item.Id=1;
            for (const auto& Each : Next) Item.Id=FMath::Max(Item.Id,Each.Id+1);
            if (!Insert(Next,Item,INDEX_NONE,Cells)) return false;
        }
        To=MoveTemp(Next);
        return true;
    }
    // The best thing for its size that still fits, or none. The tools of the raider stay on the raider.
    inline int32 Best(const FItems& From,const FItems& To,bool bKeepTools=false,int32 Cells=Capacity)
    {
        int32 Found=INDEX_NONE;
        for (int32 I=0;I<From.Num();++I)
        {
            if (bKeepTools && IsHackTool(From[I].Kind)) continue;
            if (Found!=INDEX_NONE && Worth(From[I])<=Worth(From[Found])) continue;
            FItems Try=To;
            if (Put(Try,From[I],Cells)) Found=I;
        }
        return Found;
    }
    inline bool Move(FItems& From,FItems& To,bool bKeepTools=false,uint8* MovedKind=nullptr,int32 Cells=Capacity)
    {
        const int32 Found=Best(From,To,bKeepTools,Cells);
        if (Found==INDEX_NONE || !Put(To,From[Found],Cells)) return false;
        if (MovedKind) *MovedKind=From[Found].Kind;
        From.RemoveAt(Found);
        return true;
    }
    inline int32 Money(const FItems& Items) { return Units(Items,Cash); }
    inline int32 Objects(const FItems& Items) { int32 Total=0; for (const auto& Each : Items) Total+=Each.Kind!=Cash && !IsHackTool(Each.Kind); return Total; }

    // Metres of the plot, except the shelf of the plantation, which has its place in the basement.
    struct FPlace { FVector At=FVector::ZeroVector; float Step=1; bool bBelow=false; FItems Items; };

    struct FHaul
    {
        TArray<FPlace> Places;
        PryorsPlantation::State Plantation;
        FItems Pack,Boot;
        // Spaces of the backpack worn, set after Begin.
        int32 PackCells=Capacity;
        float PlantStep=1;

        void Begin(int32 Kind,const PryorsNeighbourhoodPlan::FHome* Layout=nullptr)
        {
            using namespace PryorsTrade;
            *this=FHaul();
            // On loan, and in the backpack like any other tool.
            Put(Pack,Make(Terminal));
            const auto Gun=[](int32 Design,uint8 Rarity) { return Make(uint8(WeaponBase+Design),1,Rarity); };
            const auto Ammo=[](EAmmo Which) { return Make(AmmoBase+Which,BoxUnits(AmmoBase+Which)); };
            const auto Place=[&](double X,double Y,FItems Items) { Places.Add({FVector(X,Y,1),1,false,MoveTemp(Items)}); };
            // Lockers of the storage room, workbench, tool chest of the garage and shelves of the supplies room.
            if (Kind==0)
            {
                Place(-24.1,-23.2,{Make(Cash,25000),Gun(5,Rare),Ammo(SMGAmmo),Make(MedicKit,3),Make(Plate,5)});
                Place(-12.6,-23.1,{Gun(1,Uncommon),Ammo(PistolAmmo),Make(100,5)});
            }
            else if (Kind==1)
            {
                Place(-24.1,-23.2,{Make(Cash,25000),Make(Cash,25000),Make(Cash,20000),Gun(0,Epic),Ammo(RifleAmmo),Ammo(RifleAmmo),Make(Lookout)});
                Place(-12.6,-23.1,{Gun(7,Rare),Ammo(SMGAmmo),Make(100,5),Make(Syringe)});
                Place(20.6,10.05,{Make(RepairKit,3),Make(Duffel2),Make(101)});
            }
            else
            {
                Place(-24.1,-23.2,{Make(Cash,25000),Make(Cash,25000),Make(Cash,25000),Make(Cash,25000),Make(Cash,25000),Make(Cash,5000),Gun(3,Covert),Ammo(SniperAmmo),Make(Harbor),Make(Shift)});
                Place(-12.6,-23.1,{Gun(4,Epic),Gun(0,Legendary),Ammo(RifleAmmo),Ammo(RifleAmmo),Gun(8,Rare)});
                Place(20.6,10.05,{Make(RepairKit,3),Make(Duffel3),Make(Duffel2),Make(106)});
                Place(-37.2,3.6,{Make(Cocaine,10),Make(Cocaine,10),Make(Pills,6)});
            }
            const auto& HomePlan=Layout ? *Layout : PryorsNeighbourhoodPlan::Home[Kind];
            if (HomePlan.Data)
            {
                for (const auto& Piece : HomePlan.Set[0])
                {
                    if (Piece.Model==PryorsNeighbourhoodPlan::Locker) Places[0].At=FVector(Piece.X,Piece.Y,Piece.Up+1);
                    if (Piece.Model==PryorsNeighbourhoodPlan::Desk) Places[1].At=FVector(Piece.X,Piece.Y,Piece.Up+.85);
                }
                if (Places.Num()>2)
                    Places[2].At=HomePlan.Workshop.X1>HomePlan.Workshop.X0
                        ? FVector(HomePlan.Workshop.X0+1,HomePlan.Workshop.Y0+2,1)
                        : FVector(HomePlan.Container.X1-.5,HomePlan.Container.Y1-1,1);
                if (Places.Num()>3) Places[3].At=FVector(HomePlan.Container.X0+.5,HomePlan.Container.Y1-1,1);
            }
            int32 All=0;
            for (const auto& Each : Places) All+=Each.Items.Num();
            for (auto& Each : Places) Each.Step=HouseSeconds[Kind]/All;
            // One more table of plants in each phase, all of them ready, and bags already on the shelf.
            Plantation.Now=100000;
            Plantation.Upgrades[0]=Kind;
            for (int32 I=1;I<=4;++I) Plantation.Upgrades[I]=Kind>0;
            Plantation.Upgrades[5]=Kind>1;
            for (int32 I=0;I<PryorsPlantation::PotCount(Plantation);++I) Plantation.Pots[I]={1,Plantation.Now,false};
            FPlace Shelf;
            Shelf.bBelow=true;
            for (int32 I=0;I<=Kind;++I) Shelf.Items.Add(Make(Cocaine,10));
            PlantStep=PlantSeconds[Kind]/(PryorsPlantation::PotCount(Plantation)+Shelf.Items.Num());
            Shelf.Step=PlantStep;
            Places.Add(MoveTemp(Shelf));
            Count();
        }
        // The bags drawn on the shelf are the ones still there.
        void Count() { Plantation.Bags=0; for (const auto& Each : Places) if (Each.bBelow) for (const auto& Item : Each.Items) Plantation.Bags+=Item.Count; }
        bool Ripe(int32 Pot) const { return Pot<PryorsPlantation::PotCount(Plantation) && Plantation.Pots[Pot].Ready && Plantation.Pots[Pot].Ready<=Plantation.Now; }
        bool Grab(int32 Place,uint8* MovedKind=nullptr) { const bool bDone=Move(Places[Place].Items,Pack,false,MovedKind,PackCells); Count(); return bDone; }
        bool Harvest(int32 Pot)
        {
            if (!Ripe(Pot) || !Put(Pack,Make(PryorsTrade::Cocaine,BagsPerPlant),PackCells)) return false;
            ++Plantation.Pots[Pot].Harvests;
            Plantation.Pots[Pot].Ready=Plantation.Now+PryorsPlantation::GrowthSeconds(Plantation);
            return true;
        }
        bool CanHarvest() const { FItems Try=Pack; return Put(Try,Make(PryorsTrade::Cocaine,BagsPerPlant),PackCells); }
        bool Has(uint8 Tool) const { return Units(Pack,Tool)>0; }
        // Something besides the tools.
        bool Carries() const { return Pack.ContainsByPredicate([](const FPryorsFieldItem& Each) { return !IsHackTool(Each.Kind); }); }
        bool Load() { bool bAny=false; while (Move(Pack,Boot,true)) bAny=true; return bAny; }
        // Objects and stacks nobody took, with the plants still ready.
        int32 Behind() const
        {
            int32 Total=0;
            for (const auto& Each : Places) Total+=Each.Items.Num();
            for (int32 I=0;I<PryorsPlantation::PotCount(Plantation);++I) Total+=Ripe(I);
            return Total;
        }
    };
}
