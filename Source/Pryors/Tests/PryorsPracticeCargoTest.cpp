#include "PryorsPracticeCargo.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace PryorsPracticeCargo
{
    bool TestRoom(APryorsPlayerController& PC,bool bHost,FString& Error)
    {
        static int32 Step=0;
        auto* World=PC.GetWorld();
        auto* Body=Cast<APryorsCharacter>(PC.GetPawn());
        if (!Body || !PC.FieldReady()) return false;
        TActorIterator<APryorsPracticeCargo> Posts(World);
        if (!Posts) return false;
        auto* Post=*Posts;
        const auto Fail=[&Error](const TCHAR* Message) { Error=Message; return true; };
        const auto Press=[&PC]()
        {
            PC.InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E,IE_Pressed,1.f));
            PC.InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E,IE_Released,0.f));
        };
        const auto Shot=[](const TCHAR* Name)
        {
            FString Folder;
            FParse::Value(FCommandLine::Get(),TEXT("PryorsAlphaShots="),Folder);
            FScreenshotRequest::RequestScreenshot(Folder/Name,true,false);
        };
        const auto Units=[](const APryorsPlayerController& Player,uint8 Kind)
        {
            return PryorsFieldGrid::Units(Player.SeizablePack(),Kind);
        };
        constexpr int32 Price=1500;
        const FVector Origin=FPryorsBlock::Origin;
        if (!Post->Crate->GetStaticMesh() || !Post->Table->GetStaticMesh() || !Post->SecondTable->GetStaticMesh() || !Post->Notes->GetStaticMesh() || !Post->Bricks->GetStaticMesh())
            return Fail(TEXT("missing cargo meshes"));
        if (!bHost)
        {
            PC.SetControlRotation(FRotator(-15,!bHost && Step==0 ? 90 : 180,0));
            FVector At;
            FString Label;
            if (Step==0 && Prompt(PC,*Body,At,Label) && Post->bCrateReady)
            {
                Shot(TEXT("cargo-source.png"));
                Press();
                ++Step;
            }
            else if (Step==1 && Units(PC,134)==1 && !Post->bCrateReady && Prompt(PC,*Body,At,Label))
            {
                if (Units(PC,PryorsFieldGrid::Cash)!=0 || !Label.Contains(TEXT("1500")))
                    return Fail(TEXT("cargo sale quote"));
                Shot(TEXT("cargo-offer.png"));
                Press();
                ++Step;
            }
            else if (Step==2 && Post->Payment==Price && !Units(PC,134))
            {
                if (PC.PocketCash()!=0 || (!Post->Notes->IsVisible() || Post->BundleCount()!=3)) return Fail(TEXT("cargo paid before collection"));
                Shot(TEXT("cargo-payment.png"));
                ++Step;
            }
            else if (Step==3 && !Post->Payment)
            {
                if (PC.PocketCash()!=0 || Post->Notes->IsVisible() || Post->BundleCount()!=0) return Fail(TEXT("public payment duplicated"));
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK guest cargo sold, public cash collected by host"));
                return true;
            }
            return false;
        }
        APryorsPlayerController* Guest=nullptr;
        for (TActorIterator<APryorsPlayerController> It(World);It;++It)
            if (*It!=&PC) Guest=*It;
        auto* Other=Guest ? Cast<APryorsCharacter>(Guest->GetPawn()) : nullptr;
        if (!Other || !Guest->FieldReady() || Guest->bArrivalChoice) return false;
        if (Step==0)
        {
            // Validate both piles and the empty state without granting any player money.
            static double NextSample=0;
            static int32 Sample=0;
            if (Sample==0)
            {
                if (!Body->TeleportTo(Origin+BuyerPoint+FVector(460,340,100),FRotator(0,200,0)))
                    return Fail(TEXT("blocked truck inspection"));
                PC.SetControlRotation(FRotator(-7,200,0));
                NextSample=World->GetTimeSeconds()+1.5;
                ++Sample;
                return false;
            }
            if (World->GetTimeSeconds()<NextSample) return false;
            constexpr int32 Values[]={0,950,14350,50000,150000,0};
            constexpr int32 Counts[]={0,2,29,100,120,0};
            if (Sample<=int32(UE_ARRAY_COUNT(Values)))
            {
                const int32 Index=Sample-1;
                Post->SetStock(Post->bCrateReady,Values[Index]);
                if (Post->BundleCount()!=Counts[Index] || Post->Notes->GetInstanceCount()>8) return Fail(TEXT("incorrect cash pile size"));
                PC.SetControlRotation(FRotator(-7,200,0));
                Shot(*FString::Printf(TEXT("truck-%d.png"),Values[Index]));
                NextSample=World->GetTimeSeconds()+.65;
                ++Sample;
                return false;
            }
            if (!Other->TeleportTo(Origin+SourcePoint+FVector(0,-120,100),FRotator(0,90,0)) ||
                !Body->TeleportTo(Origin+SecondPoint+FVector(143,5,100),FRotator(0,180,0)))
                return Fail(TEXT("blocked cargo approach"));
            PC.ServerPracticeCargo(1);
            if (Units(PC,134)) return Fail(TEXT("remote cargo pickup"));
            ++Step;
        }
        else if (Step==1 && Units(*Guest,134)==1 && !Post->bCrateReady)
        {
            if (!Other->TeleportTo(Origin+BuyerPoint+FVector(107,62,100),FRotator(0,180,0)))
                return Fail(TEXT("blocked cargo buyer"));
            ++Step;
        }
        else if (Step==2 && Post->Payment==Price && !Units(*Guest,134))
        {
            if (Guest->PocketCash()!=0 || PC.PocketCash()!=0) return Fail(TEXT("cargo was credited directly"));
            PC.SetControlRotation(FRotator(-15,!bHost && Step==0 ? 90 : 180,0));
            // Wait for the payment to reach the guest before taking it.
            static double ReadyAt=World->GetTimeSeconds()+1.;
            if (World->GetTimeSeconds()<ReadyAt) return false;
            // The money leaves the table as the hand gets to it.
            static double AskedAt=-1.;
            if (AskedAt<0.)
            {
                AskedAt=World->GetTimeSeconds();
                Shot(TEXT("cargo-collect.png"));
                Press();
                PC.ServerPracticeCargo(3);
                return false;
            }
            if (World->GetTimeSeconds()<AskedAt+.6) return false;
            if (PC.PocketCash()!=Price || Post->Payment || Guest->PocketCash())
                return Fail(TEXT("cargo payment lost or duplicated"));
            UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK server cargo=1500 guest=0 host=1500"));
            return true;
        }
        return false;
    }
}
#endif
