#include "PryorsHomeStore.h"

#include "PryorsFpsRules.h"

using PryorsCity::FBase;
using namespace PryorsFieldGrid;

namespace
{
    // Room, kind, cell, rarity, count, rounds plus one, protection and uses of the drill, in hexadecimal.
    constexpr int32 Digits[]={1,2,2,1,4,2,2,1}, Fields=UE_ARRAY_COUNT(Digits), ItemText=15;

    int32 NextStored(const FBase& Base)
    {
        int32 Last=0;
        for (const auto& Room : Base.Rooms) for (const auto& Item : Room) Last=FMath::Max(Last,Item.Id);
        return Last+1;
    }

    // The backpack kept at home takes at least 30 spaces of what arrives, so nobody is held in the city with a small one.
    int32 Holds(const FBase& Base,int32 Room) { return Room==FBase::Backpack ? FMath::Max(Capacity,PryorsTrade::PackCells(Base.Pack)) : Capacity; }

    // Open stacks first, then the first free place of the rooms from First to Last.
    bool Put(FBase& Base,FPryorsFieldItem Item,int32 First,int32 Last)
    {
        auto Next=Base;
        for (int32 Room=First;Room<=Last;++Room)
            for (int32 Stack;Item.Count>0 && (Stack=FindStack(Next.Rooms[Room],Item))!=INDEX_NONE;)
            {
                const int32 Added=FMath::Min(Item.Count,StackLimit(Item.Kind)-Next.Rooms[Room][Stack].Count);
                Next.Rooms[Room][Stack].Count+=Added;
                Item.Count-=Added;
            }
        for (int32 Room=First;Room<=Last && Item.Count>0;++Room)
            if (Insert(Next.Rooms[Room],Item,INDEX_NONE,Holds(Next,Room))) Item.Count=0;
        if (Item.Count>0) return false;
        Base=MoveTemp(Next);
        return true;
    }
}

bool PryorsHomeStore::Keeps(uint8 Kind)
{
    if (IsTrialWeapon(Kind)) return false;
    // The small pouch comes free with every visit.
    return IsWeapon(Kind) || IsAmmo(Kind) || IsUtility(Kind) || PryorsTrade::Valid(Kind) || Kind==100 || Kind==101 || Kind==106 || IsHackTool(Kind) || IsGateItem(Kind) ||
        (IsPouch(Kind) && Kind!=PouchBase);
}

bool PryorsHomeStore::StoreCargo(FBase& Base,FPryorsFieldItem Item)
{
    if (!IsValuable(Item.Kind) || Item.Count<1 || Item.Count>StackLimit(Item.Kind)) return false;
    Item.Id=NextStored(Base);
    Item.bPersonal=false;
    Item.Rarity=Describe(Item.Kind).Rarity;
    return Put(Base,Item,FBase::Backpack,FBase::Backpack);
}

bool PryorsHomeStore::Any(const FBase& Base)
{
    for (const auto& Room : Base.Rooms) if (!Room.IsEmpty()) return true;
    return false;
}

bool PryorsHomeStore::Arrive(FBase& Base,FPryorsFieldItem Item)
{
    if (!Keeps(Item.Kind) || Item.Count<1 || Item.Count>StackLimit(Item.Kind)) return false;
    Item.Id=NextStored(Base);
    Item.bPersonal=false;
    return Put(Base,Item,Base.House ? 0 : FBase::Backpack,FBase::Backpack);
}

FString PryorsHomeStore::Write(const FBase& Base)
{
    FString Text;
    for (int32 Room=0;Room<FBase::RoomCount;++Room)
        for (const auto& Item : Base.Rooms[Room])
            Text+=FString::Printf(TEXT("%01X%02X%02X%01X%04X%02X%02X%01X"),Room,Item.Kind,Item.Cell,Item.Rarity,Item.Count,
                FMath::Clamp(Item.Loaded+1,0,255),FMath::Clamp(Item.StoredArmor,0,255),FMath::Min<int32>(Item.DrillUses,15));
    return Text;
}

bool PryorsHomeStore::Read(const FString& Text,FBase& Base)
{
    if (Text.IsEmpty() || Text.Len()%ItemText || Text.Len()>((FBase::RoomCount-1)*Capacity+PackLimit)*ItemText) return false;
    for (const TCHAR C : Text) if (!(C>='0' && C<='9') && !(C>='A' && C<='F')) return false;
    int32 LastRoom=0;
    for (int32 At=0,Id=1;At<Text.Len();++Id)
    {
        int32 Values[Fields];
        for (int32 I=0;I<Fields;At+=Digits[I++]) Values[I]=FParse::HexNumber(*Text.Mid(At,Digits[I]));
        if (Values[0]<LastRoom || Values[0]>=FBase::RoomCount || (Values[0]<FBase::Backpack && !Base.House) || Values[4]<1) return false;
        LastRoom=Values[0];
        // An object that left the game disappears alone. The rest of the profile stays readable.
        if (!Keeps(uint8(Values[1])) && !(Values[0]==FBase::Backpack && IsValuable(uint8(Values[1])))) continue;
        FPryorsFieldItem Item{Id,uint8(Values[1]),uint8(Values[2]),false};
        Item.Rarity=uint8(Values[3]);
        Item.Count=FMath::Min(Values[4],StackLimit(Item.Kind));
        Item.Loaded=Values[5]-1;
        Item.StoredArmor=Values[6];
        Item.DrillUses=uint8(Values[7]);
        if (IsWeapon(Item.Kind))
        {
            Item.Rarity=ClampRarity(Item.Kind-WeaponBase,Item.Rarity);
            Item.Loaded=FMath::Min(Item.Loaded,PryorsFps::Magazine(Item.Kind-WeaponBase));
        }
        if (!Insert(Base.Rooms[Values[0]],Item,Item.Cell,Values[0]==FBase::Backpack ? PackLimit : Capacity)) return false;
    }
    return true;
}
