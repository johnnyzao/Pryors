#include "Misc/AutomationTest.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundWave.h"
#include "PryorsCity.h"
#include "PryorsNeighbourhoodSpots.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsResidenceTest,"Pryors.Home.Residences",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)

bool FPryorsResidenceTest::RunTest(const FString&)
{
    using namespace PryorsNeighbourhoodPlan;
    for (int32 Id : {4,5})
    {
        PryorsCity::FBase Saved,Loaded;
        Saved.House=Id;
        Saved.Doors=Id==4 ? 511u : 255u;
        TestTrue(TEXT("Residence profile decodes"),Loaded.Decode(Saved.Encode()));
        TestTrue(TEXT("Owner and fourth upgrade keep distinct choices"),Loaded.HouseChoice()==Id-1 && Loaded.Doors==Saved.Doors);
        TestTrue(TEXT("Profile uses the selected guard tier"),Loaded.HouseTier()==Tier(Loaded.HouseChoice()));
    }
    for (bool Brick : {false,true})
    {
        PryorsCity::FBase Saved,Loaded;
        Saved.House=4;
        Saved.bBrickOwner=Brick;
        Saved.PackNotes=25000;
        Saved.Safe=70000;
        Saved.Doors=3;
        TestTrue(TEXT("Owner choice and contents survive reopening"),Loaded.Decode(Saved.Encode()) &&
            Loaded.HouseChoice()==(Brick ? BrickChoice : int(Owner)) && Loaded.HouseTier()==Owner &&
            Loaded.PackNotes==25000 && Loaded.Safe==70000 && Loaded.Doors==3 && !Loaded.RentalPlot);
    }
    for (const FHome* Layout : {&FirstHome,&SecondHome,&ThirdHome,&FourthHome,&RanchHome,&BrickHome})
    {
        const FHouseData& Data=*Layout->Data;
        const FString Family=ANSI_TO_TCHAR(Data.Folder);
        const auto Load=[this,&Family](const char* Name)
        {
            const FString Path=Name[0]=='/' ? FString(ANSI_TO_TCHAR(Name)) :
                FString::Printf(TEXT("/Game/Pryors/Environments/Homes/%s/SM_%s%s"),*Family,*Family,ANSI_TO_TCHAR(Name));
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
            if (TestNotNull(Path,Mesh)) TestTrue(Path+TEXT(" has geometry"),Mesh->GetNumTriangles(0)>0);
        };
        for (const auto& Piece : Data.Meshes) Load(Piece.Name);
        if (Layout==&FirstHome) { Load("DoorFront"); Load("DoorInner"); }
        if (Layout==&RanchHome)
            for (const char* Part : {"Door","Gate_Rails","Gate_Section1","Gate_Section2","Gate_Section3","Gate_Section4"}) Load(Part);
        if (Layout==&BrickHome)
            for (const char* Part : {"_Door","_Gate_Section1","_Gate_Section2","_Gate_Section3","_Gate_Section4"}) Load(Part);
        for (auto Model : {SmallSafe,Desk,Locker,Bed})
        {
            bool bFound=false;
            for (const auto& Place : Layout->Set[0]) if (Place.Model==Model) bFound=true;
            TestTrue(FString::Printf(TEXT("%s interaction %d"),*Family,int32(Model)),bFound);
        }
        for (const auto& Cut : Data.FloorCuts)
        {
            bool bLanding=false;
            for (const auto& S : Data.Solids)
                if (S.Z+S.High<-3 && S.At.X0<Cut.X1 && S.At.X1>Cut.X0 && S.At.Y0<Cut.Y1 && S.At.Y1>Cut.Y0) bLanding=true;
            TestTrue(Family+TEXT(" stairs reach lower floor"),bLanding);
        }
    }
    for (const TCHAR* Name : {TEXT("GarageDoor_Open"),TEXT("GarageDoor_Close")})
    {
        const FString Path=FString(TEXT("/Game/Pryors/Audio/GarageDoors/"))+Name;
        auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
        if (TestNotNull(Path,Wave)) TestTrue(Path+TEXT(" has sound"),Wave->GetDuration()>0);
    }
    return true;
}
#endif
