#include "PryorsHomeSecurity.h"

// The rules stay for the trial raid and for homes saved with devices. The page left the computer on 25 December 2026.
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeSecurityTest,"Pryors.Home.Security",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeSecurityTest::RunTest(const FString&)
{
    using namespace PryorsHomeSecurity;
    FBase Base,Copy;
    Base.Credits=100000;
    TestTrue(TEXT("Nothing without the plot"),!Install(Base,Keypad,0) && !Hide(Base,1) && Base.Credits==100000);
    Base.House=1;
    const FString Plain=Base.Encode();
    TestTrue(TEXT("A home without devices reads as before"),Copy.Decode(Plain) && Copy.Encode()==Plain && !Any(Copy.Security));
    TestTrue(TEXT("The changing code is not sold"),Install(Base,Remote,0) && !Install(Base,Rolling,0) && Base.Credits==90000 && Used(Base.Security)==1);
    TestTrue(TEXT("Two sensors"),Install(Base,Sensor,0) && Install(Base,Sensor,3) && !Install(Base,Sensor,3) && Base.Credits==80000);
    TestTrue(TEXT("Three spaces in phase 1"),Stops(Base,Keypad,0)==EStop::Full && !Install(Base,Keypad,0) && Base.Credits==80000);
    TestTrue(TEXT("Saved whole"),Copy.Decode(Base.Encode()) && Copy.Encode()==Base.Encode() && At(Copy.Security,Sensor,3) && !At(Copy.Security,Sensor,1));
    TestTrue(TEXT("Moving is free"),TakeOut(Base,Sensor,3) && Install(Base,Sensor,1) && Base.Credits==80000 && Base.Security.Owned[Sensor]==2);
    {
        const FString Old=TEXT("1000,0,0,0,0,0,0,0,0,0,0,1,0,0,,");
        TestTrue(TEXT("Whoever had the code gets the money back"),Copy.Decode(Old+TEXT("00000011110000000")) && Copy.Credits==11000 && !Copy.Security.Owned[Rolling] && At(Copy.Security,Remote,0));
        TestTrue(TEXT("Also when it was put away and nothing else is left"),Copy.Decode(Old+TEXT("00000000100000000.490168.1")) && Copy.Credits==11000 && !Any(Copy.Security) && !Copy.Security.Due);
    }
    TestTrue(TEXT("Taken out is kept"),TakeOut(Base,Remote,0) && Copy.Decode(Base.Encode()) && Copy.Security.Owned[Remote]==1 && !At(Copy.Security,Remote,0));
    TestTrue(TEXT("Hiding places of phase 1"),Hide(Base,3) && !Hide(Base,4) && Copy.Decode(Base.Encode()) && Copy.Security.Unit==3);
    Base.House=3;
    TestTrue(TEXT("Hiding places of phase 3"),Hide(Base,5) && !Hide(Base,6));
    Base.Credits=4999;
    TestTrue(TEXT("Too little money"),Stops(Base,Keypad,0)==EStop::Money && !Install(Base,Keypad,0));
    Base.Credits=1000000;
    TestTrue(TEXT("Third sensor, never a fourth"),Install(Base,Sensor,2) && Stops(Base,Sensor,3)==EStop::NoMore);
    TestTrue(TEXT("One fake terminal"),Install(Base,Decoy,2) && Stops(Base,Decoy,0)==EStop::NoMore && Install(Base,Split,0) && Install(Base,Battery,0) && Install(Base,Camera,1));
    TestTrue(TEXT("Seven spaces"),Used(Base.Security)==7 && Stops(Base,Keypad,0)==EStop::Full && Base.Credits==930000);
    const FString Full=Base.Encode();
    TestTrue(TEXT("Seven devices saved"),Copy.Decode(Full) && Copy.Encode()==Full);
    const FString Head=TEXT("0,0,0,0,0,0,0,0,0,0,0,1,0,0,,");
    TestTrue(TEXT("Known text"),Copy.Decode(Head+TEXT("11000000000000000")));
    // Too short, bad digit, more owned than there are, installed without owning, code without remote, unknown hiding place, empty.
    for (const TCHAR* Bad : {TEXT("1100"),TEXT("1100000000000000x"),TEXT("21000000000000000"),TEXT("01000000000000000"),
        TEXT("00000000110000000"),TEXT("11000000000000004"),TEXT("00000000000000000")})
        TestFalse(TEXT("Broken text"),Copy.Decode(Head+Bad));
    for (const TCHAR* Bad : {TEXT("."),TEXT(".5"),TEXT(".0.0"),TEXT(".-5.0"),TEXT(".490168.2"),TEXT(".99999999.0"),TEXT("490168.0"),TEXT(".490168.0.0")})
        TestFalse(TEXT("Broken update"),Copy.Decode(Head+TEXT("11000000000000000")+Bad));
    TestFalse(TEXT("No update without devices"),Copy.Decode(Head+TEXT("00000000000000001.490168.0")));
    TestTrue(TEXT("Update read"),Copy.Decode(Head+TEXT("11000000000000000.490168.1")) && Copy.Security.Due==490168 && Copy.Security.bLate);

    constexpr int32 Start=490000;
    FBase Home;
    Home.House=3;
    Home.Credits=1000000;
    TestTrue(TEXT("No devices, no updates"),!Pending(Home,Start) && !Settle(Home,Start).Paid);
    for (int32 K=0;K<Count;++K) if (Sold(K)) Install(Home,K,0);
    TestEqual(TEXT("One of each"),Fee(Home.Security),3400);
    Home.Credits=10000;
    TestTrue(TEXT("A profile from before starts its first week"),Pending(Home,Start) && !Settle(Home,Start).Paid && Home.Security.Due==Start+UpdateHours && Home.Credits==10000);
    TestTrue(TEXT("Nothing before the week ends"),!Pending(Home,Start+UpdateHours-1));
    TestTrue(TEXT("Each week away"),Settle(Home,Start+2*UpdateHours).Paid==6800 && Home.Credits==3200 && !Behind(Home.Security,Start+2*UpdateHours));
    const auto Short=Settle(Home,Start+3*UpdateHours);
    TestTrue(TEXT("Without money it only gets old"),Short.bMissed && !Short.Paid && Home.Credits==3200 && Behind(Home.Security,Start+3*UpdateHours)==1);
    TestTrue(TEXT("Never worse than two weeks"),Behind(Home.Security,Start+4*UpdateHours)==2 && Behind(Home.Security,Start+40*UpdateHours)==2 && !Pending(Home,Start+40*UpdateHours));
    TestTrue(TEXT("Late is saved"),Copy.Decode(Home.Encode()) && Copy.Encode()==Home.Encode() && Behind(Copy.Security,Start+4*UpdateHours)==2);
    Home.Credits=5000;
    const auto Back=Settle(Home,Start+40*UpdateHours);
    TestTrue(TEXT("One payment, no debt"),Back.bCaught && Back.Paid==3400 && Home.Credits==1600 && !Home.Security.bLate && Home.Security.Due==Start+41*UpdateHours);
    for (int32 K=0;K<Count;++K) TakeOut(Home,K,0);
    TestTrue(TEXT("Nothing installed costs nothing"),!Settle(Home,Start+41*UpdateHours).Paid && Home.Credits==1600 && !Home.Security.bLate);
    TestFalse(TEXT("No devices without a plot"),Copy.Decode(TEXT("0,0,0,0,0,0,0,0,0,0,0,0,0,0,,11000000000000000")));
    return true;
}
#endif
