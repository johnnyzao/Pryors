#pragma once

// What each piece of furniture in the TestZone town gives. Every model turns through its own sets, one on each refill,
// so the rare ones never depend on luck. Only the amounts are drawn. Plain C++, checked by Tests/town_loot.py.
namespace PryorsTownLoot
{
    // PryorsFieldGrid and PryorsTrade kinds. PryorsTownLoot.h checks them against the game.
    enum EKind : int
    {
        Bag2=2, Bag3, Bag4, Bag5, Vest1=7, Vest2, Vest3, Vest4, RepairKit=13,
        MedicKit=17, Cocaine, Plate, Syringe, Pills, Adrenaline, Regenerator,
        MK4A=32, PX9S, R880, AWX, KA47, MX7, GR12, VX9, DesertHawk,
        Silk=64, Watch=65, Cash=67, Mist=70, Shock, Light, Gas=75,
        PistolAmmo=80, SMGAmmo, RifleAmmo, SniperAmmo, Shells, Pouch1, Pouch2, Pouch3,
        Lockpick=100, Crowbar=101, Drill=106,
        Cutlery=110, Radio, Bottle, Tobacco, Perfume, Phone, Camera, Ring, Console, Medicine, Necklace, Laptop, Coins,
        Surgical, Documents, Diamonds, Painting, Statuette, Server, Antibiotics, GoldBar, Violin,
        Terminal=139, Firewall, GateAlarm, Headphones=144, StereoUnit, Loudspeaker, Television,
        Tea=154, Coffee, Rice, Milk, OliveOil, CannedBeans, Pasta, Oats, BottledWater, RedWine,
        OrangeJuice, Apple, Pear, Tangerine, Cabbage
    };
    enum ERank : int { Uncommon=1, Epic=3, Legendary=4, Mythic=5 };

    struct FPick
    {
        int Kind=0, Low=1, High=1;
        // Weapons only. Everything else has the rarity of its kind.
        int Rarity=0;
    };
    constexpr FPick Some(int Kind,int Low,int High) { return {Kind,Low,High}; }
    constexpr FPick Gun(int Kind,int Rarity) { return {Kind,1,1,Rarity}; }
    constexpr FPick One(int Kind) { return {Kind}; }

    // In the order they appear. A set of drawers shares them out from the bottom drawer up.
    inline constexpr int MostPicks=15, MostSets=6;
    struct FSet { FPick Picks[MostPicks]; };
    struct FTable { FSet Sets[MostSets]; };

    // The first sets of the nightstand, wardrobe, kitchen cabinet and fridge show the four rarities between them.
    inline constexpr FTable Drawers={{
        {{One(Lockpick),Some(Cash,120,400),One(Tobacco),One(Ring),One(Coins),One(Diamonds)}},
        {{One(Bag2),Some(PistolAmmo,12,30),One(Phone),One(Necklace),One(GoldBar)}},
        {{Gun(PX9S,Legendary),Some(PistolAmmo,12,30),One(Watch),One(Documents),One(Pouch2)}}
    }};
    inline constexpr FTable Nightstand={{
        {{Gun(PX9S,Legendary),Some(PistolAmmo,12,30),Some(Pills,1,3)}},
        {{Some(Cash,80,300),One(Watch),One(Syringe),One(Pouch3)}},
        {{Some(Pills,1,3),One(Ring)}},
        {{One(Perfume),One(Necklace),One(Diamonds)}}
    }};
    inline constexpr FTable Wardrobe={{
        {{One(Bag2),One(Camera),One(Vest3),One(Necklace),One(Painting)}},
        {{One(Silk),Some(Plate,2,4),One(Bag3),One(Vest2),One(Violin)}},
        {{One(Bag2),One(Silk),One(Perfume),One(Vest1),One(Console)}},
        {{Gun(MX7,Epic),Some(SMGAmmo,30,90),One(Silk),One(Pouch1),One(Vest4)}}
    }};
    inline constexpr FTable Kitchen={{
        {{One(Cutlery),One(Bottle),Some(Pills,1,3),One(MedicKit)}},
        {{One(Cutlery),Some(Cash,100,400),One(Coins),One(Statuette)}},
        {{One(Bottle),One(Tobacco),Gun(DesertHawk,Legendary),Some(PistolAmmo,7,21),Some(Cocaine,1,4)}},
        {{One(Bottle),One(Cutlery),One(Medicine),One(GoldBar)}},
        {{One(Tea),One(Coffee),One(Rice),One(Milk),One(OliveOil),One(CannedBeans),One(Pasta),One(Oats),One(BottledWater),One(RedWine)}},
        {{One(OrangeJuice),One(Apple),One(Pear),One(Tangerine),One(Cabbage),One(Tea),One(Milk),One(OliveOil),One(Pasta),One(BottledWater)}}
    }};
    inline constexpr FTable Fridge={{
        {{One(Bottle),One(Bottle),One(Medicine),One(Adrenaline),One(Pouch3)}},
        {{One(Bottle),Some(Cocaine,1,4),One(Surgical),One(Antibiotics)}},
        {{One(Bottle),Gun(PX9S,Legendary),Some(Cash,1000,3000)}},
        {{One(Bottle),Some(Pills,1,3),One(Medicine),One(Regenerator)}},
        {{One(Milk),One(BottledWater),One(OrangeJuice),One(RedWine),One(Apple),One(Pear),One(Medicine),One(Antibiotics)}},
        {{One(Milk),One(BottledWater),One(OrangeJuice),One(RedWine),One(Apple),One(Pear),One(Tangerine),One(Cabbage)}}
    }};
    // Cash crosses the three pictures of a stack from one set to the next.
    inline constexpr FTable SmallSafe={{
        {{Some(Cash,5000,9000),One(Ring),One(Watch),One(Diamonds)}},
        {{Some(Cash,10000,20000),One(Documents),One(GoldBar)}},
        {{Gun(DesertHawk,Legendary),Some(PistolAmmo,14,42),Some(Cash,25000,25000),Some(Cash,1000,15000),One(Necklace),One(Coins)}},
        {{One(Lockpick),Some(Cash,25000,25000),Some(Cash,25000,25000),One(Diamonds),One(GoldBar),One(Pouch3)}},
        {{Some(Cash,10000,25000),One(Headphones),One(Phone),One(Camera),One(Watch)}},
        {{Some(Cash,5000,20000),One(Headphones),One(Ring),One(Diamonds),One(GoldBar),One(Pouch2)}}
    }};
    inline constexpr FTable LargeSafe={{
        {{Some(Cash,25000,25000),Some(Cash,25000,25000),Some(Cash,25000,25000),Some(Cash,25000,25000),One(Necklace),One(GoldBar),One(GoldBar)}},
        {{One(Ring),One(Watch),One(Diamonds),One(Statuette),One(Violin)}},
        {{Gun(VX9,Legendary),Some(SMGAmmo,60,144),Some(Cash,25000,25000),Some(Cash,1000,15000),One(Ring),One(Painting)}},
        {{Some(Cash,10000,25000),One(Headphones),One(StereoUnit),One(Laptop),One(Camera),One(Watch)}},
        {{Some(Cash,10000,25000),One(Headphones),One(Console),One(Phone),One(Diamonds),One(GoldBar)}}
    }};
    inline constexpr FTable Register={{
        {{Some(Cash,200,600),One(Tobacco),One(Phone)}},
        {{Gun(PX9S,Legendary),Some(PistolAmmo,12,30),Some(Cash,1000,3000)}},
        {{Some(Cash,600,1500),One(Coins),One(Diamonds)}},
        {{One(Lockpick),Some(Cash,5000,9000),One(GoldBar)}}
    }};
    // Stands in the gun shop and in the jewelry store.
    inline constexpr FTable Display={{
        {{Gun(PX9S,Legendary),Gun(PX9S,Legendary),Gun(DesertHawk,Legendary)}},
        {{One(Ring),One(Necklace),One(Watch),One(Diamonds)}},
        {{One(Perfume),One(Coins),One(GoldBar)}},
        {{One(Phone),One(Camera),One(Laptop)}}
    }};
    inline constexpr FTable Jewels={{
        {{One(Perfume),One(Ring),One(Necklace),One(Diamonds),One(GoldBar)}},
        {{Gun(PX9S,Legendary),Some(PistolAmmo,12,30),One(Watch),One(Watch)}},
        {{One(Ring),One(Coins),One(Statuette),One(GoldBar)}}
    }};
    inline constexpr FTable CashMachine={{
        {{Some(Cash,1000,4000)}},
        {{Some(Cash,10000,20000)}},
        {{Some(Cash,25000,25000),Some(Cash,1000,15000)}},
        {{Some(Cash,25000,25000),Some(Cash,25000,25000),Some(Cash,5000,9000)}}
    }};
    inline constexpr FTable Locker={{
        {{One(Bag2),Some(RifleAmmo,30,90),Some(Shock,1,3),Gun(MK4A,Uncommon)}},
        {{Gun(R880,Epic),Some(Shells,6,18),One(MedicKit)}},
        {{Some(SniperAmmo,5,10),Some(Light,1,3),Gun(AWX,Legendary),One(Syringe),One(Pouch3)}},
        {{Some(PistolAmmo,15,45),Gun(PX9S,Legendary),Some(Plate,1,3),One(Vest1)}},
        {{One(Headphones),One(Camera),One(Phone),One(Radio),Some(PistolAmmo,12,30)}},
        {{One(Headphones),One(Console),One(Phone),One(Camera),One(Vest2)}}
    }};
    inline constexpr FTable Filing={{
        {{Some(Cash,200,600),One(Firewall),One(Documents)}},
        {{One(Bag2),One(Lockpick),One(Phone),One(Laptop)}},
        {{Some(Cash,5000,9000),One(Documents),One(Diamonds)}},
        {{One(Firewall),One(GateAlarm),One(Terminal),One(GoldBar)}}
    }};
    inline constexpr FTable Desk={{
        {{One(Lockpick),Some(Cash,200,400),One(Documents)}},
        {{Gun(DesertHawk,Legendary),Some(PistolAmmo,7,21),One(Phone)}},
        {{One(Camera),One(Laptop),One(Pouch2)}},
        {{One(Tobacco),One(Bottle),One(Firewall),One(Watch),One(GoldBar)}},
        {{One(Headphones),One(Laptop),One(Camera),One(Phone),One(Documents)}},
        {{One(Headphones),One(Console),One(Radio),One(Laptop),Some(Cash,200,600),One(Firewall)}}
    }};
    inline constexpr FTable Pharmacy={{
        {{Some(Pills,2,6),One(Medicine),Some(MedicKit,1,2)}},
        {{One(Medicine),One(Surgical),One(Antibiotics),One(Syringe),One(Pouch3)}},
        {{One(Bag2),Some(Pills,2,6),Some(Cocaine,2,6),One(Adrenaline),One(Regenerator)}}
    }};
    inline constexpr FTable Nursing={{
        {{Some(Pills,1,4),One(Medicine),One(Surgical),One(Syringe),One(Pouch3)}},
        {{One(Bag2),Some(Pills,1,4),One(MedicKit),Some(Cocaine,1,4),One(Adrenaline)}},
        {{Some(Pills,1,4),One(Medicine),One(Regenerator),One(Antibiotics)}}
    }};
    inline constexpr FTable Evidence={{
        {{Gun(PX9S,Legendary),Some(PistolAmmo,6,15),Some(Cocaine,3,10)}},
        {{Some(Cash,2000,6000),One(Phone),One(Documents),One(Diamonds)}},
        {{One(Crowbar),Some(SMGAmmo,20,60),Some(Mist,1,3),Gun(MX7,Epic)}},
        {{One(Ring),One(Watch),One(Coins),One(GoldBar)}}
    }};
    // The first set climbs through the four rarities across six weapons.
    inline constexpr FTable Guns={{
        {{Gun(R880,Epic),Gun(GR12,Uncommon),Gun(MX7,Epic),Gun(KA47,Epic),Gun(AWX,Legendary),Gun(MK4A,Uncommon)}},
        {{Gun(PX9S,Legendary),Some(PistolAmmo,30,60),Some(SMGAmmo,60,144),Gun(VX9,Legendary),Gun(DesertHawk,Legendary)}},
        {{Some(Mist,2,5),Some(Shock,2,5),Some(Light,2,5),Some(Gas,2,5),Some(Plate,2,5),One(Vest3),Gun(GR12,Uncommon)}},
        {{Some(RifleAmmo,60,120),Some(SniperAmmo,5,15),Gun(MK4A,Uncommon),Gun(KA47,Epic),Gun(AWX,Legendary)}}
    }};
    inline constexpr FTable Crate={{
        {{Some(Mist,1,3),Some(Light,1,3),Some(Gas,1,3),One(RepairKit)}},
        {{Some(RifleAmmo,30,90),Some(Shells,6,18),Gun(KA47,Epic),Gun(GR12,Uncommon)}},
        {{Gun(VX9,Legendary),Some(SMGAmmo,30,90),Some(Plate,1,3)}},
        {{One(Bottle),One(Bottle),One(Bottle),One(Console),One(Painting)}},
        {{One(Headphones),One(StereoUnit),One(Loudspeaker),One(Television)}},
        {{One(Tea),One(Coffee),One(Rice),One(Milk),One(OliveOil),One(CannedBeans),One(Pasta),One(Oats),
          One(BottledWater),One(RedWine),One(OrangeJuice),One(Apple),One(Pear),One(Tangerine),One(Cabbage)}}
    }};
    // Backpacks climb through all four ranks.
    inline constexpr FTable Freight={{
        {{One(Bag2),One(Bag3),One(Bag4),One(Server),One(Bag5)}},
        {{Gun(MX7,Epic),One(Crowbar),Some(SMGAmmo,30,90),One(RepairKit),One(Drill)}},
        {{One(Radio),One(Console),One(Laptop),One(Painting),One(Violin)}}
    }};
    inline constexpr FTable GoldCart={{ {{One(GoldBar),One(GoldBar),One(GoldBar)}} }};
    // Shelves show small things that fit in one hand and have a model. They have no reels.
    inline constexpr FTable Bookcase={{
        {{One(Bottle),One(Bottle),One(Perfume),One(Tobacco),Some(Cash,30,90)}},
        {{Some(Cash,25000,25000),Some(Cash,25000,25000),Some(Cocaine,1,3),One(Tobacco),One(Bottle)}},
        {{One(Medicine),Some(Pills,1,3),One(Syringe),One(Perfume),Some(Cash,200,600),Some(Light,1,2)}}
    }};
    inline constexpr FTable ShopShelf={{
        {{One(Bottle),One(Bottle),One(Bottle),One(Bottle),One(Bottle),One(Tobacco),One(Perfume),One(Medicine),One(Perfume),One(Tobacco),
            One(Pills),One(Syringe),One(Plate),One(Cocaine),One(Pills)}},
        {{One(Pills),One(Medicine),One(Pills),One(Medicine),One(Pills),One(Plate),One(Plate),One(Syringe),One(Plate),One(Plate),
            One(Perfume),One(Tobacco)}},
        {{One(Mist),One(Shock),One(Light),One(Gas),One(Plate),One(Bottle),One(Bottle),One(Cocaine),One(Bottle),One(Bottle),
            Some(Cash,200,600),One(Tobacco)}}
    }};

    // The village market keeps its first two grocery rows. New rows cycle through the already imported products.
    inline constexpr FTable MarketGroceries={{
        {{One(Bottle),One(Bottle),One(Bottle),One(Bottle),One(Bottle),One(Tobacco),One(Tobacco),One(Tobacco),One(Perfume),One(Perfume)}},
        {{One(Bottle),One(Perfume),One(Perfume),One(Tobacco),One(Tobacco),One(Medicine),One(Tobacco),One(Bottle),One(Bottle),One(Medicine)}},
        {{One(Tea),One(Coffee),One(Rice),One(Milk),One(OliveOil),One(CannedBeans),One(Pasta),One(Oats),One(BottledWater),One(RedWine)}},
        {{One(OrangeJuice),One(Apple),One(Pear),One(Tangerine),One(Cabbage),One(Tea),One(Coffee),One(OliveOil),One(Pasta),One(BottledWater)}}
    }};

    inline constexpr FTable CameraShelf={{
        {{One(Camera),One(Perfume),One(Tobacco),Some(Cash,60,130)}},
    }};
    // The sample house has its own first visit. A camera alternates between the two shelves.
    constexpr const FSet* PurpleHouseSet(int Model,int Visit)
    {
        switch (Model)
        {
        case 0: return &Drawers.Sets[Visit%3];
        case 1: return &Nightstand.Sets[Visit%2 ? 1 : 3];
        case 2: return &Wardrobe.Sets[Visit%2 ? 1 : 2];
        case 3: return &Kitchen.Sets[Visit%2];
        case 4: return &Fridge.Sets[Visit%2 ? 3 : 0];
        case 5: return Visit%2 ? &Bookcase.Sets[0] : &CameraShelf.Sets[0];
        case 7: return &SmallSafe.Sets[Visit%2];
        default: return nullptr;
        }
    }

    // Furniture models as in Heists/HouseBlocks.inl. Null for scenery.
    constexpr const FTable* Find(int Model)
    {
        switch (Model)
        {
        case 0: return &Drawers;
        case 1: return &Nightstand;
        case 2: return &Wardrobe;
        case 3: return &Kitchen;
        case 4: return &Fridge;
        case 5: return &Bookcase;
        case 6: case 7: return &SmallSafe;
        case 8: case 23: return &LargeSafe;
        case 9: return &Register;
        case 10: return &ShopShelf;
        case 11: return &Display;
        case 12: return &Jewels;
        case 13: return &CashMachine;
        case 14: return &Locker;
        case 15: return &Filing;
        case 16: return &Desk;
        case 17: return &Pharmacy;
        case 18: return &Nursing;
        case 19: return &Evidence;
        case 20: return &Guns;
        case 21: return &Crate;
        case 22: return &Freight;
        case 25: return &GoldCart;
        case 64: return &MarketGroceries;
        default: return nullptr;
        }
    }
    constexpr int Sets(const FTable& Table)
    {
        int Count=0;
        while (Count<MostSets && Table.Sets[Count].Picks[0].Kind) ++Count;
        return Count;
    }
    // Twin counts the earlier pieces of the same model, so two alike never hold the same set on the first visit.
    constexpr const FSet* At(int Model,int Twin,int Visit)
    {
        const FTable* Table=Find(Model);
        return Table ? &Table->Sets[(Twin+Visit)%Sets(*Table)] : nullptr;
    }
}
