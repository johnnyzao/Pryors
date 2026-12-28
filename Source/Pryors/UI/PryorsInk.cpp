#include "PryorsInk.h"
#include "UObject/StrongObjectPtr.h"

namespace PryorsInk
{
    namespace
    {
        constexpr const TCHAR* MarkNames[]={TEXT("Paint"),TEXT("Stroke"),TEXT("Dab"),TEXT("Key"),TEXT("Logo"),TEXT("Brush"),TEXT("Star"),TEXT("Loop")};

        UTexture2D* MarkArt(EMark Mark)
        {
            static TStrongObjectPtr<UTexture2D> Loaded[UE_ARRAY_COUNT(MarkNames)];
            auto& Art=Loaded[int32(Mark)];
            if (!Art.IsValid())
            {
                const TCHAR* Name=MarkNames[int32(Mark)];
                Art.Reset(LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/Menu/Ink/T_Ink%s.T_Ink%s"),Name,Name),nullptr,LOAD_NoWarn));
            }
            return Art.Get();
        }
    }

    UTexture2D* Texture(EMark Mark) { return MarkArt(Mark); }

    FSlateBrush Picture(EMark Mark)
    {
        FSlateBrush Brush;
        if (UTexture2D* Art=MarkArt(Mark)) Brush.SetResourceObject(Art);
        else Brush.DrawAs=ESlateBrushDrawType::NoDrawType;
        return Brush;
    }

    FString Calm(const FString& Text)
    {
        const auto Letter=[](TCHAR C) { return FChar::ToUpper(C)!=FChar::ToLower(C); };
        int32 Letters=0;
        for (const TCHAR C : Text) Letters+=Letter(C);
        if (Letters<4 || !Text.Equals(PryorsType::Upper(Text),ESearchCase::CaseSensitive)) return Text;
        FString Out=FText::FromString(Text).ToLower().ToString();
        // A number that opens the sentence takes the place of its capital.
        bool bStart=true;
        for (int32 I=0;I<Out.Len();++I)
        {
            if (Out[I]==TEXT('.')) bStart=true;
            else if (bStart && FChar::IsDigit(Out[I])) bStart=false;
            else if (bStart && Letter(Out[I])) { Out[I]=FChar::ToUpper(Out[I]); bStart=false; }
        }
        for (int32 At=Out.Find(TEXT("pry"),ESearchCase::CaseSensitive);At!=INDEX_NONE;At=Out.Find(TEXT("pry"),ESearchCase::CaseSensitive,ESearchDir::FromStart,At+3))
            if ((!At || !Letter(Out[At-1])) && (At+3>=Out.Len() || !Letter(Out[At+3]))) Out[At]=TEXT('P');
        return Out;
    }

    void Warm() { for (int32 I=0;I<UE_ARRAY_COUNT(MarkNames);++I) MarkArt(EMark(I)); }

    void Stamp(const PryorsPaper::FPaper& Paper,EMark Mark,float X,float Y,float W,float H,FLinearColor Color,float Across,float Down)
    {
        Across=FMath::Clamp(Across,0.f,1.f);
        Down=FMath::Clamp(Down,0.f,1.f);
        if (!MarkArt(Mark) || Color.A<.005f || Across*Down<=0) return;
        FSlateBrush Brush=Picture(Mark);
        Brush.SetUVRegion(FBox2f(FVector2f::ZeroVector,FVector2f(Across,Down)));
        FSlateDrawElement::MakeBox(Paper.Out,++Paper.L,Paper.At(X,Y,W*Across,H*Down),&Brush,ESlateDrawEffect::None,Color);
    }

    void Logo(const PryorsPaper::FPaper& Paper,float X,float Bottom,float W,float Alpha)
    {
        const float H=W*LogoRatio;
        Stamp(Paper,EMark::Logo,X,Bottom-H,W,H,FLinearColor(1,1,1,Alpha));
    }
}
