#include "CoreMinimal.h"
#include "PryorsProfile.h"
#include "PryorsShops.h"
#include "PryorsHomeStore.h"
#include "PryorsFpsRules.h"
#include "PryorsShipyard.h"
#include "PryorsRoles.h"
#include "PryorsTravel.h"
#include <cstdio>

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
    constexpr uint8 Minimums[]={Epic,Common,Common,Covert,Epic,Common,Common,Common,Common};
    static_assert(UE_ARRAY_COUNT(Minimums)==Shipyard::Count);
    for(int Design=0;Design<Shipyard::Count;++Design)
    {
        CHECK(LowestRarity(Design)==Minimums[Design]);
        CHECK(ClampRarity(Design,0)==Minimums[Design]);
        CHECK(ClampRarity(Design,Legendary)==Legendary);
        CHECK(!AllowsRarity(Design,RarityCount));
        for(uint8 Rarity=Minimums[Design];Rarity<=Legendary;++Rarity) CHECK(AllowsRarity(Design,Rarity));
        if(Minimums[Design]>Common) CHECK(!AllowsRarity(Design,Minimums[Design]-1));
    }

    FBase Base;
    Base.House=1;
    CHECK(Home::Keeps(T::Pills) && !Home::Keeps(Cash));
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

void NoSpacePurchase()
{
    FPryorsProfile Profile=Fresh();
    constexpr auto Shop=EShop::BlackMarket;
    const FOffer Offer{UtilityBase,Describe(UtilityBase).Rarity,1,1500};
    CHECK(Price(Shop,Offer.Kind,Offer.Rarity)==1500);
    CHECK(Price(EShop::Legal,Offer.Kind,Offer.Rarity)==0);
    CHECK(Price(EShop::Legal,T::MedicKit,Rare)==350 && Price(Shop,T::MedicKit,Rare)==245);
    for(auto Market:{EShop::Legal,Shop})
    {
        const auto Offers=Catalogue(Market);
        CHECK(!Offers.IsEmpty());
        for(const auto& Row:Offers)
        {
            CHECK(Row.Price>0 && Price(Market,Row.Kind,Row.Rarity)==Row.Price);
            CHECK(Row.Units==(IsAmmo(Row.Kind) ? StackLimit(Row.Kind) : 1));
        }
    }
    CHECK(Buy(Profile,Shop,Offer,true)==EResult::NotSold);
    Profile.bHouse=true;
    CHECK(Buy(Profile,Shop,{Offer.Kind,Offer.Rarity,1,1},true)==EResult::NotSold);
    CHECK(Profile.Credits==10000 && Profile.Stash.IsEmpty());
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
    CHECK(Profile.Equipment.Num()==1 && Profile.Equipment[0].Kind==PouchBase+1 &&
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
    static_assert(UE_ARRAY_COUNT(Calibres)==Shipyard::Count);
    for(int I=0;I<Shipyard::Count;++I)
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

int main()
{
    ProfileAndTravel();
    RolesAndInventory();
    CurrentStorageAndRarity();
    NoSpacePurchase();
    std::printf("Current live rules: %s (%d failures)\n",Failures ? "FAIL" : "PASS",Failures);
    return Failures!=0;
}
