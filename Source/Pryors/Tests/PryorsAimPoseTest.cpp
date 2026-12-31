#if !UE_BUILD_SHIPPING
#include "PryorsCharacter.h"
#include "PryorsBodyMesh.h"
#include "PryorsConnection.h"
#include "PryorsZingut.h"
#include "PryorsGetaway.h"
#include "GPUProfiler.h"
#include "PryorsPlayerState.h"
#include "EngineUtils.h"
#include "PryorsMuzzle.h"
#include "HAL/PlatformFileManager.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "UnrealClient.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "PryorsCar.h"
#include "PryorsFieldCache.h"
#include "PryorsInteraction.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsAdminMenu.h"
#include "PryorsDumpster.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsInventoryTypes.h"
#include "PryorsMaps.h"
#include "PryorsSwimRules.h"
#include "PryorsTradeRules.h"
#include "PryorsUnlock.h"
#include "PryorsWeaponDesigns.h"

// -PryorsAimPoseTest [-AimShots=<folder>]: the held barrel follows the view pitch in the
// shoulder view and every streak starts at the barrel the local player sees. Add -AimLeft for the left shoulder.
// Runs solo in TestZone?Admin?Parque?Profile=1?Kit, whose kit holds the KA-47 (4) and the PX9-S (1).
struct FPryorsAimPoseTest
{
    // Two local Development peers. The observer joins after the host has equipped the film.
    static void CheckFilmPeer(APryorsCharacter& R,APryorsPlayerController& PC,double Now)
    {
        auto* World=R.GetWorld();
        static int32 Stage=0;
        static double At=0;
        if (World->GetNetMode()==NM_Client)
        {
            if (World->URL.Host!=TEXT("127.0.0.1") || Stage==3) return;
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
            {
                const auto* State=It->GetPlayerState<APryorsPlayerState>();
                if (!State || !State->bGetaway || *It==&R) continue;
                const int32 Clip=It->WorldReload.GetawayFrame();
                if (Clip<0) continue;
                if (Stage==0) { UE_LOG(LogTemp,Display,TEXT("GETAWAY_NET late_join")); Stage=1; }
                if (Stage==1 && Clip>0) { UE_LOG(LogTemp,Display,TEXT("GETAWAY_NET observed_shot")); Stage=2; }
                if (Stage==2 && !Clip) { UE_LOG(LogTemp,Display,TEXT("GETAWAY_NET PASS")); Stage=3; }
                return;
            }
            return;
        }
        FString Bind;
        if (World->GetNetMode()!=NM_ListenServer || !PC.FieldReady() || !PC.AdminMode() ||
            !FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),Bind) || Bind!=TEXT("127.0.0.1")) return;
        if (!Stage)
        {
            if (!PC.EquipTestZoneItem(R,PryorsGetaway::Design)) return;
            PryorsGetaway::Select(true);
            R.bStreetSent=false;
            R.Charge=R.Capacity();
            if (R.Reserve()<30) PC.BuyTestZoneAmmo(PryorsFieldGrid::AmmoOf(PryorsGetaway::Design)-PryorsFieldGrid::AmmoBase);
            Stage=1;
            return;
        }
        const auto* State=R.GetPlayerState<APryorsPlayerState>();
        if (Stage==1 && State && State->bGetaway && R.WorldReload.GetawayFrame()==0)
        {
            UE_LOG(LogTemp,Display,TEXT("GETAWAY_NET ready"));
            Stage=2;
        }
        if (Stage==2)
        {
            for (TActorIterator<APryorsPlayerController> It(World);It;++It)
                if (!It->IsLocalController() && It->GetPawn())
                {
                    It->GetPawn()->SetActorLocation(R.GetActorLocation()-R.GetActorForwardVector()*300);
                    At=Now+6.;
                    Stage=3;
                    break;
                }
        }
        if (Stage==3 && Now>=At) { R.StartFire(); Stage=4; At=Now+.85; }
        if (Stage==4 && Now>=At) { R.StopFire(); R.Reload(); Stage=3; At=Now+5.; }
    }

    // The test callback runs just before the cosmetic rig. Check the preceding tick's load.
    static void CheckGetaway(APryorsCharacter& R,APryorsPlayerController& PC,double Now)
    {
        constexpr int32 Rifle=PryorsGetaway::Design;
        enum class EStep { Setup, Settle, Rest, Burst, Load, Reload, Restore, Done };
        static EStep Step=EStep::Setup;
        static int32 Window=0,Expected=INDEX_NONE,ReserveBefore=0;
        static double Start=FPlatformTime::Seconds(),At=Start,Last=Start;
        static FString Folder;
        static FRotator View;
        static FVector Origin,Lens;
        static TArray<double> Times,Gpu;
        static FRHIGPUFrameTimeHistory::FState History;
        static bool bLeader=false,bHalf=false;
        const double Wall=FPlatformTime::Seconds();
        const double Delta=Wall-Last;
        Last=Wall;
        const bool bCapture=Window==4;
        const bool bSpecial=bCapture || (Window%2)==1;
        const auto Finish=[](const TCHAR* Reason)
        {
            PryorsGetaway::Select(false);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s getaway_play reason=%s window=%d"),
                Reason ? TEXT("FAIL") : TEXT("PASS"),Reason ? Reason : TEXT("complete"),Window);
            Step=EStep::Done;
            FPlatformMisc::RequestExit(false);
        };
        const auto Capture=[](const TCHAR* Name){ FScreenshotRequest::RequestScreenshot(Folder/Name,false,false); };
        const auto Report=[&](const TCHAR* Action)
        {
            Times.Sort(); Gpu.Sort();
            const auto Percentile=[](const TArray<double>& Data,double Q)
            {
                return Data.IsEmpty() ? -1. : Data[FMath::RoundToInt(Q*(Data.Num()-1))];
            };
            UE_LOG(LogTemp,Display,TEXT("GETAWAY_PERF window=%d special=%d action=%s n=%d fps=%.2f median_ms=%.3f p95_ms=%.3f gpu_n=%d gpu_ms=%.3f gpu_p95_ms=%.3f"),
                Window,int(bSpecial),Action,Times.Num(),Times.Num()/(Wall-At),Percentile(Times,.5),Percentile(Times,.95),
                Gpu.Num(),Percentile(Gpu,.5),Percentile(Gpu,.95));
            Times.Reset(); Gpu.Reset();
            At=Wall;
        };
        if (Step==EStep::Done) return;
        if (Wall-Start>150) return Finish(TEXT("timeout"));
        const bool bMeasure=!bCapture && (Step==EStep::Rest || Step==EStep::Burst);
        if (bMeasure) Times.Add(Delta*1000.);
        uint64 Cycles=0;
        while (History.PopFrameCycles(Cycles)!=FRHIGPUFrameTimeHistory::EResult::Empty)
            if (bMeasure && Cycles) Gpu.Add(FPlatformTime::ToMilliseconds64(Cycles));
        if (Step==EStep::Setup)
        {
            if (!PC.FieldReady()) return;
            if (!FParse::Value(FCommandLine::Get(),TEXT("AimShots="),Folder) || Folder.IsEmpty() ||
                !FPlatformFileManager::Get().GetPlatformFile().CreateDirectoryTree(*Folder)) return Finish(TEXT("folder"));
            PryorsGetaway::Select(false);
            if (!PC.EquipTestZoneItem(R,Rifle) || R.DesignIndex()!=Rifle) return Finish(TEXT("equip"));
            R.bAutoReload=false;
            R.Charge=R.Capacity();
            View=FRotator(0,PC.GetControlRotation().Yaw,0);
            Step=EStep::Settle;
            At=Wall;
            return;
        }
        PC.SetControlRotation(View);
        const int32 Ammo=R.Ammo(),Used=R.Capacity()-Ammo;
        const int32 Frame=R.WorldReload.GetawayFrame();
        if (Frame!=Expected)
        {
            UE_LOG(LogTemp,Warning,TEXT("GETAWAY frame=%d expected=%d ammo=%d step=%d"),Frame,Expected,Ammo,int(Step));
            return Finish(TEXT("frame"));
        }
        Expected=PryorsGetaway::Selected() ? Used : INDEX_NONE;
        if (Step==EStep::Settle)
        {
            if (!R.bAiming) R.StartAim();
            if (Wall-At<2. || R.Aim<.99f || R.EquipUntil>Now) return;
            if (R.DesignIndex()!=Rifle || R.bHolstered || Used || !R.OuterProp || !R.Models.IsValidIndex(Rifle) ||
                R.OuterProp->GetStaticMesh()!=R.Models[Rifle].Get() || !PryorsMuzzle::VisibleBore(*R.OuterProp,Rifle) ||
                PryorsGetaway::Selected()!=bSpecial) return Finish(TEXT("held"));
            const FVector Eye=PC.PlayerCameraManager->GetCameraLocation();
            if (!Window) { Origin=R.GetActorLocation(); Lens=Eye; }
            if (!Origin.Equals(R.GetActorLocation(),1.) || !Lens.Equals(Eye,1.)) return Finish(TEXT("camera"));
            if (R.Reserve()<R.Capacity()) PC.BuyTestZoneAmmo(PryorsFieldGrid::AmmoOf(Rifle)-PryorsFieldGrid::AmmoBase);
            if (R.Reserve()<R.Capacity()) return Finish(TEXT("reserve"));
            ReserveBefore=R.Reserve();
            if (bCapture) Capture(TEXT("getaway.png"));
            Step=EStep::Rest;
            At=Wall;
            return;
        }
        if (Step==EStep::Rest)
        {
            if (Wall-At<2.) return;
            if (!bCapture) Report(TEXT("rest"));
            R.StartFire();
            Expected=bSpecial ? R.Capacity()-R.Ammo() : INDEX_NONE;
            Step=EStep::Burst;
            return;
        }
        if (Step==EStep::Burst)
        {
            if (bCapture && !bHalf && Used>=15) { Capture(TEXT("half.png")); bHalf=true; }
            if (Used<(bCapture ? R.Capacity() : 12)) return;
            R.StopFire();
            if (!bCapture) Report(TEXT("burst"));
            else Capture(TEXT("empty.png"));
            Step=EStep::Load;
            At=Wall;
            return;
        }
        if (Step==EStep::Load)
        {
            if (Wall-At<.4) return;
            R.Reload();
            if (R.ReloadUntil<=Now) return Finish(TEXT("reload_start"));
            Step=EStep::Reload;
            return;
        }
        if (Step==EStep::Reload)
        {
            if (bCapture && !bLeader && Frame==0 && !Used)
            {
                bLeader=true;
                Capture(TEXT("leader.png"));
            }
            if (R.ReloadUntil>Now) return;
            if (Used || R.Reserve()>=ReserveBefore) return Finish(TEXT("reload"));
            if (bCapture && !bLeader) return Finish(TEXT("leader"));
            ++Window;
            const bool bNext=Window<=4 && (Window==4 || Window%2==1);
            PryorsGetaway::Select(bNext);
            Expected=bNext ? 0 : INDEX_NONE;
            Step=bCapture ? EStep::Restore : EStep::Settle;
            At=Wall;
            return;
        }
        if (Wall-At<1.) return;
        if (Frame!=INDEX_NONE || !R.OuterProp || R.OuterProp->bHiddenInGame) return Finish(TEXT("restore"));
        static bool bOriginalCaptured=false;
        if (!bOriginalCaptured) { bOriginalCaptured=true; Capture(TEXT("original.png")); At=Wall; return; }
        Finish(nullptr);
    }

    // Standalone rendered TestZone. The rig updates WorldReload after this callback.
    static void CheckZingut(APryorsCharacter& R,APryorsPlayerController& PC,double Now)
    {
        constexpr int32 Model=PryorsZingut::Design;
        enum class EStage { Setup, Warmup, Measure, Switch, Fire, StartReload, Reload, Restore, Finish };
        static EStage Stage=EStage::Setup;
        static FString Folder;
        static FRotator View;
        static FVector Position, Lens;
        static double Started=FPlatformTime::Seconds(), At=Started;
        static int32 Window=0, Frames=0, Expected=INDEX_NONE, InitialReserve=0;
        static bool Removed=false, Returned=false, OddAmmo=false, Restored=false;
        const double Wall=FPlatformTime::Seconds();
        const auto Finish=[](const TCHAR* Reason)
        {
            PryorsZingut::Select(false);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s zingut_play reason=%s"),
                Reason ? TEXT("FAIL") : TEXT("PASS"),Reason ? Reason : TEXT("complete"));
            Stage=EStage::Finish;
            FPlatformMisc::RequestExit(false);
        };
        const auto Capture=[](const TCHAR* Name)
        {
            FScreenshotRequest::RequestScreenshot(Folder/Name,false,false);
        };
        if (Stage==EStage::Finish) return;
        if (Wall-Started>35.) return Finish(TEXT("timeout"));
        if (Stage==EStage::Setup)
        {
            if (!PC.FieldReady()) return;
            if (!FParse::Value(FCommandLine::Get(),TEXT("AimShots="),Folder) || Folder.IsEmpty() ||
                !FPlatformFileManager::Get().GetPlatformFile().CreateDirectoryTree(*Folder))
                return Finish(TEXT("capture_directory"));
            PryorsZingut::Select(false);
            if (!PC.EquipTestZoneItem(R,Model) || R.DesignIndex()!=Model) return Finish(TEXT("equip"));
            if (R.Reserve()<R.Capacity())
                PC.BuyTestZoneAmmo(PryorsFieldGrid::AmmoOf(Model)-PryorsFieldGrid::AmmoBase);
            if (R.Reserve()<R.Capacity()) return Finish(TEXT("reserve"));
            InitialReserve=R.Reserve();
            R.bAutoReload=false;
            R.Charge=R.Capacity();
            View=FRotator(0,PC.GetControlRotation().Yaw,0);
            At=Wall;
            Stage=EStage::Warmup;
            return;
        }
        PC.SetControlRotation(View);
        const int32 Slices=R.WorldReload.ZingutSlices();
        const bool Equipped=PryorsZingut::Selected();
        const int32 Ammo=R.Ammo();
        const float Phase=R.ReloadUntil>Now ?
            1.f-float(R.ReloadUntil-Now)/float(PryorsFps::ReloadSeconds(Model)) : -1.f;
        if (Slices!=Expected)
        {
            UE_LOG(LogTemp,Error,TEXT("PRYORS_ZINGUT slices=%d expected=%d ammo=%d phase=%.3f"),
                Slices,Expected,Ammo,Phase);
            return Finish(TEXT("slices"));
        }
        Expected=!Equipped ? INDEX_NONE : (Phase>=.45f && Phase<.71f ? 0 : (Ammo+1)/2);
        if (Stage==EStage::Switch)
        {
            PryorsZingut::Select(!Equipped);
            Expected=Equipped ? INDEX_NONE : (Ammo+1)/2;
            Stage=EStage::Warmup;
            At=Wall;
            return;
        }
        if (Stage==EStage::Warmup || Stage==EStage::Measure)
        {
            if (!R.bAiming) R.StartAim();
            if (Stage==EStage::Warmup && (Wall-At<1.2 || R.Aim<.99f || R.EquipUntil>Now)) return;
            if (R.DesignIndex()!=Model || R.bHolstered || R.Aim<.99f || Ammo!=R.Capacity() ||
                !R.OuterProp || !PryorsMuzzle::VisibleBore(*R.OuterProp,Model) || !R.Models.IsValidIndex(Model) ||
                !R.Models[Model] || (R.OuterProp->GetStaticMesh()!=R.Models[Model].Get() && !R.LevelModels.Contains(R.OuterProp->GetStaticMesh())) ||
                Equipped!=(Window%2!=0)) return Finish(TEXT("held_weapon"));
            const FVector Camera=PC.PlayerCameraManager->GetCameraLocation();
            if (Window==0 && Stage==EStage::Warmup)
            {
                Position=R.GetActorLocation();
                Lens=Camera;
            }
            if (!Position.Equals(R.GetActorLocation(),1.) || !Lens.Equals(Camera,1.))
                return Finish(TEXT("camera_moved"));
            if (Stage==EStage::Warmup)
            {
                Stage=EStage::Measure;
                Frames=0;
                At=Wall;
                return;
            }
            ++Frames;
            const double Duration=Wall-At;
            if (Duration<1.5) return;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_ZINGUT window=%d equipped=%d frames=%d wall_s=%.4f fps=%.2f frame_ms=%.3f slices=%d"),
                Window,int(Equipped),Frames,Duration,Frames/Duration,1000.*Duration/Frames,Slices);
            if (Frames<10) return Finish(TEXT("too_few_frames"));
            if (Window<2) Capture(Equipped ? TEXT("zingut_full.png") : TEXT("original.png"));
            if (++Window<4)
            {
                Stage=EStage::Switch;
                return;
            }
            R.StartFire();
            Expected=(R.Ammo()+1)/2;
            Stage=EStage::Fire;
            return;
        }
        if (Stage==EStage::Fire)
        {
            OddAmmo|=Ammo%2!=0;
            if (R.Capacity()-Ammo<6) return;
            R.StopFire();
            if (!OddAmmo || Ammo<=0 || R.LastShotAt<=0.) return Finish(TEXT("burst"));
            Capture(TEXT("zingut_burst.png"));
            UE_LOG(LogTemp,Display,TEXT("PRYORS_ZINGUT burst ammo=%d slices=%d"),Ammo,Slices);
            Stage=EStage::StartReload;
            return;
        }
        if (Stage==EStage::StartReload)
        {
            R.Reload();
            if (R.ReloadUntil<=Now) return Finish(TEXT("reload_start"));
            Stage=EStage::Reload;
            return;
        }
        if (Stage==EStage::Reload)
        {
            if (!Removed && Slices==0)
            {
                Removed=true;
                Capture(TEXT("zingut_removed.png"));
            }
            if (Removed && !Returned && Slices>0 && Ammo==R.Capacity())
            {
                Returned=true;
                Capture(TEXT("zingut_seated.png"));
            }
            if (R.ReloadUntil>Now) return;
            if (!Removed || !Returned || Ammo!=R.Capacity() || R.Reserve()>=InitialReserve)
                return Finish(TEXT("reload_result"));
            PryorsZingut::Select(false);
            Expected=INDEX_NONE;
            Stage=EStage::Restore;
            At=Wall;
            return;
        }
        if (Wall-At<1.) return;
        if (Equipped || Slices!=INDEX_NONE) return Finish(TEXT("restore"));
        if (!Restored)
        {
            Capture(TEXT("original_restored.png"));
            Restored=true;
            At=Wall;
            return;
        }
        Finish(nullptr);
    }

    // Exercise the real input callbacks and the local firing tick in TestZone.
    static void CheckRedraw(APryorsCharacter& R,APryorsPlayerController& PC,double Now)
    {
        static int32 Index=0,Phase=0;
        static double At=0,First=-1;
        static bool Ok=true;
        if (Index>=6 || Now<At) return;
        const int32 Model=Index<3 ? 1 : 4;
        // The first shot leaves when the draw gesture ends.
        const double Draw=WeaponDesigns::IsPistol(Model) ? .4816 : .56;
        const bool Cancel=Index%3==0;
        if (Phase==0)
        {
            if (!PC.FieldReady() && Now<5.) return;
            Ok&=PC.EquipTestZoneItem(R,Model);
            (R.bCompact ? R.SpareCharge : R.Charge)=R.Capacity();
            At=Now+.9;
            Phase=1;
            return;
        }
        if (Phase==1)
        {
            R.SelectDesign(Model,true);
            Ok&=R.bHolstered;
            if (Index%3==1) R.StartFire();
            // Let the weapon reach the holster.
            At=Now+.7;
            Phase=2;
            return;
        }
        if (Phase==2)
        {
            R.SelectDesign(Model,true);
            Ok&=!R.bHolstered && FMath::IsNearlyEqual(R.EquipUntil-Now,Draw,.001);
            if (Index%3!=1) R.StartFire();
            First=-1;
            At=Now;
            Phase=3;
            return;
        }
        const double Age=Now-At;
        const int32 Shots=R.Capacity()-R.Ammo();
        if (Shots && First<0) First=Age;
        if (Cancel && Phase==3 && Age>=.06)
        {
            Ok&=Age<Draw;
            R.ReleaseFire();
            Phase=4;
        }
        if (Age<1.) return;
        R.ReleaseFire();
        const bool Pass=Cancel ? Shots==0 : First>=Draw-.001 && First<Draw+.05 && (Model==1 ? Shots==1 : Shots>1);
        Ok&=Pass;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_REDRAW_INPUT case=%d shots=%d first=%.3f ok=%d"),Index,Shots,First,int(Pass));
        Phase=0;
        if (++Index==6)
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s redraw"),Ok ? TEXT("PASS") : TEXT("FAIL"));
            FPlatformMisc::RequestExit(false);
        }
    }

    // -PryorsAimPoseTest -RecoilTest in the standalone TestZone. Measure actual
    // control rotation and ammo after the normal input and shot paths have run.
    static void CheckRecoil(APryorsCharacter& Runner,APlayerController& PC,double Now)
    {
        static constexpr int32 Models[]={0,4,5,7,1,8,2,6,3,9,10,11,12};
        static constexpr double ExpectedPeak[]={1.40,2.80,1.26,1.40,.14,.70,1.10,1.45,2.20,.70,1.26,1.40,2.80};
        static_assert(UE_ARRAY_COUNT(Models)==UE_ARRAY_COUNT(ExpectedPeak));
        static int32 Index=0,Phase=0;
        static double At=0,Peak=0,Yaw=0;
        static bool Ok=true;
        if (Index>=UE_ARRAY_COUNT(Models)) return;
        const int32 Target=(Index<4 || Index>=10) ? 10 : 1;
        if (Phase==0)
        {
            Runner.StopFire();
            auto& Player=*CastChecked<APryorsPlayerController>(&PC);
            if (!Player.FieldReady() && Now<5.) return;
            Ok&=Player.EquipTestZoneItem(Runner,Models[Index]);
            Ok&=Runner.DesignIndex()==Models[Index];
            (Runner.bCompact ? Runner.SpareCharge : Runner.Charge)=Runner.Capacity();
            Yaw=PC.GetControlRotation().Yaw;
            At=Now+1.;
            Phase=1;
            return;
        }
        if (Now<At) return;
        if (Phase==1)
        {
            if (!Runner.bAiming) Runner.StartAim();
            if (Runner.Aim<.999f && Now-At<1.) return;
            PC.SetControlRotation(FRotator(15,Yaw,0));
            Runner.StartFire();
            Phase=2;
            At=Now;
            return;
        }
        const int32 Count=Runner.Capacity()-Runner.Ammo();
        const FRotator View=PC.GetControlRotation();
        const double Rise=View.Pitch-15.;
        if (Phase==2)
        {
            if (Count==1)
            {
                const auto& Spec=PryorsFps::SpreadProfiles[Models[Index]];
                const float Expected=FMath::Min(Spec.PerShot,Spec.Aim.Max-Spec.Aim.Min);
                const float Observed=Runner.WeaponBloom[Models[Index]].State.Extra;
                Ok &= FMath::IsNearlyEqual(Expected,Observed,.0001f);
                UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOOM model=%d first=%.3f expected=%.3f"),
                    Models[Index],Observed,Expected);
            }
            if (Count<Target && Now-At<4.) return;
            // Keep the trigger held on single-shot weapons through recovery.
            if (Target>1) Runner.StopFire();
            Peak=Rise;
            Phase=3;
            At=Now+.55;
            return;
        }
        Runner.StopFire();
        const bool Pass=Count==Target && FMath::Abs(Peak-ExpectedPeak[Index])<.02 &&
            FMath::Abs(Rise-.3*Peak)<.04 && FMath::Abs(FRotator::NormalizeAxis(View.Yaw-Yaw))<.01;
        Ok&=Pass;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_RECOIL model=%d shots=%d peak=%.4f residual=%.4f ok=%d"),
            Models[Index],Count,Peak,Rise,int(Pass));
        Phase=0;
        if (++Index==UE_ARRAY_COUNT(Models))
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s recoil"),Ok ? TEXT("PASS") : TEXT("FAIL"));
            FPlatformMisc::RequestExit(false);
        }
    }

    // Interrupt an automatic MX7 reload, a manual one, an R-880 shell chain,
    // an MX7 committed quick-switch cancel, an AWX tactical quick-switch cancel,
    // and an AWX empty reload cancelled before the bolt closes.
    static void CheckReloadSwap(APryorsCharacter& R,APryorsPlayerController& PC,double Now)
    {
        static int32 Case=0,Phase=0,Reserve=0;
        static double At=0,Deadline=0;
        static bool Ok=true;
        if (Case>=6 || Now<At) return;
        const int32 Model=Case==2 ? 2 : (Case==4 || Case==5) ? 3 : 5;
        const int32 Loaded=Case==1 || Case==3 ? 3 : Case==4 ? 2 : 0;
        if (Phase==0)
        {
            if (!PC.FieldReady() && Now<5.) return;
            R.StopFire();
            Ok&=PC.EquipTestZoneItem(R,Model) && R.DesignIndex()==Model;
            R.Charge=R.Capacity();
            R.SpareCharge=8;
            if (R.Reserve()<R.Capacity())
                Ok&=PC.BuyTestZoneAmmo(PryorsFieldGrid::AmmoOf(Model)-PryorsFieldGrid::AmmoBase);
            At=Now+1.;
            Phase=1;
            return;
        }
        if (Phase==1)
        {
            R.bAutoReload=Case==0;
            R.Charge=Loaded;
            Reserve=R.Reserve();
            if (Case!=0) R.Reload();
            const double Wait=Case==0 ? .15 : Case==3 ? PryorsFps::ReloadSeconds(Model)*PryorsFps::ReloadCommitPhase(Model,false)+.02 : Case==4 ? 2.02 : Case==5 ? 2.05 : .7;
            At=Now+Wait;
            Phase=2;
            return;
        }
        const bool bQuickCancel=Case==3 || Case==4;
        const int32 ExpectedGain=Case==2 ? 1 : bQuickCancel ? R.Capacity()-Loaded : 0;
        if (Phase==2)
        {
            Deadline=R.ReloadUntil;
            R.SelectDesign(Model,true);
            Ok&=Deadline>Now && R.ReloadUntil==Deadline && !R.bHolstered;
            if (bQuickCancel) Ok&=R.Charge==R.Capacity();
            if (Case==1 || bQuickCancel) R.Swap();
            else R.SelectDesign(1,true);
            Ok&=R.DesignIndex()==1 && !R.ReloadUntil && !R.bReloadChain && R.EquipUntil>Now;
            UE_LOG(LogTemp,Display,TEXT("RELOAD_SWAP case=%d remaining=%.3f draw=%.3f ok=%d"),
                Case,Deadline-Now,R.EquipUntil-Now,int(Ok));
            R.bAutoReload=false;
            if (bQuickCancel)
            {
                At=Now+PryorsFps::ReloadCancelSwapLock+.02;
                Phase=3;
                return;
            }
            At=FMath::Max(Deadline,R.EquipUntil)+.2;
            Phase=4;
            return;
        }
        if (Phase==3)
        {
            R.Swap();
            const double MinDraw=PryorsFps::ReloadCancelMinDraw(Model);
            const double DrawLeft=R.EquipUntil-Now;
            Ok&=R.DesignIndex()==Model && R.Charge==R.Capacity() && DrawLeft>=MinDraw-.02 && R.EquipUntil<Deadline-.05;
            UE_LOG(LogTemp,Display,TEXT("RELOAD_CANCEL case=%d model=%d draw=%.3f saved=%.3f ok=%d"),
                Case,Model,DrawLeft,Deadline-R.EquipUntil,int(Ok));
            At=FMath::Max(Deadline,R.EquipUntil)+.2;
            Phase=4;
            return;
        }
        Ok&=R.SpareCharge==8 && R.Charge==Loaded+ExpectedGain && !R.ReloadUntil;
        if (R.DesignIndex()!=Model) R.SelectDesign(Model);
        Ok&=R.DesignIndex()==Model && R.Reserve()==Reserve-ExpectedGain;
        Phase=0;
        if (++Case==6)
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s reload swap"),Ok ? TEXT("PASS") : TEXT("FAIL"));
            FPlatformMisc::RequestExit(false);
        }
    }

    // -PryorsAimPoseTest -ShellTest: the R-880 from empty, half full and interrupted, then the AWX from empty and partial.
    static void CheckShells(APryorsCharacter& Runner,APlayerController& PC,double Now)
    {
        static constexpr int32 Models[]={2,2,2,3,3}, Loaded[]={0,3,0,0,3}, Final[]={6,4,1,5,5};
        static constexpr double Seconds[]={3.3,.55,1.1,2.8,2.8};
        static int32 Case=0,Phase=0,Last=0;
        static double At=0,Finished=0;
        static bool Ok=true,Steps=true;
        if (Case>=UE_ARRAY_COUNT(Models)) return;
        if (Phase==0)
        {
            auto& Player=*CastChecked<APryorsPlayerController>(&PC);
            if (!Player.FieldReady() && Now<5.) return;
            Runner.StopFire();
            Ok&=Player.EquipTestZoneItem(Runner,Models[Case]) && Runner.DesignIndex()==Models[Case];
            Runner.Charge=Runner.Capacity();
            if (!Runner.Reserve())
                Ok&=Player.BuyTestZoneAmmo(PryorsFieldGrid::AmmoOf(Models[Case])-PryorsFieldGrid::AmmoBase) && Runner.Reserve()>=6;
            At=Now+1.;
            Phase=1;
            return;
        }
        if (Now<At) return;
        if (Phase==1)
        {
            Last=Runner.Charge=Loaded[Case];
            Runner.ReloadUntil=0;
            Runner.Reload();
            Ok&=Runner.ReloadUntil>0;
            At=Now;
            Finished=0;
            Steps=true;
            Phase=2;
            return;
        }
        if (Runner.Charge!=Last)
        {
            if (Runner.Charge>Last) { Steps&=Runner.Charge==(PryorsFps::LoadsByShell(Models[Case]) ? Last+1 : Runner.Capacity()); Finished=Now-At; }
            Last=Runner.Charge;
            if (Case==2 && Last==2) { Runner.StartFire(); Phase=3; }
        }
        // Wait past the end to catch an extra shell.
        if (Now-At<Seconds[Case]+.8) return;
        Runner.StopFire();
        const double ExpectedCommit=Seconds[Case]*PryorsFps::ReloadCommitPhase(Models[Case],Loaded[Case]==0);
        const bool Pass=Steps && Runner.Charge==Final[Case] && !Runner.ReloadUntil && FMath::Abs(Finished-ExpectedCommit)<.12;
        Ok&=Pass;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_SHELLS case=%d model=%d loaded=%d seconds=%.3f ok=%d"),
            Case,Models[Case],Runner.Charge,Finished,int(Pass));
        Phase=0;
        At=0;
        if (++Case==UE_ARRAY_COUNT(Models))
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s shells"),Ok ? TEXT("PASS") : TEXT("FAIL"));
            FPlatformMisc::RequestExit(false);
        }
    }

    static void CheckDryFire(APryorsCharacter& R,APryorsPlayerController& PC,double Now)
    {
        static int32 Phase=0;
        static double At=0,ShotAt=0;
        static float Peak=0;
        static bool Ok=true;
        if (Phase==0)
        {
            if (!PC.FieldReady() && Now<5.) return;
            R.bAutoReload=false;
            Ok=PC.EquipTestZoneItem(R,4) && R.DesignIndex()==4;
            R.Charge=0;
            R.Crouch();
            At=Now+1.5;
            Phase=1;
            return;
        }
        const float Weight=CastChecked<UPryorsBodyMesh>(R.GetMesh())->WorldPoseWeight();
        if (Phase==2 || Phase==3)
        {
            Peak=FMath::Max(Peak,Weight);
            Ok&=R.Ammo()==0 && R.LastShotAt==ShotAt && R.WeaponBloom[4].State.Extra==0.f;
        }
        if (Now<At || Phase>4) return;
        if (Phase==1)
        {
            ShotAt=R.LastShotAt;
            R.StartFire();
            Ok&=R.bPressPending && R.bIsCrouched;
        }
        else if (Phase==2)
        {
            Ok&=R.bFiring && !R.bPressPending;
            R.ReleaseFire();
        }
        else if (Phase==3)
        {
            R.StartAim();
            R.StartFire();
        }
        else
        {
            Ok&=Peak<.001f && Weight>.99f && R.LastShotAt==ShotAt;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s dry fire peak=%.4f aimed=%.4f"),Ok ? TEXT("PASS") : TEXT("FAIL"),Peak,Weight);
            FPlatformMisc::RequestExit(false);
        }
        ++Phase;
        At=Now+.6;
    }

    static void CheckAirborneStance(APryorsCharacter& R,double Now)
    {
        static int32 Case=0,Stage=0;
        static double StageAt=0;
        static bool Ok=true;
        auto* Move=R.GetCharacterMovement();
        if (!Move || Case>=4) return;
        R.Forward();
        if (Case==0)
        {
            // Jump from run, press Ctrl/Shift/Alt mid-air and release before landing.
            if (Stage==0)
            {
                if (!Move->IsMovingOnGround()) return;
                R.Walk(); R.Stand(); R.bSlowHeld=false; R.UpdatePace();
                Ok&=R.PaceMode==0 && !R.bIsCrouched && !Move->bWantsToCrouch;
                R.Jump();
                Stage=1; StageAt=Now;
            }
            else if (Stage==1 && Move->IsFalling() && Now-StageAt>.12)
            {
                R.Duck();
                const bool NoCrouch=!Move->bWantsToCrouch && !R.bIsCrouched;
                R.Run();
                const bool NoSprint=R.bShiftHeld && R.PaceMode==0 && !R.Sprinting() &&
                    FMath::IsNearlyEqual(Move->MaxWalkSpeed,PryorsFps::Pace(0),.1f);
                R.bSlowHeld=true;
                R.UpdatePace();
                const bool NoSlow=R.PaceMode==0 && FMath::IsNearlyEqual(Move->MaxWalkSpeed,PryorsFps::Pace(0),.1f);
                Ok&=NoCrouch && NoSprint && NoSlow;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=0 no_crouch=%d no_sprint=%d no_slow=%d"),
                    int(NoCrouch),int(NoSprint),int(NoSlow));
                R.Walk(); R.bSlowHeld=false; R.Stand(); R.StopJumping();
                Stage=2; StageAt=Now;
            }
            else if (Stage==2 && Move->IsMovingOnGround() && Now-StageAt>.1)
            {
                const bool CleanLand=R.PaceMode==0 && !R.bIsCrouched && !Move->bWantsToCrouch;
                Ok&=CleanLand;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=0 land=%d"),int(CleanLand));
                Case=1; Stage=0; StageAt=Now;
            }
            return;
        }
        if (Case==1)
        {
            // Jump from run, hold Shift in mid-air -> stays normal in air, sprints on landing.
            if (Stage==0 && Move->IsMovingOnGround())
            {
                R.Jump();
                Stage=1; StageAt=Now;
            }
            else if (Stage==1 && Move->IsFalling() && Now-StageAt>.12)
            {
                R.Run();
                const bool AirLocked=R.bShiftHeld && R.PaceMode==0 && !R.Sprinting();
                Ok&=AirLocked;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=1 air_locked=%d"),int(AirLocked));
                R.StopJumping();
                Stage=2; StageAt=Now;
            }
            else if (Stage==2 && Move->IsMovingOnGround() && Now-StageAt>.1)
            {
                const bool LandSprint=R.PaceMode==1 && R.Sprinting() &&
                    FMath::IsNearlyEqual(Move->MaxWalkSpeed,R.SprintSpeed(),.1f);
                Ok&=LandSprint;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=1 land_sprint=%d"),int(LandSprint));
                R.Walk();
                Case=2; Stage=0; StageAt=Now;
            }
            return;
        }
        if (Case==2)
        {
            // Jump from run, hold Ctrl in mid-air -> no crouch in air, crouches once grounded.
            if (Stage==0 && Move->IsMovingOnGround())
            {
                R.Jump();
                Stage=1; StageAt=Now;
            }
            else if (Stage==1 && Move->IsFalling() && Now-StageAt>.12)
            {
                R.Duck();
                const bool AirNoCrouch=!Move->bWantsToCrouch && !R.bIsCrouched;
                Ok&=AirNoCrouch;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=2 air_no_crouch=%d"),int(AirNoCrouch));
                R.StopJumping();
                Stage=2; StageAt=Now;
            }
            else if (Stage==2 && Move->IsMovingOnGround() && Now-StageAt>.1)
            {
                // Continuous crouch binding triggers Duck() on the ground while Ctrl remains held.
                R.Duck();
                Stage=3; StageAt=Now;
            }
            else if (Stage==3 && Now-StageAt>.05)
            {
                const bool LandCrouch=R.bIsCrouched && Move->bWantsToCrouch;
                Ok&=LandCrouch;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=2 land_crouch=%d"),int(LandCrouch));
                R.Stand();
                Case=3; Stage=0; StageAt=Now;
            }
            return;
        }
        if (Case==3)
        {
            // Jump from sprint, release Shift mid-air -> keeps air pace (not sprinting), drops to run on landing.
            if (Stage==0 && Move->IsMovingOnGround())
            {
                if (R.bIsCrouched) { R.Stand(); return; }
                R.Run();
                if (R.Sprinting() && R.PaceMode==1)
                {
                    R.Jump();
                    Stage=1; StageAt=Now;
                }
            }
            else if (Stage==1 && Move->IsFalling() && Now-StageAt>.12)
            {
                R.Walk();
                const bool AirKept=!R.bShiftHeld && R.PaceMode==1 && !R.Sprinting();
                Ok&=AirKept;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=3 air_kept=%d"),int(AirKept));
                R.StopJumping();
                Stage=2; StageAt=Now;
            }
            else if (Stage==2 && Move->IsMovingOnGround() && Now-StageAt>.1)
            {
                const bool LandRun=R.PaceMode==0 && !R.Sprinting();
                Ok&=LandRun;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIRBORNE_STANCE case=3 land_run=%d"),int(LandRun));
                UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s airborne_stance"),Ok ? TEXT("PASS") : TEXT("FAIL"));
                Case=4;
                FPlatformMisc::RequestExit(false);
            }
        }
    }

#include "PryorsWeaponFilm.inl"

    static void Tick(APryorsCharacter& Runner)
    {
        static const float Pitches[]={0.f,-60.f,40.f};
        static const uint8 Designs[]={4,1};
        constexpr int32 Count=UE_ARRAY_COUNT(Designs)*UE_ARRAY_COUNT(Pitches);
        static int32 Step=0;
        static int32 Phase=0;
        static bool Passed=true;
        static double At=-1;
        static float Yaw=0;
        auto* PC=Cast<APlayerController>(Runner.GetController());
        const double Now=Runner.GetWorld()->GetTimeSeconds();
        if (!PC || Step>Count) return;
        // Before the Getaway one: over the network both use its switch to be called (PryorsRig.cpp).
        static const bool bFilm=FCString::Stristr(FCommandLine::Get(),TEXT("-WeaponFilm="))!=nullptr;
        if (bFilm) return CheckFilm(Runner,*CastChecked<APryorsPlayerController>(PC),Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("GetawayNetTest"))) return CheckFilmPeer(Runner,*CastChecked<APryorsPlayerController>(PC),Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("GetawayPlayTest"))) return CheckGetaway(Runner,*CastChecked<APryorsPlayerController>(PC),Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("ZingutPlayTest"))) return CheckZingut(Runner,*CastChecked<APryorsPlayerController>(PC),Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("RedrawTest"))) return CheckRedraw(Runner,*CastChecked<APryorsPlayerController>(PC),Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("RecoilTest"))) return CheckRecoil(Runner,*PC,Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("ReloadSwapTest"))) return CheckReloadSwap(Runner,*CastChecked<APryorsPlayerController>(PC),Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("ShellTest"))) return CheckShells(Runner,*PC,Now);
        if (FParse::Param(FCommandLine::Get(),TEXT("AirborneStanceTest"))) return CheckAirborneStance(Runner,Now);
        // -AimLeft repeats every check over the left shoulder, with the mirrored left-handed hold.
        static const bool bLeft=FParse::Param(FCommandLine::Get(),TEXT("AimLeft"));
        if (bLeft) Runner.PerspectiveOptions.ShoulderMode=PryorsSettings::EShoulderMode::Left;
        if (FParse::Param(FCommandLine::Get(),TEXT("DryFireTest"))) return CheckDryFire(Runner,*CastChecked<APryorsPlayerController>(PC),Now);
        if (At<0) { At=Now+2.; Yaw=PC->GetControlRotation().Yaw; }
        const int32 Index=FMath::Min(Step,Count-1);
        const int32 Design=Designs[Index/UE_ARRAY_COUNT(Pitches)];
        const float Pitch=Pitches[Index%UE_ARRAY_COUNT(Pitches)];
        if (Step<Count)
        {
            Runner.Utility=0;
            if (Runner.DesignIndex()!=Design) Runner.SelectDesign(Design);
            // The relaxed third-person carry is intentionally low. Request the actual aim state.
            if (!Runner.bAiming) Runner.StartAim();
            PC->SetControlRotation(FRotator(Pitch,Yaw,0));
        }
        if (Step==Count)
        {
            // Moving trials in the shoulder view: strafe while firing, then sprint with the trigger held.
            static int32 Trial=0;
            static double TrialStart=-1;
            static double SprintStart=0;
            const FRotator View(0,Yaw,0);
            const FVector Side=-FRotationMatrix(View).GetUnitAxis(EAxis::Y);
            if (TrialStart<0)
            {
                // Give every city spawn the same unobstructed stride, as in the locomotion test.
                const FVector Start(-14200,-11500,3598);
                auto* Floor=Runner.GetWorld()->SpawnActor<AActor>();
                auto* Box=NewObject<UBoxComponent>(Floor);
                Floor->SetRootComponent(Box);
                Box->SetBoxExtent(FVector(3000,3000,20));
                Box->SetCollisionProfileName(TEXT("BlockAll"));
                Box->SetWorldLocation(Start-FVector(0,0,118));
                Box->SetMobility(EComponentMobility::Static);
                Box->RegisterComponent();
                Runner.SetActorLocationAndRotation(Start,View,false,nullptr,ETeleportType::ResetPhysics);
                if (Runner.DesignIndex()!=4) Runner.SelectDesign(4);
                Runner.EndAim();
                Runner.Charge=Runner.Capacity();
                PC->SetControlRotation(View);
                TrialStart=Now+1.;
                return;
            }
            if (Now<TrialStart) return;
            if (Trial<2 || (Trial==2 && Now-SprintStart<1.)) Runner.Left();
            if (Trial==0)
            {
                Runner.Walk();
                if (!Runner.bFiring) Runner.StartFire();
                if (Now-TrialStart<1.2) return;
                const FVector Barrel=Runner.OuterProp->GetForwardVector();
                const double Level=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Barrel.Z,-1.,1.)));
                const double Facing=FVector::DotProduct(Barrel.GetSafeNormal2D(),View.Vector());
                const bool Ok=Runner.GetVelocity().Size2D()>85. && Now-Runner.LastShotAt<.3 && FMath::Abs(Level)<6. && Facing>.93;
                Passed&=Ok;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIM_STRAFE design=%d speed=%.0f shot_age=%.2f level=%.1f facing=%.3f ok=%d"),
                    Runner.DesignIndex(),Runner.GetVelocity().Size2D(),Now-Runner.LastShotAt,Level,Facing,Ok);
                FString Folder;
                if (FParse::Value(FCommandLine::Get(),TEXT("AimShots="),Folder))
                    FScreenshotRequest::RequestScreenshot(Folder/TEXT("strafe_fire.png"),false,false);
                Trial=1;
                SprintStart=Now;
                Runner.Run();
                return;
            }
            if (Trial==1)
            {
                // The trigger stays down: starting the sprint must release it and turn the body to the path.
                // Sample before reaching the garage wall, while the feet still travel.
                static int32 Sample=0;
                static double MinFree=1000.,MaxFree=-1000.,MinCarry=1000.,MaxCarry=-1000.;
                static int32 Strides=0;
                if (Now-SprintStart>.36 && Runner.GetVelocity().Size2D()>.94*PryorsFps::Pace(1))
                {
                    auto* Rig=Runner.GetMesh();
                    const auto Hand=[&](FName Name) {
                        return Rig->GetSocketTransform(Name,RTS_Component).GetLocation()-
                            Rig->GetSocketTransform(TEXT("pelvis"),RTS_Component).GetLocation();
                    };
                    const FVector Free=Hand(bLeft ? TEXT("hand_r") : TEXT("hand_l"));
                    const FVector Carry=Hand(bLeft ? TEXT("hand_l") : TEXT("hand_r"));
                    MinFree=FMath::Min(MinFree,Free.Y);
                    MaxFree=FMath::Max(MaxFree,Free.Y);
                    MinCarry=FMath::Min(MinCarry,Carry.Y);
                    MaxCarry=FMath::Max(MaxCarry,Carry.Y);
                    // Every weapon is carried up beside the head (approved 18 Dec 2026).
                    Passed&=Carry.Z>25. && Runner.OuterProp->GetForwardVector().Z>.9;
                    ++Strides;
                }
                if (Sample<5 && Now-SprintStart>.32+.1*Sample && Runner.GetVelocity().Size2D()>.94*PryorsFps::Pace(1))
                {
                    auto* Body=Runner.GetMesh();
                    const FVector Base=Body->GetSocketTransform(TEXT("pelvis"),RTS_Component).GetLocation();
                    const FVector L=Body->GetSocketTransform(TEXT("hand_l"),RTS_Component).GetLocation()-Base;
                    const FVector R=Body->GetSocketTransform(TEXT("hand_r"),RTS_Component).GetLocation()-Base;
                    const double Down=Runner.OuterProp->GetForwardVector().Z;
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_STRIDE sample=%d left=%s right=%s down=%.3f"),
                        Sample,*L.ToString(),*R.ToString(),Down);
                    FString StrideFolder;
                    if (FParse::Value(FCommandLine::Get(),TEXT("AimShots="),StrideFolder))
                        FScreenshotRequest::RequestScreenshot(StrideFolder/(Sample==0 ? FString(TEXT("stride.png")) :
                            FString::Printf(TEXT("stride_%d.png"),Sample)),false,false);
                    ++Sample;
                }
                if (Now-SprintStart<.9) return;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_CARRY frames=%d free_cm=%.2f carry_cm=%.2f range_cm=%.2f..%.2f"),Strides,MaxFree-MinFree,MaxCarry-MinCarry,MinFree,MaxFree);
                // Gesture 11 full sprint in the gallery spans 5.87..38.17 cm.
                // This short in-game window can miss a peak. Test both sides of
                // the swing here, and compare every rotation in gesture11_arm.cjs.
                Passed&=Strides>=5 && MinFree<14. && MaxFree>28. && MaxCarry-MinCarry>5.;
                const double Turned=FVector::DotProduct(Runner.GetActorForwardVector(),Side);
                const bool Ok=Runner.Sprinting() && !Runner.bFiring && Runner.LastShotAt<SprintStart+.1 && Turned>.9;
                Passed&=Ok;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIM_SPRINT sprinting=%d firing=%d shot_after=%.2f turned=%.3f ok=%d"),
                    Runner.Sprinting(),Runner.bFiring,Runner.LastShotAt-SprintStart,Turned,Ok);
                FString Folder;
                if (FParse::Value(FCommandLine::Get(),TEXT("AimShots="),Folder))
                    FScreenshotRequest::RequestScreenshot(Folder/TEXT("sprint.png"),false,false);
                Runner.StopFire();
                Runner.Walk();
                Trial=2;
                SprintStart=Now;
                return;
            }
            if (Trial==2)
            {
                if (Now-SprintStart<.85) return;
                // Walking/running without firing keeps the body oriented towards the travel path.
                const double WalkTurned=FVector::DotProduct(Runner.GetActorForwardVector(),Side);
                const bool WalkOk=!Runner.Sprinting() && !Runner.bUseControllerRotationYaw &&
                    Runner.GetCharacterMovement()->bOrientRotationToMovement && WalkTurned>.9;
                Passed&=WalkOk;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AIM_WALK turned=%.3f control=%d orient=%d ok=%d"),
                    WalkTurned,Runner.bUseControllerRotationYaw,Runner.GetCharacterMovement()->bOrientRotationToMovement,WalkOk);
                Runner.StartFire();
                Trial=3;
                SprintStart=Now;
                return;
            }
            if (Trial>3)
            {
                // A new press with the sprint key held, first in a jump and then on the ground: the shot
                // leaves at once, the run pace stays while firing and the sprint returns by itself.
                static int32 Stage=0;
                static double StageAt=0, PressedAt=0, Takeoff=0;
                static bool bShotInAir=false;
                auto* Move=Runner.GetCharacterMovement();
                const bool bJump=Trial==4;
                const double Speed=Runner.GetVelocity().Size2D();
                Runner.Forward();
                if (Stage==0)
                {
                    Runner.SetActorLocationAndRotation(FVector(-16800,-11500,3598),View,false,nullptr,ETeleportType::ResetPhysics);
                    Runner.Charge=Runner.Capacity();
                    Runner.Run();
                    bShotInAir=false;
                    StageAt=Now; Stage=1;
                }
                else if (Stage==1 && Now-StageAt>.7 && Runner.Sprinting() && Speed>600. && Move->IsMovingOnGround())
                {
                    if (bJump) Runner.Jump();
                    StageAt=Now; Stage=2;
                }
                else if (Stage==2 && (!bJump || (Move->IsFalling() && Now-StageAt>.15)))
                {
                    Takeoff=Speed;
                    PressedAt=Now;
                    Runner.StartFire();
                    Stage=3;
                }
                else if (Stage==3)
                {
                    if (Runner.LastShotAt>=PressedAt && Move->IsFalling()) bShotInAir=true;
                    if (Now-PressedAt<.1) return;
                    const bool Ok=Runner.LastShotAt>=PressedAt && Runner.bFiring && !Runner.Sprinting() && Runner.bShiftHeld &&
                        (!bJump || (bShotInAir && Speed>Takeoff-40.));
                    Passed&=Ok;
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_SPRINT_FIRE jump=%d shot=%d air=%d speed=%.0f..%.0f ok=%d"),
                        bJump,Runner.LastShotAt>=PressedAt,bShotInAir,Takeoff,Speed,Ok);
                    Stage=4;
                }
                else if (Stage==4 && Now-PressedAt>1.1)
                {
                    const bool Ok=Runner.bFiring && !Runner.Sprinting() && Now-Runner.LastShotAt<.3 &&
                        Move->IsMovingOnGround() && Speed<450.;
                    Passed&=Ok;
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_SPRINT_HOLD jump=%d speed=%.0f firing=%d ok=%d"),bJump,Speed,Runner.bFiring,Ok);
                    Runner.StopFire();
                    StageAt=Now; Stage=5;
                }
                else if (Stage==5 && Now-StageAt>.8)
                {
                    const bool Ok=Runner.Sprinting() && !Runner.bFiring && Speed>600.;
                    Passed&=Ok;
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_SPRINT_RESUME jump=%d speed=%.0f ok=%d"),bJump,Speed,Ok);
                    Runner.StopJumping();
                    Runner.Walk();
                    Stage=0;
                    if (++Trial<6) return;
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s aim_pose"),Passed ? TEXT("PASS") : TEXT("FAIL"));
                    ++Step;
                    FPlatformMisc::RequestExit(false);
                }
                return;
            }
            if (Now-SprintStart<.8) return;
            // Firing eases the body back to the current view heading and locks control yaw.
            const double Back=FMath::Abs(FRotator::NormalizeAxis(Runner.GetActorRotation().Yaw-PC->GetControlRotation().Yaw));
            const bool Ok=Back<3. && Runner.bUseControllerRotationYaw;
            Passed&=Ok;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_AIM_RETURN yaw_error=%.1f control=%d ok=%d"),Back,Runner.bUseControllerRotationYaw,Ok);
            Runner.StopFire();
            Trial=4;
            return;
        }
        if (Now<At) return;
        if (Phase==0)
        {
            const FVector Barrel=Runner.OuterProp->GetForwardVector();
            const double Held=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Barrel.Z,-1.,1.)));
            const FVector Tip=Runner.MuzzlePoint();
            const FVector Lens=PC->PlayerCameraManager->GetCameraLocation();
            const double Ahead=FVector::DotProduct(Tip-Runner.OuterProp->GetComponentLocation(),Barrel);
            const FVector Offset=FRotator(0,PC->GetControlRotation().Yaw,0).UnrotateVector(Tip-Runner.ShotOrigin());
            // Shoulder view: the body's barrel matches the view.
            const double Error=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(
                FVector::DotProduct(Barrel,PC->GetControlRotation().Vector()),-1.,1.)));
            UE_LOG(LogTemp,Display,TEXT("PRYORS_BORE design=%d pitch=%.0f left=%d error_deg=%.3f"),
                Design,Pitch,int(bLeft),Error);
            const bool Ok=Runner.DesignIndex()==Design && Ahead>4. && FMath::Abs(Held-Pitch)<4. && Error<4.;
            Passed&=Ok;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_AIM_POSE design=%d pitch=%.0f held=%.1f ahead=%.1f lateral=%.1f reach=%.1f drop=%.1f tip=%s lens=%s ok=%d"),
                Design,Pitch,Held,Ahead,Offset.Y,Offset.X,Offset.Z,*Tip.ToString(),*Lens.ToString(),Ok);
            Runner.bPressPending=false;
            Runner.StartFire();
            Phase=1;
            At=Now+.03;
            return;
        }
        Runner.StopFire();
        FString Folder;
        if (FParse::Value(FCommandLine::Get(),TEXT("AimShots="),Folder))
            FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("aim_d%d_tp_p%d.png"),Design,int32(Pitch)),false,false);
        Phase=0;
        ++Step;
        At=Now+1.1;
    }
};

namespace PryorsAimPoseTest
{
    void Tick(APryorsCharacter& Runner){ FPryorsAimPoseTest::Tick(Runner); }
}
#endif
