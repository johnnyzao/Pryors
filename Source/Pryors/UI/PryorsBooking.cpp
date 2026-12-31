#include "PryorsBooking.h"
#include "Identity/PryorsPlayerName.h"
#include "PryorsInk.h"
#include "PryorsSavedFile.h"
#include "InputCoreTypes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
    FString File() { return PryorsSavedFile::Find(FPaths::ProjectSavedDir(),TEXT("Booking.ini"),TEXT("Ficha.ini")); }

    // Shared by paint and mouse input, in the gallery's 1280 by 720 frame.
    constexpr float ButtonX=520, ButtonY=418, ButtonW=240, ButtonH=56;
}

bool FPryorsBooking::Wanted()
{
    if (FParse::Param(FCommandLine::Get(),TEXT("NoPryorsBooking")) || FApp::IsBenchmarking() || !FApp::CanEverRender()
        || FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsIntroProbe="))) return false;
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBooking")) || FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsBookingProbe="))) return true;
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

void FPryorsBooking::Type(TCHAR C)
{
    if (bFinished || Name.Len()>=PryorsPlayerName::MaxLength || !PryorsPlayerName::IsEntryCharacter(C)) return;
    Name.AppendChar(C);
    bSaveFailed=false;
}

void FPryorsBooking::Confirm()
{
    if (bFinished || !NameOk()) return;
#if !UE_BUILD_SHIPPING
    if (FCString::Strifind(FCommandLine::Get(),TEXT("-PryorsBookingProbe=")))
    {
        bFinished=true;
        return;
    }
#endif
    // A single write keeps the file compatible with existing installations.
    bFinished=FFileHelper::SaveStringToFile(FString::Printf(TEXT("Name=%s\nDone=1\n"),*Name),*File());
    bSaveFailed=!bFinished;
}

void FPryorsBooking::Key(const FKey& K)
{
    if (bFinished) return;
    if (K==EKeys::Enter) Confirm();
    else if (K==EKeys::BackSpace && !Name.IsEmpty())
    {
        Name.LeftChopInline(1);
        bSaveFailed=false;
    }
}

void FPryorsBooking::Click(FVector2D Pos)
{
    if (PryorsPaper::In(Pos,ButtonX,ButtonY,ButtonW,ButtonH)) Confirm();
}

void FPryorsBooking::Tick(float Dt)
{
    Clock+=Dt;
#if !UE_BUILD_SHIPPING
    // Exercise the same handlers as the player without reading or changing the profile.
    FString Folder;
    if (!FParse::Value(FCommandLine::Get(),TEXT("PryorsBookingProbe="),Folder) || bFinished || Clock<.4*(ProbeStep+1)) return;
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
        for (TCHAR C : FString(TEXT("_123456789-0Z"))) Type(C);
        Click(FVector2D::ZeroVector);
        ensureAlways(!bFinished && Name==TEXT("Ab_123456789-0") && NameOk());
        FScreenshotRequest::RequestScreenshot(Folder/TEXT("name.png"),true,false);
        break;
    case 3:
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsNameClick"))) Click(FVector2D(ButtonX+ButtonW/2,ButtonY+ButtonH/2));
        else Key(EKeys::Enter);
        ensureAlways(bFinished);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_NAME confirmed=%d length=%d"),int32(bFinished),Name.Len());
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
