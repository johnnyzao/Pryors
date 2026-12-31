#include "CoreMinimal.h"
#include "PryorsProfile.h"
#include "PryorsShops.h"
#include "PryorsHomeStore.h"
struct FDateTime
{
    static FDateTime UtcNow() { return {}; }
    int ToUnixTimestamp() const { return 20000*86400; }
};
#include "PryorsEvolution.h"
#include "PryorsHouseRules.h"
#include "PryorsFpsRules.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsRoles.h"
#include "PryorsTravel.h"
#include <cstdio>
#include "PryorsPlantationRules.h"

using namespace PryorsFieldGrid;
using namespace PryorsProfile;
using namespace PryorsShops;
namespace T=PryorsTrade;
using PryorsCity::FBase;
// Keep the current shop and travel checks isolated from the user's saved profile.
FPryorsProfile& PryorsProfile::Local()
{
    static FPryorsProfile Profile;
    return Profile;
}

bool PryorsProfile::Save() { return false; }
int Failures=0;

void Check(bool Value,const char* Expression,int Line)
{
    if(Value) return;
    ++Failures;
    std::printf("FAIL line %d: %s\n",Line,Expression);
}
#define CHECK(Expression) Check(bool(Expression),#Expression,__LINE__)

FPryorsFieldItem Make(int Id,uint8 Kind,int Cell,int Count=1)
{
    FPryorsFieldItem Item;
    Item.Id=Id; Item.Kind=Kind; Item.Cell=uint8(Cell); Item.Count=Count;
    Item.Rarity=Describe(Kind).Rarity;
    return Item;
}

void CurrentStorageAndRarity()
{
    namespace Home=PryorsHomeStore;
    namespace Evo=PryorsEvolution;
    int First=0,Second=0;
    constexpr int Mags[]={40,18,8,7,45,45,16,50,9,6,65,75,200};
    constexpr double Times[]={2.18,1.78,.45,2.4,2.27,2.2,2.09,2.,1.97,2.02,2.18,2.22,4.25};
    for (int D=0;D<13;++D)
    {
        FBase B;
        B.House=1;
        B.Credits=1000000;
        CHECK(!Evo::Research(B,D,1) && !Evo::Buy(B,D,1));
        CHECK(Evo::Buy(B,D,0) && Evo::Known(B,D)==1);
        CHECK(!Evo::Research(B,D,2) && !Evo::Upgrade(B,0,0,1));
        First+=Evo::ResearchCost(D,1);
        Second+=Evo::ResearchCost(D,2);
        for (int L=1;L<=2;++L)
        {
            auto Poor=B;
            Poor.Credits=Evo::ResearchCost(D,L)-1;
            CHECK(!Evo::Research(Poor,D,L) && Poor.Credits==Evo::ResearchCost(D,L)-1);
            CHECK(Evo::Research(B,D,L) && !Evo::Research(B,D,L));
            CHECK(Evo::Upgrade(B,0,0,L) && !Evo::Upgrade(B,0,0,L));
            CHECK(B.Rooms[0][0].Loaded==PryorsFps::Magazine(D));
        }
        CHECK(B.Credits==1000000-Evo::Price(D,2)-Evo::ResearchCost(D,1)-Evo::ResearchCost(D,2));
        CHECK(PryorsFps::Magazine(D,2)==Mags[D] && PryorsFps::ReloadSeconds(D,2)==Times[D]);
        B.Rooms[0][0].Loaded=Mags[D];
        FBase Copy;
        Copy.House=1;
        CHECK(Home::Read(Home::Write(B),Copy) && Copy.Rooms[0][0].Level==2 && Copy.Rooms[0][0].Loaded==Mags[D]);
        Copy.Rooms[0].Reset();
        FBase Lost;
        Lost.Credits=1000000;
        CHECK(Home::Read(Home::Write(Copy),Lost) && Evo::Known(Lost,D)==3);
        if (D>=11)
        {
            CHECK(!Evo::Buy(Lost,D,0) && Evo::InStock(Lost,D==11 ? 12 : 11));
            --Lost.MythicPurchaseDay[D-11];
        }
        CHECK(Evo::Buy(Lost,D,2) && Lost.Rooms[FBase::Backpack][0].Level==2);
    }
    CHECK(First==333000 && Second==725000);
    CHECK(PryorsFps::ReloadSeconds(12,0)==5. && PryorsFps::ReloadSeconds(12,1)==5.);
    // The reload take plays whole at its own speed. On the Masterwork every contact moves to its place in the gesture.
    for (int D=0;D<13;++D) for (int Empty=0;Empty<2;++Empty)
    {
        PryorsFps::FReloadPiece Piece{};
        const double Made=PryorsFps::ReloadSeconds(D), Fast=PryorsFps::ReloadSeconds(D,2);
        CHECK(Fast<Made && PryorsFps::ReloadPiece(D,Empty,Made,0,Piece) && Piece.Start==0. && Piece.Offset==0.);
        CHECK(!PryorsFps::ReloadPiece(D,Empty,Made,1,Piece));
        double Before=-1.;
        int Count=0;
        for (;PryorsFps::ReloadPiece(D,Empty,Fast,Count,Piece);++Count)
        {
            const double Phase=PryorsFps::ReloadContacts(D,Empty).At[Count];
            const double Heard=Piece.Start+Phase*Made-Piece.Offset;
            CHECK(Piece.Start>Before && Piece.Offset>=0. && Heard>Phase*Fast-1e-9 && Heard<Phase*Fast+1e-9);
            Before=Piece.Start;
        }
        CHECK(Count>=1);
    }
    CHECK(!Evo::Price(-1,0) && !Evo::Price(13,1) && !Evo::Price(1,3));
#include "RarityChecks.inl"
    constexpr uint8 Minimums[]={Uncommon,Legendary,Epic,Legendary,Epic,Epic,Uncommon,Legendary,Legendary,Uncommon,Epic,Mythic,Mythic};
    static_assert(UE_ARRAY_COUNT(Minimums)==WeaponDesigns::Count);
    for(int Design=0;Design<WeaponDesigns::Count;++Design)
    {
        CHECK(LowestRarity(Design)==Minimums[Design]);
        CHECK(ClampRarity(Design,0)==Minimums[Design]);
        CHECK(ClampRarity(Design,Legendary)==Minimums[Design]);
        CHECK(!AllowsRarity(Design,RarityCount));
        for(uint8 Rarity=0;Rarity<=Mythic;++Rarity) CHECK(AllowsRarity(Design,Rarity)==(Rarity==Minimums[Design]));
        if(Minimums[Design]>Uncommon) CHECK(!AllowsRarity(Design,Minimums[Design]-1));
    }

    CHECK(!Valid(T::Duffel1) && T::PackCells(T::Duffel2)==30);
    int Counts[6]={};
    for(int I=0;I<10000;++I) ++Counts[LootRarity(I)];
    CHECK(Counts[1]==7500 && Counts[3]==2450 && Counts[4]==45 && Counts[5]==5);
    CHECK(ClampRarity(1,2)==Legendary && ClampRarity(1,0)==Legendary);
    FBase Base;
    Base.House=1;
    CHECK(Home::Keeps(T::Pills) && !Home::Keeps(Cash));
    FBase Legacy;
    Legacy.House=1;
    auto OldBag=Make(1,T::Duffel1,0);
    Legacy.Rooms[0].Add(OldBag);
    auto OldWeapon=Make(2,WeaponBase+1,2);
    OldWeapon.Rarity=2;
    Legacy.Rooms[0].Add(OldWeapon);
    FBase Migrated;
    Migrated.House=1;
    CHECK(Home::Read(Home::Write(Legacy),Migrated));
    CHECK(Migrated.Rooms[0].Num()==2 && Migrated.Rooms[0][0].Kind==T::Duffel2 && Migrated.Rooms[0][1].Rarity==Legendary);
    FBase Visitor;
    CHECK(!Home::Any(Visitor));
    CHECK(!Home::Arrive(Visitor,Make(0,Cash,0)));
    CHECK(Home::Arrive(Visitor,Make(0,T::Pills,0)));
    CHECK(Home::Any(Visitor) && Visitor.Rooms[FBase::Backpack].Num()==1);
    CHECK(Visitor.Rooms[0].IsEmpty() && Visitor.Rooms[1].IsEmpty());
    for(int Room=0;Room<2;++Room)
        for(int Cell=0;Cell<Capacity;++Cell)
            Base.Rooms[Room].Add(Make(1+Room*Capacity+Cell,T::Pills,Cell,StackLimit(T::Pills)));
    CHECK(Home::Arrive(Base,Make(0,T::MedicKit,0)));
    CHECK(Base.Rooms[FBase::Backpack].Num()==1 && Base.Rooms[FBase::Backpack][0].Kind==T::MedicKit);

    FBase Full;
    Full.House=1;
    for(int Room=0;Room<FBase::RoomCount;++Room)
        for(int Cell=0;Cell<Capacity;++Cell)
            Full.Rooms[Room].Add(Make(1+Room*Capacity+Cell,T::Pills,Cell,StackLimit(T::Pills)));
    const auto Before=Full;
    CHECK(!Home::Arrive(Full,Make(999,T::MedicKit,0)));
    for(int Room=0;Room<FBase::RoomCount;++Room) CHECK(Full.Rooms[Room]==Before.Rooms[Room]);

    FBase RoundTrip;
    RoundTrip.House=1;
    CHECK(Home::Arrive(RoundTrip,Make(0,T::Pills,0,3)));
    CHECK(Home::Arrive(RoundTrip,Make(0,T::Pills,0,4)));
    FBase Decoded;
    Decoded.House=RoundTrip.House;
    CHECK(Home::Read(Home::Write(RoundTrip),Decoded));
    for(int Room=0;Room<FBase::RoomCount;++Room) CHECK(Decoded.Rooms[Room]==RoundTrip.Rooms[Room]);
    int Total=0;
    for(const auto& Room:Decoded.Rooms) Total+=Units(Room,T::Pills);
    CHECK(Total==7);
    for(const FString& Bad : {FString(""), FString("Z00000000000000"), FString("300000000000000")})
    {
        FBase Empty;
        CHECK(!Home::Read(Bad,Empty) && !Home::Any(Empty));
    }
}

// The backpack has the rows of its level. What a larger one left below stays, and closes up when it can.
void BackpackSizes()
{
    constexpr int Sizes[]={18,30,30,36,42,54};
    for(int Pack=0;Pack<=T::Duffel5;++Pack)
    {
        const int Cells=T::PackCells(Pack);
        CHECK(Cells==Sizes[Pack]);
        TArray<FPryorsFieldItem> Items;
        int Id=1;
        while(Insert(Items,Make(Id,T::Plate,0,5),INDEX_NONE,Cells)) ++Id;
        CHECK(Items.Num()==Cells && Used(Items)==Cells);
        CHECK(!CanPlace(Items,Make(99,T::Plate,0),Cells,0,Cells));
        CHECK(!AddUnits(Items,T::Plate,1,false,[&Id]{return ++Id;},Cells));

        FPryorsProfile Profile=Fresh();
        Profile.Credits=1000000;
        if(Pack) Profile.Equipment.Add(Make(500,uint8(Pack),4));
        const FOffer Gun=Catalogue(EShop::Legal)[0];
        CHECK(IsWeapon(Gun.Kind));
        int Bought=0;
        while(Buy(Profile,EShop::Legal,Gun)==EResult::Ok) ++Bought;
        if(Bought!=Cells/2) std::printf("pack %d bought %d of %d\n",Pack,Bought,Cells/2);
        CHECK(Bought==Cells/2);
    }

    // From 54 spaces to 18: nothing is lost, and nothing goes in while it does not fit.
    TArray<FPryorsFieldItem> Items;
    for(int I=0;I<18;++I) CHECK(Insert(Items,Make(1+I,T::Plate,0,5),36+I,PackLimit));
    CHECK(Repack(Items,18) && Items.Num()==18 && Used(Items)==18);
    for(const auto& Item:Items) CHECK(Item.Cell<18);
    Items.Add(Make(90,T::Plate,53,5));
    const auto Before=Items;
    CHECK(!Repack(Items,18) && Items==Before);
    CHECK(!CanPlace(Items,Make(91,T::Plate,0),18,0,18) && CanPlace(Items,Make(91,T::Plate,0),18,0,24));
    // A stray object below does not stop two others from trading places.
    CHECK(CanSwap(Items,18,Items,18,Items[0],Items[1].Cell) && !CanSwap(Items,18,Items,18,Items[0],53));

    // Gaps of one space take a weapon of two only after the rest moves.
    TArray<FPryorsFieldItem> Loose;
    for(int I=0;I<9;++I) CHECK(Insert(Loose,Make(1+I,T::Plate,0,5),I/3*6+I%3*2,18));
    for(int I=0;I<4;++I) CHECK(Insert(Loose,Make(20+I,WeaponBase,0),24+I*6,PackLimit));
    CHECK(FirstFit(Loose,Make(40,WeaponBase,0),0,18)==INDEX_NONE);
    CHECK(Repack(Loose,18) && Loose.Num()==13 && Used(Loose)==17);

    // Stacks grew, a purchase did not.
    CHECK(StackLimit(AmmoBase+RifleAmmo)==360 && BoxUnits(AmmoBase+RifleAmmo)==120);
    CHECK(StackLimit(AmmoBase+SMGAmmo)==360 && BoxUnits(AmmoBase+SMGAmmo)==144);
    CHECK(StackLimit(AmmoBase+ShotgunShells)==60 && BoxUnits(AmmoBase+ShotgunShells)==24);
    CHECK(StackLimit(AmmoBase+PistolAmmo)==60 && StackLimit(AmmoBase+SniperAmmo)==15 && StackLimit(100)==20);
}

void NoSpacePurchase()
{
    FPryorsProfile Profile=Fresh();
    constexpr auto Shop=EShop::BlackMarket;
    const FOffer Offer{UtilityBase,Describe(UtilityBase).Rarity,1,1500};
    CHECK(Price(Shop,Offer.Kind,Offer.Rarity)==1500);
    CHECK(Price(EShop::Legal,Offer.Kind,Offer.Rarity)==0);
    CHECK(Price(EShop::Legal,T::MedicKit,Uncommon)==350 && Price(Shop,T::MedicKit,Uncommon)==245);
    for(auto Market:{EShop::Legal,Shop})
    {
        const auto Offers=Catalogue(Market);
        CHECK(!Offers.IsEmpty());
        for(const auto& Row:Offers)
        {
            CHECK(Row.Price>0 && Price(Market,Row.Kind,Row.Rarity)==Row.Price);
            CHECK(Row.Units==(IsAmmo(Row.Kind) ? BoxUnits(Row.Kind) : 1));
        }
    }
    CHECK(Buy(Profile,Shop,Offer,true)==EResult::NotSold);
    Profile.bHouse=true;
    CHECK(Buy(Profile,Shop,{Offer.Kind,Offer.Rarity,1,1},true)==EResult::NotSold);
    CHECK(Profile.Credits==10000 && Profile.Stash.IsEmpty());
    auto Mixed=Profile;
    Mixed.Credits=500;
    Mixed.Pack.Add(Make(801,Cash,0,800));
    Mixed.Pouch.Add(Make(802,Cash,0,400));
    CHECK(Buy(Mixed,Shop,Offer,true)==EResult::Ok);
    CHECK(Units(Mixed.Pack,Cash)==0 && Units(Mixed.Pouch,Cash)==0 && Mixed.Credits==200);
    Profile.Credits=1499;
    CHECK(Buy(Profile,Shop,Offer,true)==EResult::NoCredits);
    CHECK(Profile.Credits==1499 && Profile.Stash.IsEmpty());
    Profile.Credits=10000;
    for(int Cell=0;Cell<2*Capacity;++Cell)
        Profile.Stash.Add(Make(Cell+2,T::Pills,Cell,StackLimit(T::Pills)));
    Profile.Stash.RemoveAt(Capacity);
    CHECK(Buy(Profile,Shop,Offer,true)==EResult::Ok);
    CHECK(Profile.Credits==8500 && Profile.Stash.back().Cell==Capacity);
    CHECK(Profile.Stash.back().Kind==UtilityBase);
    Profile.Stash.back()=Make(100,T::Pills,Capacity,StackLimit(T::Pills));
    const auto Stash=Profile.Stash;
    const auto Pack=Profile.Pack;
    CHECK(Buy(Profile,Shop,Offer,true)==EResult::NoSpace);
    CHECK(Profile.Credits==8500 && Profile.Stash==Stash && Profile.Pack==Pack);
}

void ProfileAndTravel()
{
    using namespace PryorsTravel;
    auto& Profile=Local();
    Profile=Fresh();
    CHECK(Profile.Credits==10000 && !Profile.bHouse && !Profile.bArrivalSeen && !Profile.bInBay);
    CHECK(!Profile.Reputation && !Profile.DutySeconds);
    CHECK(Profile.Pack.IsEmpty() && Profile.Stash.IsEmpty() && Profile.Pouch.IsEmpty());
    CHECK(Profile.Equipment.Num()==1 && Profile.Equipment[0].Kind==PouchBase &&
          Profile.Equipment[0].Cell==PouchMount && Profile.Equipment[0].Id>0);
    FString Reason;
    CHECK(Start()==EPlace::Lobby && Allowed(EPlace::Lobby) && Allowed(EPlace::Bay));
    CHECK(!Allowed(EPlace::House,&Reason) && !Reason.IsEmpty());
    Profile.bHouse=true;
    CHECK(Start()==EPlace::House && Allowed(EPlace::House));
    auto Now=Profile;
    Now.Credits+=450;
    CHECK(Settle(Profile,Now,EEnd::Failure).Credits==10000);
    CHECK(Settle(Profile,Now,EEnd::Dock).Credits==10450);
}

void RolesAndInventory()
{
    using namespace PryorsRoles;
#ifdef ORIGINAL_POLICE
    for(int N=1;N<=24;++N) CHECK(PoliceSlots(N)==N);
    CHECK(ArrestReward(0)==450 && ArrestReward(950)==450 && SalaryPay==5000);
#else
    for(int N=1;N<=24;++N) CHECK(PoliceSlots(N)==std::max(1,N/4));
    CHECK(ArrestReward(0)==0 && ArrestReward(950)==190 && SalaryPay==10000);
#endif
    CHECK(MaskSeconds==2 && HarmPenalty==5 && KillPenalty==25 && HarmCooldown==60);
    CHECK(SalarySeconds==1800 && IdleSeconds==300 && PryorsTravel::HousePrice==100000);
    for(uint8 K=0;K<PouchBase+PouchCount;++K)
    {
        const bool Supply=K==T::Pills || K==T::Plate || K==T::MedicKit || K==T::RepairKit ||
                          K==T::Cocaine || K==T::Syringe;
        CHECK(FitsPouch(K)==(IsAmmo(K) || Supply || K==Cash));
    }
    for(int Grade=0;Grade<3;++Grade)
    {
        const int Spaces=PouchSpaces(uint8(PouchBase+Grade));
        CHECK(Spaces==2+2*Grade);
        for(uint8 Kind:{uint8(T::MedicKit),uint8(T::RepairKit),uint8(T::Syringe)})
        {
            CHECK(PouchSize(Kind)==2);
            TArray<FPryorsFieldItem> Items;
            for(int I=0;I<Spaces;I+=2)
            {
                auto Item=Make(3+I,Kind,I,StackLimit(Kind));
                CHECK(CanPouch(Items,Spaces,Item,I+1));
                Items.Add(Item);
                CHECK(!CanPouch(Items,Spaces,Make(50,T::Plate,I+1),I+1));
            }
            CHECK(FitsPouchLimits(Items,Spaces) && !FitsPouchLimits(Items,Spaces-2));
        }
    }
    CHECK(!CanPouch({},6,Make(1,T::Pills,0,0),0));
    TArray<FPryorsFieldItem> Split={Make(1,T::Pills,0),Make(2,T::Plate,2)};
    CHECK(PlaceInPouch(Split,4,Make(3,T::Syringe,0),INDEX_NONE));
    CHECK(Split.Num()==3 && Split[2].Cell==0 && Split[0].Cell==2 && Split[1].Cell==3);
    CHECK(!FitsPouchLimits({Make(1,Cash,0),Make(2,Cash,1),Make(3,Cash,2)},6));
    constexpr int Calibres[]={RifleAmmo,PistolAmmo,ShotgunShells,SniperAmmo,RifleAmmo,
                              SMGAmmo,ShotgunShells,SMGAmmo,PistolAmmo};
    static_assert(UE_ARRAY_COUNT(Calibres)==WeaponDesigns::StandardCount);
    for(int I=0;I<WeaponDesigns::StandardCount;++I)
    {
        CHECK(AmmoOf(I)==AmmoBase+Calibres[I]);
        int Size=PryorsFps::Magazine(I);
        CHECK(PryorsFps::ReloadAmount(Size,Size,9)==0);
        CHECK(PryorsFps::ReloadAmount(Size-1,Size,9)==1);
        CHECK(PryorsFps::ReloadAmount(0,Size,0)==0);
        CHECK(PryorsFps::ReloadAmount(0,Size,Size+1)==Size);
        CHECK(PryorsFps::ReloadAmount(0,Size,1)==1);
    }
}

void Banknotes()
{
    using namespace PryorsHouseRules;
    for (int Plot : RentalPlots)
    {
        FBase Base;
        Base.Credits=25000;
        Base.PackNotes=75000;
        Base.Pouch=25000;
        Base.Safe=50000;
        CHECK(Base.HomeLimit()==150000 && !Base.PayNotes(125001));
        CHECK(Rent(Base,Plot) && Base.RentalPlot==Plot && !Base.PackNotes && !Base.Pouch && Base.Credits==5000);
        CHECK(!Rent(Base,Plot) && Base.Safe==50000);
        for (int Phase=1;Phase<Phases;++Phase)
        {
            Base.PackNotes=Cost[Phase]-10000;
            Base.Credits=15000;
            CHECK(Apply(Base,EMove::Buy,Phase) && !Base.PackNotes && Base.Credits==5000 && Base.Safe==50000);
        }
        CHECK(Base.House==5 && PryorsEvolution::Buy(Base,0,0) && Base.Credits==500);
    }
    FBase Rich;
    Rich.Credits=T::Limit;
    Rich.PackNotes=T::MostPackCells*CashStack;
    Rich.Pouch=FBase::PouchMost;
    CHECK(Rich.AvailableNotes()==2001400000 && Rich.PayNotes(1400000) && Rich.Credits==T::Limit);
}

int main()
{
    Banknotes();
    ProfileAndTravel();
    RolesAndInventory();
    CurrentStorageAndRarity();
    BackpackSizes();
    NoSpacePurchase();
    std::printf("Current live rules: %s (%d failures)\n",Failures ? "FAIL" : "PASS",Failures);
    return Failures!=0;
}
