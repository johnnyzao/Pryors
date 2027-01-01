#pragma once

#include "CoreMinimal.h"

// Inventory and saves use Kind. The short references in Docs/PortoLoot.csv
// are design labels, never site numbers, physical item IDs or actor IDs.
namespace PryorsPortoItems
{
    enum EKind : uint8
    {
        R01=188, R02=189, R03=190, R04=191, R05=192, R06=193, R07=194, R08=195, R09=196, R10=197,
        B01=198, B02=199, B03=200, B04=201, B05=202, B06=203, B07=204, B08=205,
        C01=206, C02=207, C03=208, C04=209, C05=210, C06=211,
        H01=212, H02=213, H03=214, H04=215, H05=216, H06=217, H07=218, H08=219, H09=220, H10=221,
        J01=222, J02=223, J03=224, J04=225, J05=226, J06=227, J07=228, J08=229,
        W01=230, W02=231, W03=232, W04=233, W05=234, W06=235,
        A01=236, A02=237, A03=238, A04=239, A05=240, A06=241,
        D01=242, D02=243, D03=244, D04=245, D05=246, D06=247
    };

    inline constexpr uint8 First=R01, Last=D06, KeyCount=C06-First+1;

    // Source is a starter label below, or the credential for the preceding room.
    inline constexpr uint8 House01=1, House02=2, House03=3, House06=6, Street01=101, Street07=107;

    struct FItem
    {
        uint8 Kind;
        const TCHAR* Ref;
        const TCHAR* Name;
        uint8 Rarity, Width, Height;
        int32 Value;
        uint8 Source, ChancePct;
        const TCHAR* Destination;
        uint8 Lead;
    };

    inline constexpr FItem Items[]={
        {R01,TEXT("R01"),TEXT("Ribeira flat key"),1,1,1,0,House02,25,TEXT("Ribeira riverside flat"),0},
        {R02,TEXT("R02"),TEXT("Sé flat key"),1,1,1,0,House03,25,TEXT("Sé merchant flat"),0},
        {R03,TEXT("R03"),TEXT("Cedofeita flat key"),1,1,1,0,House06,25,TEXT("Cedofeita photographer flat"),0},
        {R04,TEXT("R04"),TEXT("Foz villa key"),4,1,1,0,B02,15,TEXT("Foz merchant villa"),0},
        {R05,TEXT("R05"),TEXT("Boavista penthouse key"),4,1,1,0,C05,15,TEXT("Boavista penthouse"),0},
        {R06,TEXT("R06"),TEXT("Gaia estate key"),4,1,1,0,C04,20,TEXT("Gaia vineyard estate"),0},
        {R07,TEXT("R07"),TEXT("Watchmaker house key"),3,1,1,0,B05,30,TEXT("Porto watchmaker residence"),0},
        {R08,TEXT("R08"),TEXT("Collector house key"),4,1,1,0,R09,18,TEXT("Porto collector residence"),0},
        {R09,TEXT("R09"),TEXT("Antiquarian house key"),3,1,1,0,B04,35,TEXT("Miragaia antiquarian residence"),0},
        {R10,TEXT("R10"),TEXT("Footballer flat key"),3,1,1,0,B01,35,TEXT("Campanhã former player flat"),0},
        {B01,TEXT("B01"),TEXT("Vilar storeroom key"),1,1,1,0,House01,30,TEXT("Café Vilar storeroom"),0},
        {B02,TEXT("B02"),TEXT("Bolhão warehouse key"),3,1,1,0,R02,40,TEXT("Bolhão merchant warehouse"),0},
        {B03,TEXT("B03"),TEXT("Gaia warehouse key"),3,1,1,0,R01,40,TEXT("Gaia wine warehouse"),0},
        {B04,TEXT("B04"),TEXT("Antique shop key"),1,1,1,0,Street01,20,TEXT("Miragaia antique shop"),0},
        {B05,TEXT("B05"),TEXT("Watch workshop key"),3,1,1,0,R03,30,TEXT("Cedofeita watch workshop"),0},
        {B06,TEXT("B06"),TEXT("Jeweller office key"),4,1,1,0,R07,20,TEXT("Jeweller private office"),0},
        {B07,TEXT("B07"),TEXT("Container 07 key"),4,1,1,0,C03,30,TEXT("Gaia bonded container 07"),0},
        {B08,TEXT("B08"),TEXT("Gaia garage key"),3,1,1,0,R04,35,TEXT("Gaia private garage"),0},
        {C01,TEXT("C01"),TEXT("Changing room card"),3,1,1,0,R10,45,TEXT("Estádio do Dragão changing room"),0},
        {C02,TEXT("C02"),TEXT("Club office card"),3,1,1,0,C01,35,TEXT("Estádio do Dragão club office"),0},
        {C03,TEXT("C03"),TEXT("Freight terminal card"),3,1,1,0,Street07,20,TEXT("Gaia freight dispatch office"),0},
        {C04,TEXT("C04"),TEXT("Cellar access card"),3,1,1,0,B03,35,TEXT("Gaia private ageing cellar"),0},
        {C05,TEXT("C05"),TEXT("Photo studio card"),3,1,1,0,R03,35,TEXT("Cedofeita photo studio"),0},
        {C06,TEXT("C06"),TEXT("Memorabilia archive card"),4,1,1,0,C02,25,TEXT("Estádio do Dragão club archive"),0},
        {H01,TEXT("H01"),TEXT("Steam iron"),1,2,1,75,R02,55,TEXT(""),0},
        {H02,TEXT("H02"),TEXT("Toaster"),1,2,1,65,R01,60,TEXT(""),0},
        {H03,TEXT("H03"),TEXT("Enamel kettle"),1,1,2,55,R01,55,TEXT(""),0},
        {H04,TEXT("H04"),TEXT("Copper coffee pot"),3,1,2,450,B01,25,TEXT(""),0},
        {H05,TEXT("H05"),TEXT("Sewing box"),1,2,1,95,R09,45,TEXT(""),0},
        {H06,TEXT("H06"),TEXT("Alarm clock"),1,1,1,60,R10,60,TEXT(""),0},
        {H07,TEXT("H07"),TEXT("Electric shaver"),1,1,1,115,R03,45,TEXT(""),0},
        {H08,TEXT("H08"),TEXT("Ceramic serving dish"),1,2,1,125,R06,55,TEXT(""),0},
        {H09,TEXT("H09"),TEXT("Hand mixer"),1,2,1,105,R04,50,TEXT(""),0},
        {H10,TEXT("H10"),TEXT("Electric fan"),1,2,2,130,R02,35,TEXT(""),0},
        {J01,TEXT("J01"),TEXT("Filigree earrings"),3,1,1,850,R04,35,TEXT(""),0},
        {J02,TEXT("J02"),TEXT("Gold cufflinks"),3,1,1,900,R05,45,TEXT(""),0},
        {J03,TEXT("J03"),TEXT("Silver bangle"),3,1,1,650,R10,25,TEXT(""),0},
        {J04,TEXT("J04"),TEXT("Diamond brooch"),4,1,1,3350,B06,20,TEXT(""),0},
        {J05,TEXT("J05"),TEXT("Pearl hairpin"),3,1,1,750,R06,35,TEXT(""),0},
        {J06,TEXT("J06"),TEXT("Gold pocket watch"),4,1,1,2850,R07,20,TEXT(""),0},
        {J07,TEXT("J07"),TEXT("Sapphire tie pin"),4,1,1,2150,B08,25,TEXT(""),0},
        {J08,TEXT("J08"),TEXT("Gold watch chain"),3,1,1,970,B05,30,TEXT(""),0},
        {W01,TEXT("W01"),TEXT("Sardine gift tin"),1,1,1,80,B01,60,TEXT(""),0},
        {W02,TEXT("W02"),TEXT("Cured ham"),1,2,1,145,B02,50,TEXT(""),0},
        {W03,TEXT("W03"),TEXT("Quince paste box"),1,1,1,60,R02,65,TEXT(""),0},
        {W04,TEXT("W04"),TEXT("Douro tasting set"),3,2,2,720,B03,45,TEXT(""),0},
        {W05,TEXT("W05"),TEXT("1963 vintage port"),4,1,2,3100,C04,15,TEXT(""),0},
        {W06,TEXT("W06"),TEXT("Centenary port"),5,1,2,8200,R06,2,TEXT(""),0},
        {A01,TEXT("A01"),TEXT("Tram ticket punch"),3,1,1,550,B04,40,TEXT(""),0},
        {A02,TEXT("A02"),TEXT("Hand-painted azulejo"),3,1,1,630,R09,35,TEXT(""),0},
        {A03,TEXT("A03"),TEXT("Silver rabelo"),3,2,1,1150,B04,20,TEXT(""),0},
        {A04,TEXT("A04"),TEXT("Brass plate camera"),4,2,2,2650,C05,20,TEXT(""),0},
        {A05,TEXT("A05"),TEXT("Bridge engineering drawing"),4,2,1,3800,R08,20,TEXT(""),0},
        {A06,TEXT("A06"),TEXT("Championship medal"),3,1,1,1250,C06,40,TEXT(""),0},
        {D01,TEXT("D01"),TEXT("Freight waybill"),1,1,1,110,C03,55,TEXT(""),B07},
        {D02,TEXT("D02"),TEXT("Vineyard deed"),3,1,1,850,C04,25,TEXT(""),R06},
        {D03,TEXT("D03"),TEXT("Jewellery appraisal"),3,1,1,640,R07,35,TEXT(""),B06},
        {D04,TEXT("D04"),TEXT("Match team sheet"),1,1,1,165,C01,60,TEXT(""),C02},
        {D05,TEXT("D05"),TEXT("Club transfer contract"),3,1,1,790,C02,35,TEXT(""),C06},
        {D06,TEXT("D06"),TEXT("Collector sale invoice"),3,1,1,680,R09,40,TEXT(""),R08}
    };

    inline constexpr const FItem* Find(int32 Kind)
    {
        return Kind>=First && Kind<=Last ? &Items[Kind-First] : nullptr;
    }

    inline constexpr bool IsCredential(int32 Kind) { return Kind>=First && Kind<=C06; }
    inline constexpr bool IsGoods(int32 Kind) { return Kind>=H01 && Kind<=Last; }

    // A document identifies the destination even if its key was never drawn.
    // Only the corresponding credential can open that lock.
    inline constexpr const TCHAR* Detail(const FItem& Item)
    {
        if (IsCredential(Item.Kind)) return Item.Destination;
        if (const auto* Key=Find(Item.Lead)) return Key->Destination;
        return TEXT("Valuables");
    }

    static_assert(UE_ARRAY_COUNT(Items)==Last-First+1 && KeyCount==24);
    static_assert([] {
        int32 Kind=First;
        for (const FItem& Item:Items)
        {
            if (Item.Kind!=Kind++ || !Item.Width || !Item.Height || !Item.ChancePct || Item.ChancePct>100) return false;
            if (IsCredential(Item.Kind))
            {
                if (Item.Value || Item.Width!=1 || Item.Height!=1 || !*Item.Destination || Item.Lead) return false;
            }
            else if (Item.Value<=0 || *Item.Destination) return false;
            if (Item.Lead && (!IsCredential(Item.Lead) || Find(Item.Lead)->Source!=Item.Source)) return false;
        }
        return true;
    }());
}
