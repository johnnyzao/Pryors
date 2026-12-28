// Rules of the police file: what proves each charge, the totals and the saved line.
#ifdef RECORD_RULES
#include RECORD_RULES
#else
#include "../Source/Pryors/Core/PryorsRecordRules.h"
#endif
#include <cassert>
#include <cstdio>
#include <random>

#ifdef NDEBUG
#error Assertions must be enabled
#endif

using namespace PryorsRecord;

static bool Said(const FNight& N,int Charge)
{
    int Times=0;
    for (const FNote& Note : N.Notes) Times+=Note.What==Proven && Note.Value==Charge;
    assert(Times<2);
    return Times==1;
}
static int Sum(const FNight& N,int What)
{
    int Total=0;
    for (const FNote& Note : N.Notes) if (Note.What==What) Total+=Note.Value;
    return Total;
}
static FTake Loot(int Site,int Box,unsigned long long Cycle=1,int Kind=111) { FTake T; T.Site=Site; T.Box=Box; T.Cycle=Cycle; T.Kind=Kind; return T; }

int main()
{
    {   // The bank: emptied, quietly, alone. Half a cart proves nothing.
        FNight N;
        FTake T=Loot(36,15,1,GoldBar);
        T.bAlone=true;
        N.Take(T);
        assert(!Said(N,BankEmptied) && Sum(N,Heist)==1);
        T.bBoxEmpty=true;
        N.Take(T);
        assert(Said(N,BankEmptied) && Said(N,NoShots) && Said(N,BankAlone) && Sum(N,Heist)==1 && !Said(N,BankAndJewels));
        N.Take(Loot(32,0));
        assert(Said(N,BankAndJewels) && !Said(N,Displays));
    }
    {   // One shot and company.
        FNight N;
        N.Shot();
        FTake T=Loot(36,15);
        T.bBoxEmpty=true;
        N.Take(T);
        assert(Said(N,BankEmptied) && !Said(N,NoShots) && !Said(N,BankAlone));
    }
    {   // Four machines: the same stock counts once, a refilled one again.
        FNight N;
        N.Take(Loot(11,0)); N.Take(Loot(11,0)); N.Take(Loot(12,0)); N.Take(Loot(13,0));
        assert(!Said(N,CashMachines));
        N.Take(Loot(11,0,2));
        assert(Said(N,CashMachines) && Sum(N,Heist)==4 && !Sum(N,House));
    }
    {   // Displays of one stock only.
        FNight N;
        for (int I=0;I<3;++I) { FTake T=Loot(32,I); T.bBoxEmpty=true; N.Take(T); }
        FTake T=Loot(32,3,2); T.bBoxEmpty=true; N.Take(T);
        assert(!Said(N,Displays));
        for (int I=0;I<3;++I) { T.Box=I; N.Take(T); }
        assert(Said(N,Displays));
    }
    {   // The yacht, with and without the police knowing; the other single places.
        FNight N;
        FTake T=Loot(34,3); T.bAlarm=true; N.Take(T);
        assert(!Said(N,CaptainsSafe));
        T.bAlarm=false; N.Take(T);
        assert(Said(N,CaptainsSafe));
        N.Take(Loot(31,0)); assert(!Said(N,Medicine));
        N.Take(Loot(31,0,1,Antibiotics)); assert(Said(N,Medicine));
        N.Take(Loot(30,1)); assert(!Said(N,GunCabinet));
        N.Take(Loot(30,2)); assert(Said(N,GunCabinet));
        N.Take(Loot(26,0)); assert(!Said(N,WallSafe));
        N.Take(Loot(26,1)); assert(Said(N,WallSafe) && Sum(N,House)==1);
        N.Take(Loot(33,1)); assert(!Said(N,Container));
        N.Take(Loot(33,2)); assert(Said(N,Container));
        T=Loot(7,1); N.Take(T); assert(!Said(N,CornerStore));
        T.bSiteEmpty=true; N.Take(T); assert(Said(N,CornerStore));
        N.Enter(36); assert(!Said(N,StationPass));
        N.Enter(35); assert(Said(N,StationPass));
        N.Trunk(); assert(Said(N,FullTrunk));
    }
    {   // Cameras: this player switched them off, before going in.
        FNight N;
        FTake T=Loot(32,0); T.bCamerasOff=true; N.Take(T);
        assert(!Said(N,CamerasOff));
        N.SwitchCameras(); N.Take(Loot(32,0)); assert(!Said(N,CamerasOff));
        N.Take(T); assert(Said(N,CamerasOff));
    }
    {   // Twelve boxes of the same stock.
        FNight N;
        for (int I=0;I<=11;++I) N.Open(36,I,1);
        N.Open(36,12,2); N.Open(32,12,1);
        assert(!Said(N,DepositBoxes));
        for (int I=1;I<12;++I) N.Open(36,I,2);
        assert(Said(N,DepositBoxes));
    }
    {   // Alarms count when the loot is sold, once each, and an arrest takes them.
        FNight N;
        N.Ride(true); assert(!Said(N,Motorcycle));
        N.Raise(1,1); N.Raise(1,1); N.Raise(2,1);
        N.Ride(false); assert(!Said(N,Motorcycle));
        N.Ride(true); assert(Said(N,Motorcycle));
        N.Sell(0,0,true); assert(!Sum(N,Alarms));
        N.Sell(500,0,false); assert(Sum(N,Alarms)==2 && Sum(N,Sold)==500 && !Said(N,NoArmour) && !Said(N,GoldSold));
        N.Sell(500,1,true); assert(Sum(N,Alarms)==2 && Said(N,GoldSold) && !Said(N,NoArmour));
        N.Raise(3,1); N.Arrest(); N.Sell(1,0,true);
        assert(Sum(N,Alarms)==2 && Sum(N,Caught)==1 && !Said(N,NoArmour));
        N.Raise(4,1); N.Sell(1,0,true); assert(Said(N,NoArmour));
    }
    {   // The bridge and the car.
        FNight N;
        N.Bridge(2,false); assert(N.Notes.empty());
        N.Bridge(3,false); assert(Said(N,GoldBridge) && !Said(N,SirenBridge));
        N.Bridge(0,true); assert(Said(N,SirenBridge));
        const auto Before=N.Notes.size();
        N.Drive(11,0); N.Drive(11,0); N.Drive(11,4); assert(N.Notes.size()==Before+2);
        FFile F;
        assert(!F.Car && F.Write(N.Notes.back(),1222) && F.Model()==11 && F.Coat()==4 && !F.Write(N.Notes.back(),1222));
    }
    {   // Rare objects: the right place, far away and still standing.
        FNight N;
        const auto Far=[](int) { return true; };
        N.Take(Loot(1,0,1,120)); N.Take(Loot(2,2,1,GoldBar)); N.Escape(Far);
        assert(!Sum(N,Rare) && TrophyOf(120,1)<0);
        N.Take(Loot(32,0,1,120)); N.Take(Loot(36,15,1,GoldBar));
        N.Escape([](int) { return false; }); assert(!Sum(N,Rare));
        N.Escape([](int Site) { return Site==32; }); assert(Sum(N,Rare)==Necklace);
        N.Escape(Far); N.Escape(Far); assert(Sum(N,Rare)==Necklace+Ingot);
        N.Take(Loot(34,3,1,131)); N.Arrest(); N.Escape(Far);
        N.Take(Loot(34,3,1,131)); N.Fall(); N.Escape(Far); assert(Sum(N,Rare)==Necklace+Ingot);
        const int Kinds[TrophyCount][2]={{136,3},{116,29},{135,0},{132,30},{120,32},{127,33},{112,34},{130,36},{122,30},{65,5},{131,34},{133,35}};
        for (int I=0;I<TrophyCount;++I) assert(TrophyOf(Kinds[I][0],Kinds[I][1])==I);
        assert(TrophyOf(132,33)<0 && TrophyOf(127,34)<0);
    }
    {   // Burning: a full file, one object stays, and those that survived before.
        FFile F;
        assert(F.Write({Rare,Violin},1201) && !F.Write({Rare,Violin},1202) && F.Shelf[Violin].Day==1201);
        assert(!F.Write({Rare,TrophyCount},1201) && !F.CanBurn() && !F.Burn(Violin));
        F.Write({Rare,Bottle},1202); F.Write({Sold,999},1202); F.Write({Heist,1},1202); F.Write({Caught,1},1202); F.Write({Seen,5},1202);
        const auto Fill=[](FFile& Into) { for (int I=0;I<ChargeCount;++I) Into.Write({Proven,I},1203); };
        Fill(F);
        assert(F.CanBurn() && !F.Burn(Crown) && !F.Burn(-1) && !F.Burn(TrophyCount) && F.Number==1);
        const int Fame=F.Fame;
        assert(F.Burn(Violin) && F.Number==2 && F.Fame==Fame && !F.ProvenCount() && !F.Heists && !F.CaughtTimes && !F.Stolen && !F.Car && !F.Houses);
        assert(F.Shelf[Violin].File==1 && F.Shelf[Violin].Day==1201 && !F.Shelf[Bottle].Day && !F.CanKeep(Violin));
        assert(F.Choosing() && !F.Choose(NoTheme) && !F.Choose(ThemeCount));
        Fill(F); assert(F.ProvenCount()==ChargeCount-PerSheet && !F.CanBurn());
        assert(F.Choose(Driver) && !F.Choose(Ghost));
        Fill(F); assert(F.ProvenCount()==ChargeCount-PerSheet);
        for (int I=QuietJewels;I<EveryCharge;++I) F.Write({Proven,I},1203);
        assert(F.ProvenCount()==ChargeCount && !F.CanBurn());
        F.Write({Rare,Bottle},1204); assert(!F.Burn(Violin) && F.Burn(Bottle) && F.Shelf[Violin].File==1 && F.Shelf[Bottle].File==2 && F.Number==3 && F.Marks==1<<Driver && F.Burned()==(1|1<<Driver) && !F.Theme && F.Choosing());
        FFile Back; assert(Back.Decode(F.Encode()) && Back.Encode()==F.Encode());
    }
    {   // A file from before the shelf.
        std::string Old="1,3,11,2,4,9,1,5000,77,20";
        for (int I=0;I<ChargeCount;++I) Old+=I ? ",0" : ",1222";
        FFile F;
        assert(F.Decode(Old) && F.Number==3 && F.Houses==11 && F.Fame==77 && F.Day[0]==1222 && !F.Shelf[0].Day && F.Encode()[0]=='3' && !F.Choosing());
        assert(!F.Decode("2"+Old.substr(1)) && !F.Decode(Old+",0"));
        std::string Full=F.Encode();
        assert(!F.Decode("1"+Full.substr(1)) && !F.Decode("2"+Full.substr(1)));
        for (const char* Bad : {",3,0,0",",0,1,0",",0,8,0",",0,0,268435456"}) assert(!F.Decode(Full.substr(0,Full.size()-6)+Bad));
        assert(F.Decode(Full.substr(0,Full.size()-6)+",2,2,0") && F.Theme==Driver);
        // A file from before the themes.
        Full="2"+Full.substr(1,Full.size()-7);
        for (const char* Bad : {",0,1",",1222,3",",1300,0"}) assert(!F.Decode(Full.substr(0,Full.size()-4)+Bad));
        assert(F.Decode(Full.substr(0,Full.size()-4)+",1222,2"));
    }
    {   // Quiet nights: nobody called the police before the player was far away.
        const auto Far=[](int) { return true; };
        FNight N;
        N.Take(Loot(36,3)); N.Take(Loot(31,2)); N.Escape([](int) { return false; });
        assert(!Said(N,QuietBank));
        N.Hear(31,1); N.Escape(Far); assert(Said(N,QuietBank) && !Said(N,QuietHospital));
        N.Take(Loot(31,2,2)); N.Escape(Far); assert(Said(N,QuietHospital));
        for (int Site=0;Site<5;++Site) { if (Site==4) N.Hear(4,1); N.Take(Loot(Site,0)); N.Escape(Far); }
        assert(!Said(N,QuietHouses));
        N.Take(Loot(25,0)); N.Escape(Far); assert(Said(N,QuietHouses));
        N.Panel(25,1); N.Panel(25,1); N.Panel(26,1); assert(!Said(N,AlarmPanels));
        N.Panel(25,2); assert(Said(N,AlarmPanels));
        for (int I=0;I<4;++I) { assert(!Said(N,BlindCameras)); N.BreakCamera(); }
        assert(Said(N,BlindCameras));
        N.Sell(49999,0,false); assert(!Said(N,QuietSale)); N.Sell(1,0,false); assert(Said(N,QuietSale));
        FNight Loud;
        Loud.Raise(1,1); Loud.Sell(90000,0,false); assert(!Said(Loud,QuietSale));
        Loud.Shot();
        auto Safe=Loot(34,3); Loud.Take(Safe); assert(Said(Loud,CaptainsSafe) && !Said(Loud,QuietSafe));
        FNight Soft; Soft.Take(Safe); assert(Said(Soft,QuietSafe));
        for (int Box=0;Box<4;++Box) { auto G=Loot(32,Box); G.bBoxEmpty=true; Soft.Take(G); }
        assert(Said(Soft,QuietJewels) && Said(Soft,Displays));
        FNight Rang; Rang.Hear(32,1);
        for (int Box=0;Box<4;++Box) { auto G=Loot(32,Box); G.bBoxEmpty=true; Rang.Take(G); }
        assert(!Said(Rang,QuietJewels) && Said(Rang,Displays));
        // The police gave up, but they had been told, before this player arrived.
        FNight Late;
        for (int Site : {36,31,34}) { auto T=Loot(Site,3); T.bAlarm=true; Late.Take(T); }
        for (int Site=0;Site<5;++Site) { auto T=Loot(Site,0); T.bAlarm=true; Late.Take(T); }
        Late.Escape(Far);
        assert(!Said(Late,QuietBank) && !Said(Late,QuietHospital) && !Said(Late,QuietHouses) && !Said(Late,QuietSafe) && !Said(Late,CaptainsSafe));
        for (int Site : {25,26,27}) { Late.Hear(Site,1); Late.Panel(Site,1); }
        assert(!Said(Late,AlarmPanels));
    }
    {   // Getaways: one for each robbery, and different cars add up in the file of the driver.
        FNight N;
        N.Chase({1,7,0,1,false,true,false}); N.Chase({1,7,0,1,false,true,true});
        assert(Said(N,TrunkChase) && !Said(N,SquadOut));
        N.Chase({2,8,0,1,true,false,true}); assert(Said(N,SquadOut) && !Said(N,GoldBike) && !Said(N,ThreeChases));
        N.Chase({3,9,1,1,true,false,false}); assert(Said(N,GoldBike) && Said(N,ThreeChases));
        N.Bridge(1,false); assert(!Said(N,GoldSiren)); N.Bridge(1,true); assert(Said(N,GoldSiren) && !Said(N,GoldBridge));
        N.Steal(true); N.Steal(false); N.Sell(5,0,false); assert(!Said(N,PoliceCar));
        N.Steal(true); N.Sell(5,0,false); assert(Said(N,PoliceCar));
        N.Dock(true,false); N.Dock(false,true); assert(!Said(N,OnRims)); N.Dock(true,true); assert(Said(N,OnRims));
        FFile F;
        assert(!F.Write({Getaway,7},1201));
        F.Number=2; assert(F.Choose(Driver));
        for (int Car : {7,8,8,9,10}) F.Write({Getaway,Car},1201);
        assert(!F.ProvenCount() && F.Write({Getaway,11},1201) && F.Day[FiveCars-TrunkChase]==1201);
        F.Write({Proven,QuietBank},1201); F.Write({Proven,BankEmptied},1201); F.Write({Alarms,12},1201); assert(F.ProvenCount()==1);
    }
    {   // The file: dates stay, tens prove, fame only rises.
        FFile F;
        assert(F.Number==1 && !F.ProvenCount());
        assert(F.Write({Proven,Displays},1201) && !F.Write({Proven,Displays},1202) && F.Day[Displays]==1201 && F.Fame==FamePerCharge);
        for (int I=0;I<9;++I) F.Write({House,1},1202);
        assert(!F.Day[TenHouses]);
        F.Write({House,1},1203); F.Write({House,1},1204);
        assert(F.Day[TenHouses]==1203 && F.Houses==11);
        F.Write({Alarms,12},1204); assert(F.Day[TenAlarms]==1204);
        for (int I=0;I<Many;++I) F.Write({Job,1},1205);
        assert(F.Day[TenJobs]==1205);
        const int Fame=F.Fame;
        F.Write({Sold,150},1205); F.Write({Sold,50},1205); assert(F.Fame==Fame+2 && F.Stolen==200);
        for (const FNote Bad : {FNote{Proven,ChargeCount},FNote{Proven,-1},FNote{NoteCount,1},FNote{Sold,0},FNote{Seen,0}}) assert(!F.Write(Bad,1205));
        assert(!F.Write({Proven,0},1300) && !F.Write({Proven,0},0));
        F.Write({Sold,Most},1205); F.Write({Sold,Most},1205); assert(F.Stolen==Most && F.Fame<=Most);
        FFile Back;
        assert(Back.Decode(F.Encode()) && Back.Encode()==F.Encode());
        const std::string Good=Back.Encode();
        for (const char* Bad : {"","1","2,1","1,,","x"}) assert(!Back.Decode(Bad) && Back.Encode()==Good);
        assert(!Back.Decode(Good+",0") && !Back.Decode("4"+Good.substr(1)) && Back.Encode()==Good);
    }
    // Random notes and broken lines.
    std::mt19937 Rng(24);
    const auto Up=[&Rng](int To) { return int(Rng()%unsigned(To)); };
    for (int Run=0;Run<3000;++Run)
    {
        FFile F;
        int Fame=0,Count=0;
        for (int I=0;I<60;++I)
        {
            F.Write({Up(NoteCount+1),Up(30)},100*(1+Up(12))+1+Up(28));
            assert(F.Fame>=Fame && F.ProvenCount()>=Count);
            Fame=F.Fame; Count=F.ProvenCount();
        }
        std::string Line=F.Encode();
        FFile Back;
        assert(Back.Decode(Line) && Back.Encode()==Line);
        Line[std::size_t(Up(int(Line.size())))]=char(32+Up(95));
        FFile Other;
        if (Other.Decode(Line)) { FFile Third; assert(Third.Decode(Other.Encode())); }
    }
    std::puts("RECORD_RULES ok");
}
