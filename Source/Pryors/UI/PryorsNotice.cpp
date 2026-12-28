#include "PryorsNotice.h"

#include "PryorsText.h"
#include "Widgets/SLeafWidget.h"

namespace PryorsNotice
{
    namespace
    {
        // Menu units in one HUD unit.
        constexpr float MenuUnit=.8f;

        struct FLines { FString Head,Next; };

        // The table holds whole messages, so translate before splitting.
        FLines Split(const FString& Message)
        {
            FLines Out;
            const FString Text=PryorsText::Show(Message);
            if (!Text.Split(TEXT(" / "),&Out.Head,&Out.Next)) Out.Head=Text;
            Out.Head.TrimStartAndEndInline();
            Out.Next.TrimStartAndEndInline();
            return Out;
        }

        float Wide(const FString& Line,float Px)
        {
            return Line.IsEmpty() ? 0 : FMath::Min(Limit,PryorsMenuPen::FPen::Width(Line,Px,Face));
        }

        // One drawing for the match canvas and for Slate. TPen writes, measures, paints the stroke and draws a line.
        template<class TPen> void Lay(const TPen& Pen,EKind Kind,const FLines& Lines,float X,float Y,float Alpha)
        {
            if (Alpha<=.005f || Lines.Head.IsEmpty()) return;
            const FLinearColor Bone=PryorsInk::Bone.CopyWithNewOpacity(Alpha),Red=Rust.CopyWithNewOpacity(Alpha);
            const auto Dark=[&](float Share) { return PryorsInk::Ink.CopyWithNewOpacity(Share*Alpha); };
            // Without a band, the letters carry a soft shadow and a dark edge.
            const auto Write=[&](const FString& Line,float At,float Mid,float Px)
            {
                for (const FVector2f Way : {FVector2f(-1,0),FVector2f(1,0),FVector2f(0,-1),FVector2f(0,1),
                    FVector2f(-.7f,-.7f),FVector2f(.7f,-.7f),FVector2f(-.7f,.7f),FVector2f(.7f,.7f)})
                    Pen.Write(Line,At+Way.X*4,Mid+Way.Y*4,Px,Dark(.14f));
                for (const FVector2f Way : {FVector2f(-1.5f,0),FVector2f(1.5f,0),FVector2f(0,-1.5f),FVector2f(0,1.5f)})
                    Pen.Write(Line,At+Way.X,Mid+Way.Y,Px,Dark(.68f));
                Pen.Write(Line,At,Mid,Px,Bone);
            };
            if (Kind==EKind::Refusal)
            {
                const float Cross=X-Pen.Wide(Lines.Head,SmallPx)*.5f-11;
                for (const float Way : {-1.f,1.f}) Pen.Line({Cross-7,Y-7*Way},{Cross+7,Y+7*Way},Dark(.6f),6);
                for (const float Way : {-1.f,1.f}) Pen.Line({Cross-6,Y-6*Way},{Cross+6,Y+6*Way},Red,4);
                Write(Lines.Head,X+11,Y,SmallPx);
                if (!Lines.Next.IsEmpty()) Write(Lines.Next,X+11,Y+27,SmallPx);
                return;
            }
            const bool bDanger=Kind==EKind::Danger;
            if (bDanger)
            {
                const float W=Pen.Wide(Lines.Head,HeadPx)+28;
                Pen.Stroke(X-W*.5f,Y+16,W,20,Red);
            }
            Write(Lines.Head,X,Y,HeadPx);
            if (!Lines.Next.IsEmpty()) Write(Lines.Next,X,Y+(bDanger ? 46 : 33),NextPx);
        }

        struct FMatchPen
        {
            const PryorsHUDCanvas::FHUDText& B;
            float Wide(const FString& Line,float Px) const { return PryorsNotice::Wide(Line,Px); }
            void Write(const FString& Line,float X,float Y,float Px,FLinearColor Color) const { B.DrawLabel(Line,X,Y,Px,Color,Limit,1,Face,0); }
            void Line(FVector2f From,FVector2f To,FLinearColor Color,float Thick) const { B.Line(From.X,From.Y,To.X,To.Y,Color,Thick); }
            void Stroke(float X,float Y,float W,float H,FLinearColor Color) const
            {
                if (UTexture2D* Art=PryorsInk::Texture(PryorsInk::EMark::Stroke))
                    B.HUD.DrawTexture(Art,X*B.Scale,Y*B.Scale,W*B.Scale,H*B.Scale,0,0,1,1,Color,BLEND_Translucent);
            }
        };

        struct FPaperPen
        {
            const PryorsPaper::FPaper& P;
            float Wide(const FString& Line,float Px) const { return PryorsNotice::Wide(Line,Px); }
            void Write(const FString& Line,float X,float Y,float Px,FLinearColor Color) const
            {
                P.Write(Face,X*MenuUnit,Y*MenuUnit,Px*MenuUnit,Line,Color,Limit*MenuUnit,true,false);
            }
            void Line(FVector2f From,FVector2f To,FLinearColor Color,float Thick) const
            {
                P.Line({From*MenuUnit,To*MenuUnit},Color,Thick*MenuUnit);
            }
            void Stroke(float X,float Y,float W,float H,FLinearColor Color) const
            {
                PryorsInk::Stamp(P,PryorsInk::EMark::Stroke,X*MenuUnit,Y*MenuUnit,W*MenuUnit,H*MenuUnit,Color);
            }
        };

        class SNoticeBanner : public SLeafWidget
        {
        public:
            SLATE_BEGIN_ARGS(SNoticeBanner) {}
                SLATE_ARGUMENT(EKind,Kind)
                SLATE_ARGUMENT(FString,Message)
            SLATE_END_ARGS()

            void Construct(const FArguments& Args)
            {
                Kind=Args._Kind;
                Message=Args._Message;
                SetVisibility(EVisibility::HitTestInvisible);
            }
            virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }
            virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,int32 Layer,
                const FWidgetStyle&,bool) const override
            {
                const FVector2f Size(G.GetLocalSize());
                const float Scale=FMath::Min(Size.X/1280.f,Size.Y/720.f);
                if (Scale<=0) return Layer;
                Show(PryorsPaper::FPaper(G,Out,Layer,Scale,nullptr),Kind,Message,800,46);
                return Layer;
            }

        private:
            EKind Kind=EKind::Info;
            FString Message;
        };
    }

    float Width(const FString& Message,EKind Kind)
    {
        const FLines Lines=Split(Message);
        if (Kind==EKind::Refusal) return FMath::Max(Wide(Lines.Head,SmallPx),Wide(Lines.Next,SmallPx))+36;
        return FMath::Max(Wide(Lines.Head,HeadPx),Wide(Lines.Next,NextPx))+(Kind==EKind::Danger ? 28 : 0);
    }

    void Show(const PryorsHUDCanvas::FHUDText& B,EKind Kind,const FString& Message,float X,float Y,float Alpha)
    {
        Lay(FMatchPen{B},Kind,Split(Message),X,Y,Alpha);
    }

    void Show(const PryorsPaper::FPaper& P,EKind Kind,const FString& Message,float X,float Y,float Alpha)
    {
        Lay(FPaperPen{P},Kind,Split(Message),X,Y,Alpha);
    }

    TSharedRef<SWidget> Banner(EKind Kind,const FString& Message)
    {
        return SNew(SNoticeBanner).Kind(Kind).Message(Message);
    }
}
