#include "PryorsHomeStore.h"

#include "PryorsFpsRules.h"
#include "PryorsPortoItems.h"

using PryorsCity::FBase;
using namespace PryorsFieldGrid;

namespace
{
    // Room, kind, cell, rarity, count, rounds plus one, protection and uses of the drill, in hexadecimal.
    constexpr int32 Digits[]={1,2,2,1,4,2,2,1}, Fields=UE_ARRAY_COUNT(Digits), ItemText=15;

    // Gate box cards carry counts and positions only. As on load, only a
    // weapon owns a rarity distinct from the catalogue entry for its kind.
    uint8 StoredRarity(uint8 Kind,uint8 Rarity)
    {
        return IsWeapon(Kind) ? Rarity : Describe(Kind).Rarity;
    }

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
    if (PryorsTrade::TrialKit(Kind) || IsPortoCredential(Kind)) return true;
    // The small pouch comes free with every visit.
    return IsWeapon(Kind) || IsAmmo(Kind) || IsUtility(Kind) || PryorsTrade::Valid(Kind) || Kind==100 || Kind==101 || Kind==106 || IsHackTool(Kind) || IsGateItem(Kind) ||
        (IsPouch(Kind) && Kind!=PouchBase);
}

bool PryorsHomeStore::StoreCargo(FBase& Base,FPryorsFieldItem Item)
{
    if (Item.bAdminSample || !IsCargo(Item.Kind) || Item.Count<1 || Item.Count>StackLimit(Item.Kind)) return false;
    Item.Id=NextStored(Base);
    Item.bPersonal=false;
    Item.Rarity=Describe(Item.Kind).Rarity;
    return Put(Base,Item,FBase::Backpack,FBase::Backpack);
}

bool PryorsHomeStore::Any(const FBase& Base)
{
    if (Base.MeiAccess) return true;
    for (uint8 Stage : Base.WeaponResearch) if (Stage) return true;
    for (const auto& Room : Base.Rooms) if (!Room.IsEmpty()) return true;
    return false;
}

bool PryorsHomeStore::Arrive(FBase& Base,FPryorsFieldItem Item)
{
    if (Item.bAdminSample || !Keeps(Item.Kind) || Item.Count<1 || Item.Count>StackLimit(Item.Kind)) return false;
    Item.Rarity=StoredRarity(Item.Kind,Item.Rarity);
    Item.Id=NextStored(Base);
    Item.bPersonal=false;
    if (!Put(Base,Item,Base.House ? 0 : FBase::Backpack,FBase::Backpack)) return false;
    if (IsWeapon(Item.Kind) && !Base.WeaponResearch[Item.Kind-WeaponBase]) Base.WeaponResearch[Item.Kind-WeaponBase]=1;
    return true;
}

FString PryorsHomeStore::Write(const FBase& Base)
{
    FString Text;
    if (Base.MeiAccess) Text=FString::Printf(TEXT("M%d"),Base.MeiAccess);
    // Optional version marker followed by thirteen stages and two UTC day numbers.
    for (uint8 Stage : Base.WeaponResearch) if (Stage)
    {
        Text.AppendChar('W');
        for (uint8 Value : Base.WeaponResearch) Text.AppendInt(Value);
        Text+=FString::Printf(TEXT("%05X%05X"),Base.MythicPurchaseDay[0],Base.MythicPurchaseDay[1]);
        break;
    }
    for (int32 Room=0;Room<FBase::RoomCount;++Room)
        for (const auto& Item : Base.Rooms[Room])
            Text+=FString::Printf(TEXT("%01X%02X%02X%01X%04X%02X%02X%01X"),Room,Item.Kind,Item.Cell,StoredRarity(Item.Kind,Item.Rarity),Item.Count,
                FMath::Clamp(Item.Loaded+1,0,255),FMath::Clamp(Item.StoredArmor,0,255),IsWeapon(Item.Kind) ? int32(Item.Level) : FMath::Min<int32>(Item.DrillUses,15));
    return Text;
}

bool PryorsHomeStore::Read(const FString& Saved,FBase& Base)
{
    const bool bAccess=Saved.StartsWith(TEXT("M"),ESearchCase::CaseSensitive);
    if (bAccess && (Saved.Len()<2 || Saved[1]<'1' || Saved[1]>'2')) return false;
    Base.MeiAccess=bAccess ? uint8(Saved[1]-'0') : 0;
    const FString Text=bAccess ? Saved.Mid(2) : Saved;
    if (bAccess && Text.IsEmpty()) return true;
    if (Text.IsEmpty()) return false;
    const int32 Prefix=Text[0]=='W' ? 24 : 0;
    const int32 Size=Text.Len()-Prefix;
    if (Size<0 || Size%ItemText || Size>((FBase::RoomCount-1)*Capacity+PackLimit)*ItemText) return false;
    for (int32 I=Prefix ? 1 : 0;I<Text.Len();++I)
        if (!(Text[I]>='0' && Text[I]<='9') && !(Text[I]>='A' && Text[I]<='F')) return false;
    if (Prefix)
    {
        for (int32 I=0;I<13;++I)
        {
            if (Text[I+1]>'3') return false;
            Base.WeaponResearch[I]=uint8(Text[I+1]-'0');
        }
        for (int32 I=0;I<2;++I)
        {
            Base.MythicPurchaseDay[I]=FParse::HexNumber(*Text.Mid(14+5*I,5));
            if (Base.MythicPurchaseDay[I] && !Base.WeaponResearch[11+I]) return false;
        }
    }
    int32 LastRoom=0;
    for (int32 At=Prefix,Id=1;At<Text.Len();++Id)
    {
        int32 Values[Fields];
        for (int32 I=0;I<Fields;At+=Digits[I++]) Values[I]=FParse::HexNumber(*Text.Mid(At,Digits[I]));
        if (Values[0]<LastRoom || Values[0]>=FBase::RoomCount || (Values[0]<FBase::Backpack && !Base.House) || Values[4]<1) return false;
        LastRoom=Values[0];
        // An object that left the game disappears alone. The rest of the profile stays readable.
        if (Values[1]==PryorsTrade::Duffel1) Values[1]=PryorsTrade::Duffel2;
        // The bridge already moved unsold goods through StoreCargo. They may
        // subsequently be put into a locker, without a second TakeHome award.
        if (!Keeps(uint8(Values[1])) && !PryorsPortoItems::IsGoods(Values[1]) &&
            !(Values[0]==FBase::Backpack && IsValuable(uint8(Values[1])))) continue;
        FPryorsFieldItem Item{Id,uint8(Values[1]),uint8(Values[2]),false};
        Item.Rarity=StoredRarity(Item.Kind,uint8(Values[3]));
        Item.Count=FMath::Min(Values[4],StackLimit(Item.Kind));
        Item.Loaded=Values[5]-1;
        Item.StoredArmor=Values[6];
        Item.DrillUses=uint8(Values[7]);
        if (IsWeapon(Item.Kind))
        {
            if (Values[7]>2) return false;
            Item.Level=uint8(Values[7]);
            Item.DrillUses=0;
            if (!Base.WeaponResearch[Item.Kind-WeaponBase]) Base.WeaponResearch[Item.Kind-WeaponBase]=1;
            Item.Rarity=ClampRarity(Item.Kind-WeaponBase,Item.Rarity);
            Item.Loaded=FMath::Min(Item.Loaded,PryorsFps::Magazine(Item.Kind-WeaponBase,Item.Level));
        }
        if (!Insert(Base.Rooms[Values[0]],Item,Item.Cell,Values[0]==FBase::Backpack ? PackLimit : Capacity)) return false;
    }
    return true;
}
