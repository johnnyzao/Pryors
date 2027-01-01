#include "PryorsBooking.h"
#include "Identity/PryorsPlayerName.h"
#include "PryorsInk.h"
#include "PryorsSavedFile.h"
#include "InputCoreTypes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "PryorsBookingRoom.inl"

namespace
{
    FString File() { return PryorsSavedFile::Find(FPaths::ProjectSavedDir(),TEXT("Booking.ini"),TEXT("Ficha.ini")); }

    // Shared by paint and mouse input, in the gallery's 1280 by 720 frame.
    constexpr float ButtonX=520, ButtonY=418, ButtonW=240, ButtonH=56;
}

bool FPryorsBooking::Enabled()
{
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsNameOnly"))) return false;
#endif
    return true;
}

static FString BookingLookPath()
{
    return FPaths::ProjectSavedDir()/TEXT("BookingLook.ini");
}

bool FPryorsBooking::NeedsLook()
{
    if (!Enabled()) return false;
    FString Data;
    return !FFileHelper::LoadFileToString(Data,*BookingLookPath()) || Data!=TEXT("Ready=1");
}

bool FPryorsBooking::KeepLook()
{
    return FFileHelper::SaveStringToFile(TEXT("Ready=1"),*BookingLookPath());
}

bool FPryorsBooking::Wanted()
{
    if (FParse::Param(FCommandLine::Get(),TEXT("NoPryorsBooking")) || FApp::IsBenchmarking() || !FApp::CanEverRender()
        || FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsIntroProbe="))) return false;
#if !UE_BUILD_SHIPPING
    if (FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsBookingProbe="))) return true;
#endif
    // Older versions saved the name before marking the film complete.
    return !PryorsPlayerName::IsValidEntry(StoredName());
}

FString FPryorsBooking::StoredName()
{
    FString Text,Name;
    if (FFileHelper::LoadFileToString(Text,*File())) FParse::Value(*Text,TEXT("Name="),Name);
    return Name;
}

bool FPryorsBooking::NameOk() const
{
    return PryorsPlayerName::IsValidEntry(Name);
}

bool FPryorsBooking::CanWrite() const
{
    return !bFinished && !bSigned && (!Room || Room->Time==7);
}

void FPryorsBooking::Type(TCHAR C)
{
    if (!CanWrite() || Name.Len()>=PryorsPlayerName::MaxLength || !PryorsPlayerName::IsEntryCharacter(C)) return;
    Name.AppendChar(C);
    if (Room) { Room->Print(0,Name); Room->Sound(TEXT("/Game/Pryors/Audio/Booking/Booking_Letter")); }
    bSaveFailed=false;
}

void FPryorsBooking::Confirm()
{
    if (!CanWrite() || !NameOk()) return;
#if !UE_BUILD_SHIPPING
    if (FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsBookingProbe=")))
    {
        bSigned=true;
        bFinished=!Room;
        return;
    }
#endif
    // A single write keeps the file compatible with existing installations.
    bSigned=FFileHelper::SaveStringToFile(FString::Printf(TEXT("Name=%s\nDone=1\n"),*Name),*File());
    bSaveFailed=!bSigned;
    bFinished=bSigned && !Room;
}

void FPryorsBooking::Key(const FKey& K)
{
    if (Room && K==EKeys::Escape)
    {
        if (bSigned) bFinished=true;
        else Room->Time=7;
        return;
    }
    if (!CanWrite()) return;
    if (K==EKeys::Enter) Confirm();
    else if (K==EKeys::BackSpace && !Name.IsEmpty())
    {
        Name.LeftChopInline(1);
        if (Room) Room->Print(0,Name);
        bSaveFailed=false;
    }
}

void FPryorsBooking::Click(FVector2D Pos)
{
    if (PryorsPaper::In(Pos,ButtonX,Room ? 596 : ButtonY,ButtonW,ButtonH)) Confirm();
}

void FPryorsBooking::Tick(float Dt,UCameraComponent* Camera)
{
    if (Clock==0 && !Room && !bFallback && Enabled())
    {
        Room=MakeShared<FPryorsBookingRoom>();
        if (!Room->Open(Camera)) { Room.Reset(); bFallback=true; }
    }
    Clock+=Dt;
    if (Room)
    {
        Room->Advance(FMath::Clamp(Dt,0.f,.1f),bSigned,Name);
        if (!Room->Complete) { Room.Reset(); bFinished=bSigned; }
        else if (bFinished || Room->Time>=22)
        {
            Room->HandOver();
            bFinished=true;
        }
    }
#if !UE_BUILD_SHIPPING
    // Exercise the same handlers as the player without reading or changing the profile.
    FString Folder;
    if (!FParse::Value(FCommandLine::Get(),TEXT("PryorsBookingProbe="),Folder) || bFinished) return;
    if (Room)
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBookingRecord")))
        {

            if (CanWrite())
            {
                const FString Sample=FParse::Param(FCommandLine::Get(),TEXT("PryorsBookingHush")) ? TEXT("Hush") : TEXT("Raven");
                if (Room->Live>7.4f+Name.Len()*.19f && Name.Len()<Sample.Len()) Type(Sample[Name.Len()]);
                if (Room->Live>9.2f)
                {
                    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsNameClick"))) Click(FVector2D(ButtonX+ButtonW/2,624));
                    else Key(EKeys::Enter);
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_NAME confirmed=%d length=%d"),int32(bSigned),Name.Len());
                }
            }
            return;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBookingSkip")))
        {
            if (Room->Time<7 || bSigned) { Key(EKeys::Escape); return; }
        }
        if (!CanWrite() || Clock<7.4+.4*ProbeStep) return;
    }
    if (Clock<.4*(ProbeStep+1)) return;
    switch (ProbeStep++)
    {
    case 0:
        FScreenshotRequest::RequestScreenshot(Folder/TEXT("empty.png"),true,false);
        break;
    case 1:
        Type('A'); Type('!'); Type('b'); Key(EKeys::Enter); Key(EKeys::Escape);
        ensureAlways(!bFinished && Name==TEXT("Ab"));
        FScreenshotRequest::RequestScreenshot(Folder/TEXT("short.png"),true,false);
        break;
    case 2:
        Type('X'); Key(EKeys::BackSpace);
        if (Room && FParse::Param(FCommandLine::Get(),TEXT("PryorsBookingSkip")))
        {
            Type('3');
            ensureAlways(Name.Len()==3 && NameOk());
            FScreenshotRequest::RequestScreenshot(Folder/TEXT("name.png"),true,false);
            break;
        }
        for (TCHAR C : FString(TEXT("_123456789-0Z"))) Type(C);
        Click(FVector2D::ZeroVector);
        ensureAlways(!bFinished && Name==TEXT("Ab_123456789-0") && NameOk());
        FScreenshotRequest::RequestScreenshot(Folder/TEXT("name.png"),true,false);
        break;
    case 3:
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsNameClick"))) Click(FVector2D(ButtonX+ButtonW/2,(Room ? 596 : ButtonY)+ButtonH/2));
        else Key(EKeys::Enter);
        ensureAlways(bSigned);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_NAME confirmed=%d length=%d"),int32(bSigned),Name.Len());
        break;
    }
#endif
}

int32 FPryorsBooking::Paint(const FGeometry& G,FSlateWindowElementList& Out,int32 Layer) const
{
    using namespace PryorsInk;
    const FVector2f View(G.GetLocalSize());
    const float S=FMath::Max(.01f,FMath::Min(View.X/1280.f,View.Y/720.f));
    const PryorsPaper::FPaper P(G,Out,Layer,S,nullptr);
    if (Room)
    {
        const float T=Room->Time;
        if (T>=15.5f && T<17.5f)
        {
            P.Box(278,115,724,450,Bone);
            for (int I=0;I<2;++I)
            {
                FSlateBrush Image;
                Image.SetResourceObject(Room->Prints[I+2].Get());
                FSlateDrawElement::MakeBox(Out,++Layer,P.At(294+350*I,132,340,425),&Image,ESlateDrawEffect::None,FLinearColor::White);
            }
        }
        const TCHAR* Line=T>.6f && T<2.35f ? TEXT("Next.") : T>=2.5f && T<5.55f ? TEXT("Chin up. Eyes on the lens.") :
            T>=15.6f && T<18 ? TEXT("You're free to go.") : T>=18.8f && T<21 ? TEXT("For now.") : nullptr;
        if (Line) P.Note(640,642,24,Line,Bone,720,true,true);
        if (CanWrite())
        {
            for (int I=0;I<32;++I)
                P.Box(-P.Origin.X/S,520+I*6.25f,View.X/S,6.3f,Ink.CopyWithNewOpacity(FMath::SmoothStep(0.f,6.f,float(I))));
            bool Short=Name.Len()>0 && !NameOk();
            P.Note(640,572,17,bSaveFailed ? TEXT("Save failed") : Short ? TEXT("Too short: 3–14 characters") : TEXT("3–14 letters, numbers, _ or -"),
                bSaveFailed || Short ? Danger : Bone,440,true,true);
            P.Gothic(640,624,24,TEXT("Continue"),NameOk() ? Bone : Steel,190,true,true);
        }
        return Layer;
    }
    P.Box(-P.Origin.X/S,-P.Origin.Y/S,View.X/S,View.Y/S,Ink);
    P.Gothic(640,254,36,TEXT("Choose name"),Bone,480,true);

    // Player names keep their case and must never pass through the translation table.
    const FSlateFontInfo Font=PryorsType::Font(PryorsType::EFace::Label,28);
    const FVector2f Size(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Name,Font));
    if (!Name.IsEmpty())
        FSlateDrawElement::MakeText(Out,++Layer,P.At(640-Size.X*.5f,326-Size.Y*.5f,480,64),Name,Font,ESlateDrawEffect::None,Bone);
    if (FMath::Fmod(Clock,1.0)<.55) P.Box(642+Size.X*.5f,310,2,32,Bone);
    P.Box(420,354,440,1,Steel);
    const bool bShort=!Name.IsEmpty() && Name.Len()<PryorsPlayerName::MinLength;
    const TCHAR* Help=bSaveFailed ? TEXT("Save failed") : bShort ? TEXT("Too short: 3–14 characters") : TEXT("3–14 letters, numbers, _ or -");
    P.Note(640,379,17,Help,bSaveFailed || bShort ? Danger : Steel,440,true);

    // The ink textures can still be compiling on the first frame with a valid name.
    P.Gothic(640,ButtonY+ButtonH*.5f,24,TEXT("Continue"),NameOk() ? Bone : Steel,ButtonW-50,true);
    return Layer;
}
