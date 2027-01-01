// All lights belong to the temporary set. Keep their positions locked to the props.
namespace BookingLight
{
    static USpotLightComponent* Spot(FPryorsBookingRoom& Room,FVector At,FVector Target,
        FLinearColor Colour,float Reach,float Inner,float Outer,float Radius,bool Shadows)
    {
        auto* Light=Room.Part<USpotLightComponent>();
        Light->SetIntensity(0.f);
        Light->SetIntensityUnits(ELightUnits::Unitless);
        Light->SetRelativeLocationAndRotation(At,(Target-At).Rotation());
        Light->SetLightColor(Colour);
        Light->SetAttenuationRadius(Reach);
        Light->SetOuterConeAngle(Outer);
        Light->SetInnerConeAngle(Inner);
        Light->SetSourceRadius(Radius);
        Light->SetCastShadows(Shadows);
        if (Shadows)
        {
            Light->SetShadowBias(.32f);
            // Short traces at the eyelids, hairline and collar, independent of shot size.
            Light->ContactShadowLengthInWS=true;
            Light->ContactShadowLength=1.6f;
            Light->MarkRenderStateDirty();
        }
        return Light;
    }

    static void PortraitMaterials(USkeletalMeshComponent& Rig)
    {
        for (int32 Slot=0;Slot<Rig.GetNumMaterials();++Slot)
        {
            auto* Original=Rig.GetMaterial(Slot);
            auto* Layer=Cast<UMaterialInstanceDynamic>(Original);
            UMaterialInterface* Base=Layer ? Layer->Parent.Get() : Original;
            if (!Base) continue;
            const FString Name=Base->GetName();
            if (Name!=TEXT("M_Raven_Skin") && Name!=TEXT("M_Raven_SkinLayers") &&
                Name!=TEXT("M_Hush_Skin") && Name!=TEXT("M_Hush_SkinInk") &&
                Name!=TEXT("M_Raven_Detail") && Name!=TEXT("M_Hush_Detail")) continue;
            if (Base->GetPathName()!=FString::Printf(TEXT("/Game/Pryors/People/Street/Materials/%s.%s"),*Name,*Name)) continue;
            const FString Path=FString::Printf(TEXT("/Game/Pryors/Art/Booking/Look/%s_Portrait.%s_Portrait"),*Name,*Name);
            auto* Portrait=LoadObject<UMaterialInterface>(nullptr,*Path,nullptr,LOAD_NoWarn | LOAD_Quiet);
            if (!Portrait) continue;
            Portrait->EnsureIsComplete();
            if (auto* Local=UMaterialInstanceDynamic::Create(Portrait,&Rig))
            {
                if (Layer) Local->CopyParameterOverrides(Layer);
                Rig.SetMaterial(Slot,Local);
            }
        }
    }

    bool Open(FPryorsBookingRoom& Room)
    {
        PortraitMaterials(*Room.Rig);
        const FVector Mark(0,0,145);
        const FVector Shade(146,112,211);
        Room.Lamp=Spot(Room,Shade+(Mark-Shade).GetSafeNormal()*22,Mark,
            {1.f,.975f,.95f},365,17,37,4,true);
        // Broad return from the camera side, just above the lens line.
        Room.Bounce=Spot(Room,{-26,147,171},{0,0,143},{.89f,.94f,1.f},305,20,45,24,false);
        Room.Bounce->SetSoftSourceRadius(15);
        Room.Edge=Spot(Room,{-156,56,203},{0,0,117},{.62f,.78f,1.f},355,28,58,38,false);
        Room.Burst=Spot(Room,{106,178,171},Mark,{.96f,.98f,1.f},470,24,44,1,true);
        // Bias only the temporary rig and attached hair and garments.
        Room.Rig->StreamingDistanceMultiplier=2.f;
        Room.Rig->MarkRenderStateDirty();
        TArray<USceneComponent*> Parts;
        Room.Rig->GetChildrenComponents(true,Parts);
        for (auto* Part : Parts)
        {
            if (auto* Hair=Cast<UStaticMeshComponent>(Part))
                Hair->StreamingDistanceMultiplier=FMath::Max(1.5f,Hair->StreamingDistanceMultiplier);
            else if (auto* Garment=Cast<USkeletalMeshComponent>(Part))
                Garment->StreamingDistanceMultiplier=FMath::Max(1.5f,Garment->StreamingDistanceMultiplier);
            else continue;
            Part->MarkRenderStateDirty();
        }
        return true;
    }

    static float SinceFlash(float Time)
    {
        return Time-(Time>=15.f ? 15.f : 9.6f);
    }

    void Advance(FPryorsBookingRoom& Room,float Time,float Live)
    {
        const float On=FMath::SmoothStep(.55f,.61f,Time)*(1.f-FMath::SmoothStep(21.f,21.05f,Time));
        const float Close=FMath::SmoothStep(2.2f,2.55f,Time)*(1.f-FMath::SmoothStep(5.3f,5.6f,Time));
        const float Board=FMath::SmoothStep(5.3f,5.6f,Time)*(1.f-FMath::SmoothStep(7.f,7.35f,Time));
        const float Portrait=FMath::SmoothStep(7.f,7.3f,Time)*(1.f-FMath::SmoothStep(9.6f,9.85f,Time));
        const float Profile=FMath::SmoothStep(10.55f,13.5f,Time);
        const float Last=FMath::SmoothStep(17.15f,17.55f,Time);
        const float Age=SinceFlash(Time);
        const float Pulse=Age<0.f ? 0.f : 1.f-FMath::SmoothStep(.045f,.155f,Age);
        // Hand back at equal incident light on the mark (209 vs 174 cm).
        // Crossfading two shadow maps would split the silhouette on the chart.
        const float Key=On*(13400.f-900.f*Board-3100.f*Profile);
        const float Flash=118000.f*Pulse;
        const bool Photograph=Flash>1.44f*Key;
        Room.Lamp->SetIntensity(Photograph ? 0.f : Key);
        Room.Bounce->SetIntensity(On*(920.f+400.f*Close+350.f*Board+680.f*Portrait+490.f*Profile+430.f*Last));
        Room.Edge->SetIntensity(3650.f+250.f*Profile);
        Room.Burst->SetIntensity(Photograph ? Flash : 0.f);
    }

    void Grade(FPostProcessSettings& Look,float Time)
    {
        const float Age=SinceFlash(Time);
        const float Recovery=FMath::SmoothStep(.045f,.17f,Age)*(1.f-FMath::SmoothStep(.17f,.72f,Age));
        Look.bOverride_AutoExposureMethod=true;
        Look.AutoExposureMethod=AEM_Manual;
        Look.bOverride_AutoExposureApplyPhysicalCameraExposure=true;
        Look.AutoExposureApplyPhysicalCameraExposure=false;
        Look.bOverride_AutoExposureBias=true;
        Look.AutoExposureBias=Time<.55f || Time>=21.05f ? -3.4f : -1.42f-.52f*Recovery;
        Look.bOverride_ColorSaturation=true;
        Look.ColorSaturation=FVector4(1,1,1,.84);
        Look.bOverride_ColorContrast=true;
        Look.ColorContrast=FVector4(1,1,1,1.055);
        Look.bOverride_VignetteIntensity=true;
        Look.VignetteIntensity=.34f;
        Look.bOverride_BloomIntensity=true;
        Look.BloomIntensity=.14f;
    }
}
