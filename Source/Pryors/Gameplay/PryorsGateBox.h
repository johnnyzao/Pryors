#pragma once

#include "PryorsHomeStore.h"

// The box beside the gate. While a firewall is left inside, a raider only opens the gate by hacking the box.
// Rules approved by the player on 2026-12-25. Both prices are provisional. Practice only for now.
namespace PryorsGateBox
{
    using PryorsCity::FBase;
    using FBox=PryorsCity::FGateBox;
    inline constexpr int32 Stack=5, FirewallPrice=500, AlarmPrice=2500;

    // It comes with the house and takes none of the spaces for devices. The owner of the street has the ones of phase 3 until decided.
    inline int32 Spaces(int32 House) { constexpr int32 Most[]={0,8,12,16,16}; return Most[FMath::Clamp(House,0,4)]; }
    // The fewest spaces they can take.
    inline int32 Used(const FBox& Box) { return FMath::DivideAndRoundUp(Box.Firewalls,Stack)+Box.bAlarm; }
    inline bool Any(const FBox& Box) { return Box.Firewalls>0 || Box.bAlarm; }
    inline bool Valid(const FBase& Base) { return Base.Box.Firewalls>=0 && Used(Base.Box)<=Spaces(Base.House); }
    inline uint8 Kind(bool bAlarm) { return bAlarm ? PryorsFieldGrid::GateAlarm : PryorsFieldGrid::Firewall; }
    inline int32 Price(bool bAlarm) { return bAlarm ? AlarmPrice : FirewallPrice; }
    // How many more fit.
    inline int32 Room(const FBase& Base,bool bAlarm)
    {
        if (bAlarm) return !Base.Box.bAlarm && Used(Base.Box)<Spaces(Base.House);
        return FMath::Max(0,(Spaces(Base.House)-Base.Box.bAlarm)*Stack-Base.Box.Firewalls);
    }
    inline void Add(FBox& Box,bool bAlarm,int32 Many) { if (bAlarm) Box.bAlarm=Many>0; else Box.Firewalls+=Many; }

    // At the computer of the house for now, so it can be tried. They arrive in the storage. Everything or nothing.
    inline bool Buy(FBase& Base,bool bAlarm,int32 Many)
    {
        if (!Base.House || Many<1 || Base.Credits<Many*Price(bAlarm)) return false;
        FBase Next=Base;
        Next.Credits-=Many*Price(bAlarm);
        for (int32 Left=Many;Left>0;)
        {
            FPryorsFieldItem Item;
            Item.Kind=Kind(bAlarm);
            Item.Count=FMath::Min(Left,PryorsFieldGrid::StackLimit(Item.Kind));
            Left-=Item.Count;
            if (!PryorsHomeStore::Arrive(Next,Item)) return false;
        }
        Base=MoveTemp(Next);
        return true;
    }

    using FItems=TArray<FPryorsFieldItem>;
    // One character for each space: 0 empty, 1 to 5 firewalls, A the alarm. Whoever changes only the numbers leaves
    // an old arrangement behind, so it counts only while it adds up.
    inline bool Arranged(const FBox& Box)
    {
        int32 Firewalls=0,Alarms=0;
        for (const TCHAR C : Box.Places)
        {
            if (C=='A') ++Alarms;
            else if (C>='0' && C<='0'+Stack) Firewalls+=C-'0';
            else return false;
        }
        return !Box.Places.IsEmpty() && Firewalls==Box.Firewalls && Alarms==int32(Box.bAlarm);
    }
    // Without an arrangement, firewalls fill from the first space and the alarm keeps the last one, as in the cabinet.
    inline FString Packed(const FBox& Box,int32 Total)
    {
        FString Places;
        for (int32 I=0;I<Total;++I)
            Places+=Box.bAlarm && I==Total-1 ? TCHAR('A') : TCHAR('0'+FMath::Clamp(Box.Firewalls-I*Stack,0,Stack));
        return Places;
    }
    // What is in the box, as objects of the inventory.
    inline FItems Cards(const FBase& Base)
    {
        FItems Result;
        const FString Places=Arranged(Base.Box) ? Base.Box.Places : Packed(Base.Box,Spaces(Base.House));
        for (int32 I=0;I<Places.Len();++I)
        {
            if (Places[I]=='0') continue;
            FPryorsFieldItem Item{1000+I,Kind(Places[I]=='A'),uint8(I),false};
            if (Places[I]!='A') Item.Count=Places[I]-'0';
            Result.Add(Item);
        }
        return Result;
    }

    // The rooms at home and, after them, the box.
    inline constexpr int32 BoxRoom=FBase::RoomCount;
    inline FItems Contents(const FBase& Base,int32 Room) { return Room==BoxRoom ? Cards(Base) : Base.Rooms[Room]; }
    inline void Keep(FBase& Base,int32 Room,const FItems& Items)
    {
        if (Room!=BoxRoom) { Base.Rooms[Room]=Items; return; }
        const int32 Total=Spaces(Base.House);
        FBox Box;
        Box.Places=FString::ChrN(Total,'0');
        for (const auto& Item : Items)
        {
            const bool bAlarm=Item.Kind==PryorsFieldGrid::GateAlarm;
            Box.Places[Item.Cell]=bAlarm ? TCHAR('A') : TCHAR('0'+Item.Count);
            Add(Box,bAlarm,Item.Count);
        }
        if (Box.Places==Packed(Box,Total)) Box.Places.Reset();
        Base.Box=MoveTemp(Box);
    }
    // Moves the object of a cell to a cell of any room, or to the open stacks and then the first free place. What does
    // not fit stays where it was. False when nothing moved.
    inline bool Shift(FBase& Base,int32 From,int32 FromCell,int32 To,int32 ToCell=INDEX_NONE)
    {
        namespace Grid=PryorsFieldGrid;
        // Without a plot there is only the backpack.
        if ((!Base.House && (From!=FBase::Backpack || To!=From)) || From<0 || From>BoxRoom || To<0 || To>BoxRoom || (From==To && (ToCell==INDEX_NONE || ToCell==FromCell))) return false;
        auto Source=Contents(Base,From);
        const int32 At=Source.IndexOfByPredicate([&](const FPryorsFieldItem& Each) { return Each.Cell==FromCell; });
        if (At==INDEX_NONE) return false;
        const auto Whole=Source[At];
        Source.RemoveAt(At);
        auto Target=From==To ? Source : Contents(Base,To);
        if (To==BoxRoom && (!Grid::IsGateItem(Whole.Kind) || ToCell>=Spaces(Base.House) ||
            (Whole.Kind==Grid::GateAlarm && Grid::Units(Target,Whole.Kind)))) return false;
        auto Item=Whole;
        Item.Id=1;
        for (const auto& Room : Base.Rooms) for (const auto& Each : Room) Item.Id=FMath::Max(Item.Id,Each.Id+1);
        const auto Join=[&]
        {
            const int32 Open=Grid::FindStack(Target,Item,ToCell);
            if (Open==INDEX_NONE) return false;
            const int32 Part=FMath::Min(Item.Count,Grid::StackLimit(Item.Kind)-Target[Open].Count);
            Target[Open].Count+=Part;
            Item.Count-=Part;
            return true;
        };
        bool bJoined=Join();
        while (ToCell==INDEX_NONE && Item.Count>0 && Join()) bJoined=true;
        if (Item.Count>0 && !(bJoined && ToCell!=INDEX_NONE))
        {
            const int32 Cell=ToCell==INDEX_NONE ? Grid::FirstFit(Target,Item) : ToCell;
            if (Cell!=INDEX_NONE && (To!=BoxRoom || Cell<Spaces(Base.House)) && Grid::Insert(Target,Item,Cell)) Item.Count=0;
        }
        if (Item.Count==Whole.Count) return false;
        if (Item.Count>0)
        {
            auto Rest=Whole;
            Rest.Count=Item.Count;
            (From==To ? Target : Source).Add(Rest);
        }
        if (From!=To) Keep(Base,From,Source);
        Keep(Base,To,Target);
        return true;
    }

    // Firewalls, then whether there is an alarm and, only when the owner arranged them, the places.
    inline FString Write(const FBox& Box)
    {
        const FString Numbers=FString::Printf(TEXT("%d.%d"),Box.Firewalls,int32(Box.bAlarm));
        return Arranged(Box) ? Numbers+TEXT(".")+Box.Places : Numbers;
    }
    inline bool Read(const FString& Text,FBase& Base)
    {
        FString Many,Alarm,Places;
        if (!Text.Split(TEXT("."),&Many,&Alarm)) return false;
        const bool bPlaces=Alarm.Contains(TEXT("."));
        if (bPlaces) { const FString Rest=Alarm; Rest.Split(TEXT("."),&Alarm,&Places); }
        if (Many.IsEmpty() || Many.Len()>3 || (Alarm!=TEXT("0") && Alarm!=TEXT("1"))) return false;
        for (const TCHAR C : Many) if (C<'0' || C>'9') return false;
        Base.Box.Firewalls=FCString::Atoi(*Many);
        Base.Box.bAlarm=Alarm==TEXT("1");
        // The house may have grown since they were arranged.
        Base.Box.Places=Places;
        if (bPlaces && (!Arranged(Base.Box) || Places.Len()>Spaces(Base.House))) return false;
        return Any(Base.Box) && Valid(Base);
    }
}
