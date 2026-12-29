#pragma once

#include "HeistCatalog.h"

namespace BayHeists::Finds
{
    // Field kinds. Prices and footprints are always read from the inventory.
    enum Kind : int
    {
        Silk=64, Watch=65, Cash=67, Cutlery=110, Radio, Liquor, Tobacco, Perfume, Phone,
        Camera, Ring, Medicine=119, Documents=124,
        Headphones=144, Speaker=146,
        Tea=154, Coffee, Rice, Milk, Oil, Beans, Pasta, Oats, Water, Wine, Juice, Apple, Pear, Tangerine, Cabbage
    };

    struct Pool
    {
        int Goods[12]{};
    };

    // Registers, ATMs, visible shelves, mission cargo and the starter drawer keep their rolls.
    constexpr Pool Choices(int Site,int Box)
    {
        if (Site<6)
        {
            if (Box==0) return Site==0 ? Pool{} : Pool{Coffee,Tea,Tobacco,Juice,Water};
            if (Box==1) return {Tea,Juice,Water,Apple,Pear,Tangerine};
            return {Perfume,Headphones,Radio,Cutlery,Liquor,Tobacco};
        }
        if (Site<9 && Box==2) return {Radio,Headphones,Perfume,Tobacco,Liquor};
        if (Site>=9 && Site<11 && Box==2) return {Radio,Headphones,Tobacco,Coffee,Water};
        if (Site>=15 && Site<25)
        {
            switch (Site%3)
            {
            case 0: return {Coffee,Tea,Rice,Oil,Beans,Pasta,Oats,Wine,Milk,Cabbage};
            case 1: return {Radio,Headphones,Speaker,Phone,Camera};
            default: return {Cutlery,Liquor,Tobacco,Perfume,Silk,Medicine,Ring};
            }
        }
        if (Site>=25 && Site<=27)
        {
            if (Box==0) return {Headphones,Radio,Tobacco,Coffee,Tea};
            if (Box==1) return {Ring,Phone,Camera,Silk,Perfume,Headphones};
        }
        if (Site==28 && Box==2) return {Perfume,Silk,Headphones};
        if (Site==31 && Box==3) return {Medicine,Phone,Headphones,Radio};
        if (Site==33 && Box==0) return {Radio,Headphones,Tobacco,Coffee};
        if (Site==34 && Box==0) return {Headphones,Perfume,Liquor,Tobacco,Wine};
        if (Site==35 && Box==1) return {Documents,Phone,Watch,Camera,Headphones};
        return {};
    }

    // Run after redistribution and packing. Only spend part of a cash stack when
    // the find fits a free space. Existing items never move or lose their IDs.
    template<class Stock,class Describe,class Random,class Add>
    bool Place(int Site,int Box,Stock& Items,Describe Look,Random Rand,Add Put)
    {
        const Pool Options=Choices(Site,Box);
        if (!Options.Goods[0] || !Items.Num()) return false;
        int Notes=-1;
        for (int I=0;I<Items.Num();++I)
            if (Items[I].Kind==Cash) { Notes=I; break; }
        if (Notes<0 || Rand(1,4)==1) return false;
        StockGrid Grid{ContainerAt(Site,Box).Cells};
        if (!Grid.Read(Items,Look)) return false;
        const int Budget=Items[Notes].Count*4/5;
        const bool Street=Site>=15 && Site<25;
        const int Attempts=Street ? Rand(1,3) : 1;
        int Remaining=Budget;
        for (int Pick=0;Pick<Attempts;++Pick)
        {
            int Selected=0,Cell=-1,Eligible=0;
            for (int Candidate : Options.Goods)
            {
                if (!Candidate) break;
                bool Present=false;
                for (const auto& Entry : Items) if (Entry.Kind==Candidate) Present=true;
                if (Present) continue;
                const auto Shape=Look(Candidate);
                if (Shape.Value<=0 || Shape.Value>Remaining) continue;
                const int At=Grid.FirstFit(Shape.Width,Shape.Height);
                if (At<0 || Rand(1,++Eligible)!=1) continue;
                Selected=Candidate;
                Cell=At;
            }
            if (!Selected) break;
            const auto Shape=Look(Selected);
            Grid.Place(Cell,Shape.Width,Shape.Height);
            const int Affordable=Remaining/Shape.Value;
            const int Units=Street && Selected>=Tea && Selected<=Cabbage ?
                Rand(1,Affordable<3 ? Affordable : 3) : 1;
            Remaining-=Shape.Value*Units;
            Items[Notes].Count-=Shape.Value*Units;
            Put(Selected,Cell,Units);
        }
        return Remaining<Budget;
    }
}
