// Generated from the loaded FVC face order. Include after FSurface.
namespace Workshop12
{




struct FRun { int32 First,End; };
static bool Has(const FRun* Runs,int32 Count,int32 Face)
{
    int32 Lo=0;
    while (Lo<Count)
    {
        const int32 M=(Lo+Count)/2;
        if (Runs[M].End<=Face) Lo=M+1; else Count=M;
    }
    return Runs[Lo].First<=Face && Face<Runs[Lo].End;
}
static bool Wing(FName Part,int32 Level,int32 Face)
{
    return 0;
}
static bool Rim(FName Part,int32 Level,int32 Face)
{
    if (Level==0 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,760},{920,952},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,760},{920,952},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,760},{920,952},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,760},{920,952},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,634},{781,804},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,634},{781,804},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,634},{784,805},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,634},{784,806},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,406},{493,516},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,403},{490,512},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,406},{492,513},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,413},{499,521},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,303},{364,384},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,305},{365,385},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,298},{358,378},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,295},{353,373},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    return 0;
}
static bool Tyre(FName Part,int32 Level,int32 Face)
{
    if (Level==0 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{1034,1538},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{1034,1538},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{1034,1538},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{1034,1538},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{854,1332},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{854,1328},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{855,1333},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{856,1334},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{552,977},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{549,974},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{550,975},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{558,984},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{405,636},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{402,630},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{395,620},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{390,624},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 1;
        }
        return 0;
    }
    return 0;
}
static uint8 Zone(FName Part,int32 Level,int32 Face)
{
    if (Level==0 && Part=="Body")
    {
        {
            static constexpr FRun R[]={{2975,2976},{2992,2994},{2995,2998},{3002,3008},{3011,3014},{3019,3023},{3024,3032},{3034,3039},{3040,3047},{3050,3051},{3055,3056},{3058,3060},{3071,3079},{3080,3081},{3084,3090},{3091,3093},{3096,3097},{3100,3102},{3103,3104},{3604,3605},{3710,3711},{3712,3734},{3735,3785},{3786,4005},{4012,4053},{4055,4068},{4069,4090},{4189,4203},{5217,5303},{16567,16568},{16584,16586},{16587,16590},{16594,16600},{16603,16606},{16611,16615},{16616,16624},{16626,16631},{16632,16639},{16642,16643},{16647,16648},{16650,16652},{16663,16671},{16672,16673},{16676,16682},{16683,16685},{16688,16689},{16692,16694},{16695,16696},{17196,17197},{17302,17303},{17304,17326},{17327,17377},{17378,17597},{17604,17645},{17647,17660},{17661,17682},{17781,17795},{18809,18895},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 2;
        }
        {
            static constexpr FRun R[]={{9922,10416},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{506,521},{8361,9922},{14098,14113},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,168},{280,696},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,168},{280,696},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,168},{280,696},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==0 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,168},{280,696},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==0 && Part=="Front-1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==0 && Part=="Front1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==0 && Part=="Rear-1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==0 && Part=="Rear1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==1 && Part=="Body")
    {
        {
            static constexpr FRun R[]={{8883,8884},{8887,8888},{8889,8892},{8893,8896},{8899,8902},{9058,9059},{9060,9089},{9093,9095},{9097,9102},{9128,9130},{9735,9748},{11805,11806},{11813,11814},{11815,11820},{11821,11822},{11824,11826},{11828,11829},{11985,11995},{11996,12023},{12024,12025},{12026,12031},{12057,12060},{12670,12699},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 2;
        }
        {
            static constexpr FRun R[]={{4633,4997},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{1012,1027},{3098,4633},{6918,6933},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,168},{224,615},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,168},{224,615},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,168},{224,615},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==1 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,168},{224,615},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==1 && Part=="Front-1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==1 && Part=="Front1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==1 && Part=="Rear-1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==1 && Part=="Rear1")
    {
        {
            static constexpr FRun R[]={{76,88},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{12,76},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==2 && Part=="Body")
    {
        {
            static constexpr FRun R[]={{1333,1334},{1335,1337},{1338,1339},{1341,1345},{1346,1347},{1349,1350},{1351,1352},{1356,1360},{1361,1362},{1363,1365},{1366,1367},{1547,1549},{1550,1576},{1578,1581},{1582,1585},{1629,1632},{1765,1774},{4691,4694},{4696,4698},{4699,4706},{4707,4709},{4711,4712},{4717,4718},{4719,4720},{4721,4722},{4724,4726},{4875,4876},{4912,4915},{4916,4943},{4945,4946},{4947,4950},{4951,4952},{4991,4993},{5137,5148},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 2;
        }
        {
            static constexpr FRun R[]={{3014,3068},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{782,784},{2470,3014},{4097,4099},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,98},{145,391},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,97},{143,389},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,98},{145,391},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==2 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,103},{153,399},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==2 && Part=="Front-1")
    {
        {
            static constexpr FRun R[]={{3,11},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==2 && Part=="Front1")
    {
        {
            static constexpr FRun R[]={{3,11},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==2 && Part=="Rear-1")
    {
        {
            static constexpr FRun R[]={{0,8},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==2 && Part=="Rear1")
    {
        {
            static constexpr FRun R[]={{3,13},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==3 && Part=="Body")
    {
        {
            static constexpr FRun R[]={{882,888},{892,893},{895,896},{897,899},{1016,1040},{1080,1081},{1177,1179},{3036,3038},{3039,3042},{3050,3052},{3055,3057},{3173,3197},{3198,3199},{3346,3352},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 2;
        }
        {
            static constexpr FRun R[]={{1966,1980},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 3;
        }
        {
            static constexpr FRun R[]={{569,570},{1626,1966},{2687,2688},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_DE")
    {
        {
            static constexpr FRun R[]={{0,83},{115,289},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_DD")
    {
        {
            static constexpr FRun R[]={{0,82},{112,293},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_TE")
    {
        {
            static constexpr FRun R[]={{0,80},{111,284},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==3 && Part=="Roda_TD")
    {
        {
            static constexpr FRun R[]={{0,76},{107,281},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 4;
        }
        return 0;
    }
    if (Level==3 && Part=="Front-1")
    {
        {
            static constexpr FRun R[]={{0,7},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==3 && Part=="Front1")
    {
        {
            static constexpr FRun R[]={{0,7},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==3 && Part=="Rear-1")
    {
        {
            static constexpr FRun R[]={{0,5},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    if (Level==3 && Part=="Rear1")
    {
        {
            static constexpr FRun R[]={{0,6},{2147483647,2147483647}};
            if (Has(R,UE_ARRAY_COUNT(R)-1,Face)) return 5;
        }
        return 0;
    }
    return 0;
}
static void Parts(FSurface& S,const FPart& Part,const FKoukiBuild& Build)
{
    if (Build.bLip && Part.Name=="Body")
    {
        static const FVector3f V[]={
            {221.058f,-80.000f,14.310f},
            {225.100f,-72.000f,18.610f},
            {220.058f,-80.000f,18.610f},
            {226.100f,-72.000f,14.310f},
            {236.100f,-72.000f,18.010f},
            {231.058f,-80.000f,18.010f},
            {238.400f,-72.000f,15.410f},
            {233.358f,-80.000f,15.410f},
            {238.100f,-72.000f,14.310f},
            {233.058f,-80.000f,14.310f},
            {235.210f,-64.000f,18.610f},
            {236.210f,-64.000f,14.310f},
            {246.210f,-64.000f,18.010f},
            {248.510f,-64.000f,15.410f},
            {248.210f,-64.000f,14.310f},
            {241.176f,-56.000f,18.610f},
            {242.176f,-56.000f,14.310f},
            {252.176f,-56.000f,18.010f},
            {254.476f,-56.000f,15.410f},
            {254.176f,-56.000f,14.310f},
            {245.459f,-48.000f,18.600f},
            {246.459f,-48.000f,14.300f},
            {256.459f,-48.000f,18.000f},
            {258.759f,-48.000f,15.400f},
            {258.459f,-48.000f,14.300f},
            {248.502f,-40.000f,18.600f},
            {249.502f,-40.000f,14.300f},
            {259.502f,-40.000f,18.000f},
            {261.802f,-40.000f,15.400f},
            {261.502f,-40.000f,14.300f},
            {250.893f,-32.000f,18.600f},
            {251.893f,-32.000f,14.300f},
            {261.893f,-32.000f,18.000f},
            {264.193f,-32.000f,15.400f},
            {263.893f,-32.000f,14.300f},
            {252.747f,-24.000f,18.600f},
            {253.747f,-24.000f,14.300f},
            {263.747f,-24.000f,18.000f},
            {266.047f,-24.000f,15.400f},
            {265.747f,-24.000f,14.300f},
            {254.088f,-16.000f,18.600f},
            {255.088f,-16.000f,14.300f},
            {265.088f,-16.000f,18.000f},
            {267.388f,-16.000f,15.400f},
            {267.088f,-16.000f,14.300f},
            {254.871f,-8.000f,18.600f},
            {255.871f,-8.000f,14.300f},
            {265.871f,-8.000f,18.000f},
            {268.171f,-8.000f,15.400f},
            {267.871f,-8.000f,14.300f},
            {255.160f,0.000f,18.600f},
            {256.160f,0.000f,14.300f},
            {266.160f,0.000f,18.000f},
            {268.460f,0.000f,15.400f},
            {268.160f,0.000f,14.300f},
            {254.869f,8.000f,18.600f},
            {255.869f,8.000f,14.300f},
            {265.869f,8.000f,18.000f},
            {268.169f,8.000f,15.400f},
            {267.869f,8.000f,14.300f},
            {254.086f,16.000f,18.600f},
            {255.086f,16.000f,14.300f},
            {265.086f,16.000f,18.000f},
            {267.386f,16.000f,15.400f},
            {267.086f,16.000f,14.300f},
            {252.743f,24.000f,18.600f},
            {253.743f,24.000f,14.300f},
            {263.743f,24.000f,18.000f},
            {266.043f,24.000f,15.400f},
            {265.743f,24.000f,14.300f},
            {250.887f,32.000f,18.600f},
            {251.887f,32.000f,14.300f},
            {261.887f,32.000f,18.000f},
            {264.187f,32.000f,15.400f},
            {263.887f,32.000f,14.300f},
            {248.496f,40.000f,18.600f},
            {249.496f,40.000f,14.300f},
            {259.496f,40.000f,18.000f},
            {261.796f,40.000f,15.400f},
            {261.496f,40.000f,14.300f},
            {245.450f,48.000f,18.600f},
            {246.450f,48.000f,14.300f},
            {256.450f,48.000f,18.000f},
            {258.750f,48.000f,15.400f},
            {258.450f,48.000f,14.300f},
            {241.164f,56.000f,18.610f},
            {242.164f,56.000f,14.310f},
            {252.164f,56.000f,18.010f},
            {254.464f,56.000f,15.410f},
            {254.164f,56.000f,14.310f},
            {235.196f,64.000f,18.610f},
            {236.196f,64.000f,14.310f},
            {246.196f,64.000f,18.010f},
            {248.496f,64.000f,15.410f},
            {248.196f,64.000f,14.310f},
            {225.092f,72.000f,18.610f},
            {226.092f,72.000f,14.310f},
            {236.092f,72.000f,18.010f},
            {238.392f,72.000f,15.410f},
            {238.092f,72.000f,14.310f},
            {220.037f,80.000f,18.610f},
            {221.037f,80.000f,14.310f},
            {231.037f,80.000f,18.010f},
            {233.337f,80.000f,15.410f},
            {233.037f,80.000f,14.310f}};
        static constexpr uint8 T[][3]={
            {0,1,2},
            {0,3,1},
            {2,4,5},
            {2,1,4},
            {5,6,7},
            {5,4,6},
            {7,8,9},
            {7,6,8},
            {9,3,0},
            {9,8,3},
            {2,5,7},
            {2,7,9},
            {2,9,0},
            {3,10,1},
            {3,11,10},
            {1,12,4},
            {1,10,12},
            {4,13,6},
            {4,12,13},
            {6,14,8},
            {6,13,14},
            {8,11,3},
            {8,14,11},
            {11,15,10},
            {11,16,15},
            {10,17,12},
            {10,15,17},
            {12,18,13},
            {12,17,18},
            {13,19,14},
            {13,18,19},
            {14,16,11},
            {14,19,16},
            {16,20,15},
            {16,21,20},
            {15,22,17},
            {15,20,22},
            {17,23,18},
            {17,22,23},
            {18,24,19},
            {18,23,24},
            {19,21,16},
            {19,24,21},
            {21,25,20},
            {21,26,25},
            {20,27,22},
            {20,25,27},
            {22,28,23},
            {22,27,28},
            {23,29,24},
            {23,28,29},
            {24,26,21},
            {24,29,26},
            {26,30,25},
            {26,31,30},
            {25,32,27},
            {25,30,32},
            {27,33,28},
            {27,32,33},
            {28,34,29},
            {28,33,34},
            {29,31,26},
            {29,34,31},
            {31,35,30},
            {31,36,35},
            {30,37,32},
            {30,35,37},
            {32,38,33},
            {32,37,38},
            {33,39,34},
            {33,38,39},
            {34,36,31},
            {34,39,36},
            {36,40,35},
            {36,41,40},
            {35,42,37},
            {35,40,42},
            {37,43,38},
            {37,42,43},
            {38,44,39},
            {38,43,44},
            {39,41,36},
            {39,44,41},
            {41,45,40},
            {41,46,45},
            {40,47,42},
            {40,45,47},
            {42,48,43},
            {42,47,48},
            {43,49,44},
            {43,48,49},
            {44,46,41},
            {44,49,46},
            {46,50,45},
            {46,51,50},
            {45,52,47},
            {45,50,52},
            {47,53,48},
            {47,52,53},
            {48,54,49},
            {48,53,54},
            {49,51,46},
            {49,54,51},
            {51,55,50},
            {51,56,55},
            {50,57,52},
            {50,55,57},
            {52,58,53},
            {52,57,58},
            {53,59,54},
            {53,58,59},
            {54,56,51},
            {54,59,56},
            {56,60,55},
            {56,61,60},
            {55,62,57},
            {55,60,62},
            {57,63,58},
            {57,62,63},
            {58,64,59},
            {58,63,64},
            {59,61,56},
            {59,64,61},
            {61,65,60},
            {61,66,65},
            {60,67,62},
            {60,65,67},
            {62,68,63},
            {62,67,68},
            {63,69,64},
            {63,68,69},
            {64,66,61},
            {64,69,66},
            {66,70,65},
            {66,71,70},
            {65,72,67},
            {65,70,72},
            {67,73,68},
            {67,72,73},
            {68,74,69},
            {68,73,74},
            {69,71,66},
            {69,74,71},
            {71,75,70},
            {71,76,75},
            {70,77,72},
            {70,75,77},
            {72,78,73},
            {72,77,78},
            {73,79,74},
            {73,78,79},
            {74,76,71},
            {74,79,76},
            {76,80,75},
            {76,81,80},
            {75,82,77},
            {75,80,82},
            {77,83,78},
            {77,82,83},
            {78,84,79},
            {78,83,84},
            {79,81,76},
            {79,84,81},
            {81,85,80},
            {81,86,85},
            {80,87,82},
            {80,85,87},
            {82,88,83},
            {82,87,88},
            {83,89,84},
            {83,88,89},
            {84,86,81},
            {84,89,86},
            {86,90,85},
            {86,91,90},
            {85,92,87},
            {85,90,92},
            {87,93,88},
            {87,92,93},
            {88,94,89},
            {88,93,94},
            {89,91,86},
            {89,94,91},
            {91,95,90},
            {91,96,95},
            {90,97,92},
            {90,95,97},
            {92,98,93},
            {92,97,98},
            {93,99,94},
            {93,98,99},
            {94,96,91},
            {94,99,96},
            {96,100,95},
            {96,101,100},
            {95,102,97},
            {95,100,102},
            {97,103,98},
            {97,102,103},
            {98,104,99},
            {98,103,104},
            {99,101,96},
            {99,104,101},
            {100,103,102},
            {100,104,103},
            {100,101,104}};
        for (const auto& I:T)
        {
            const auto& A=V[I[0]]; const auto& B=V[I[1]]; const auto& C=V[I[2]];
            S.Triangle(A,B,C,FVector3f::CrossProduct(C-A,B-A));
        }
    }
    if (Build.bSkirts && Part.Name=="Body")
    {
        static const FVector3f V[]={
            {-99.000f,-82.223f,14.300f},
            {-71.250f,-80.797f,20.005f},
            {-99.000f,-81.223f,20.100f},
            {-71.250f,-81.797f,14.300f},
            {-71.250f,-88.797f,19.705f},
            {-99.000f,-89.223f,19.800f},
            {-71.250f,-92.297f,15.600f},
            {-99.000f,-92.723f,15.600f},
            {-71.250f,-92.097f,14.300f},
            {-99.000f,-92.523f,14.300f},
            {-43.500f,-80.975f,19.888f},
            {-43.500f,-81.975f,14.300f},
            {-43.500f,-88.975f,19.588f},
            {-43.500f,-92.475f,15.600f},
            {-43.500f,-92.275f,14.300f},
            {-15.750f,-81.096f,19.666f},
            {-15.750f,-82.096f,14.300f},
            {-15.750f,-89.096f,19.366f},
            {-15.750f,-92.596f,15.600f},
            {-15.750f,-92.396f,14.300f},
            {12.000f,-81.654f,19.444f},
            {12.000f,-82.654f,14.300f},
            {12.000f,-89.654f,19.144f},
            {12.000f,-93.154f,15.600f},
            {12.000f,-92.954f,14.300f},
            {39.750f,-81.568f,19.261f},
            {39.750f,-82.568f,14.300f},
            {39.750f,-89.568f,18.961f},
            {39.750f,-93.068f,15.600f},
            {39.750f,-92.868f,14.300f},
            {67.500f,-80.500f,19.150f},
            {67.500f,-81.500f,14.300f},
            {67.500f,-88.500f,18.850f},
            {67.500f,-92.000f,15.600f},
            {67.500f,-91.800f,14.300f},
            {95.250f,-80.500f,19.100f},
            {95.250f,-81.500f,14.300f},
            {95.250f,-88.500f,18.800f},
            {95.250f,-92.000f,15.600f},
            {95.250f,-91.800f,14.300f},
            {123.000f,-81.656f,19.100f},
            {123.000f,-82.656f,14.300f},
            {123.000f,-89.656f,18.800f},
            {123.000f,-93.156f,15.600f},
            {123.000f,-92.956f,14.300f}};
        static constexpr uint8 T[][3]={
            {0,1,2},
            {0,3,1},
            {2,4,5},
            {2,1,4},
            {5,6,7},
            {5,4,6},
            {7,8,9},
            {7,6,8},
            {9,3,0},
            {9,8,3},
            {2,5,7},
            {2,7,9},
            {2,9,0},
            {3,10,1},
            {3,11,10},
            {1,12,4},
            {1,10,12},
            {4,13,6},
            {4,12,13},
            {6,14,8},
            {6,13,14},
            {8,11,3},
            {8,14,11},
            {11,15,10},
            {11,16,15},
            {10,17,12},
            {10,15,17},
            {12,18,13},
            {12,17,18},
            {13,19,14},
            {13,18,19},
            {14,16,11},
            {14,19,16},
            {16,20,15},
            {16,21,20},
            {15,22,17},
            {15,20,22},
            {17,23,18},
            {17,22,23},
            {18,24,19},
            {18,23,24},
            {19,21,16},
            {19,24,21},
            {21,25,20},
            {21,26,25},
            {20,27,22},
            {20,25,27},
            {22,28,23},
            {22,27,28},
            {23,29,24},
            {23,28,29},
            {24,26,21},
            {24,29,26},
            {26,30,25},
            {26,31,30},
            {25,32,27},
            {25,30,32},
            {27,33,28},
            {27,32,33},
            {28,34,29},
            {28,33,34},
            {29,31,26},
            {29,34,31},
            {31,35,30},
            {31,36,35},
            {30,37,32},
            {30,35,37},
            {32,38,33},
            {32,37,38},
            {33,39,34},
            {33,38,39},
            {34,36,31},
            {34,39,36},
            {36,40,35},
            {36,41,40},
            {35,42,37},
            {35,40,42},
            {37,43,38},
            {37,42,43},
            {38,44,39},
            {38,43,44},
            {39,41,36},
            {39,44,41},
            {40,43,42},
            {40,44,43},
            {40,41,44}};
        for (const auto& I:T)
        {
            const auto& A=V[I[0]]; const auto& B=V[I[1]]; const auto& C=V[I[2]];
            S.Triangle(A,B,C,FVector3f::CrossProduct(C-A,B-A));
        }
    }
    if (Build.bSpoiler && Part.Name=="Boot")
    {
        static const FVector3f V[]={
            {-239.000f,-39.000f,118.000f},
            {-236.000f,-39.000f,102.400f},
            {-236.000f,-35.000f,102.400f},
            {-239.000f,-35.000f,118.000f},
            {-226.000f,-39.000f,102.400f},
            {-226.000f,-35.000f,102.400f},
            {-230.000f,-39.000f,118.000f},
            {-230.000f,-35.000f,118.000f}};
        static constexpr uint8 T[][3]={
            {0,1,2},
            {0,2,3},
            {1,4,5},
            {1,5,2},
            {4,6,7},
            {4,7,5},
            {6,0,3},
            {6,3,7},
            {1,6,4},
            {1,0,6},
            {2,5,7},
            {2,7,3}};
        for (const auto& I:T)
        {
            const auto& A=V[I[0]]; const auto& B=V[I[1]]; const auto& C=V[I[2]];
            S.Triangle(A,B,C,FVector3f::CrossProduct(C-A,B-A));
        }
    }
    if (Build.bSkirts && Part.Name=="Body")
    {
        static const FVector3f V[]={
            {-99.000f,82.223f,14.300f},
            {-99.000f,81.223f,20.100f},
            {-71.250f,80.797f,20.005f},
            {-71.250f,81.797f,14.300f},
            {-99.000f,89.223f,19.800f},
            {-71.250f,88.797f,19.705f},
            {-99.000f,92.723f,15.600f},
            {-71.250f,92.297f,15.600f},
            {-99.000f,92.523f,14.300f},
            {-71.250f,92.097f,14.300f},
            {-43.500f,80.975f,19.888f},
            {-43.500f,81.975f,14.300f},
            {-43.500f,88.975f,19.588f},
            {-43.500f,92.475f,15.600f},
            {-43.500f,92.275f,14.300f},
            {-15.750f,81.096f,19.666f},
            {-15.750f,82.096f,14.300f},
            {-15.750f,89.096f,19.366f},
            {-15.750f,92.596f,15.600f},
            {-15.750f,92.396f,14.300f},
            {12.000f,81.654f,19.444f},
            {12.000f,82.654f,14.300f},
            {12.000f,89.654f,19.144f},
            {12.000f,93.154f,15.600f},
            {12.000f,92.954f,14.300f},
            {39.750f,81.568f,19.261f},
            {39.750f,82.568f,14.300f},
            {39.750f,89.568f,18.961f},
            {39.750f,93.068f,15.600f},
            {39.750f,92.868f,14.300f},
            {67.500f,80.500f,19.150f},
            {67.500f,81.500f,14.300f},
            {67.500f,88.500f,18.850f},
            {67.500f,92.000f,15.600f},
            {67.500f,91.800f,14.300f},
            {95.250f,80.500f,19.100f},
            {95.250f,81.500f,14.300f},
            {95.250f,88.500f,18.800f},
            {95.250f,92.000f,15.600f},
            {95.250f,91.800f,14.300f},
            {123.000f,81.656f,19.100f},
            {123.000f,82.656f,14.300f},
            {123.000f,89.656f,18.800f},
            {123.000f,93.156f,15.600f},
            {123.000f,92.956f,14.300f}};
        static constexpr uint8 T[][3]={
            {0,1,2},
            {0,2,3},
            {1,4,5},
            {1,5,2},
            {4,6,7},
            {4,7,5},
            {6,8,9},
            {6,9,7},
            {8,0,3},
            {8,3,9},
            {1,6,4},
            {1,8,6},
            {1,0,8},
            {3,2,10},
            {3,10,11},
            {2,5,12},
            {2,12,10},
            {5,7,13},
            {5,13,12},
            {7,9,14},
            {7,14,13},
            {9,3,11},
            {9,11,14},
            {11,10,15},
            {11,15,16},
            {10,12,17},
            {10,17,15},
            {12,13,18},
            {12,18,17},
            {13,14,19},
            {13,19,18},
            {14,11,16},
            {14,16,19},
            {16,15,20},
            {16,20,21},
            {15,17,22},
            {15,22,20},
            {17,18,23},
            {17,23,22},
            {18,19,24},
            {18,24,23},
            {19,16,21},
            {19,21,24},
            {21,20,25},
            {21,25,26},
            {20,22,27},
            {20,27,25},
            {22,23,28},
            {22,28,27},
            {23,24,29},
            {23,29,28},
            {24,21,26},
            {24,26,29},
            {26,25,30},
            {26,30,31},
            {25,27,32},
            {25,32,30},
            {27,28,33},
            {27,33,32},
            {28,29,34},
            {28,34,33},
            {29,26,31},
            {29,31,34},
            {31,30,35},
            {31,35,36},
            {30,32,37},
            {30,37,35},
            {32,33,38},
            {32,38,37},
            {33,34,39},
            {33,39,38},
            {34,31,36},
            {34,36,39},
            {36,35,40},
            {36,40,41},
            {35,37,42},
            {35,42,40},
            {37,38,43},
            {37,43,42},
            {38,39,44},
            {38,44,43},
            {39,36,41},
            {39,41,44},
            {40,42,43},
            {40,43,44},
            {40,44,41}};
        for (const auto& I:T)
        {
            const auto& A=V[I[0]]; const auto& B=V[I[1]]; const auto& C=V[I[2]];
            S.Triangle(A,B,C,FVector3f::CrossProduct(C-A,B-A));
        }
    }
    if (Build.bSpoiler && Part.Name=="Boot")
    {
        static const FVector3f V[]={
            {-239.000f,35.000f,118.000f},
            {-236.000f,35.000f,102.400f},
            {-236.000f,39.000f,102.400f},
            {-239.000f,39.000f,118.000f},
            {-226.000f,35.000f,102.400f},
            {-226.000f,39.000f,102.400f},
            {-230.000f,35.000f,118.000f},
            {-230.000f,39.000f,118.000f}};
        static constexpr uint8 T[][3]={
            {0,1,2},
            {0,2,3},
            {1,4,5},
            {1,5,2},
            {4,6,7},
            {4,7,5},
            {6,0,3},
            {6,3,7},
            {1,6,4},
            {1,0,6},
            {2,5,7},
            {2,7,3}};
        for (const auto& I:T)
        {
            const auto& A=V[I[0]]; const auto& B=V[I[1]]; const auto& C=V[I[2]];
            S.Triangle(A,B,C,FVector3f::CrossProduct(C-A,B-A));
        }
    }
    if (Build.bSpoiler && Part.Name=="Boot")
    {
        static const FVector3f V[]={
            {-248.000f,-64.500f,119.700f},
            {-248.000f,-41.000f,120.200f},
            {-248.000f,-64.500f,121.900f},
            {-248.000f,-41.000f,118.000f},
            {-228.000f,-41.000f,118.800f},
            {-228.000f,-64.500f,120.500f},
            {-228.000f,-41.000f,117.000f},
            {-228.000f,-64.500f,118.700f},
            {-248.000f,41.000f,120.200f},
            {-248.000f,41.000f,118.000f},
            {-228.000f,41.000f,118.800f},
            {-228.000f,41.000f,117.000f},
            {-248.000f,64.500f,121.900f},
            {-248.000f,64.500f,119.700f},
            {-228.000f,64.500f,120.500f},
            {-228.000f,64.500f,118.700f}};
        static constexpr uint8 T[][3]={
            {0,1,2},
            {0,3,1},
            {2,4,5},
            {2,1,4},
            {5,6,7},
            {5,4,6},
            {7,3,0},
            {7,6,3},
            {2,5,7},
            {2,7,0},
            {3,8,1},
            {3,9,8},
            {1,10,4},
            {1,8,10},
            {4,11,6},
            {4,10,11},
            {6,9,3},
            {6,11,9},
            {9,12,8},
            {9,13,12},
            {8,14,10},
            {8,12,14},
            {10,15,11},
            {10,14,15},
            {11,13,9},
            {11,15,13},
            {12,15,14},
            {12,13,15}};
        for (const auto& I:T)
        {
            const auto& A=V[I[0]]; const auto& B=V[I[1]]; const auto& C=V[I[2]];
            S.Triangle(A,B,C,FVector3f::CrossProduct(C-A,B-A));
        }
    }
    S.End(TEXT("gasket"));
}
}
