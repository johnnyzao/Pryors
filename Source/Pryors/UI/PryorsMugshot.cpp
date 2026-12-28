#include "PryorsMugshot.h"
#include "PryorsFonts.h"
#include "PryorsGameState.h"
#include "PryorsStreet.h"
#include "CanvasItem.h"
#include "CanvasTypes.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Misc/CoreDelegates.h"
#include "PreviewScene.h"
#include "RenderUtils.h"
#include "TextureResource.h"
#include "UObject/StrongObjectPtr.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

namespace PryorsMugshot
{
    namespace
    {
        constexpr int32 Width=512,Height=640;
        constexpr int32 IconSize=256,SheetWidth=512,SheetHeight=1024;
        // Prints kept. Whatever is still in use elsewhere stays alive on its own.
        constexpr int32 Album=32;
        // Corners of the photograph in T_Field_138, clockwise from the top left: Assets/Equipment/PoliceFile/place.json.
        constexpr double Corners[4][2]={{74.29,64.32},{144.89,39.46},{164.28,120.09},{93.68,144.95}};
        // The photograph without its border, and the empty part of the stamp, in T_PoliceFile_Cover (pictures.py).
        constexpr double PhotoX=10.24,PhotoY=698.22,PhotoW=235.52,PhotoH=295.55;
        constexpr double NameX=256,NameY=563,NameW=286,NamePixels=46;

        UTexture2D* Picture(const TCHAR* Path)
        {
            return LoadObject<UTexture2D>(nullptr,Path,nullptr,LOAD_NoWarn|LOAD_Quiet);
        }

        // Half floats are linear on the way in and on the way out, so no step changes the colours.
        UTextureRenderTarget2D* Target(int32 W,int32 H,bool bMips,const FLinearColor& Empty=FLinearColor::Transparent)
        {
            auto* Image=NewObject<UTextureRenderTarget2D>(GetTransientPackage(),NAME_None,RF_Transient);
            Image->RenderTargetFormat=RTF_RGBA16f;
            Image->ClearColor=Empty;
            Image->bAutoGenerateMips=bMips;
            Image->Filter=bMips ? TF_Trilinear : TF_Bilinear;
            Image->AddressX=Image->AddressY=TA_Clamp;
            Image->InitAutoFormat(W,H);
            Image->UpdateResourceImmediate(true);
            return Image;
        }

        void Paste(FCanvas& Canvas,const UTexture* Texture,const FVector2D& At,const FVector2D& Size,ESimpleElementBlendMode Blend)
        {
            if (!Texture || !Texture->GetResource()) return;
            FCanvasTileItem Tile(At,Texture->GetResource(),Size,FVector2D::ZeroVector,FVector2D(1,1),FLinearColor::White);
            Tile.BlendMode=Blend;
            Canvas.DrawItem(Tile);
        }

        // A seven-pixel tile holds two offset dots, giving a 45-degree screen at a pitch of 4.95 px.
        // Precompute coverage at each tone so the screen never moves with the menu camera.
        UTexture2D* Newsprint(UTextureRenderTarget2D& Exposure)
        {
            auto* Resource=Exposure.GameThread_GetRenderTargetResource();
            TArray<FColor> Pixels;
            if (!Resource || !Resource->ReadPixels(Pixels) || Pixels.Num()!=Width*Height) return nullptr;

            constexpr int32 Tile=7;
            static const auto Screen=[]
            {
                TStaticArray<uint8,Tile*Tile*256> Table;
                for (int32 Y=0;Y<Tile;++Y) for (int32 X=0;X<Tile;++X)
                {
                    const float DX=FMath::Abs(X-3.f),DY=FMath::Abs(Y-3.f);
                    const float Distance=FMath::Sqrt(FMath::Min(DX*DX+DY*DY,
                        FMath::Square(3.5f-DX)+FMath::Square(3.5f-DY)));
                    for (int32 Tone=0;Tone<256;++Tone)
                    {
                        const float Light=FMath::Clamp((Tone-16.f)/226.f,0.f,1.f);
                        const float Radius=FMath::Sqrt((1-Light)*24.5f/UE_PI);
                        const float Paper=FMath::SmoothStep(Radius-.7f,Radius+.7f,Distance);
                        Table[(Y*Tile+X)*256+Tone]=uint8(20+224*FMath::Lerp(Light,Paper,.70f));
                    }
                }
                return Table;
            }();
            for (int32 Y=0;Y<Height;++Y) for (int32 X=0;X<Width;++X)
            {
                FColor& Pixel=Pixels[Y*Width+X];
                const int32 Tone=(54*Pixel.R+183*Pixel.G+19*Pixel.B+128)>>8;
                const uint8 Gray=Screen[((Y%Tile)*Tile+X%Tile)*256+Tone];
                Pixel=FColor(Gray,Gray,Gray,255);
            }
            auto* Image=UTexture2D::CreateTransient(Width,Height,PF_B8G8R8A8,NAME_None,
                TConstArrayView64<uint8>(reinterpret_cast<const uint8*>(Pixels.GetData()),Pixels.Num()*sizeof(FColor)));
            if (!Image) return nullptr;
            Image->SRGB=true;
            Image->Filter=TF_Bilinear;
            Image->AddressX=Image->AddressY=TA_Clamp;
            Image->UpdateResource();
            return Image;
        }

        struct FPrint
        {
            TStrongObjectPtr<UTextureRenderTarget2D> Icon,Cover;
            FString Name;
            PryorsStreet::FLook Look;
            uint64 Used=0;
            bool bTaken=false,bNewspaper=false;
            TStrongObjectPtr<UTexture2D> Portrait;
        };

        // Photo is null while the portrait is not there yet: the silhouette of the artwork shows.
        void Compose(const FPrint& Print,UTextureRenderTarget2D* Photo)
        {
            if (auto* Resource=Print.Icon->GameThread_GetRenderTargetResource())
            {
                FCanvas Canvas(Resource,nullptr,FGameTime(),GMaxRHIFeatureLevel);
                Canvas.Clear(FLinearColor::Transparent);
                const FVector2D All(IconSize,IconSize);
                Paste(Canvas,Picture(TEXT("/Game/Pryors/Art/Clay/HUD/Inventory/T_Field_138.T_Field_138")),FVector2D::ZeroVector,All,SE_BLEND_Opaque);
                if (Photo && Photo->GetResource())
                {
                    FCanvasUVTri Halves[2];
                    const auto Corner=[](int32 I) { return FVector2D(Corners[I][0],Corners[I][1]); };
                    const FVector2D UV[]={FVector2D(0,0),FVector2D(1,0),FVector2D(1,1),FVector2D(0,1)};
                    for (int32 I=0;I<2;++I)
                    {
                        auto& Half=Halves[I];
                        Half.V0_Pos=Corner(0); Half.V1_Pos=Corner(I+1); Half.V2_Pos=Corner(I+2);
                        Half.V0_UV=UV[0]; Half.V1_UV=UV[I+1]; Half.V2_UV=UV[I+2];
                        Half.V0_Color=Half.V1_Color=Half.V2_Color=FLinearColor::White;
                    }
                    FCanvasTriangleItem Face(TArray<FCanvasUVTri>(Halves,2),Photo->GetResource());
                    Face.BlendMode=SE_BLEND_Translucent;
                    Canvas.DrawItem(Face);
                    // The clip and the edges of the photograph go back over it.
                    Paste(Canvas,Picture(TEXT("/Game/Pryors/Equipment/PoliceFile/T_PoliceFile_Top.T_PoliceFile_Top")),FVector2D::ZeroVector,All,SE_BLEND_Translucent);
                }
                Canvas.Flush_GameThread();
            }
            if (auto* Resource=Print.Cover->GameThread_GetRenderTargetResource())
            {
                FCanvas Canvas(Resource,nullptr,FGameTime(),GMaxRHIFeatureLevel);
                Paste(Canvas,Picture(TEXT("/Game/Pryors/Equipment/PoliceFile/T_PoliceFile_Cover.T_PoliceFile_Cover")),FVector2D::ZeroVector,FVector2D(SheetWidth,SheetHeight),SE_BLEND_Opaque);
                if (Photo) Paste(Canvas,Photo,FVector2D(PhotoX,PhotoY),FVector2D(PhotoW,PhotoH),SE_BLEND_Translucent);
                if (!Print.Name.IsEmpty() && FSlateApplication::IsInitialized())
                {
                    static const TSharedRef<FCompositeFont> Typed=PryorsFace(TEXT("CourierPrime-Bold.ttf"));
                    const FString Name=Print.Name.ToUpper();
                    const auto Measure=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
                    // Slate sizes are points: three quarters of a pixel.
                    FSlateFontInfo Font(Typed,float(NamePixels*.75));
                    FVector2D Size(Measure->Measure(Name,Font));
                    if (Size.X>NameW)
                    {
                        Font.Size*=float(NameW/Size.X);
                        Size=FVector2D(Measure->Measure(Name,Font));
                    }
                    FCanvasTextItem Line(FVector2D(NameX,NameY)-Size*.5,FText::FromString(Name),Font,FLinearColor::FromSRGBColor(FColor(27,26,30)));
                    Line.BlendMode=SE_BLEND_Translucent;
                    Canvas.DrawItem(Line);
                }
                Canvas.Flush_GameThread();
                Print.Cover->UpdateResourceImmediate(false);
            }
        }

        TMap<FString,FPrint> Prints;
        bool bClosed=false;

        // The room where the photographs are taken. It exists only while somebody waits for one.
        class FBooth : public FPreviewScene
        {
        public:
            FBooth() : FPreviewScene(ConstructionValues().SetEditor(false).SetTransactional(false)
                .SetCreateDefaultLighting(false).AllowAudioPlayback(false).SetForceMipsResident(true))
            {
                GetWorld()->SetShouldTick(false);
                // Without anti-aliasing the capture leaves the alpha of the clear colour, so that one is opaque.
                Photo=Target(Width,Height,true,FLinearColor::Black);
                Build();
            }
            virtual void AddReferencedObjects(FReferenceCollector& Collector) override
            {
                FPreviewScene::AddReferencedObjects(Collector);
                Collector.AddReferencedObject(Photo);
            }
            virtual FString GetReferencerName() const override { return TEXT("PryorsMugshot"); }

            // False when there is nothing left to photograph.
            bool Step()
            {
                if (!Sitter.IsValid())
                {
                    Key.Reset();
                    for (const auto& Print:Prints) if (!Print.Value.bTaken) { Key=Print.Key; break; }
                    if (Key.IsEmpty()) return false;
                    if (!Seat(Prints[Key].Look)) Prints[Key].bTaken=true;
                    return true;
                }
                auto* Print=Prints.Find(Key);
                if (!Print) { Clear(); return true; }
                const double Wait=FPlatformTime::Seconds()-Since;
#if WITH_EDITOR
                if (Wait<25 && GShaderCompilingManager && GShaderCompilingManager->IsCompiling()) { Frames=0; return true; }
#endif
                if (!Frames && Wait<2 && Streaming()) return true;
                Camera->CaptureScene();
                // The first exposures settle the shadows and the edges.
                if (++Frames<4) return true;
                if (Print->bNewspaper)
                {
                    // Print once per look. The shared booth and police folder retain their colour.
                    Print->Portrait.Reset(Newsprint(*Photo.Get()));
                    Print->bTaken=true;
                    Clear();
                    return true;
                }
                // The plate with the number, in front of the chest.
                if (auto* Resource=Photo->GameThread_GetRenderTargetResource())
                {
                    FCanvas Canvas(Resource,nullptr,FGameTime(),GMaxRHIFeatureLevel);
                    Paste(Canvas,Picture(TEXT("/Game/Pryors/Equipment/PoliceFile/T_PoliceFile_Plate.T_PoliceFile_Plate")),FVector2D::ZeroVector,FVector2D(Width,Height),SE_BLEND_Translucent);
                    Canvas.Flush_GameThread();
                    Photo->UpdateResourceImmediate(false);
                }
                Compose(*Print,Photo);
                Print->bTaken=true;
                UE_LOG(LogTemp,Log,TEXT("PRYORS_MUGSHOT ready ms=%.0f"),Wait*1000);
                Clear();
                return true;
            }

        private:
            TObjectPtr<UTextureRenderTarget2D> Photo;
            USceneCaptureComponent2D* Camera=nullptr;
            USceneComponent* Wall=nullptr;
            TWeakObjectPtr<AActor> Sitter;
            FString Key;
            double Since=0;
            int32 Frames=0;

            template<class T> T* Make() { return NewObject<T>(GetTransientPackage(),NAME_None,RF_Transient); }

            void Lamp(ULocalLightComponent* Light,const FVector& At,const FVector& Aim,const FLinearColor& Tone,float Candela,float Reach)
            {
                Light->SetMobility(EComponentMobility::Movable);
                Light->IntensityUnits=ELightUnits::Candelas;
                Light->Intensity=Candela;
                Light->LightColor=Tone.ToFColor(true);
                Light->AttenuationRadius=Reach;
                AddComponent(Light,FTransform((Aim-At).Rotation(),At));
            }

            void Build()
            {
                // The lamps of the Wardrobe (PryorsWardrobeSet.cpp), around somebody standing at the origin and facing -X.
                const auto Panel=[&](const FVector& At,double Aim,const FLinearColor& Tone,float Candela,float W,float H)
                {
                    auto* Light=Make<URectLightComponent>();
                    Light->SourceWidth=W;
                    Light->SourceHeight=H;
                    Lamp(Light,At,FVector(0,0,Aim),Tone,Candela,700);
                };
                Panel(FVector(-125,-135,235),135,FLinearColor(1,.93f,.86f),1460,60,60);
                Panel(FVector(35,140,240),150,FLinearColor(.55f,.74f,1),1700,40,120);
                // The fill comes from the camera and is stronger than there: the face has to read at the size of a stamp.
                const auto Fill=[&](const FVector& At,const FLinearColor& Tone,float Candela)
                {
                    auto* Light=Make<UPointLightComponent>();
                    Light->CastShadows=false;
                    Light->SourceRadius=60;
                    Light->SoftSourceRadius=90;
                    Light->SpecularScale=0;
                    Lamp(Light,At,FVector(0,0,150),Tone,Candela,520);
                };
                Fill(FVector(-170,-40,12),FLinearColor(.60f,.74f,.95f),90);
                Fill(FVector(-150,60,165),FLinearColor(.80f,.88f,1),260);

                // The wall with the lines of height moves with whoever stands in front of it.
                Wall=Make<USceneComponent>();
                AddComponent(Wall,FTransform::Identity);
                auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
                auto* Clay=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Palette/M_Clay.M_Clay"));
                const auto Slab=[&](const FVector& At,const FVector& Size,FColor Tone)
                {
                    auto* Part=Make<UStaticMeshComponent>();
                    Part->SetStaticMesh(Cube);
                    if (Clay)
                    {
                        auto* Paint=UMaterialInstanceDynamic::Create(Clay,Part);
                        Paint->SetVectorParameterValue(TEXT("Tint"),FLinearColor::FromSRGBColor(Tone));
                        Part->SetMaterial(0,Paint);
                    }
                    Part->SetCastShadow(false);
                    AddComponent(Part,FTransform(FQuat::Identity,At,Size/100.));
                    Part->AttachToComponent(Wall,FAttachmentTransformRules::KeepRelativeTransform);
                };
                Slab(FVector(57,0,0),FVector(4,240,200),FColor(178,186,190));
                for (int32 I=-7;I<=7;++I) Slab(FVector(54.9,0,I*8.),FVector(.4,240,I%2 ? .5 : 1.),FColor(82,88,94));

                Camera=Make<USceneCaptureComponent2D>();
                Camera->bCaptureEveryFrame=false;
                Camera->bCaptureOnMovement=false;
                Camera->bAlwaysPersistRenderingState=true;
                // Linear, with the tone curve of the game.
                Camera->CaptureSource=ESceneCaptureSource::SCS_FinalToneCurveHDR;
                Camera->TextureTarget=Photo;
                auto& Show=Camera->ShowFlags;
                Show.SetMotionBlur(false);
                Show.SetTemporalAA(false);
                Show.SetAntiAliasing(true);
                Show.SetLumenGlobalIllumination(false);
                Show.SetLumenReflections(false);
                Show.SetFog(false);
                Show.SetAtmosphere(false);
                Show.SetDepthOfField(false);
                Show.SetLensFlares(false);
                Show.SetBloom(false);
                Show.SetVignette(false);
                Show.SetEyeAdaptation(true);
                Camera->PostProcessBlendWeight=1;
                auto& Grade=Camera->PostProcessSettings;
                Grade.bOverride_AutoExposureMethod=true;
                Grade.AutoExposureMethod=AEM_Manual;
                Grade.bOverride_AutoExposureApplyPhysicalCameraExposure=true;
                Grade.AutoExposureApplyPhysicalCameraExposure=false;
                // The exposure of the Wardrobe.
                Grade.bOverride_AutoExposureBias=true;
                Grade.AutoExposureBias=-4.8f;
                AddComponent(Camera,FTransform::Identity);
            }

            bool Seat(const PryorsStreet::FLook& Look)
            {
                if (!PryorsStreet::Available()) return false;
                auto* Actor=GetWorld()->SpawnActor<AActor>();
                if (!Actor) return false;
                auto* Root=NewObject<USceneComponent>(Actor);
                Actor->SetRootComponent(Root);
                Root->RegisterComponent();
                auto* Rig=PryorsStreet::Spawn(*Actor);
                PryorsStreet::Apply(*Rig,Look);
                // This world has no clock.
                Rig->TickComponent(.05f,LEVELTICK_All,nullptr);
                Rig->RefreshBoneTransforms();
                GetWorld()->SendAllEndOfFrameUpdates();
                Sitter=Actor;
                Since=FPlatformTime::Seconds();
                Frames=0;
                if (Rig->GetBoneIndex(TEXT("head"))==INDEX_NONE) { Clear(); return false; }
                Actor->ForEachComponent<UMeshComponent>(false,[](UMeshComponent* Part) { Part->SetTextureForceResidentFlag(true); });
                // Head and shoulders, with room for tall hair, and the same frame for everybody.
                constexpr double Tall=50,Away=190;
                const FVector Middle=Rig->GetBoneLocation(TEXT("head"))+FVector(0,0,2);
                Camera->FOVAngle=float(2*FMath::RadiansToDegrees(FMath::Atan(Tall*.5*Width/Height/Away)));
                Camera->SetWorldLocationAndRotation(Middle-FVector(Away,0,0),FRotator::ZeroRotator);
                Wall->SetWorldLocation(FVector(0,0,Middle.Z));
                return true;
            }

            void Clear()
            {
                if (Sitter.IsValid()) Sitter->Destroy();
                Sitter.Reset();
            }

            bool Streaming() const
            {
                bool bWaiting=false;
                Sitter->ForEachComponent<UMeshComponent>(false,[&](UMeshComponent* Part)
                {
                    TArray<UTexture*> Used;
                    Part->GetUsedTextures(Used,GetCachedScalabilityCVars().MaterialQualityLevel);
                    for (auto* Texture:Used)
                        if (auto* Stream=Cast<UStreamableRenderAsset>(Texture)) bWaiting|=Stream->IsStreamable() && !Stream->IsFullyStreamedIn();
                });
                return bWaiting;
            }
        };

        TUniquePtr<FBooth> Booth;
        FTSTicker::FDelegateHandle Clock;

        FPrint* RequestPrint(const TArray<uint8>& Street,const FString& Name,bool bNewspaper)
        {
            if (bClosed || !FApp::CanEverRender() || IsRunningDedicatedServer()) return nullptr;
            FPrint Fresh;
            if (!PryorsStreet::Unpack(Street,Fresh.Look)) return nullptr;
            const FString Key=FString(bNewspaper ? TEXT("press/") : TEXT("file/"))+FString::FromHexBlob(Street.GetData(),Street.Num())+TEXT("/")+Name;
            if (auto* Known=Prints.Find(Key))
            {
                Known->Used=GFrameCounter;
                return Known;
            }
            static bool bWatching=false;
            if (!bWatching)
            {
                bWatching=true;
                FCoreDelegates::OnEnginePreExit.AddLambda([]
                {
                    bClosed=true;
                    if (Clock.IsValid()) FTSTicker::GetCoreTicker().RemoveTicker(Clock);
                    Booth.Reset();
                    Prints.Reset();
                });
            }
            if (Prints.Num()>=Album)
            {
                FString Oldest;
                uint64 Age=MAX_uint64;
                for (const auto& Other:Prints) if (Other.Value.bTaken && Other.Value.Used<Age) { Age=Other.Value.Used; Oldest=Other.Key; }
                Prints.Remove(Oldest);
            }
            Fresh.Name=Name;
            Fresh.Used=GFrameCounter;
            Fresh.bNewspaper=bNewspaper;
            if (!bNewspaper)
            {
                Fresh.Icon.Reset(Target(IconSize,IconSize,false));
                Fresh.Cover.Reset(Target(SheetWidth,SheetHeight,true));
                Compose(Fresh,nullptr);
            }
            auto& Print=Prints.Add(Key,MoveTemp(Fresh));
            if (!Clock.IsValid())
                Clock=FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
                {
                    if (!Booth) Booth=MakeUnique<FBooth>();
                    if (Booth->Step()) return true;
                    Booth.Reset();
                    Clock.Reset();
                    return false;
                }));
            return &Print;
        }

        FPrint* Find(const UWorld* World,int32 Item)
        {
            const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
            const auto* Folder=State ? State->FindFolder(Item) : nullptr;
            return Folder ? RequestPrint(Folder->Look,Folder->Name,false) : nullptr;
        }
    }

    UTexture* Newspaper(const TArray<uint8>& Street)
    {
        const auto* Print=RequestPrint(Street,FString(),true);
        return Print ? Print->Portrait.Get() : nullptr;
    }

    UTexture* Icon(const UWorld* World,int32 Item)
    {
        const auto* Print=Find(World,Item);
        return Print ? Print->Icon.Get() : nullptr;
    }
    UTexture* Cover(const UWorld* World,int32 Item)
    {
        const auto* Print=Find(World,Item);
        return Print ? Print->Cover.Get() : nullptr;
    }
}
