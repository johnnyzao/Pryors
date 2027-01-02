#include "PryorsFieldInventoryUI.h"
#include "PryorsCombatKits.h"
#include "PryorsArena.h"
#include "GameFramework/HUD.h"
#include "PryorsBlockShop.h"
#include "PryorsAlpha.h"
#include "PryorsConnection.h"
#include "Identity/PryorsPlayerName.h"
#include "PryorsPlayerState.h"
#include "PryorsCar.h"
#include "PryorsStudio.h"
#include "Algo/AnyOf.h"
#include "Algo/Count.h"
#include "Misc/PackageName.h"
#include "Misc/ScopeExit.h"
#include "PryorsText.h"
#include "PryorsTide.h"
#include "PryorsKeys.h"
#include "PryorsHUDPen.h"
#include "PryorsKeyArt.h"
#include "PryorsCaldera.h"
#include "PryorsTradeRules.h"
#include "PryorsFieldGrid.h"
#include "PryorsFpsRules.h"
#include "PryorsRecoil.h"
#include "../Gameplay/PryorsRules.h"
#include "PryorsLootReveal.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsWeaponLevels.h"
#include "PryorsSeats.h"
#include "Engine/Texture2D.h"

namespace PryorsFieldInventoryUI
{
namespace
{
    using PryorsHUDCanvas::EMapIcon;
    using PryorsHUDCanvas::FHUDText;
    using PryorsHUDCanvas::Paint;
    using PryorsType::EFace;

    constexpr int32 Columns=6, Rows=5, MaxKeys=6;
    constexpr float Gap=5.f;
    // Every cutout fills its room, so a short pistol would come out as wide as a rifle and taller.
    constexpr float PistolSize=.72f;
    constexpr float InventoryItemScale=.80f;
    const auto White=Paint(0xffffff), Gold=Paint(0xffffff), Pale=Paint(0xa8bdd0), Night=Paint(0x0c1726);
    const auto Lime=Paint(0xb8f25a), Alert=Paint(0xff6b3d), Cyan=Paint(0x4ad8e8);
    const auto Deep=Paint(0x0c1726,.94f);
    // Rarity slots use the persisted sparse IDs. Slots 0 and 2 only colour records being migrated.
    const FLinearColor Tints[]={Paint(0x67f835),Paint(0x67f835),Paint(0xe375ff),Paint(0xe375ff),Paint(0xffb52e),Paint(0xff5a4f)};
    const uint32 Rarities[]={0x67f835,0x67f835,0xe375ff,0xe375ff,0xffb52e,0xff5a4f};
    static_assert(UE_ARRAY_COUNT(Tints)==PryorsFieldGrid::RarityCount);
    static_assert(UE_ARRAY_COUNT(Rarities)==PryorsFieldGrid::RarityCount);

    // Inventory study 01 (.runtime/previews/pryors-inventario-01), approved on 18 December 2026. Every size is
    // in pixels of its 1600x900 screen; the inventory is drawn at 82 % of them, against the left edge.
    namespace Study
    {
        constexpr float Zoom=.82f, Left=22, Pad=14, Head=56, TabH=40, TabGap=10, Foot=54, Space=10;
        constexpr float EquipW=330, GridW=480, Cell=72, CellGap=4, Mount=130, MountGap=8, SubH=45, QuickGap=8;
        constexpr float TipW=316, Top=53, PanelTop=70, PanelH=794;
        // Keys 1 and 2 belong to the weapon mounts; the Quick row shows keys 3 to 6.
        constexpr int32 QuickFirst=2, QuickCount=MaxKeys-QuickFirst;
        // The pouch under the Quick row: its mount, then three columns of two spaces.
        constexpr float PouchCell=54;
        constexpr int32 PouchColumns=PryorsFieldGrid::PouchCapacity/2;
    }

    struct FArea
    {
        float X=0,Y=0,W=0,H=0;
        float CX() const { return X+.5f*W; }
        float CY() const { return Y+.5f*H; }
        bool Contains(FVector2D P) const { return P.X>=X && P.Y>=Y && P.X<X+W && P.Y<Y+H; }
    };

    const FItem* Find(const TArray<FItem>& Items,int32 Id)
    {
        return Id ? Items.FindByPredicate([Id](const FItem& I){return I.Id==Id;}) : nullptr;
    }

    const FItem* Visible(const FView& V,int32 Id)
    {
        // A split stack is on both sides: the offered part answers when it is the one chosen.
        if (V.bFromOffer)
            if (const auto* Item=Find(V.External,Id)) return Item;
        if (Id && V.Mode==EMode::Fence && V.PackItem.Id==Id) return &V.PackItem;
        if (const auto* Item=Find(V.Pack,Id)) return Item;
        if (const auto* Item=Find(V.Equipment,Id)) return Item;
        if (const auto* Item=Find(V.Pouch,Id)) return Item;
        if (const auto* Item=Find(V.Store,Id)) return Item;
        if (V.Mode!=EMode::Player)
            if (const auto* Item=Find(V.External,Id)) return Item;
        return Find(V.Hotbar,Id);
    }

    const FItem* AtSlot(const TArray<FItem>& Items,int32 Index)
    {
        return Items.FindByPredicate([Index](const FItem& I){return I.Id && I.Cell==Index;});
    }

    const FItem* AtPouchCell(const TArray<FItem>& Items,int32 Index)
    {
        return Items.FindByPredicate([Index](const FItem& I){return I.Id && Index>=I.Cell && Index<I.Cell+I.Width*I.Height;});
    }

    const FItem* AtCell(const TArray<FItem>& Items,int32 Index)
    {
        return Items.FindByPredicate([Index](const FItem& I)
        {
            const int32 X=Index%Columns-I.Cell%Columns, Y=Index/Columns-I.Cell/Columns;
            return I.Id && X>=0 && X<I.Width && Y>=0 && Y<I.Height;
        });
    }

    // Rows of the backpack on screen: its level, and any object left below it. The seller's offer copies that grid.
    int32 PackRows(const FView& V)
    {
        int32 Most=V.PackCells/Columns;
        for (const auto& I : V.Pack) if (I.Id) Most=FMath::Max(Most,int32(I.Cell)/Columns+int32(I.Height));
        if (V.Mode==EMode::Fence) for (const auto& I : V.External) if (I.Id) Most=FMath::Max(Most,int32(I.Cell)/Columns+int32(I.Height));
        return FMath::Clamp(Most,1,PryorsFieldGrid::PackRows);
    }

    // Cells are square, so the width of the grid gives their size whatever the number of rows.
    // Adjacent cells share half the gutter. A large item has no dead seams between cells.
    int32 CellUnder(const FArea& Area,FVector2D Point,float G)
    {
        if (!Area.Contains(Point)) return INDEX_NONE;
        const int32 X=FMath::Clamp(int32((Point.X-Area.X+.5f*G)*Columns/(Area.W+G)),0,Columns-1);
        const int32 Y=FMath::Clamp(int32((Point.Y-Area.Y+.5f*G)*Columns/(Area.W+G)),0,FMath::Max(1,FMath::RoundToInt((Area.H+G)*Columns/(Area.W+G)))-1);
        return X+Y*Columns;
    }

    FArea CellArea(const FArea& Area,int32 Index,float G,int32 W=1,int32 H=1)
    {
        const float D=(Area.W+G)/Columns;
        return {Area.X+(Index%Columns)*D,Area.Y+(Index/Columns)*D,D*W-G,D*H-G};
    }

    // One pixel of the 1600x900 reference screen on this canvas.
    float ClosedUnit(float Width,float Height) { return FMath::Min(Width/1600.f,Height/900.f); }

    FString Caps(const FString& Text) { return PryorsText::Show(Text).ToUpper(); }

    // Rough width of a Barlow Condensed caption, to place right-aligned key captions.
    float Measure(const FString& Text,float Pixels) { return PryorsText::Show(Text).Len()*Pixels*.6f; }

    // Titles, names and key captions, in the letter of the PRYORS menus. Narrower than capitals for one size.
    constexpr float CaptionSize=19.5f;
    float CaptionWidth(const FString& Text,float Scale) { return PryorsText::Show(Text).Len()*CaptionSize*Scale*.5f; }

    FString Thousands(int32 Value)
    {
        FString Digits=FString::FromInt(FMath::Abs(Value));
        for (int32 I=Digits.Len()-3;I>0;I-=3) Digits.InsertAt(I,TEXT(','));
        return Value<0 ? TEXT("-")+Digits : Digits;
    }

    struct FLayout
    {
        // S: canvas units per study pixel. G: gutter between cells.
        float S=1, G=Gap, FootY=0, QuickY=0, PouchY=0;
        FArea SafeSplit;
        FArea Pack,External,Equipment,PackGrid,ExternalGrid,Store,StoreGrid,StoreTabs[FView::StoreTabs],Tabs,Mounts[4],Keys[MaxKeys],Actions[2],Pouch,Spaces[PryorsFieldGrid::PouchCapacity];

        FLayout(const FView& V,float Width,float Height)
        {
            if (V.Mode==EMode::Closed)
            {
                // The approved bar (hotbar study 01), measured on a 1600x900 screen: every slot is drawn,
                // the locked ones dimmed, then a divider and the backpack on the right.
                const float U=ClosedUnit(Width,Height);
                float Right=Width-(32+52+14+2+12)*U;
                for (int32 I=MaxKeys-1;I>=0;--I)
                {
                    const float Span=(I<2 ? 122.f : 52.f)*U;
                    Keys[I]={Right-Span,Height-(22+18+6+52)*U,Span,52*U};
                    Right-=Span+6*U;
                }
                return;
            }

            // Equipment, backpack and the open container, side by side from the left edge. With only the
            // backpack open there is no container panel, so the street stays in view on the right.
            using namespace Study;
            const bool Personal=V.Mode==EMode::Player;
            const float U=ClosedUnit(Width,Height);
            const bool Selling=V.Mode==EMode::Fence;
            S=Selling ? U : U*Zoom;
            G=CellGap*S;
            const float GridSide=Columns*Cell+(Columns-1)*CellGap, GridTall=Rows*Cell+(Rows-1)*CellGap;
            const float Inner=EquipW-2*Pad, QuickSide=(Inner-(QuickCount-1)*QuickGap)/QuickCount;
            // The study's panels run from 70 to 864 px of its screen, under a 53 px shift: nearly the full height.
            const float H=PanelH*S;
            const float X=Selling ? (Width-(2*GridW+2*Space+EquipW)*S)*.5f : Left*U;
            const float Y=Selling ? (Height-H)*.5f : (Top+PanelTop*Zoom)*U;
            FootY=Y+H-Foot*S;
            const auto PackArea=[&](const FArea& Panel)
            {
                // The seller writes the receipt and the item below the grid, so a tall backpack has smaller cells there.
                const int32 Tall=PackRows(V);
                const float Step=Selling ? FMath::Min(Cell+CellGap,(PanelH-Head-Foot-204+CellGap)/Tall) : Cell+CellGap;
                const float Side=Columns*Step-CellGap;
                return FArea{Panel.X+(Pad+(GridSide-Side)*.5f)*S,Y+Head*S,Side*S,(Tall*Step-CellGap)*S};
            };
            const auto Compartment=[&](const FArea& Panel,FArea& Above,FArea& Grid,bool bWithTabs)
            {
                Above=bWithTabs ? FArea{Panel.X+Pad*S,Y+Head*S,GridSide*S,TabH*S} : FArea{};
                Grid={Panel.X+Pad*S,bWithTabs ? Above.Y+(TabH+TabGap)*S : Y+Head*S,GridSide*S,GridTall*S};
                const FString FenceBtn=V.bFenceHasValuables ? TEXT("Select loot") : V.bFenceCanAdd ? TEXT("Select all") : TEXT("Clear offer");
                const float Take=(26+9)*S+CaptionWidth(Selling ? FenceBtn : V.PackAction.IsEmpty() ? FString(TEXT("Take all")) : V.PackAction,S);
                Actions[0]={Panel.X+Panel.W-Pad*S-Take,FootY,Take,Foot*S};
            };
            if (V.Mode==EMode::ArenaSafe)
            {
                const float RowsHeight=PackRows(V)*(Cell+CellGap)-CellGap;
                S=U*FMath::Min(1.f,804.f/(Head+RowsHeight+Foot));
                G=CellGap*S;
                const float TopEdge=(Height-(Head+FMath::Max(RowsHeight,346.f)+Foot)*S)*.5f;
                Pack={Width*.5f-514*S,TopEdge,GridW*S,(Head+RowsHeight+Foot)*S};
                PackGrid={Pack.X+Pad*S,TopEdge+Head*S,GridSide*S,RowsHeight*S};
                External={Width*.5f+176*S,TopEdge,338*S,(Head+346+Foot)*S};
                ExternalGrid={External.X+Pad*S,TopEdge+Head*S,310*S,346*S};
                FootY=ExternalGrid.Y+ExternalGrid.H;
                SafeSplit={PackGrid.X,PackGrid.Y+PackGrid.H+9*S,113*S,39*S};
                Actions[0]={PackGrid.X+PackGrid.W-241*S,SafeSplit.Y,241*S,39*S};
                Actions[1]={ExternalGrid.X+ExternalGrid.W-112*S,FootY,112*S,Foot*S};
                return;
            }
            if (V.Mode==EMode::Home)
            {
                Store={X,Y,GridW*S,H};
                Pack={X+(GridW+Space)*S,Y,GridW*S,H};
                External={X+2*(GridW+Space)*S,Y,GridW*S,H};
                FArea All;
                Compartment(Store,All,StoreGrid,true);
                if (V.PackAction.IsEmpty()) Compartment(External,Tabs,ExternalGrid,false);
                else
                {
                    External={};
                    Actions[0].X=Pack.X+Pack.W-Pad*S-Actions[0].W;
                }
                PackGrid=PackArea(Pack);
                const int32 Count=V.VisibleStoreTabs();
                const float Half=(All.W-(Count-1)*G)/Count;
                for (int32 I=0;I<Count;++I) StoreTabs[I]={All.X+I*(Half+G),All.Y,Half,All.H};
                Actions[1]={X+Pad*S,FootY,(26+9)*S+CaptionWidth(V.CloseName,S),Foot*S};
                return;
            }

            Equipment={Selling ? X+2*(GridW+Space)*S : X,Y,EquipW*S,H};
            Pack={X+((Selling ? GridW : EquipW)+Space)*S,Y,GridW*S,H};
            PackGrid=PackArea(Pack);
            if (!Personal)
            {
                External={Selling ? X : Pack.X+(GridW+Space)*S,Y,GridW*S,H};
                Compartment(External,Tabs,ExternalGrid,V.CargoSlots>0);
                if (Selling) ExternalGrid=PackArea(External);
                else if (V.CargoSlots || V.ExternalCells>PryorsFieldGrid::Capacity)
                {
                    // Same fit as a tall offer, with the whole panel above the footer available.
                    const int32 Tall=V.OutsideRows();
                    const float Offset=Head+(V.CargoSlots ? TabH+TabGap : 0.f);
                    const float Step=FMath::Min(Cell+CellGap,(PanelH-Offset-Foot+CellGap)/Tall);
                    const float Side=Columns*Step-CellGap;
                    ExternalGrid={External.X+(Pad+(GridSide-Side)*.5f)*S,Y+Offset*S,Side*S,(Tall*Step-CellGap)*S};
                }
            }
            Actions[1]={Equipment.X+Pad*S,FootY,(26+9)*S+CaptionWidth(TEXT("Close"),S),Foot*S};

            const float MX=Equipment.X+Pad*S, MY=Y+Head*S, Half=(Inner-MountGap)*.5f;
            Mounts[0]={MX,MY,Inner*S,Mount*S};
            Mounts[1]={MX,MY+(Mount+MountGap)*S,Inner*S,Mount*S};
            Mounts[2]={MX,MY+2*(Mount+MountGap)*S,Half*S,Mount*S};
            Mounts[3]={MX+(Half+MountGap)*S,Mounts[2].Y,Half*S,Mount*S};
            QuickY=Mounts[2].Y+Mount*S;
            for (int32 I=QuickFirst;I<MaxKeys;++I)
                Keys[I]={MX+(I-QuickFirst)*(QuickSide+QuickGap)*S,QuickY+SubH*S,QuickSide*S,QuickSide*S};
            // Each rarity opens one more column, from left to right.
            PouchY=QuickY+(SubH+QuickSide)*S;
            const float Wide=PouchColumns*PouchCell+(PouchColumns-1)*CellGap, Tall=2*PouchCell+CellGap;
            Pouch={MX,PouchY+SubH*S,(Inner-Wide-MountGap)*S,Tall*S};
            for (int32 I=0;I<PryorsFieldGrid::PouchCapacity;++I)
                Spaces[I]={MX+(Inner-Wide+(I/2)*(PouchCell+CellGap))*S,Pouch.Y+(I%2)*(PouchCell+CellGap)*S,PouchCell*S,PouchCell*S};
        }

        // Mounts[3] is the backpack worn, which is not an equipment slot.
        FArea PouchArea(int32 Cell,const FItem& I) const
        {
            const bool Pair=I.Width*I.Height==2;
            FArea A=Spaces[Pair ? Cell/2*2 : Cell];
            if (Pair) A.H=Pouch.H;
            return A;
        }

        const FArea& Slot(int32 Cell) const
        {
            return Cell==PryorsFieldGrid::PouchMount ? Pouch : Mounts[FMath::Clamp(Cell,0,2)];
        }

        FHit Locate(const FView& V,FVector2D Point) const
        {
            for (int32 I=0;I<V.SlotCount;++I)
                if (Keys[I].Contains(Point))
                {
                    const auto* P=AtSlot(V.Hotbar,I);
                    return {EZone::Hotbar,I,P ? P->Id : 0};
                }
            if (V.Mode==EMode::Closed) return {};
            if (V.Mode==EMode::Fence && Point.Y>=FootY && Point.Y<FootY+Study::Foot*S &&
                Point.X>=External.X+9*S && Point.X<External.X+184*S) return {EZone::Action,2,0};
            for (int32 I=0;I<2;++I)
                if (Actions[I].Contains(Point)) return {EZone::Action,I,0};
            if (V.Mode==EMode::ArenaSafe)
            {
                if (SafeSplit.Contains(Point)) return {EZone::Action,2,0};
                if (ExternalGrid.Contains(Point)) return {EZone::External,0,0};
            }
            // The tabs of the storage follow the two buttons.
            if (V.CargoSlots && Tabs.Contains(Point)) return {EZone::Action,Point.X<Tabs.CX() ? 5 : 6,0};
            for (int32 I=0;I<V.VisibleStoreTabs();++I)
                if (StoreTabs[I].Contains(Point)) return {EZone::Action,2+I,0};
            if (StoreGrid.Contains(Point))
            {
                const int32 Index=CellUnder(StoreGrid,Point,G);
                if (Index==INDEX_NONE || !(V.StoreMask & (1u<<Index))) return {};
                const auto* P=AtCell(V.Store,Index);
                return {EZone::Store,Index,P ? P->Id : 0};
            }
            for (int32 I=0;I<V.PouchSpaces && I<PryorsFieldGrid::PouchCapacity;++I)
                if (Spaces[I].Contains(Point))
                {
                    const auto* P=AtPouchCell(V.Pouch,I);
                    return {EZone::Pouch,I,P ? P->Id : 0};
                }
            for (int32 I=0;I<=PryorsFieldGrid::PouchMount;++I)
                if (Slot(I).Contains(Point))
                {
                    const auto* P=AtSlot(V.Equipment,I);
                    return {EZone::Equipment,I,P ? P->Id : 0};
                }
            if (V.Mode==EMode::Fence && Mounts[3].Contains(Point)) return {EZone::Equipment,4,V.PackItem.Id};
            const bool InPack=PackGrid.Contains(Point);
            if (!InPack && !ExternalGrid.Contains(Point))
            {
                if (Equipment.Contains(Point) || Store.Contains(Point) || Pack.Contains(Point) || External.Contains(Point)) return {};
                return {EZone::Ground,INDEX_NONE,0};
            }
            const int32 Index=CellUnder(InPack ? PackGrid : ExternalGrid,Point,G);
            if (Index==INDEX_NONE || (!InPack && V.Mode==EMode::Vehicle && V.SourceName==TEXT("Underseat storage") && Index>=Columns)) return {};
            if (InPack && V.bKeyRack && (V.PackBlocked & (1ull<<Index))) return {};
            if (!InPack && V.Mode!=EMode::Fence && !V.ExternalOpen(Index)) return {};
            const auto* P=AtCell(InPack ? V.Pack : V.External,Index);
            return {InPack ? EZone::Pack : EZone::External,Index,P ? P->Id : 0};
        }

        // Where an item is drawn, for its information panel.
        FArea Place(const FView& V,const FItem& I) const
        {
            if (V.bFromOffer && Find(V.External,I.Id)) return CellArea(ExternalGrid,I.Cell,G,I.Width,I.Height);
            if (V.Mode==EMode::Fence && I.Id && I.Id==V.PackItem.Id && !Find(V.External,I.Id)) return Mounts[3];
            if (Find(V.Pack,I.Id)) return CellArea(PackGrid,I.Cell,G,I.Width,I.Height);
            if (Find(V.Store,I.Id)) return CellArea(StoreGrid,I.Cell,G,I.Width,I.Height);
            if (V.Mode!=EMode::Player && Find(V.External,I.Id)) return CellArea(ExternalGrid,I.Cell,G,I.Width,I.Height);
            if (Find(V.Equipment,I.Id)) return Slot(I.Cell);
            if (Find(V.Pouch,I.Id)) return PouchArea(FMath::Clamp(I.Cell,0,PryorsFieldGrid::PouchCapacity-1),I);
            return Keys[FMath::Clamp(I.Cell,0,MaxKeys-1)];
        }
    };

    void Fill(const FHUDText& B,const FArea& A,FLinearColor C,float Radius=7)
    {
        B.Panel(A.X,A.Y,A.W,A.H,C,Radius);
    }

    void Frame(const FHUDText& B,const FArea& A,FLinearColor Edge,FLinearColor Face,float Thickness=1,float Radius=7)
    {
        Fill(B,A,Edge,Radius);
        B.Panel(A.X+Thickness,A.Y+Thickness,A.W-2*Thickness,A.H-2*Thickness,Face,Radius-Thickness);
    }

    // Stroke only, following the same rounded corners as Panel, so a translucent face stays clean. Drawn as a band of
    // triangles: canvas lines ignore the colour's opacity, and the study's edges are faint.
    void Outline(const FHUDText& B,const FArea& A,FLinearColor C,float Thickness=2,float Radius=7)
    {
        if (A.W<=Thickness*2 || A.H<=Thickness*2 || Thickness<=0) return;
        const auto Ring=[&](float Inset)
        {
            const float X=A.X+Inset,Y=A.Y+Inset,W=A.W-2*Inset,H=A.H-2*Inset;
            const float R=FMath::Min3(FMath::Max(Radius-Inset,0.f),W*.5f,H*.5f);
            const FVector2D Centers[]={{X+W-R,Y+R},{X+W-R,Y+H-R},{X+R,Y+H-R},{X+R,Y+R}};
            constexpr int32 Steps=5;
            TArray<FVector2D,TInlineAllocator<4*(Steps+1)>> Points;
            for (int32 Corner=0;Corner<4;++Corner)
                for (int32 Step=0;Step<=Steps;++Step)
                {
                    const float Angle=(Corner-1+float(Step)/Steps)*(UE_PI*.5f);
                    Points.Add((Centers[Corner]+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*R)*B.Scale);
                }
            return Points;
        };
        const auto Outer=Ring(0), Inner=Ring(Thickness);
        const int32 N=Outer.Num();
        FCanvasTriangleItem Band(Outer[0],Outer[1],Inner[0],GWhiteTexture);
        Band.TriangleList.SetNum(2*N);
        Band.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<N;++I)
        {
            const int32 J=(I+1)%N;
            FCanvasUVTri& First=Band.TriangleList[2*I];
            First.V0_Pos=Outer[I]; First.V1_Pos=Outer[J]; First.V2_Pos=Inner[I];
            FCanvasUVTri& Second=Band.TriangleList[2*I+1];
            Second.V0_Pos=Outer[J]; Second.V1_Pos=Inner[J]; Second.V2_Pos=Inner[I];
            for (FCanvasUVTri* Tri : TArray<FCanvasUVTri*,TInlineAllocator<2>>{&First,&Second})
            {
                Tri->V0_UV=Tri->V1_UV=Tri->V2_UV=FVector2D::ZeroVector;
                Tri->V0_Color=Tri->V1_Color=Tri->V2_Color=C;
            }
        }
        B.Canvas.DrawItem(Band);
    }

    // Rounded box whose colour runs from Top to Bottom. The fan vertices take the colour of their height, so the
    // vertical gradient is exact inside each triangle.
    void FadePanel(const FHUDText& B,const FArea& A,FLinearColor Top,FLinearColor Bottom,float Radius,bool Horizontal=false)
    {
        if (A.W<=0.f || A.H<=0.f) return;
        const float R=FMath::Min3(Radius,A.W*.5f,A.H*.5f);
        const FVector2D Centers[]={{A.X+A.W-R,A.Y+R},{A.X+A.W-R,A.Y+A.H-R},{A.X+R,A.Y+A.H-R},{A.X+R,A.Y+R}};
        constexpr int32 Steps=4, Sides=4*(Steps+1);
        FVector2D Points[Sides];
        for (int32 Corner=0;Corner<4;++Corner)
            for (int32 Step=0;Step<=Steps;++Step)
            {
                const float Angle=(Corner-1+float(Step)/Steps)*(UE_PI*.5f);
                Points[Corner*(Steps+1)+Step]=Centers[Corner]+FVector2D(FMath::Cos(Angle),FMath::Sin(Angle))*R;
            }
        const auto At=[&](const FVector2D& P){ return Top+(Bottom-Top)*FMath::Clamp(Horizontal ? (P.X-A.X)/A.W : (P.Y-A.Y)/A.H,0.f,1.f); };
        const FVector2D Center(A.CX(),A.CY());
        FCanvasTriangleItem Fan(Points[0]*B.Scale,Points[1]*B.Scale,Points[2]*B.Scale,GWhiteTexture);
        Fan.TriangleList.SetNum(Sides);
        Fan.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<Sides;++I)
        {
            FCanvasUVTri& Tri=Fan.TriangleList[I];
            const FVector2D& P=Points[I];
            const FVector2D& Q=Points[(I+1)%Sides];
            Tri.V0_Pos=Center*B.Scale; Tri.V1_Pos=P*B.Scale; Tri.V2_Pos=Q*B.Scale;
            Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
            Tri.V0_Color=At(Center); Tri.V1_Color=At(P); Tri.V2_Color=At(Q);
        }
        B.Canvas.DrawItem(Fan);
    }

    // Plain polygon (convex, clockwise) in one colour.
    void Polygon(const FHUDText& B,TConstArrayView<FVector2D> Points,FLinearColor C)
    {
        if (Points.Num()<3) return;
        FCanvasTriangleItem Fan(Points[0]*B.Scale,Points[1]*B.Scale,Points[2]*B.Scale,GWhiteTexture);
        Fan.TriangleList.SetNum(Points.Num()-2);
        Fan.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<Points.Num()-2;++I)
        {
            FCanvasUVTri& Tri=Fan.TriangleList[I];
            Tri.V0_Pos=Points[0]*B.Scale; Tri.V1_Pos=Points[I+1]*B.Scale; Tri.V2_Pos=Points[I+2]*B.Scale;
            Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
            Tri.V0_Color=Tri.V1_Color=Tri.V2_Color=C;
        }
        B.Canvas.DrawItem(Fan);
    }

    // Rectangle whose colour runs from Left to Right.
    void Sweep(const FHUDText& B,const FArea& A,FLinearColor Left,FLinearColor Right)
    {
        const FVector2D P[]={{A.X,A.Y},{A.X+A.W,A.Y},{A.X+A.W,A.Y+A.H},{A.X,A.Y+A.H}};
        const FLinearColor C[]={Left,Right,Right,Left};
        FCanvasTriangleItem Quad(P[0]*B.Scale,P[1]*B.Scale,P[2]*B.Scale,GWhiteTexture);
        Quad.TriangleList.SetNum(2);
        Quad.BlendMode=SE_BLEND_Translucent;
        const int32 Order[2][3]={{0,1,2},{0,2,3}};
        for (int32 T=0;T<2;++T)
        {
            FCanvasUVTri& Tri=Quad.TriangleList[T];
            Tri.V0_Pos=P[Order[T][0]]*B.Scale; Tri.V1_Pos=P[Order[T][1]]*B.Scale; Tri.V2_Pos=P[Order[T][2]]*B.Scale;
            Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
            Tri.V0_Color=C[Order[T][0]]; Tri.V1_Color=C[Order[T][1]]; Tri.V2_Color=C[Order[T][2]];
        }
        B.Canvas.DrawItem(Quad);
    }

    int32 Rank(const FItem& I) { return PryorsFieldGrid::SavedRank(FMath::Min(I.Rarity,uint8(PryorsFieldGrid::RarityCount-1))); }
    uint32 ItemTone(const FItem& I) { return I.Rarity==PryorsFieldGrid::Unranked ? 0xffffffu : Rarities[Rank(I)]; }
    FLinearColor Shade(const FItem& I,float Alpha=1) { return Paint(ItemTone(I),Alpha); }

    // Draws a texture fitted into an area, keeping its proportions.
    void Fit(const FHUDText& B,UTexture* Texture,const FArea& A,FLinearColor Tint)
    {
        if (!Texture || Texture->GetSurfaceWidth()<=0 || Texture->GetSurfaceHeight()<=0) return;
        const float Scale=FMath::Min(A.W/Texture->GetSurfaceWidth(),A.H/Texture->GetSurfaceHeight());
        const float W=Scale*Texture->GetSurfaceWidth(),H=Scale*Texture->GetSurfaceHeight();
        B.HUD.DrawTexture(Texture,(A.CX()-W*.5f)*B.Scale,(A.CY()-H*.5f)*B.Scale,W*B.Scale,H*B.Scale,0,0,1,1,Tint,BLEND_Translucent);
    }

    // Fits the painted silhouette, leaving the V3 shadow outside its original bounds.
    FArea WeaponRoom(const UTexture2D& Texture,const FArea& A)
    {
        const float Aspect=float(Texture.GetSizeY())/FMath::Max(1,Texture.GetSizeX());
        const float Width=FMath::Min(A.W/.83f,A.H/FMath::Max(.1f,Aspect-.17f));
        const float Height=Width*Aspect;
        return {A.CX()-Width*.5f,A.CY()-Height*.5f+Width*.016f,Width,Height};
    }

    void FitWeapon(const FHUDText& B,UTexture2D* Texture,const FArea& A,FLinearColor Tint)
    {
        if (Texture && Texture->GetSizeX()>0) Fit(B,Texture,WeaponRoom(*Texture,A),Tint);
    }

    // Rectangle, plain or with a picture, turned around Pivot and cut at the edges of Clip. Crop cuts it before the
    // turn. The canvas has no clipping of its own. Tones are the corners from the top left, clockwise.
    void Cut(const FHUDText& B,UTexture* Texture,const FArea& A,const FArea& Crop,float Degrees,FVector2D Pivot,
        const FArea& Clip,const FLinearColor (&Tones)[4])
    {
        const FTexture* Skin=GWhiteTexture;
        if (Texture) Skin=Texture->GetResource();
        const float X0=FMath::Max(A.X,Crop.X),Y0=FMath::Max(A.Y,Crop.Y);
        const float X1=FMath::Min(A.X+A.W,Crop.X+Crop.W),Y1=FMath::Min(A.Y+A.H,Crop.Y+Crop.H);
        if (!Skin || X1<=X0 || Y1<=Y0) return;
        struct FCorner { FVector2D P,UV; FLinearColor C; };
        using FShape=TArray<FCorner,TInlineAllocator<12>>;
        FShape Shape;
        const FVector2D Corners[]={FVector2D(X0,Y0),FVector2D(X1,Y0),FVector2D(X1,Y1),FVector2D(X0,Y1)};
        for (int32 I=0;I<4;++I)
            Shape.Add({Pivot+(Corners[I]-Pivot).GetRotated(Degrees),
                FVector2D((Corners[I].X-A.X)/A.W,(Corners[I].Y-A.Y)/A.H),Tones[I]});
        const double Edges[]={Clip.X,Clip.Y,Clip.X+Clip.W,Clip.Y+Clip.H};
        for (int32 Side=0;Side<4;++Side)
        {
            const auto Inside=[&](const FCorner& Corner)
            {
                const double At=Side%2 ? Corner.P.Y : Corner.P.X;
                return Side<2 ? At-Edges[Side] : Edges[Side]-At;
            };
            FShape Kept;
            for (int32 I=0;I<Shape.Num();++I)
            {
                const auto& From=Shape[I];
                const auto& To=Shape[(I+1)%Shape.Num()];
                const double Here=Inside(From),There=Inside(To);
                if (Here>=0) Kept.Add(From);
                if ((Here>=0)==(There>=0)) continue;
                const double T=Here/(Here-There);
                Kept.Add({From.P+(To.P-From.P)*T,From.UV+(To.UV-From.UV)*T,From.C+(To.C-From.C)*float(T)});
            }
            Shape=MoveTemp(Kept);
        }
        if (Shape.Num()<3) return;
        FCanvasTriangleItem Fan(Shape[0].P*B.Scale,Shape[1].P*B.Scale,Shape[2].P*B.Scale,Skin);
        Fan.TriangleList.SetNum(Shape.Num()-2);
        Fan.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<Shape.Num()-2;++I)
        {
            FCanvasUVTri& Tri=Fan.TriangleList[I];
            Tri.V0_Pos=Shape[0].P*B.Scale; Tri.V1_Pos=Shape[I+1].P*B.Scale; Tri.V2_Pos=Shape[I+2].P*B.Scale;
            Tri.V0_UV=Shape[0].UV; Tri.V1_UV=Shape[I+1].UV; Tri.V2_UV=Shape[I+2].UV;
            Tri.V0_Color=Shape[0].C; Tri.V1_Color=Shape[I+1].C; Tri.V2_Color=Shape[I+2].C;
        }
        B.Canvas.DrawItem(Fan);
    }

    void Art(const FHUDText& B,const FItem& I,const FArea& A,bool bLetters=true)
    {
        if (I.bMissionCase && !I.Icon && B.MapIcon(EMapIcon::Luggage,A.CX(),A.CY(),FMath::Min(A.W,A.H))) return;
        if (I.Icon && I.Icon->GetSurfaceWidth()>0 && I.Icon->GetSurfaceHeight()>0)
        {
            Fit(B,I.Icon,A,FLinearColor::White);
            return;
        }

        if (I.UtilityIndex!=INDEX_NONE) return;

        // Stable fallback for an item whose texture is not available yet.
        const float R=FMath::Min(A.W,A.H)*.31f;
        const auto Tint=I.Rarity==PryorsFieldGrid::Unranked ? FLinearColor::White : Tints[Rank(I)];
        B.Shape(A.CX(),A.CY(),R,true,Tint.CopyWithNewOpacity(.24f));
        if (bLetters) B.Label(I.Name.Left(2).ToUpper(),A.CX(),A.CY(),FMath::Min(25.f,R),Tint,A.W*.8f,true);
    }

    // While recharging: the slot darkens from the top as the wait runs out and shows the seconds left.
    void Cooldown(const FHUDText& B,const FArea& A,const FItem& Item)
    {
        const float Wait=Item.Wait;
        const float Share=FMath::Clamp(Wait/Item.WaitDuration,0.f,1.f);
        B.Panel(A.X+2,A.Y+2,A.W-4,(A.H-4)*Share,Paint(0x0c1726,.70f),3);
        B.Label(FString::Printf(TEXT("%d s"),FMath::CeilToInt32(Wait)),A.CX(),A.CY()-4,17,PryorsHUDCanvas::Sand,A.W-6,true);
    }

    // White silhouettes from Tools/build_hotbar_ghosts.py. The one after the last slot is the backpack.
    UTexture2D* Ghost(int32 Slot)
    {
        static const TCHAR* const Names[]={TEXT("Rifle"),TEXT("Pistol"),nullptr,nullptr,TEXT("Frag"),TEXT("Medkit"),TEXT("Bag")};
        static_assert(UE_ARRAY_COUNT(Names)==MaxKeys+1);
        static TWeakObjectPtr<UTexture2D> Loaded[MaxKeys+1];
        if (Slot<0 || Slot>MaxKeys || !Names[Slot]) return nullptr;
        // A missing file is looked for once: asking again every frame stalls the loading of everything else.
        static bool Missing[MaxKeys+1]={};
        if (!Loaded[Slot].IsValid() && !Missing[Slot])
        {
            const FString Asset=FString::Printf(TEXT("T_Hotbar_Ghost_%s"),Names[Slot]);
            for (const TCHAR* Folder:{TEXT("V3Adaptive/"),TEXT("")})
            {
                const FString Package=FString::Printf(TEXT("/Game/Pryors/Art/HUD/Hotbar/%s%s"),Folder,*Asset);
                if (!FPackageName::DoesPackageExist(Package)) continue;
                Loaded[Slot]=LoadObject<UTexture2D>(nullptr,*(Package+TEXT(".")+Asset),nullptr,LOAD_NoWarn|LOAD_Quiet);
                break;
            }
            Missing[Slot]=!Loaded[Slot].IsValid();
        }
        return Loaded[Slot].Get();
    }

    // Closed hotbar, approved study 01 (.runtime/previews/pryors-hotbar-02): neutral translucent boxes, the item
    // in hand outlined in lime with its rounds in the corner, the key under each slot and the backpack after a divider.
    // Empty dedicated slots show the silhouette of what they take (rifle, pistol, grenade, medkit); free slots an X.
    void DrawClosedBar(const FHUDText& B,const FView& V,const FLayout& L)
    {
        const float U=L.Keys[0].H/52.f;
        const auto BarAccent=Paint(0xc9e35b);
        const auto Box=[&](const FArea& A,FLinearColor C){ B.Panel(A.X,A.Y,A.W,A.H,C,3*U); };
        const auto Key=[&](float CX,float Top,const FString& Name,FLinearColor C,float Alpha)
        {
            const float W=FMath::Max(18.f,8.f+7.f*PryorsText::Show(Name).Len())*U;
            const FArea A{CX-W*.5f,Top,W,18*U};
            Box(A,Paint(0xffffff,.36f*Alpha));
            B.Panel(A.X+U,A.Y+U,A.W-2*U,A.H-2*U,Paint(0x0c1726,.85f*Alpha),2*U);
            B.Label(Name,A.CX(),A.CY(),12*U,C.CopyWithNewOpacity(Alpha),W-4*U,true);
        };
        const auto WeaponRoom=[](const FArea& A,bool bPistol)
        {
            const float Size=bPistol ? PistolSize : 1.f;
            return FArea{A.CX()-A.W*.42f*Size,A.CY()-A.H*.39f*Size,A.W*.84f*Size,A.H*.78f*Size};
        };
        // The square silhouettes carry their own margin and are already centred and matched in size.
        const auto IconRoom=[&](const FArea& A){ return FArea{A.CX()-20*U,A.CY()-20*U,40*U,40*U}; };
        const auto Glare=[&](const FArea& Room)
        {
            if (V.GlareAlpha<=0.f) return;
            static TStrongObjectPtr<UTexture2D> Cutout;
            if (!Cutout.IsValid()) Cutout.Reset(LoadObject<UTexture2D>(nullptr,
                TEXT("/Game/Pryors/Caldera/Icons2D/T_Grenade_Glare_Confirmation.T_Grenade_Glare_Confirmation")));
            Fit(B,Cutout.Get(),Room,White.CopyWithNewOpacity(V.GlareAlpha));
        };
        const auto Slot=[&](const FArea& A,const FItem* I,int32 N,bool Open)
        {
            const bool Active=I && V.ActiveSlot==N;
            const bool Consuming=I && I->UseProgress>=0.f;
            const bool Reloading=Active && !Consuming && I->Ammo.Reload>=0.f;
            // Keep selection separate from the rarity tint.
            Box(A,Paint(0x171514,I ? .50f : .40f));
            if (I && I->Rarity!=PryorsFieldGrid::Unranked) FadePanel(B,A,Shade(*I,0.f),Shade(*I,.20f),3*U);
            if (Consuming || Reloading)
            {
                const float Progress=Consuming ? I->UseProgress : I->Ammo.Reload;
                const float FillH=FMath::Clamp(Progress,0.f,1.f)*A.H;
                if (FillH>0.f) B.Panel(A.X,A.Y+A.H-FillH,A.W,FillH,Shade(*I,Consuming ? .62f : .50f),3*U);
            }
            if (Consuming || Reloading) Outline(B,A,Shade(*I,1.f),2*U,3*U);
            else if (Active) Outline(B,A,BarAccent,2*U,3*U);
            if (I)
            {
                const bool Weapon=I->Ammo.Capacity>0 || N==-1 && I->Cutout;
                const float Alpha=Active || Consuming ? 1.f : I->Cutout ? .90f : .55f;
                if (I->Cutout)
                    FitWeapon(B,I->Cutout,WeaponRoom(A,I->bPistol),FLinearColor(1,1,1,Alpha));
                else
                    Art(B,*I,{A.CX()-A.W*.37f,A.CY()-A.H*.37f,A.W*.74f,A.H*.74f});
                if (N==4 && I->UtilityIndex==Caldera::Light)
                    Glare({A.CX()-A.W*.37f,A.CY()-A.H*.37f,A.W*.74f,A.H*.74f});
                if (Weapon && Active)
                {
                    const auto& Ammo=I->Ammo;
                    const auto Color=Ammo.Reload>=0 ? Paint(0xa8bdd0) : Ammo.Low() ? Paint(0xff6b3d) : White;
                    B.DrawLabel(FString::Printf(TEXT("%d|%d"),Ammo.Loaded,Ammo.Behind()),A.X+A.W-5*U,A.Y+A.H-11*U,13.5f*U,Color,
                        A.W-10*U,2,EFace::Label,0,Paint(0x000000,.85f));
                }
                if (Consuming || Reloading)
                {
                    const float Left=Consuming ? I->UseRemaining : I->Ammo.ReloadRemaining;
                    const float Secs=FMath::CeilToFloat(FMath::Max(0.f,Left)*10.f)/10.f;
                    B.DrawLabel(FString::Printf(TEXT("%.1fs"),Secs),A.CX(),A.Y+9*U,12.5f*U,White,
                        A.W-4*U,1,EFace::Label,0,Paint(0x000000,.90f));
                }
                if (I->Wait>0) Cooldown(B,A,*I);
                if (I->Count>1)
                    B.DrawLabel(FString::Printf(TEXT("×%d"),I->Count),A.X+A.W-5*U,A.Y+A.H-11*U,13.5f*U,White,
                        A.W-10*U,2,EFace::Label,0,Paint(0x000000,.85f));
                // Subtle top micro-pips on a closed grenade slot when additional grenade types are carried.
                if (I->UtilityIndex!=INDEX_NONE && V.GrenadeTypes>1 && !(Active && V.GrenadeStack.Num()>0))
                {
                    const int32 Pips=FMath::Min(V.GrenadeTypes,4);
                    const float PipW=8.f*U, PipH=2.f*U, PipGap=3.f*U;
                    const float TotalW=Pips*PipW+(Pips-1)*PipGap;
                    const float StartX=A.CX()-TotalW*.5f;
                    const float PipY=A.Y-6.f*U;
                    for (int32 P=0;P<Pips;++P)
                    {
                        const bool bCurr=(P==V.GrenadeActiveIndex);
                        B.Panel(StartX+P*(PipW+PipGap),PipY,PipW,PipH,
                            bCurr ? BarAccent : Paint(0xffffff,.50f),U);
                    }
                }
            }
            else if (UTexture2D* Silhouette=N>=0 ? Ghost(N) : nullptr)
            {
                const float Alpha=Open ? .28f : .15f;
                const FArea Room=N<2 ? WeaponRoom(A,N==1) : IconRoom(A);
                Fit(B,Silhouette,Room,FLinearColor(1,1,1,N==4 ? Alpha*(1.f-V.GlareAlpha) : Alpha));
                if (N==4) Glare({A.CX()-A.W*.37f,A.CY()-A.H*.37f,A.W*.74f,A.H*.74f});
            }
            else if (N>=0)
            {
                const auto C=Paint(0xffffff,Open ? .42f : .22f);
                B.Line(A.CX()-5*U,A.CY()-5*U,A.CX()+5*U,A.CY()+5*U,C,1.7f*U);
                B.Line(A.CX()+5*U,A.CY()-5*U,A.CX()-5*U,A.CY()+5*U,C,1.7f*U);
            }
            if (N>=0) Key(A.CX(),A.Y+A.H+6*U,PryorsKeys::Name(PryorsKeys::Slot(N)),
                (Consuming || Reloading) ? Shade(*I,1.f) : Active ? BarAccent : White,Open ? 1.f : .45f);
        };

        // A weapon picked up with both weapon slots full waits to the left of the bar.
        float LeftEdge=L.Keys[0].X;
        if (V.Unbound.Id)
        {
            LeftEdge-=128*U;
            Slot({LeftEdge,L.Keys[0].Y,122*U,52*U},&V.Unbound,-1,true);
        }
        // A consumable used directly from the backpack or pouch shows its progress in a temporary slot to the left.
        if (V.UnboundUse.UseProgress>=0.f)
        {
            const FArea Temp{LeftEdge-58*U,L.Keys[0].Y,52*U,52*U};
            Slot(Temp,&V.UnboundUse,-1,true);
            Key(Temp.CX(),Temp.Y+Temp.H+6*U,PryorsKeys::Name(EPryorsAction::Inventory),Shade(V.UnboundUse,1.f),1.f);
        }
        for (int32 N=0;N<MaxKeys;++N) Slot(L.Keys[N],N<V.SlotCount ? AtSlot(V.Hotbar,N) : nullptr,N,N<V.SlotCount);
        // Proposal 02 · Coluna Compacta: compact 44x44 reserve grenade boxes rising above the active grenade slot.
        {
            static bool bWasOpen=false;
            static double OpenStart=0.;
            const bool bOpen=V.ActiveSlot>=0 && V.ActiveSlot<MaxKeys && V.GrenadeStack.Num()>0;
            const double NowSec=FPlatformTime::Seconds();
            if (bOpen && !bWasOpen) OpenStart=NowSec;
            bWasOpen=bOpen;
            if (bOpen)
            {
                const FArea& Base=L.Keys[V.ActiveSlot];
                const float Side=44.f*U, StackGap=3.f*U;
                const float Left=Base.CX()-Side*.5f;
                const float Elapsed=float(NowSec-OpenStart);
                float TopEdge=Base.Y;
                for (int32 Idx=0;Idx<V.GrenadeStack.Num();++Idx)
                {
                    const auto& Entry=V.GrenadeStack[Idx];
                    const float Delay=Idx*.028f;
                    const float T=FMath::Clamp((Elapsed-Delay)/.15f,0.f,1.f);
                    const float Ease=1.f-FMath::Pow(1.f-T,3.f);
                    const float Slide=(1.f-Ease)*12.f*U;
                    const float Y=Base.Y-(Idx+1)*(Side+StackGap)+Slide;
                    TopEdge=FMath::Min(TopEdge,Y);
                    const FArea Cell{Left,Y,Side,Side};
                    Box(Cell,Paint(0x171514,.46f*Ease));
                    if (Entry.Icon && Entry.Icon->GetSurfaceWidth()>0 && Entry.Icon->GetSurfaceHeight()>0)
                    {
                        const float ArtSide=Side*.72f;
                        const FArea IconArea{Cell.CX()-ArtSide*.5f,Cell.CY()-ArtSide*.5f,ArtSide,ArtSide};
                        Fit(B,Entry.Icon,IconArea,FLinearColor(1,1,1,.74f*Ease));
                        if (V.ActiveSlot==4 && Entry.UtilityIndex==Caldera::Light) Glare(IconArea);
                    }
                    if (Entry.Count>1)
                        B.DrawLabel(FString::Printf(TEXT("×%d"),Entry.Count),Cell.X+Cell.W-4.f*U,Cell.Y+Cell.H-10.f*U,12.f*U,
                            White.CopyWithNewOpacity(.90f*Ease),Cell.W-8.f*U,2,EFace::Label,0,Paint(0x000000,.85f*Ease));
                }
                // Subtle scroll chevron above the top reserve grenade.
                const float CueT=FMath::Clamp((Elapsed-.04f)/.14f,0.f,1.f);
                if (CueT>0.f)
                {
                    const float CY=TopEdge-6.f*U+(1.f-CueT)*4.f*U;
                    const auto CueCol=Paint(0xffffff,.70f*CueT);
                    B.Line(Base.CX()-4.f*U,CY,Base.CX(),CY-4.f*U,CueCol,1.6f*U);
                    B.Line(Base.CX(),CY-4.f*U,Base.CX()+4.f*U,CY,CueCol,1.6f*U);
                }
            }
        }
        if (V.GlareAlpha>0.f && V.SlotCount>4)
        {
            const auto* Current=AtSlot(V.Hotbar,4);
            if (Current && Current->UtilityIndex!=Caldera::Light)
            {
                const int32 RowsAbove=V.ActiveSlot==4 ? V.GrenadeStack.Num() : 0;
                if (!RowsAbove || !V.GrenadeStack.ContainsByPredicate([](const FItem& Entry){return Entry.UtilityIndex==Caldera::Light;}))
                    Glare({L.Keys[4].CX()-17*U,L.Keys[4].Y-(40+RowsAbove*47)*U,34*U,34*U});
            }
        }
        const auto& Last=L.Keys[MaxKeys-1];
        const float Divider=Last.X+Last.W+12*U;
        B.Panel(Divider,Last.Y,2*U,52*U,Paint(0xffffff,.70f),U);
        const FArea Bag{Divider+16*U,Last.Y,52*U,52*U};
        Box(Bag,Paint(0x3a3438,.65f));
        if (UTexture2D* Picture=Ghost(MaxKeys)) Fit(B,Picture,IconRoom(Bag),White);
        const float Total=FMath::Max(1,V.PackCells),Share=FMath::Clamp(V.UsedCells/Total,0.f,1.f);
        B.Panel(Bag.X+15*U,Bag.Y+Bag.H-7*U,22*U,3*U,Paint(0xffffff,.25f),1.5f*U);
        if (Share>0) B.Panel(Bag.X+15*U,Bag.Y+Bag.H-7*U,22*U*Share,3*U,Share>=1 ? Paint(0xff6b3d) : White,1.5f*U);
        if (V.ReturnProgress>=0)
        {
            const FItem* Bound=Find(V.Hotbar,V.ReturnedItem.Id);
            const FArea& A=Bound ? L.Keys[Bound->Cell] : Bag;
            const float T=V.ReturnProgress;
            const float Lift=FMath::Sin(PI*FMath::Pow(T,.65f));
            const float Size=(26+10*Lift)*U;
            const float Y=A.CY()-Lift*62*U;
            const float Alpha=FMath::Min(1.f,(1-T)*4);
            const auto Signal=Paint(0xff6b3d,Alpha);
            if (Bound) Outline(B,A,Signal,2*U,3*U);
            const float X=A.CX()+FMath::Sin(4*PI*T)*(1-T)*4*U;
            const FArea Badge{X-Size*.5f,Y-Size*.5f,Size,Size};
            Box(Badge,Paint(0x171514,.88f*Alpha));
            if (V.ReturnedItem.Icon) Fit(B,V.ReturnedItem.Icon,Badge,White.CopyWithNewOpacity(Alpha));
            B.Label(TEXT("×"),Badge.X+Size,Badge.Y+4*U,21*U,Signal,22*U,true);
        }

        Key(Bag.CX(),Bag.Y+Bag.H+6*U,PryorsKeys::Name(EPryorsAction::Inventory),White,1.f);
    }

    // ---------- Open inventory: inventory study 01 ----------

    // The translucent veil behind each panel (Light), with its fine inner edge.
    void Veil(const FHUDText& B,const FLayout& L,const FArea& A)
    {
        FadePanel(B,A,Paint(0x0c1726,.70f),Paint(0x060d18,.80f),5*L.S);
        Outline(B,A,Paint(0xffffff,.07f),1,5*L.S);
    }

    // Shade over the street behind the panels, darkest at the left edge.
    void Backdrop(const FHUDText& B,float Width,float Height)
    {
        const auto Ink=[](float Alpha){ return Paint(0x060d18,Alpha); };
        Sweep(B,{0,0,Width*.40f,Height},Ink(.45f),Ink(.40f));
        Sweep(B,{Width*.40f,0,Width*.42f,Height},Ink(.40f),Ink(.20f));
        Sweep(B,{Width*.82f,0,Width*.18f,Height},Ink(.20f),Ink(0));
    }

    // Panel heading.
    void Heading(const FHUDText& B,const FLayout& L,const FArea& A,const FString& Title)
    {
        const float S=L.S, MidY=A.Y+28*S;
        B.DrawLabel(Title,A.X+Study::Pad*S,MidY,23*S,White,A.W-2*Study::Pad*S,0,EFace::Name,0,Paint(0x060d18,.5f));
    }

    // A key cap and its caption in a panel footer. Returns the caption's right edge.
    float KeyCap(const FHUDText& B,const FLayout& L,float X,const FString& Key,const FString& Caption,bool bHover)
    {
        const float S=L.S, MidY=L.FootY+Study::Foot*.5f*S;
        const FArea Cap{X,MidY-13*S,FMath::Max(26.f,10.f+Measure(Key,15)*1.f)*S,26*S};
        PryorsKeyArt::Key(B,Cap.X,MidY,Cap.W,Cap.H,15*S,Key);
        const auto C=bHover ? White : White.CopyWithNewOpacity(.72f);
        B.DrawLabel(Caption,Cap.X+Cap.W+9*S,MidY,CaptionSize*S,C,0,0,EFace::Name,0);
        return Cap.X+Cap.W+9*S+CaptionWidth(Caption,S);
    }

    // The strokes of a weapon level, with their shadow: T_Level_1 to T_Level_3.
    UTexture2D* LevelStrokes(int32 Level)
    {
        static TWeakObjectPtr<UTexture2D> Pictures[PryorsWeaponLevels::Count];
        const int32 N=FMath::Clamp(Level,0,PryorsWeaponLevels::Count-1);
        if (!Pictures[N].IsValid())
        {
            const FString Asset=FString::Printf(TEXT("T_Level_%d"),N+1);
            Pictures[N]=LoadObject<UTexture2D>(nullptr,
                *FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/Weapons/Levels/%s.%s"),*Asset,*Asset),nullptr,LOAD_NoWarn|LOAD_Quiet);
        }
        return Pictures[N].Get();
    }

    // Item tile: the rarity colour rises from the bottom edge, the picture in the middle and the rounds (or the vest's
    // protection, or a count) in the corner.
    void Tile(const FHUDText& B,const FView& V,const FLayout& L,const FArea& A,const FItem& I,bool bHover,bool bSlot,
        const FString& Key=FString(),const FString& Count=FString())
    {
        const float S=L.S;
        const auto C=Shade(I);
        B.Panel(A.X,A.Y,A.W,A.H,Paint(0x262525,.90f),3*S);
        if (I.Rarity!=PryorsFieldGrid::Unranked)
            FadePanel(B,A,C.CopyWithNewOpacity(0),C.CopyWithNewOpacity(.20f),3*S);
        Outline(B,A,C.CopyWithNewOpacity(.22f),1,3*S);
        if (I.Rarity!=PryorsFieldGrid::Unranked)
            B.Panel(A.X+1.5f*S,A.Y+A.H-2*S,A.W-3*S,2*S,C.CopyWithNewOpacity(.80f),S);
        const bool Chosen=V.Selected==I.Id || I.OfferedInPlace>0;
        if (bHover || Chosen)
        {
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0xffffff,.07f),3*S);
            Outline(B,A,Gold,2*S,3*S);
        }
        const int32 Cells=I.Width*I.Height;
        const float ItemScale=InventoryItemScale+FMath::Min(.20f,Cells>1 ? .05f*Cells : 0.f);
        const float Size=I.bPistol ? PistolSize : (I.Cutout ? 1.f : ItemScale);
        const float WShare=(bSlot ? .82f : .84f)*Size, HShare=(bSlot ? .70f : .80f)*Size;
        const FArea Room{A.CX()-A.W*WShare*.5f,A.CY()-A.H*HShare*.52f,A.W*WShare,A.H*HShare};
        // The reel has just stopped: the picture drops into place, always inside its tile.
        const bool bLocks=I.Arrival>=0 && I.Arrival<PryorsLootReveal::Lock;
        const auto Drop=[&](UTexture* Picture,FArea At,float Angle)
        {
            At.Y+=At.H*float(PryorsLootReveal::SlipAt(I.Arrival));
            Cut(B,Picture,At,At,Angle,FVector2D(At.CX(),At.CY()),A,
                {FLinearColor::White,FLinearColor::White,FLinearColor::White,FLinearColor::White});
        };
        if (I.Cutout && bLocks) Drop(I.Cutout,WeaponRoom(*I.Cutout,Room),0);
        else if (I.Cutout) FitWeapon(B,I.Cutout,Room,FLinearColor::White);
        else if (I.Icon && I.IconAxis>0.f && A.W>0.f && A.H>0.f)
        {
            const float Angle=I.IconAxis-FMath::RadiansToDegrees(FMath::Atan2(A.H,A.W));
            // Narrow drawings have transparent corners. Fit their rotated silhouette, not the square PNG.
            const float ShortSide=FMath::Min(A.W,A.H);
            const float LongSide=FMath::Max(A.W,A.H);
            const float Fill=I.IconAxis>55.f ? 1.40f : I.IconAxis>45.f ? 1.22f : .91f*ItemScale;
            const float Side=FMath::Min(ShortSide*Fill,LongSide*.94f);
            if (bLocks) Drop(I.Icon,{A.CX()-Side*.5f,A.CY()-Side*.5f,Side,Side},Angle);
            else B.HUD.DrawTexture(I.Icon,(A.CX()-Side*.5f)*B.Scale,(A.CY()-Side*.5f)*B.Scale,
                Side*B.Scale,Side*B.Scale,0,0,1,1,FLinearColor::White,BLEND_Translucent,
                1.f,false,Angle,FVector2D(.5f,.5f));
        }
        else if (I.Icon && bLocks && I.Icon->GetSurfaceWidth()>0 && I.Icon->GetSurfaceHeight()>0)
        {
            const float Share=FMath::Min(Room.W/I.Icon->GetSurfaceWidth(),Room.H/I.Icon->GetSurfaceHeight());
            const float W=Share*I.Icon->GetSurfaceWidth(),H=Share*I.Icon->GetSurfaceHeight();
            Drop(I.Icon,{Room.CX()-W*.5f,Room.CY()-H*.5f,W,H},0);
        }
        else Art(B,I,Room,false);

        const float Right=A.X+A.W-6*S;
        const float MidY=(V.Mode==EMode::Fence && I.Price>0) ? A.Y+12*S : A.Y+A.H-12*S;
        const auto Shadow=Paint(0x060d18,.9f);
        if (!Count.IsEmpty())
            B.DrawLabel(Count,Right,MidY,17*S,White,A.W-10*S,2,EFace::Label,20,Shadow);
        else if (I.Ammo.Capacity>0)
        {
            B.Panel(Right-4*S,MidY-5.5f*S,4*S,11*S,White.CopyWithNewOpacity(.9f),S);
            B.DrawLabel(FString::FromInt(I.Ammo.Loaded),Right-7*S,MidY,17*S,White,A.W-14*S,2,EFace::Label,20,Shadow);
        }
        else if (I.Armor>=0)
        {
            const FArea Track{A.X+A.W*.1f,A.Y+A.H-10*S,A.W*.8f,3*S};
            B.Panel(Track.X,Track.Y,Track.W,Track.H,Paint(0xffffff,.15f),1.5f*S);
            const float Share=FMath::Clamp(I.Armor/100.f,0.f,1.f);
            if (Share>0) B.Panel(Track.X,Track.Y,Track.W*Share,Track.H,Cyan,1.5f*S);
        }
        if (I.Wait>0) Cooldown(B,A,I);
        if (I.OfferedInPlace)
            B.DrawLabel(FString::Printf(TEXT("%d / %d"),I.OfferedInPlace,I.Count),A.CX(),A.Y+A.H-13*S,16*S,Lime,A.W-6*S,1,EFace::Label,0,Shadow);
        if ((I.Count>1 || I.bCash) && Count.IsEmpty())
        {
            FString Units=I.bCash ? TEXT("$")+Thousands(I.Count) : FString::Printf(TEXT("×%d"),I.Count);
            if (V.Mode==EMode::ArenaSafe && I.bCash) Units.ReplaceInline(TEXT(","),TEXT(" "));
            B.DrawLabel(Units,Right,MidY,17*S,White,A.W-10*S,2,EFace::Label,20,Shadow);
        }
        if (!Key.IsEmpty())
        {
            const FArea Badge{A.X+5*S,A.Y+5*S,FMath::Max(17.f,8.f+Measure(Key,13))*S,17*S};
            B.Panel(Badge.X,Badge.Y,Badge.W,Badge.H,Paint(0x060d18,.69f),3*S);
            B.Label(Key,Badge.CX(),Badge.CY(),13*S,Pale,Badge.W,true);
        }
        if (const float* Pulse=V.Pulses.Find(I.Id))
        {
            const bool Accepted=*Pulse>0;
            const float Left=FMath::Abs(*Pulse);
            const float Wave=FMath::Sin((1-Left)*PI);
            const auto Signal=Accepted ? Lime : Alert;
            const float Offset=Accepted ? 0.f : 3*S*Left*FMath::Sin((1-Left)*6*PI);
            const float Inset=Accepted ? 3*S*Wave : 0.f;
            const FArea Edge{A.X+Inset+Offset,A.Y+Inset,A.W-2*Inset,A.H-2*Inset};
            B.Panel(A.X,A.Y,A.W,A.H,Signal.CopyWithNewOpacity(.22f*Left),3*S);
            Outline(B,Edge,Signal.CopyWithNewOpacity(FMath::Min(1.f,2*Left)),2*S,3*S);
            if (!Accepted)
            {
                const float X=A.X+A.W-10*S+Offset,Y=A.Y+(11-4*Wave)*S;
                B.Panel(X-9*S,Y-9*S,18*S,18*S,Deep.CopyWithNewOpacity(.9f*Left),4*S);
                B.Label(TEXT("\u00d7"),X,Y,20*S,Alert.CopyWithNewOpacity(FMath::Min(1.f,2*Left)),18*S,true);
            }
        }
        if (I.Ammo.Capacity>0)
        {
            // One, two or three strokes say the level. Its name stays in the card and in the menus.
            Fit(B,LevelStrokes(I.Level),{A.X+3.5f*S,A.Y+3.5f*S,36*S,36*S},FLinearColor::White);
        }
        if (V.Dragged==I.Id) B.Panel(A.X,A.Y,A.W,A.H,Paint(0x060d18,.62f),3*S);
        else if (V.Queued.Contains(I.Id))
        {
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0x060d18,.38f),3*S);
            Outline(B,A,Lime,1.5f*S,3*S);
        }
    }

    void EmptyCell(const FHUDText& B,const FLayout& L,const FArea& A,bool bHover)
    {
        B.Panel(A.X,A.Y,A.W,A.H,Paint(0xffffff,bHover ? .09f : .043f),3*L.S);
        Outline(B,A,Paint(0xffffff,bHover ? .22f : .05f),1,3*L.S);
    }

    // Two colours mixed in sRGB, as in the approved study. Share is how much of First is left.
    FLinearColor Blend(uint32 First,uint32 Second,float Share)
    {
        uint32 Mixed=0;
        for (int32 Shift=0;Shift<24;Shift+=8)
            Mixed|=uint32(FMath::RoundToInt32(FMath::Lerp(float((Second>>Shift)&255),float((First>>Shift)&255),Share)))<<Shift;
        return Paint(Mixed);
    }

    // Price at the foot of a tile, dark all around so it reads over any picture.
    void DrawPrice(const FHUDText& B,const FArea& A,float S,int32 Price,float Grow,float Rise,float Alpha,FLinearColor Tint=White)
    {
        const FString Text=TEXT("$")+Thousands(Price);
        const float Y=A.Y+A.H-(5+10*Grow+Rise)*S;
        const auto Dark=Paint(0x060d18,.75f*Alpha);
        for (const float Side:{-1.5f,1.5f})
            B.DrawLabel(Text,A.CX()+Side*S,Y,20*Grow*S,Dark,A.W,1,EFace::Label,0);
        B.DrawLabel(Text,A.CX(),Y,20*Grow*S,Tint.CopyWithNewOpacity(Alpha),A.W,1,EFace::Label,0,Dark);
    }

    // A closed item: it falls into its cell, spins, and climbs colour by colour to its rarity while its price grows.
    void DrawReel(const FHUDText& B,const FView& V,const FLayout& L,const FReel& R)
    {
        if (R.Fall<0) return;
        const float S=L.S;
        const auto& Grid=L.ExternalGrid;
        FArea A=CellArea(Grid,R.Cell,L.G,FMath::Clamp<int32>(R.Width,1,Columns-R.Cell%Columns),
            FMath::Clamp<int32>(R.Height,1,V.ExternalCells/Columns-R.Cell/Columns));
        // The bounce is measured on a longer way than the fall, so it shows on the top row too.
        const float Way=A.Y-Grid.Y+A.H+(R.Fall<PryorsLootReveal::Fall ? 40 : 420)*S;
        A.Y+=Way*float(PryorsLootReveal::FallAt(R.Fall));
        const float Lean=float(PryorsLootReveal::LeanAt(R.Fall))*((R.Cell+R.Cell/Columns)%2 ? 1 : -1);
        const FVector2D Middle(A.CX(),A.CY());
        const auto Piece=[&](const FArea& At,FLinearColor C0,FLinearColor C1,FLinearColor C2,FLinearColor C3,UTexture2D* Picture=nullptr)
        {
            Cut(B,Picture,At,A,Lean,Middle,Grid,{C0,C1,C2,C3});
        };
        const bool bCounts=R.Step>=0;
        const uint32 Tone=Rarities[FMath::Clamp(R.Step,0,int32(PryorsFieldGrid::RarityCount-1))];
        if (bCounts)
        {
            const auto High=Blend(Tone,0x0c1726,.16f),Low=Blend(Tone,0x0c1726,.58f);
            Piece({A.X,A.Y,A.W,A.H*.15f},High,High,High,High);
            Piece({A.X,A.Y+A.H*.15f,A.W,A.H*.85f},High,High,Low,Low);
        }
        else
        {
            const auto Rim=Paint(0x0a1422),Mid=Paint(0x1b2c42);
            Piece({A.X,A.Y,A.W,A.H*.5f},Rim,Rim,Mid,Mid);
            Piece({A.X,A.Y+A.H*.5f,A.W,A.H*.5f},Mid,Mid,Rim,Rim);
        }
        // Two pictures are in sight at any time, one leaving through the bottom and one coming in from the top.
        const int32 First=FMath::FloorToInt32(R.Turn);
        const float Part=R.Turn-First, Side=FMath::Min(A.W*.84f,A.H*.80f);
        const auto Faint=White.CopyWithNewOpacity(.62f);
        for (int32 N=0;N<2;++N)
            if (auto* Picture=V.ReelArt[((-First-N)%ReelPictures+ReelPictures)%ReelPictures])
                Piece({A.CX()-Side*.5f,A.CY()+(Part-N)*A.H-Side*.56f,Side,Side*1.12f},Faint,Faint,Faint,Faint,Picture);
        const auto Line=bCounts ? Paint(Tone) : Paint(0xa8bdd0,.18f);
        if (bCounts)
        {
            // Light from the edges inwards, strong at each new step.
            const float Inset=FMath::Min(FMath::Min(A.W,A.H)*.5f,(8+26*(1-R.Ease))*S);
            const auto Lit=Line.CopyWithNewOpacity(.50f),None=Line.CopyWithNewOpacity(0);
            Piece({A.X,A.Y,A.W,Inset},Lit,Lit,None,None);
            Piece({A.X,A.Y+A.H-Inset,A.W,Inset},None,None,Lit,Lit);
            Piece({A.X,A.Y,Inset,A.H},Lit,None,None,Lit);
            Piece({A.X+A.W-Inset,A.Y,Inset,A.H},None,Lit,Lit,None);
        }
        const float Thick=bCounts ? 2*S : 1;
        Piece({A.X,A.Y,A.W,Thick},Line,Line,Line,Line);
        Piece({A.X,A.Y+A.H-Thick,A.W,Thick},Line,Line,Line,Line);
        Piece({A.X,A.Y+Thick,Thick,A.H-2*Thick},Line,Line,Line,Line);
        Piece({A.X+A.W-Thick,A.Y+Thick,Thick,A.H-2*Thick},Line,Line,Line,Line);
        if (bCounts && R.Price>0) DrawPrice(B,A,S,R.Price,1+.3f*(1-R.Ease),0,1);
    }

    int32 Occupied(const TArray<FItem>& Items,bool bCells=false)
    {
        int32 Count=0;
        for (const auto& I:Items) if (I.Id) Count+=bCells ? I.Width*I.Height : 1;
        return Count;
    }

    // The compartment tab above a multi-compartment grid: white while open, with the number of objects inside.
    void DrawTab(const FHUDText& B,const FLayout& L,const FArea& A,const FString& Name,int32 Count,bool bOpen=true,int32 Limit=0)
    {
        const float S=L.S;
        const float Cut=9*S;
        const FVector2D Corners[]={{A.X+Cut,A.Y},{A.X+A.W,A.Y},{A.X+A.W-Cut,A.Y+A.H},{A.X,A.Y+A.H}};
        const auto Ink=bOpen ? Night : Pale;
        Polygon(B,Corners,bOpen ? Gold : Paint(0xffffff,.08f));
        B.DrawLabel(Name,A.X+18*S,A.CY(),22*S,Ink,A.W*.7f,0,EFace::Name,0);
        B.DrawLabel(Limit ? FString::Printf(TEXT("%d/%d"),Count,Limit) : FString::FromInt(Count),
            A.X+A.W-16*S,A.CY(),Limit ? 18*S : 22*S,Ink,0,2,EFace::Label,0);
    }

    void DrawArenaSafe(const FHUDText& B,const FView& V,const FLayout& L,const FHit& Over)
    {
        const float S=L.S;
        const auto& Grid=L.PackGrid;
        const auto& Drop=L.ExternalGrid;
        const auto Amount=[](int32 Value){return TEXT("$")+Thousands(Value).Replace(TEXT(","),TEXT(" "));};
        const auto Hot=[&](int32 Index){return Over.Zone==EZone::Action && Over.Cell==Index;};
        const float TitleY=Grid.Y-36*S;
        B.DrawLabel(TEXT("Inventory"),Grid.X,TitleY,38*S,White,270*S,0,EFace::Name,0);
        B.DrawLabel(Amount(V.SafeCash),Grid.X+Grid.W,TitleY,31*S,White,175*S,2,EFace::Label,0);
        B.DrawLabel(TEXT("Safe"),Drop.X,TitleY,38*S,White,155*S,0,EFace::Name,0);
        B.DrawLabel(Caps(TEXT("Deposits only")),Drop.X+Drop.W,TitleY,15*S,Pale,150*S,2,EFace::Label,0);
        for (int32 N=0;N<Columns*PackRows(V);++N)
        {
            const auto* Item=AtCell(V.Pack,N);
            if (!Item && N<V.PackCells) EmptyCell(B,L,CellArea(Grid,N,L.G),false);
            if (!Item || Item->Cell!=N) continue;
            const auto Area=CellArea(Grid,N,L.G,Item->Width,Item->Height);
            Tile(B,V,L,Area,*Item,!V.Dragged && Over.Zone==EZone::Pack && Over.Id==Item->Id,false);
            if (V.SafeStack==Item->Id) Outline(B,Area,White,1.5f*S,3*S);
        }
        const auto* Selected=Find(V.Pack,V.SafeStack);
        const auto Button=[&](const FArea& A,const TCHAR* Caption,int32 Index,bool Enabled)
        {
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0x171514,Hot(Index) && Enabled ? .97f : .76f),2*S);
            B.DrawLabel(Caption,A.X+12*S,A.CY(),24*S,Enabled ? White : Pale.CopyWithNewOpacity(.45f),
                104*S,0,EFace::Name,0);
        };
        Button(L.SafeSplit,TEXT("Split"),2,Selected && Selected->Count>1);
        Button(L.Actions[0],TEXT("Deposit"),0,Selected!=nullptr);
        if (Selected) B.DrawLabel(Amount(Selected->Count),Grid.X+Grid.W-10*S,L.Actions[0].CY(),23*S,White,110*S,2,EFace::Label,0);
        B.Panel(Drop.X,Drop.Y,Drop.W,Drop.H,Paint(0x141416,.78f),3*S);
        Outline(B,Drop,Paint(0xffffff,.14f),S,3*S);
        static TStrongObjectPtr<UTexture2D> SafeSheet,Notes;
        if (!SafeSheet.IsValid()) SafeSheet.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/Home/T_Safe.T_Safe")));
        if (!Notes.IsValid()) Notes.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/Home/T_Safe_Money.T_Safe_Money")));
        const int32 Frame=FMath::Clamp(int32(V.SafeAge/.055f),0,13);
        const FArea Whole{Drop.X,Drop.Y+10*S,Drop.W,Drop.W*592/768};
        const auto Sprite=[&](UTexture2D* Sheet,const FArea& A,float X,float Y,float W,float H,float SW,float SH)
        {
            if (Sheet) B.HUD.DrawTexture(Sheet,A.X*B.Scale,A.Y*B.Scale,A.W*B.Scale,A.H*B.Scale,
                (X+.5f)/SW,(Y+.5f)/SH,(W-1)/SW,(H-1)/SH,White,BLEND_Translucent);
        };
        Sprite(SafeSheet.Get(),Whole,2304+Frame%4*192,1776+Frame/4*148,192,148,3072,2368);
        Sprite(SafeSheet.Get(),Whole,0,0,768,592,3072,2368);
        for (int32 I=0;I<4 && V.SafeBalance>I*50000;++I)
        {
            const int32 Row=FMath::Min(4,(V.SafeBalance-I*50000-1)/10000);
            const FArea Stack{Whole.X+(.203f+.214f*(I%2))*Whole.W,Whole.Y+(.204f+.175f*(I/2))*Whole.H,
                .225f*Whole.W,.172f*Whole.H};
            Sprite(Notes.Get(),Stack,I*192,Row*128,192,128,1152,768);
        }
        Sprite(SafeSheet.Get(),Whole,(Frame+1)%4*768,(Frame+1)/4*592,768,592,3072,2368);
        B.DrawLabel(Amount(V.SafeBalance),Drop.CX(),Drop.Y+278*S,40*S,White,Drop.W,1,EFace::Label,0);
        B.DrawLabel(TEXT("Drop cash here"),Drop.CX(),Drop.Y+321*S,18*S,White,Drop.W,1,EFace::Label,0);
        KeyCap(B,L,L.Actions[1].X,PryorsKeys::Name(EPryorsAction::Use),TEXT("Close"),Hot(1));
    }

    void DrawGrid(const FHUDText& B,const FView& V,const FLayout& L,EZone Zone,const FHit& Over)
    {
        const bool Personal=Zone==EZone::Pack;
        const bool Stored=Zone==EZone::Store, Home=V.Mode==EMode::Home;
        const auto& Items=Personal ? V.Pack : Stored ? V.Store : V.External;
        const auto& Panel=Personal ? L.Pack : Stored ? L.Store : L.External;
        const auto& Grid=Personal ? L.PackGrid : Stored ? L.StoreGrid : L.ExternalGrid;
        const bool bAsPack=Personal || (Zone==EZone::External && V.Mode==EMode::Fence);
        const auto Opens=[&](int32 N) { return bAsPack ? N<V.PackCells && (!V.bKeyRack || !(V.PackBlocked & (1ull<<N))) : Stored ? (V.StoreMask & (1u<<N))!=0 : V.ExternalOpen(N); };
        const float S=L.S;
        Veil(B,L,Panel);
        FString Title=TEXT("Backpack");
        if (Stored) Title=V.StoreName.IsEmpty() ? FString(TEXT("Storage")) : V.StoreName;
        else if (!Personal)
        {
            Title=V.Mode==EMode::Vehicle ? V.SourceDetail : V.SourceName;
            if (Title.IsEmpty()) Title=V.Mode==EMode::Vehicle ? TEXT("Trunk") : TEXT("Loot");
        }
        Heading(B,L,Panel,Title);
        if (Stored)
            for (int32 I=0;I<V.VisibleStoreTabs();++I)
                DrawTab(B,L,L.StoreTabs[I],I==2 ? PryorsText::Show(TEXT("Armoury")) :
                    PryorsText::Show(TEXT("Locker"))+FString::Printf(TEXT(" %d"),I+1),V.StoreCounts[I],I==V.StoreTab);
        const auto Crossed=[&](const FArea& A)
        {
            const auto Cross=Paint(0xa8bdd0,.30f);
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0x060d18,.22f),3*S);
            const float Arm=5*S;
            B.Line(A.CX()-Arm,A.CY()-Arm,A.CX()+Arm,A.CY()+Arm,Cross,1.4f*S);
            B.Line(A.CX()+Arm,A.CY()-Arm,A.CX()-Arm,A.CY()+Arm,Cross,1.4f*S);
        };

        const int32 VisibleRows=!Personal && V.Mode==EMode::Vehicle && V.SourceName==TEXT("Underseat storage") ? 1 : bAsPack ? PackRows(V) : Stored ? Rows : V.OutsideRows();
        const bool HasCargo=Zone==EZone::External && V.CargoSlots>0;
        if (HasCargo)
        {
            const float Half=(L.Tabs.W-L.G)*.5f;
            DrawTab(B,L,{L.Tabs.X,L.Tabs.Y,Half,L.Tabs.H},PryorsText::Show(TEXT("Trunk")),V.TrunkUsed,!V.bCargoTab,V.TrunkLimit);
            DrawTab(B,L,{L.Tabs.X+Half+L.G,L.Tabs.Y,Half,L.Tabs.H},PryorsText::Show(TEXT("Cargo")),V.CargoUsed,V.bCargoTab,V.CargoSlots);
        }
        for (int32 N=0;N<Columns*VisibleRows;++N)
        {
            const auto* I=AtCell(Items,N);
            if (!Opens(N) && !(bAsPack && I))
            {
                // At home these spaces come with the plot or with a later phase, and in the backpack with a larger one.
                if (Home || bAsPack) Crossed(CellArea(Grid,N,L.G));
                continue;
            }
            if (!I) EmptyCell(B,L,CellArea(Grid,N,L.G),false);
            else if (N==I->Cell)
            {
                const int32 W=FMath::Clamp(int32(I->Width),1,Columns-N%Columns);
                const int32 H=FMath::Clamp(int32(I->Height),1,VisibleRows-N/Columns);
                Tile(B,V,L,CellArea(Grid,N,L.G,W,H),*I,!V.Dragged && Over.Zone==Zone && Over.Id==I->Id,false);
            }
        }
        if (Zone==EZone::External && V.Mode!=EMode::Fence)
        {
            for (const auto& Reel:V.Reels) DrawReel(B,V,L,Reel);
            // The final price lifts off the item and fades.
            for (const auto& I:Items)
            {
                if (!I.Id || I.Price<=0 || I.Arrival<0 || I.Arrival>=PryorsLootReveal::Paid) continue;
                const float T=FMath::Square(I.Arrival/float(PryorsLootReveal::Paid));
                DrawPrice(B,CellArea(Grid,I.Cell,L.G,I.Width,I.Height),S,I.Price,1,40*T,1-T);
            }
        }

        // The fence uses this space for the receipt and item details.
        if (!HasCargo && V.Mode!=EMode::Fence && V.Mode!=EMode::Vehicle)
        {
            const float Pitch=(Study::Cell+Study::CellGap)*S, Side=Study::Cell*S;
            for (float Y=Grid.Y+Pitch*VisibleRows;Y+Side<=L.FootY-4*S;Y+=Pitch)
                for (int32 X=0;X<Columns;++X) Crossed({Grid.X+X*Pitch,Y,Side,Side});
        }
        const float MidY=L.FootY+Study::Foot*.5f*S, Left=Panel.X+Study::Pad*S, Right=Panel.X+Panel.W-Study::Pad*S;
        if (Personal && V.Mode!=EMode::Fence)
        {
            // Match the stack estimates on the cards, including partial ammo boxes.
            int32 Estimate=0;
            for (const auto* Slots : {&V.Pack,&V.Pouch})
                for (const auto& Item : *Slots)
                    Estimate+=Item.Estimate();
            B.DrawLabel(TEXT("$")+Thousands(Estimate),Right,Panel.Y+28*S,20*S,White,(Right-Left)*.5f,2,EFace::Label,0);
        }
        if (V.Mode==EMode::Fence)
        {
            for (const auto& I:Items)
            {
                const auto A=CellArea(Grid,I.Cell,L.G,I.Width,I.Height);
                if (I.Price>0) DrawPrice(B,A,S,I.Price,.87f,-2,1,I.bBonus ? Lime : White);
                else B.Panel(A.X,A.Y,A.W,A.H,Paint(0x060d18,.49f),3*S);
            }
            const float Y=Grid.Y+Grid.H+27*S;
            const float Span=Right-Left;
            if (Personal)
            {
                B.DrawLabel(V.PackName,Right,Panel.Y+28*S,17*S,Pale,Span*.55f,2,EFace::Name,0);
                const auto* Focus=Over.Zone==EZone::External ? Find(V.External,Over.Id) :
                    Over.Zone==EZone::Pack ? Find(V.Pack,Over.Id) : Visible(V,Over.Id);
                if (Focus)
                {
                    B.DrawLabel(Focus->Name,Left,Y+13*S,25*S,Shade(*Focus),Span*.7f,0,EFace::Name,0);
                    B.DrawLabel(FString::Printf(TEXT("×%d"),Focus->Count),Right,Y+13*S,22*S,White,Span*.28f,2,EFace::Label,0);
                    B.DrawLabel(Focus->Price>0 ? TEXT("$")+Thousands(Focus->Price) : FString(TEXT("Not for sale")),
                        Left,Y+51*S,22*S,Focus->Price>0 ? Lime : Pale,Span*.7f,0,EFace::Label,0);
                    if (Focus->bBonus)
                        B.DrawLabel(TEXT("+50%"),Right,Y+51*S,20*S,Gold,Span*.28f,2,EFace::Label,0);
                }
                else B.DrawLabel(TEXT("Drag a stack to the offer"),Left,Y+28*S,22*S,Pale,Span,0,EFace::Name,0);
                B.Line(Left,Y+90*S,Right,Y+90*S,Paint(0xffffff,.16f),S);
                B.DrawLabel(TEXT("Scroll to adjust quantity"),Left,Y+126*S,18*S,Pale,Span,0,EFace::Label,0);
                B.DrawLabel(TEXT("Collect payment at the table"),Left,Y+159*S,18*S,White,Span,0,EFace::Label,0);
                KeyCap(B,L,Left,TEXT("1×"),TEXT("Move one"),false);
                KeyCap(B,L,Left+Span*.49f,TEXT("Ctrl"),TEXT("Click for stack"),false);
            }
            else
            {
                if (!V.FenceSpecialty.IsEmpty())
                    B.DrawLabel(V.FenceSpecialty,Right,Panel.Y+28*S,16*S,Gold,Span*.62f,2,EFace::Label,0);
                const auto Row=[&](const FString& Name,const FString& Amount,float Offset,float Size,FLinearColor Tone)
                {
                    B.DrawLabel(Name,Left,Y+Offset*S,Size*S,Tone,Span*.46f,0,EFace::Name,0);
                    B.DrawLabel(Amount,Right,Y+Offset*S,Size*S,Tone,Span*.52f,2,EFace::Label,0);
                };
                Row(TEXT("Subtotal"),TEXT("$")+Thousands(V.FenceQuote-V.FenceBonus),12,21,White);
                Row(TEXT("Bonus"),TEXT("+$")+Thousands(V.FenceBonus),51,21,V.FenceBonus ? Gold : Pale);
                B.Line(Left,Y+90*S,Right,Y+90*S,Paint(0xffffff,.22f),S);
                Row(TEXT("Total"),TEXT("$")+Thousands(V.FenceQuote),132,34,V.FenceQuote ? Lime : Pale);
                if (V.FenceQuote>0)
                {
                    B.Panel(Left-5*S,MidY-20*S,175*S,40*S,Paint(0xb8f25a,.13f),3*S);
                    KeyCap(B,L,Left,PryorsKeys::Name(EKeys::Enter),TEXT("Sell"),Over.Zone==EZone::Action && Over.Cell==2);
                }
                else
                {
                    PryorsKeyArt::Key(B,Left,MidY,26*S,26*S,15*S,TEXT("–"),.48f);
                    B.DrawLabel(TEXT("Sell"),Left+35*S,MidY,CaptionSize*S,Pale,115*S,0,EFace::Name,0);
                }
                if (V.bFenceCanAdd || V.FenceQuote>0)
                    KeyCap(B,L,L.Actions[0].X,TEXT("1×"),V.bFenceHasValuables ? TEXT("Select loot") : V.bFenceCanAdd ? TEXT("Select all") : TEXT("Clear offer"),Over.Zone==EZone::Action && Over.Cell==0);
            }
            return;
        }
        if (Personal && !V.PackAction.IsEmpty())
        {
            B.DrawLabel(Caps(V.PackName),Left,MidY,16*S,Pale,Panel.W*.4f,0,EFace::Label,60);
            KeyCap(B,L,L.Actions[0].X,TEXT("1×"),V.PackAction,Over.Zone==EZone::Action && Over.Cell==0);
            return;
        }
        if (Personal)
        {
            KeyCap(B,L,Left,TEXT("1×"),TEXT("Click transfer"),false);
            B.DrawLabel(V.PackName,Right,MidY,16*S,Pale,Panel.W*.4f,2,EFace::Name,0);
            return;
        }
        if (Stored)
        {
            KeyCap(B,L,L.Actions[1].X,PryorsKeys::Name(EKeys::Escape),V.CloseName,Over.Zone==EZone::Action && Over.Cell==1);
            if (V.StoreTab==2 && !V.StoreHint.IsEmpty())
                KeyCap(B,L,L.Actions[0].X,TEXT("R"),V.StoreHint,Over.Zone==EZone::Action && Over.Cell==0);
            else if (!V.Notice.IsEmpty()) B.DrawLabel(V.Notice,Right,MidY,15*S,Alert,Panel.W*.68f,2,EFace::Label,20);
            return;
        }
        if (Home) B.DrawLabel(V.SourceUsed,Left,MidY,16*S,Pale,Panel.W*.4f,0,EFace::Label,60);
        // Whose source this is: the owner's guild tag and name, as on the nametag.
        float X=Left;
        if (!V.SourceOwner.IsEmpty())
        {
            const auto Mark=Pale;
            B.Shape(X+7.5f*S,MidY-2.5f*S,2.7f*S,true,Mark);
            B.Panel(X+2.5f*S,MidY+.5f*S,10*S,6*S,Mark,3*S);
            X+=23*S;
            if (!V.SourceOwnerTag.IsEmpty())
            {
                B.DrawLabel(V.SourceOwnerTag,X,MidY,17*S,Pale,0,0,EFace::Label,20);
                X+=Measure(V.SourceOwnerTag,17*S)+6*S;
            }
            B.DrawLabel(V.SourceOwner,X,MidY,17*S,White,L.Actions[0].X-X-8*S,0,EFace::Label,20);
        }
        const bool Hover=V.bTakingAll || (Over.Zone==EZone::Action && Over.Cell==0);
        KeyCap(B,L,L.Actions[0].X,TEXT("1×"),TEXT("Take all"),Hover);
    }

    void DrawEquipment(const FHUDText& B,const FView& V,const FLayout& L,const FHit& Over)
    {
        using namespace Study;
        const float S=L.S;
        Veil(B,L,L.Equipment);
        Heading(B,L,L.Equipment,TEXT("Equipment"));
        static const TCHAR* const Names[]={TEXT("Primary"),TEXT("Secondary##weapon"),TEXT("Vest"),TEXT("Backpack")};
        const auto Plain=[&](const FArea& A,bool bHover)
        {
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0xffffff,bHover ? .09f : .043f),3*S);
            Outline(B,A,Paint(0xffffff,bHover ? .22f : .05f),1,3*S);
        };
        const auto Empty=[&](const FArea& A,const FString& Caption,bool bHover)
        {
            Plain(A,bHover);
            B.DrawLabel(Caption,A.CX(),A.CY(),15*S,Paint(0xa8bdd0,.44f),A.W-10*S,1,EFace::Label,100);
        };
        for (int32 N=0;N<3;++N)
        {
            const auto& A=L.Mounts[N];
            const bool Hover=!V.Dragged && Over.Zone==EZone::Equipment && Over.Cell==N;
            const FString Key=N<2 ? PryorsKeys::Name(PryorsKeys::Slot(N)) : FString();
            if (const auto* I=AtSlot(V.Equipment,N)) Tile(B,V,L,A,*I,Hover,true,Key);
            else Empty(A,(Key.IsEmpty() ? FString() : Key+TEXT(" · "))+Caps(Names[N]),Hover);
        }
        // The backpack worn, with how much of the grid is in use.
        if (V.PackItem.Id) Tile(B,V,L,L.Mounts[3],V.PackItem,false,true,FString(),
            FString::Printf(TEXT("%d / %d"),V.UsedCells,V.PackCells));
        else Empty(L.Mounts[3],Caps(Names[3]),false);

        const auto Locked=[&](const FArea& A)
        {
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0x060d18,.25f),3*S);
            const auto C=Paint(0xa8bdd0,.42f);
            const float Arm=5.4f*S;
            B.Line(A.CX()-Arm,A.CY()-Arm,A.CX()+Arm,A.CY()+Arm,C,1.7f*S);
            B.Line(A.CX()+Arm,A.CY()-Arm,A.CX()-Arm,A.CY()+Arm,C,1.7f*S);
        };

        // Quick row: keys 3 to 6. Those the backpack has not unlocked are crossed out.
        const float SubY=L.QuickY+18*S+8.5f*S;
        B.DrawLabel(TEXT("Quick"),L.Mounts[0].X,SubY,18*S,White,L.Mounts[0].W*.6f,0,EFace::Name,0);
        const int32 Open=FMath::Clamp(V.SlotCount-QuickFirst,0,QuickCount);
        B.DrawLabel(FString::Printf(TEXT("%d / %d"),Open,QuickCount),L.Mounts[0].X+L.Mounts[0].W,SubY,15*S,Pale,0,2,EFace::Label,60);
        for (int32 N=QuickFirst;N<MaxKeys;++N)
        {
            const auto& A=L.Keys[N];
            const bool Hover=!V.Dragged && Over.Zone==EZone::Hotbar && Over.Cell==N;
            if (N>=V.SlotCount) Locked(A);
            else if (const auto* I=AtSlot(V.Hotbar,N)) Tile(B,V,L,A,*I,Hover,true);
            else Plain(A,Hover);
            B.Label(PryorsKeys::Name(PryorsKeys::Slot(N)),A.X+6*S,A.Y+13.5f*S,13*S,Paint(0xa8bdd0,.6f),A.W*.5f);
        }

        // The pouch worn and what it protects. The spaces this pouch does not have are crossed out.
        const float PouchSub=L.PouchY+18*S+8.5f*S;
        B.DrawLabel(TEXT("Pouch"),L.Mounts[0].X,PouchSub,18*S,White,L.Mounts[0].W*.6f,0,EFace::Name,0);
        B.DrawLabel(FString::Printf(TEXT("%d / %d"),Occupied(V.Pouch,true),V.PouchSpaces),L.Mounts[0].X+L.Mounts[0].W,PouchSub,
            15*S,Pale,0,2,EFace::Label,60);
        const bool PouchHover=!V.Dragged && Over.Zone==EZone::Equipment && Over.Cell==PryorsFieldGrid::PouchMount;
        if (const auto* I=AtSlot(V.Equipment,PryorsFieldGrid::PouchMount)) Tile(B,V,L,L.Pouch,*I,PouchHover,true);
        else Empty(L.Pouch,Caps(TEXT("Empty")),PouchHover);
        for (int32 N=0;N<PryorsFieldGrid::PouchCapacity;++N)
        {
            const bool SpaceHover=!V.Dragged && Over.Zone==EZone::Pouch && Over.Cell==N;
            if (N>=V.PouchSpaces) Locked(L.Spaces[N]);
            else if (const auto* I=AtPouchCell(V.Pouch,N))
            {
                if (I->Cell==N) Tile(B,V,L,L.PouchArea(N,*I),*I,!V.Dragged && Over.Zone==EZone::Pouch && Over.Id==I->Id,true);
            }
            else Plain(L.Spaces[N],SpaceHover);
        }

        const bool Hover=Over.Zone==EZone::Action && Over.Cell==1;
        KeyCap(B,L,L.Actions[1].X,PryorsKeys::Name(EKeys::Escape),TEXT("Close"),Hover);
    }

    // What a weapon level gives over the one before, read from the rules of the match.
    struct FGain { const TCHAR* Name; FString Value; };
    using FGains=TArray<FGain,TInlineAllocator<4>>;

    FGains LevelGains(const FItem& I)
    {
        int32 Design=WeaponDesigns::Count-1;
        while (Design>=0 && I.Name!=WeaponDesigns::Designs[Design].Name) --Design;
        FGains Gains;
        if (Design==INDEX_NONE || I.Ammo.Capacity<=0 || I.Level<1) return Gains;
        const auto Share=[&Gains](const TCHAR* Name,double Part,const TCHAR* Words)
        {
            if (const int32 Percent=FMath::RoundToInt32(100*Part); Percent>0)
                Gains.Add({Name,PryorsText::Show(Words).Replace(TEXT("#"),*FString::FromInt(Percent))});
        };
        const auto Change=[&Gains](const TCHAR* Name,const FString& From,const FString& To,const TCHAR* Words)
        {
            if (From!=To) Gains.Add({Name,PryorsText::Show(Words).Replace(TEXT("#"),*From).Replace(TEXT("@"),*To)});
        };
        if (I.Level==1)
        {
            Share(TEXT("Aiming"),1.-1./PryorsFps::AimMultiplier(Design,1),TEXT("#% less time"));
            Share(TEXT("Climb"),1.-PryorsFps::ClimbControl[Design],TEXT("#% less"));
            Share(TEXT("Sideways recoil"),1.-PryorsFps::LateralControl[Design],TEXT("#% less"));
            return Gains;
        }
        const auto Seconds=[Design](int32 Level){ return FString::Printf(TEXT("%.2f"),PryorsFps::ReloadSeconds(Design,Level)); };
        Change(TEXT("Magazine"),FString::FromInt(PryorsFps::Magazine(Design,1)),FString::FromInt(PryorsFps::Magazine(Design,2)),TEXT("# to @"));
        Change(TEXT("Reload"),Seconds(1),Seconds(2),TEXT("# to @ s"));
        Share(TEXT("Range"),PryorsFps::RangeMultiplier(Design,2)-1.,TEXT("#% more"));
        if (I.bLevelParts && PryorsWeaponLevels::Silenced(Design,2))
            Gains.Add({TEXT("Silenced shot"),PryorsText::Show(TEXT("heard to # m"))
                .Replace(TEXT("#"),*FString::FromInt(FMath::RoundToInt32(PryorsWeaponLevels::SilencerReach/100)))});
        return Gains;
    }

    // Height the gains add to the card, with the space above them.
    float GainsHeight(const FGains& Gains) { return Gains.IsEmpty() ? 0.f : 50.f+25.f*Gains.Num(); }

    // Place and size of the information card, with its buttons when it stays open.
    struct FTip
    {
        FArea Area;
        float S=1, Units=0;
        FArea Buttons[FView::CardCount];
    };

    FTip TipFor(const FView& V,const FLayout& L,const FItem& I,float Width,float Height)
    {
        constexpr float Row=34,Between=6,Foot=16;
        const bool Weapon=I.Ammo.Capacity>0 && Algo::AnyOf(WeaponDesigns::Designs,[&I](const auto& Design){ return I.Name==Design.Name; });
        const bool HasDetail=!I.Detail.IsEmpty() && I.Detail!=I.Name;
        FTip Tip;
        Tip.Units=Weapon ? 409.f+GainsHeight(LevelGains(I)) : 44+12+(HasDetail ? 34 : 0)+26+14;
        int32 Count=0;
        if (V.Card==I.Id) for (const auto& Name : V.CardActions) if (!Name.IsEmpty()) ++Count;
        const int32 Lines=(Count+1)/2;
        const float Total=Tip.Units+(Lines ? Lines*Row+(Lines-1)*Between+Foot : 0.f);
        const float CardWidth=Weapon ? 343.f : Study::TipW;
        const float S=Tip.S=FMath::Min3(L.S,Width/(CardWidth+12),Height/(Total+12));
        const float W=CardWidth*S,H=Total*S;
        const FArea At=L.Place(V,I);
        float X=At.X+At.W+10*S;
        if (X+W>Width-6*S) X=At.X-W-10*S;
        Tip.Area={FMath::Clamp(X,6*S,Width-W-6*S),FMath::Clamp(At.Y,6*S,Height-H-6*S),W,H};
        const float Half=(W-(32+Between)*S)*.5f;
        int32 N=0;
        for (int32 K=0;K<FView::CardCount && Count;++K)
        {
            if (V.CardActions[K].IsEmpty()) continue;
            // An odd last button takes the whole line.
            const bool Wide=N==Count-1 && N%2==0;
            Tip.Buttons[K]={Tip.Area.X+16*S+(N%2)*(Half+Between*S),Tip.Area.Y+(Tip.Units+N/2*(Row+Between))*S,
                Wide ? W-32*S : Half,Row*S};
            ++N;
        }
        return Tip;
    }

    void DrawCardButtons(const FHUDText& B,const FView& V,const FTip& Tip,const FHit& Over)
    {
        for (int32 K=0;K<FView::CardCount;++K)
        {
            const auto& A=Tip.Buttons[K];
            if (A.W<=0) continue;
            const bool Hot=Over.Zone==EZone::Card && Over.Cell==K;
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0xffffff,Hot ? .20f : .07f),3*Tip.S);
            const auto Ink=K==FView::CardDelete && Hot ? Alert : White.CopyWithNewOpacity(Hot ? 1.f : .82f);
            B.DrawLabel(V.CardActions[K],A.CX(),A.CY(),18*Tip.S,Ink,A.W-12*Tip.S,1,EFace::Name,0);
        }
    }

    // Information panel beside the object under the pointer: name, rarity, description, the figures that matter
    // and how to move it.
    void DrawTip(const FHUDText& B,const FView& V,const FLayout& L,const FHit& Over,float Width,float Height)
    {
        // As in the study, the panel fades in while rising 4 px over 0.12 s, and fades out the same way. Moving from
        // one object to the next keeps it shown.
        constexpr double Ease=.12;
        static int32 Shown=0;
        static double Changed=0;
        static bool bOn=false;
        const double Now=FPlatformTime::Seconds();
        // The hovered destination can cover the source that just refused a move.
        if (!V.Card && !V.Pulses.IsEmpty())
        {
            Shown=0;
            bOn=false;
            Changed=Now-Ease;
            return;
        }
        const int32 Want=V.Card ? V.Card : !V.Dragged && Over.Id && Visible(V,Over.Id) ? Over.Id : 0;
        if ((Want!=0)!=bOn)
        {
            const float Done=FMath::Clamp(float((Now-Changed)/Ease),0.f,1.f);
            Changed=Now-(1.f-Done)*Ease;
            bOn=Want!=0;
        }
        if (Want) Shown=Want;
        const float Step=FMath::Clamp(float((Now-Changed)/Ease),0.f,1.f);
        const float Fade=bOn ? Step : 1.f-Step;
        if (Fade<=0.f || !Shown) return;
        const auto* I=Visible(V,Shown);
        if (!I || V.Dragged) return;
        const auto F=[Fade](FLinearColor C){ return C.CopyWithNewOpacity(C.A*Fade); };

        // FieldGrid::Describe supplies the canonical, untranslated weapon name in every container.
        static_assert(WeaponDesigns::Count==UE_ARRAY_COUNT(PryorsRules::Designs));
        static_assert(WeaponDesigns::Count==UE_ARRAY_COUNT(PryorsFps::Patterns));
        int32 Model=INDEX_NONE;
        if (I->Ammo.Capacity>0)
            for (int32 N=0;N<WeaponDesigns::Count;++N)
                if (I->Name==WeaponDesigns::Designs[N].Name) { Model=N; break; }
        const bool Weapon=Model!=INDEX_NONE;
        const bool HasDetail=!I->Detail.IsEmpty() && I->Detail!=I->Name;
        const FTip Tip=TipFor(V,L,*I,Width,Height);
        const float S=Tip.S, W=Tip.Area.W, H=Tip.Area.H, Inner=W-32*S, HeadH=44*S;
        const float X=Tip.Area.X, Y=Tip.Area.Y+(V.Card ? 0.f : 4*S*(1.f-Fade));
        const FArea A{X,Y,W,H};
        ON_SCOPE_EXIT { if (V.Card==I->Id) DrawCardButtons(B,V,Tip,Over); };
        const uint32 Tone=ItemTone(*I);
        const auto C=Paint(Tone);
        if (Weapon)
        {
            // Ruled A. Keep the captions distinct from the numerical readouts.
            static constexpr const TCHAR* Descriptions[]={
                TEXT("Automatic assault rifle."),TEXT("Pistol."),TEXT("Pump-action shotgun."),
                TEXT("Precision rifle."),TEXT("Automatic assault rifle."),TEXT("Compact automatic."),
                TEXT("Shotgun."),TEXT("Compact automatic."),TEXT("Heavy pistol."),
                TEXT("Revolver."),TEXT("Drum submachine gun."),TEXT("Bullpup light machine gun."),TEXT("Light machine gun.")
            };
            static_assert(UE_ARRAY_COUNT(Descriptions)==WeaponDesigns::Count);
            B.Panel(X,Y,W,H,F(Paint(0x333435)),4*S);
            if (I->Rarity!=PryorsFieldGrid::Unranked)
                FadePanel(B,{X,Y,W,49*S},F(Blend(Tone,0x292a2b,.38f)),F(Paint(0x2c2d2e)),4*S,true);
            B.Panel(X,Y+49*S,W,S,F(C.CopyWithNewOpacity(.45f)),0);
            B.DrawLabel(I->Name,X+18*S,Y+25*S,23*S,F(C),W-132*S,0,EFace::Name,0);
            static const TCHAR* const WeaponLevels[]={TEXT("Standard"),TEXT("Enhanced"),TEXT("Masterwork")};
            B.DrawLabel(PryorsText::Show(WeaponLevels[FMath::Min<int32>(I->Level,2)]),X+W-18*S,Y+25*S,14*S,
                F(Paint(0xd4d3ce)),108*S,2,EFace::Label,0);
            B.Note(Descriptions[Model],X+18*S,Y+72*S,14*S,F(Paint(0xd4d3ce)),W-36*S);
            B.Panel(X+18*S,Y+94*S,W-36*S,267*S,F(Paint(0x242526)),4*S);
            using PryorsRules::HitZone;
            const auto& Profile=PryorsRules::Designs[Model];
            const auto& Pattern=PryorsFps::Patterns[Model];
            const double RangeScale=PryorsFps::RangeMultiplier(Model,I->Level);
            const auto Damage=[&](HitZone Zone,double Metres)
            {
                PryorsRules::DamageEvent Shot;
                for (int32 N=0;N<Pattern.Samples;++N) Shot.Add(Profile,Zone,Metres/RangeScale);
                return Shot.Total;
            };
            const auto Ink=F(Paint(0xfafafa)), Dim=F(Paint(0xc1c1c1));
            const float Left=X+30*S, Right=X+W-30*S;
            const auto Stat=[&](float Offset,const TCHAR* Caption,const FString& Value)
            {
                const float Mid=Y+Offset*S;
                B.DrawLabel(Caption,Left,Mid,15.5f*S,F(Paint(0xd9dbdc)),188*S,0,EFace::Name,0);
                B.DrawLabel(Value,Right,Mid,18*S,Ink,90*S,2,EFace::Label,0);
                B.Line(Left,Mid+15*S,Right,Mid+15*S,F(Paint(0x3a3b3b)),S);
            };
            const double Body=Damage(HitZone::Upper,0);
            Stat(111,TEXT("Body / head damage"),FString::Printf(TEXT("%d / %d"),
                Profile.Round(Body),Profile.Round(Damage(HitZone::Head,0))));
            Stat(141,TEXT("Fire rate"),FString::Printf(TEXT("%d rpm"),int32(FMath::RoundToInt(60./Pattern.Interval))));
            Stat(171,TEXT("Magazine capacity"),FString::FromInt(I->Ammo.Capacity));
            B.DrawLabel(TEXT("Body damage by distance"),Left,Y+206*S,15.5f*S,Ink,
                Pattern.Samples>1 ? 197*S : Right-Left,0,EFace::Name,0);
            if (Pattern.Samples>1)
                B.DrawLabel(TEXT("All pellets"),Right,Y+206*S,13*S,Dim,81*S,2,EFace::Name,0);

            // The grid is evenly spaced. Damage knots use their true distance.
            const float Start=Left+15*S, Span=Right-Left-30*S, Base=Y+328*S;
            const auto Grid=F(Paint(0x4d4e4f));
            for (int32 N=0;N<=10;++N)
            {
                const float GX=Start+Span*N/10.f;
                B.Line(GX,Base,GX,Base-76*S,Grid,1.5f*S);
            }
            B.Line(Start,Base,Start+Span,Base,Dim,2*S);
            B.Line(Start,Base,Start,Base-76*S,Dim,2*S);
            double Previous=0;
            float LastLabel=Start, LastX=Start, LastY=Base-70*S;
            for (int32 N=-1;N<=FMath::Max(1,Profile.PointCount);++N)
            {
                const double Metres=(N<0 ? 0. : N==0 ? Profile.Near :
                    Profile.Curve ? Profile.Curve[N-1].Metres : Profile.Far)*RangeScale;
                const double Value=Damage(HitZone::Upper,Metres);
                const float PX=Start+Span*float(Metres/(Profile.Far*RangeScale));
                const float PY=Base-70*S*float(Value/Body);
                if (Metres>Previous) B.Line(LastX,LastY,PX,PY,Ink,2*S);
                B.Line(PX,PY-4*S,PX,PY+4*S,Ink,2.5f*S);
                // Keep closely spaced knots on the line without overlapping their labels.
                if (N<0 || PX-LastLabel>=34*S || N==FMath::Max(1,Profile.PointCount))
                {
                    B.Panel(PX-11*S,PY-20*S,22*S,15*S,F(Paint(0x242526)),0);
                    B.DrawLabel(FString::FromInt(Profile.Round(Value)),PX,PY-12*S,14*S,Ink,32*S,1,EFace::Label,0);
                    B.DrawLabel(FString::Printf(TEXT("%d m"),int32(FMath::RoundToInt(Metres))),PX,Base+13*S,13*S,Dim,36*S,1,EFace::Label,0);
                    LastLabel=PX;
                }
                Previous=Metres;
                LastX=PX;
                LastY=PY;
            }
            const auto Gains=LevelGains(*I);
            if (!Gains.IsEmpty())
            {
                const float Top=Y+369*S;
                B.Panel(X+18*S,Top,W-36*S,(GainsHeight(Gains)-8)*S,F(Paint(0x242526)),4*S);
                B.DrawLabel(TEXT("Upgrades"),Left,Top+21*S,15.5f*S,Ink,Right-Left,0,EFace::Name,0);
                for (int32 N=0;N<Gains.Num();++N)
                {
                    const float Mid=Top+(46.5f+25*N)*S;
                    B.DrawLabel(Gains[N].Name,Left,Mid,15.5f*S,Dim,140*S,0,EFace::Name,0);
                    B.DrawLabel(Gains[N].Value,Right,Mid,16*S,Ink,140*S,2,EFace::Label,0);
                }
            }
            const float Foot=Y+(384+GainsHeight(Gains))*S;
            B.DrawLabel(TEXT("Magazine"),X+18*S,Foot,15.5f*S,Dim,105*S,0,EFace::Name,0);
            const bool HasPrice=I->Value>0 && !I->bCash;
            B.DrawLabel(FString::Printf(TEXT("%d / %d"),I->Ammo.Loaded,I->Ammo.Capacity),
                HasPrice ? X+130*S : X+W-18*S,Foot,16*S,Ink,82*S,HasPrice ? 0 : 2,EFace::Label,0);
            if (HasPrice)
                B.DrawLabel(TEXT("$")+Thousands(I->Estimate()),X+W-18*S,Foot,16*S,Ink,106*S,2,EFace::Label,0);
            return;
        }

        // Proposal 01: matte charcoal body, rarity-tinted header gradient, optional ~$ price.
        B.Panel(A.X,A.Y,A.W,A.H,F(Paint(0x262624,.96f)),6*S);
        FadePanel(B,{A.X,A.Y,A.W,HeadH},F(Blend(Tone,0x1e201e,.34f).CopyWithNewOpacity(.96f)),F(Paint(0x262624,.96f)),6*S);
        B.Panel(A.X,A.Y+HeadH-1,A.W,1,F(C.CopyWithNewOpacity(.24f)),0);
        Outline(B,A,F(Paint(0xffffff,.08f)),1,6*S);

        B.DrawLabel(I->Name,A.X+16*S,A.Y+HeadH*.5f,24.5f*S,F(C),Inner,0,EFace::Name,0);

        float Row=A.Y+HeadH+12*S;
        if (HasDetail)
        {
            B.Note(I->Detail,A.X+16*S,Row+10*S,14*S,F(Paint(0xe6e8ea)),Inner);
            Row+=34*S;
        }
        const float FootMid=Row+13*S;
        FString Figure;
        if (I->Ammo.Capacity>0) Figure=FString::Printf(TEXT("%s %d / %d"),*PryorsText::Show(TEXT("Mag")),I->Ammo.Loaded,I->Ammo.Capacity);
        else if (I->Armor>=0) Figure=FString::Printf(TEXT("%s %d / 100"),*PryorsText::Show(TEXT("Armor")),I->Armor);
        else Figure=FString::Printf(TEXT("%s %d × %d"),*PryorsText::Show(TEXT("Size")),int32(I->Width),int32(I->Height));
        const auto Muted=Paint(0x9da5ab);
        const int32 TotalValue=I->bCash ? 0 : I->Estimate();
        B.DrawLabel(Caps(Figure),A.X+16*S,FootMid,15*S,F(Muted),TotalValue>0 ? Inner*.52f : Inner,0,EFace::Label,40);
        if (TotalValue>0)
        {
            const FString Amount=FString::Printf(TEXT("$%s"),*Thousands(TotalValue));
            const float AmountW=Measure(Amount,18*S);
            B.DrawLabel(Amount,A.X+A.W-16*S,FootMid,18*S,F(Paint(0xf0f2f4)),0,2,EFace::Label,20);
            B.DrawLabel(Caps(TEXT("Price"))+TEXT(" ~"),A.X+A.W-16*S-AmountW-5*S,FootMid,16*S,F(Muted),0,2,EFace::Label,30);
        }
    }

    void Highlight(const FHUDText& B,const FLayout& L,const FArea& A,bool bOk)
    {
        const auto C=bOk ? Lime : Alert;
        B.Panel(A.X,A.Y,A.W,A.H,C.CopyWithNewOpacity(.2f),3*L.S);
        Outline(B,A,C.CopyWithNewOpacity(.6f),1,3*L.S);
    }

    // While dragging: the cells it would take light up (lime when it fits, orange when it does not) and the object
    // follows the pointer from the point where it was picked up.
    void DrawDrag(const FHUDText& B,const FView& V,const FLayout& L,const FHit& Over)
    {
        const auto* I=V.bFromOffer ? Find(V.External,V.Dragged) : Visible(V,V.Dragged);
        if (!I) return;
        // Every place that takes it, faintly. The colour is only for the one under the pointer.
        const auto Open=[&](const FArea& A)
        {
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0xffffff,.07f),3*L.S);
            Outline(B,A,Paint(0xffffff,.34f),1,3*L.S);
        };
        const int32 Tall=PackRows(V);
        for (int32 N=0;N<Columns*Tall;++N) if (V.PackDrop & (uint64(1)<<N)) Open(CellArea(L.PackGrid,N,L.G));
        const int32 OutsideRows=V.Mode==EMode::Fence ? Tall : V.OutsideRows();
        for (int32 N=0;N<Columns*OutsideRows;++N)
            if (V.BagDrop.IsValidIndex(N) ? bool(V.BagDrop[N]) : N<64 && (V.ExternalDrop & (uint64(1)<<N)))
                Open(CellArea(L.ExternalGrid,N,L.G));
        for (int32 N=0;N<Columns*Rows;++N) if (V.StoreDrop & (1u<<N)) Open(CellArea(L.StoreGrid,N,L.G));
        for (int32 N=0;N<=PryorsFieldGrid::PouchMount;++N) if (V.MountDrop & (1u<<N)) Open(L.Slot(N));
        for (int32 N=0;N<PryorsFieldGrid::PouchCapacity;++N) if (V.PouchDrop & (1u<<N)) Open(L.Spaces[N]);
        for (int32 N=Study::QuickFirst;N<MaxKeys;++N) if (V.KeyDrop & (1u<<N)) Open(L.Keys[N]);
        if (V.Mode==EMode::ArenaSafe && Over.Zone==EZone::External)
            Highlight(B,L,L.ExternalGrid,V.bCanDrop);
        else if (V.Mode==EMode::Fence && (V.bFromOffer || Over.Zone==EZone::External))
        {
            if (V.bCanDrop)
                Highlight(B,L,V.bFromOffer ? L.PackGrid : L.ExternalGrid,true);
        }
        else if (Over.Zone==EZone::Hotbar) Highlight(B,L,L.Keys[Over.Cell],V.bCanDrop);
        else if (Over.Zone==EZone::Equipment) Highlight(B,L,L.Slot(Over.Cell),V.bCanDrop);
        else if (Over.Zone==EZone::Pouch) Highlight(B,L,L.PouchArea(Over.Cell,*I),V.bCanDrop);
        else if (V.bCargoTab && Over.Zone==EZone::External)
            Highlight(B,L,CellArea(L.ExternalGrid,Over.Cell,L.G),V.bCanDrop);
        else if (Over.Zone==EZone::Pack || Over.Zone==EZone::External || Over.Zone==EZone::Store)
        {
            const auto& Grid=Over.Zone==EZone::Pack ? L.PackGrid : Over.Zone==EZone::Store ? L.StoreGrid : L.ExternalGrid;
            const int32 Left=Over.Cell%Columns-V.GrabOffset.X,Top=Over.Cell/Columns-V.GrabOffset.Y;
            for (int32 Y=FMath::Max(0,Top);Y<FMath::Min(Over.Zone==EZone::Pack ? Tall : Over.Zone==EZone::External ? OutsideRows : Rows,Top+I->Height);++Y)
                for (int32 X=FMath::Max(0,Left);X<FMath::Min(Columns,Left+I->Width);++X)
                    Highlight(B,L,CellArea(Grid,Y*Columns+X,L.G),V.bCanDrop);
        }
        const float Step=(Study::Cell+Study::CellGap)*L.S;
        const float W=I->Width*Step-L.G, H=I->Height*Step-L.G;
        const float X=float(V.Cursor.X)-(V.GrabOffset.X*Step+Step*.5f-2*L.S);
        const float Y=float(V.Cursor.Y)-(V.GrabOffset.Y*Step+Step*.5f-2*L.S);
        B.Panel(X+2*L.S,Y+8*L.S,W,H,Paint(0x060d18,.35f),4*L.S);
        FView Floating=V;
        Floating.Dragged=0;
        Floating.Selected=0;
        Tile(B,Floating,L,{X,Y,W,H},*I,false,false);
    }
}

void DrawPickupFeed(const PryorsHUDCanvas::FHUDText& B,const APryorsPlayerController& PC)
{
    const auto& Lines=PC.PickupLines;
    const double Time=PC.GetWorld()->GetTimeSeconds();
    int32 Last=Lines.Num()-1;
    while (Last>=0 && Lines[Last].Start>Time) --Last;
    if (Last<0 || Time-Lines[Last].Start>=3.32) return;
    const float Phase=FMath::Clamp(float((Time-Lines[Last].Start)/.2),0.f,1.f);
    const float Rise=FMath::Sin(Phase*UE_HALF_PI);
    const float Width=B.Canvas.SizeX/B.Scale,Height=B.Canvas.SizeY/B.Scale;
    const float Edge=Width*.5f+FMath::Min(Width*.31f,496.f);
    for (int32 I=Last;I>=0 && I>Last-4;--I)
    {
        const auto& Line=Lines[I];
        const int32 Age=Last-I;
        const float Tail=FMath::Clamp(float((Time-Line.Start-3.)/.32),0.f,1.f);
        const float Alpha=(1-Tail)*(Age==3 ? 1-Phase : Age==0 ? FMath::Min(1.f,Phase*1.6f) : 1.f);
        if (Alpha<=0) continue;
        const float X=Edge+(Age==0 ? 19.f*(1-Rise) : 0.f);
        const float Y=Height*.63f+38.f*(1-Age-Rise)-12.f*Tail;
        FPryorsFieldItem Item;
        Item.Kind=Line.Kind;
        Item.Count=Line.Count;
        Item.Level=Line.Level;
        const auto Card=StoredCard(Item);
        const FString Label=Card.bCash ? TEXT("+$")+Thousands(Line.Count) :
            (Line.Count==1 ? FString(TEXT("+ ")) : FString::Printf(TEXT("+%d "),Line.Count))+PryorsText::Show(Card.Name);
        const FLinearColor Ink(1,1,1,Alpha);
        const float LabelWidth=B.DrawLabel(Label,X-40,Y,21,Ink,FMath::Min(260.f,Width*.21f),2,PryorsType::EFace::Label,0,
            FLinearColor(0,0,0,.92f*Alpha),false);
        if (!Card.bCash && Card.Rarity!=PryorsFieldGrid::Unranked && LabelWidth>0.f)
        {
            const float Left=X-40-LabelWidth, RampWidth=LabelWidth*.68f;
            const auto Underline=[&](float Top,FLinearColor Colour)
            {
                FadePanel(B,{Left,Top,RampWidth,2.4f},Colour.CopyWithNewOpacity(0),Colour,0,true);
                B.Panel(Left+RampWidth,Top,LabelWidth-RampWidth,2.4f,Colour,0);
            };
            Underline(Y+13.08f,FLinearColor(0,0,0,.8f*Alpha));
            Underline(Y+12.2f,RarityColour(Card.Rarity).CopyWithNewOpacity(Alpha));
        }
        const auto Draw=[&](UTexture* Texture,float Size,float Top)
        {
            if (Texture) B.HUD.DrawTexture(Texture,(X-34)*B.Scale,Top*B.Scale,Size*B.Scale,Size*B.Scale,
                0,0,1,1,Ink,BLEND_Translucent);
        };
        Draw(Card.Cutout ? static_cast<UTexture*>(Card.Cutout) : Card.Icon,34,Y-17);
        if (Card.Cutout) Draw(LevelStrokes(Line.Level),14,Y-17);
    }
}

UTexture2D* BagSilhouette()
{
    return Ghost(MaxKeys);
}

FLinearColor RarityColour(int32 Rarity)
{
    return Rarity==PryorsFieldGrid::Unranked ? FLinearColor::White :
        Paint(Rarities[PryorsFieldGrid::SavedRank(FMath::Min(uint8(Rarity),uint8(PryorsFieldGrid::RarityCount-1)))]);
}

FHit Hit(const FView& View,float Width,float Height,FVector2D Position)
{
    if (Width<=0 || Height<=0) return {};
    const FLayout Layout(View,Width,Height);
    // The open card lies over the grids.
    if (const auto* Item=View.Card ? Visible(View,View.Card) : nullptr)
    {
        const FTip Tip=TipFor(View,Layout,*Item,Width,Height);
        for (int32 K=0;K<FView::CardCount;++K)
            if (Tip.Buttons[K].Contains(Position)) return {EZone::Card,K,0};
        if (Tip.Area.Contains(Position)) return {EZone::Card,INDEX_NONE,0};
    }
    return Layout.Locate(View,Position);
}

PryorsTide::FLayout SplitDialog(float Width,float Height)
{
    auto Modal=PryorsTide::Centered(Width,Height);
    Modal.Extra=50.f;
    return Modal;
}

PryorsTide::FButton SplitBar(float Width,float Height)
{
    const auto Modal=SplitDialog(Width,Height);
    return {Modal.X-148*Modal.Scale,Modal.Y+24*Modal.Scale,296*Modal.Scale,22*Modal.Scale};
}

void DrawCarDraw(const PryorsHUDCanvas::FHUDText& B,float Width,float Height,const FPryorsBlockShop& Shop)
{
    namespace Kits=PryorsCombatKits;
    if (Shop.DrawPrimaries.IsEmpty() || Shop.DrawSidearms.IsEmpty() || Shop.DrawCars.IsEmpty()) return;
    static const TCHAR* const LevelNames[]={TEXT("Standard"),TEXT("Enhanced"),TEXT("Masterwork")};
    static const TCHAR* const ReelTitles[]={TEXT("Primary"),TEXT("Sidearm"),TEXT("Vehicle")};
    const FView V{};
    const FLayout L(V,Width,Height);
    const float CX=Width*.5f, CY=Height*.5f;
    const bool AllLocked=Shop.DrawTime>=Shop.SpinSeconds;
    const float PanelW=742.f, PanelH=556.f;
    const float PX=CX-PanelW*.5f, PY=CY-PanelH*.5f;
    B.Panel(0,0,Width,Height,Paint(0x060d18,.68f),0);
    B.Panel(PX,PY,PanelW,PanelH,Paint(0x141414,.97f),4);
    B.DrawLabel(Caps(AllLocked ? TEXT("Your kit") : TEXT("Kit draw")),PX+20,PY+28,22,White,460,0,EFace::Title,0);
    B.DrawLabel(PryorsArena::Active(B.HUD.GetWorld()) ? TEXT("FFA") : TEXT("TESTZONE"),PX+PanelW-20,PY+28,16,Gold,190,2,EFace::Label,0);

    const float ColW=224.f, ColGap=15.f;
    const float ColStartX=CX-(ColW*3.f+ColGap*2.f)*.5f;
    const float ReelY=PY+82.f, ReelH=240.f;
    const float CardH=98.f, StepY=106.f;
    const float ReelMidY=ReelY+ReelH*.5f;

    for (int32 R=0;R<3;++R)
    {
        const float ColX=ColStartX+R*(ColW+ColGap);
        const float ColCX=ColX+ColW*.5f;
        const bool Locked=Shop.DrawTime>=Shop.ReelStopTime(R);
        const float Pos=Shop.ReelPosition(R);
        const int32 Centre=FMath::RoundToInt(Pos);
        const int32 Count=R==0 ? Shop.DrawPrimaries.Num() : R==1 ? Shop.DrawSidearms.Num() : Shop.DrawCars.Num();

        B.DrawLabel(Caps(ReelTitles[R]),ColCX,ReelY-14.f,14,Locked ? White : Pale,ColW,1,EFace::Label,0);
        B.Panel(ColX,ReelY,ColW,ReelH,Paint(0x1c1c1c),3);

        for (int32 I=Centre-1;I<=Centre+1;++I)
        {
            const float Offset=(I-Pos)*StepY;
            const float CardY=ReelMidY+Offset-CardH*.5f;
            const float Top=FMath::Max(ReelY+2.f,CardY);
            const float Bottom=FMath::Min(ReelY+ReelH-2.f,CardY+CardH);
            if (Bottom<=Top) continue;
            const int32 Idx=(I%Count+Count)%Count;
            const float Dist=FMath::Min(1.f,FMath::Abs(Offset)/StepY);
            const float Dim=Locked && I!=Centre ? .72f : .58f*Dist;
            const FArea Card{ColX+6.f,CardY,ColW-12.f,CardH};

            if (R<2)
            {
                const auto Roll=R==0 ? Shop.DrawPrimaries[Idx] : Shop.DrawSidearms[Idx];
                const auto Gun=KitCard(uint8(PryorsFieldGrid::WeaponBase+Roll.Design),1,Roll.Level);
                if (CardY>=ReelY && CardY+CardH<=ReelY+ReelH)
                    Tile(B,V,L,Card,Gun,false,false,FString(),FString::Printf(TEXT("×%d"),Kits::Reserve(Roll.Design)));
                else
                {
                    B.Panel(Card.X,Top,Card.W,Bottom-Top,Paint(0x262525,.85f),2);
                    if (Bottom-Top>22.f)
                        B.DrawLabel(WeaponDesigns::Designs[Roll.Design].Name,ColCX,(Top+Bottom)*.5f,15,Pale,Card.W-12.f,1,EFace::Label,0);
                }
                if (Dim>.01f) B.Panel(Card.X,Top,Card.W,Bottom-Top,Paint(0x141414,Dim),2);
            }
            else
            {
                const int32 Model=Shop.DrawCars[Idx];
                B.Panel(Card.X,Top,Card.W,Bottom-Top,Paint(0x242424),2);
                UTexture* Image=nullptr;
                PryorsStudio::Photo(PryorsStudio::Car(Model+1),Image);
                const float Light=1.f-Dim;
                if (Image)
                    B.HUD.DrawTexture(Image,Card.X*B.Scale,Top*B.Scale,Card.W*B.Scale,(Bottom-Top)*B.Scale,
                        0,(Top-CardY)/CardH,1,(Bottom-Top)/CardH,FLinearColor(Light,Light,Light),BLEND_Translucent);
                else if (Bottom-Top>22.f)
                    B.DrawLabel(APryorsCar::FleetName(Model),ColCX,(Top+Bottom)*.5f,16,White,Card.W-12.f,1,EFace::Label,0);
            }
        }

        // Centre slot frame and side markers.
        const FArea Focus{ColX+4.f,ReelMidY-CardH*.5f-2.f,ColW-8.f,CardH+4.f};
        Outline(B,Focus,Locked ? White : Paint(0xffffff,.45f),Locked ? 3.f : 1.5f,3.f);
        B.Panel(ColX-2.f,ReelMidY-3.f,8.f,6.f,Locked ? White : Pale,1.f);
        B.Panel(ColX+ColW-6.f,ReelMidY-3.f,8.f,6.f,Locked ? White : Pale,1.f);

        const int32 WinIdx=(Centre%Count+Count)%Count;
        const float NameY=ReelY+ReelH+20.f;
        if (R<2)
        {
            const auto Roll=R==0 ? Shop.DrawPrimaries[WinIdx] : Shop.DrawSidearms[WinIdx];
            B.DrawLabel(WeaponDesigns::Designs[Roll.Design].Name,ColCX,NameY,19,White,ColW,1,EFace::Title,0);
            B.DrawLabel(PryorsText::Show(LevelNames[FMath::Clamp<int32>(Roll.Level,0,2)]),
                ColCX,NameY+21.f,14,Locked ? White : Pale,ColW,1,EFace::Label,0);
        }
        else
        {
            const int32 Model=Shop.DrawCars[WinIdx];
            B.DrawLabel(APryorsCar::FleetName(Model),ColCX,NameY+8.f,19,White,ColW,1,EFace::Title,0);
        }
    }

    const float Footer=PY+PanelH-146.f;
    B.Panel(PX+20.f,Footer-8.f,PanelW-40.f,1.f,Paint(0xffffff,.14f),0);
    B.DrawLabel(Caps(TEXT("Included in every kit")),PX+20.f,Footer+14.f,15,Pale,660,0,EFace::Label,0);
    const float SupplyStart=CX-(110.f*6.f+6.f*5.f)*.5f;
    for (int32 I=0;I<int32(UE_ARRAY_COUNT(Kits::Supplies));++I)
    {
        const uint8 Kind=Kits::Supplies[I];
        const int32 Amount=Kits::SupplyCount(Kind);
        const auto Item=KitCard(Kind,Amount);
        const float Start=SupplyStart+116.f*I;
        Tile(B,V,L,{Start,Footer+32.f,110.f,66.f},Item,false,false,FString(),FString::FromInt(Amount));
        B.DrawLabel(PryorsText::Show(Item.Name),Start+55.f,Footer+113.f,14,White,110.f,1,EFace::Label,0);
    }
}

void DrawRoomTeams(const PryorsHUDCanvas::FHUDText& B,float Width,float Height,int32 Row,const APryorsPlayerController& PC)
{
    namespace Kits=PryorsCombatKits;
    const float X=Width*.5f+Kits::Left,Start=Height*.5f+Kits::TeamTop;
    const TCHAR* Names[]={TEXT("Team 1"),TEXT("Team 2"),TEXT("Team 3"),TEXT("Team 4"),TEXT("Solo"),TEXT("Continue")};
    static_assert(UE_ARRAY_COUNT(Names)==Kits::TeamRows && Kits::ContinueRow==PryorsAlpha::SoloChoice+1);
    B.Panel(0,0,Width,Height,Paint(0x060d18,.58f),0);
    B.Panel(X-14,Start-56,Kits::Width+28,68+Kits::TeamRows*Kits::Pitch,Paint(0x141414,.94f),4);
    B.DrawLabel(Caps(TEXT("Team")),X,Start-28,22,White,460,0,EFace::Title,0);
    B.DrawLabel(TEXT("TESTZONE"),X+Kits::Width,Start-28,16,Gold,190,2,EFace::Label,0);
    for (int32 I=0;I<Kits::TeamRows;++I)
    {
        const FArea Area{X,Start+I*Kits::Pitch,Kits::Width,Kits::Height};
        B.Panel(Area.X,Area.Y,Area.W,Area.H,Paint(Row==I ? 0x3a3a3a : 0x242424),3);
        B.DrawLabel(Caps(Names[I]),X+20,Area.CY(),20,Row==I ? White : Pale,130,0,EFace::Label,0);
        if (I!=Kits::ContinueRow)
        {
            // Room for the four players of a room in the same row. The player's own name is white, the others are pale.
            float At=X+165;
            const auto Players=PryorsAlpha::Members(PC.GetWorld(),I);
            for (const auto* Player : Players)
            {
                B.DrawLabel(Player->GetPlayerName().TrimStartAndEnd().Left(PryorsPlayerName::MaxLength),At,Area.CY(),17,
                    Player==PC.PlayerState ? White : Pale,122,0,EFace::Text,0);
                At+=129;
            }
            if (Players.IsEmpty() && I!=PryorsAlpha::SoloChoice) B.DrawLabel(TEXT("Empty"),At,Area.CY(),17,Pale,122,0,EFace::Text,0);
        }
        if (Row==I) Outline(B,Area,Gold,2,3);
    }
}

void DrawCombatKits(const PryorsHUDCanvas::FHUDText& B,float Width,float Height,int32 Row)
{
    namespace Kits=PryorsCombatKits;
    const FView V{};
    const FLayout L(V,Width,Height);
    const float X=Width*.5f+Kits::Left,Y=Height*.5f+Kits::Top;
    B.Panel(0,0,Width,Height,Paint(0x060d18,.58f),0);
    B.Panel(X-14,Y-56,Kits::Width+28,Kits::PanelHeight,Paint(0x141414,.94f),4);
    B.DrawLabel(Caps(TEXT("Combat kits")),X,Y-28,22,White,460,0,EFace::Title,0);
    B.DrawLabel(PryorsArena::Active(B.HUD.GetWorld()) ? TEXT("FFA") : TEXT("TESTZONE"),X+Kits::Width,Y-28,16,Gold,190,2,EFace::Label,0);
    for (int32 I=0;I<Kits::Count;++I)
    {
        const auto Pair=Kits::Choices[I];
        const float Top=Y+I*Kits::Pitch;
        const FArea Area{X,Top,Kits::Width,Kits::Height};
        const bool Active=Row==I;
        B.Panel(X,Top,Area.W,Area.H,Paint(Active ? 0x3a3a3a : 0x242424),3);
        for (int32 Slot=0;Slot<2;++Slot)
        {
            const int32 Design=Slot ? Pair.Sidearm : Pair.Primary;
            const float Start=X+8+Slot*340;
            const auto Gun=KitCard(uint8(PryorsFieldGrid::WeaponBase+Design),1);
            Tile(B,V,L,{Start,Top+4,164,52},Gun,false,false);
            B.DrawLabel(WeaponDesigns::Designs[Design].Name,Start+176,Area.CY(),18,White,105,0,EFace::Label,0);
            B.DrawLabel(FString::Printf(TEXT("×%d"),Kits::Reserve(Design)),Start+326,Area.CY(),16,Pale,44,2,EFace::Label,0);
        }
        if (Active) Outline(B,Area,Gold,2,3);
    }
    const float Footer=Y+Kits::ListHeight;
    B.DrawLabel(Caps(TEXT("Included in every kit")),X,Footer+20,16,Pale,660,0,EFace::Label,0);
    for (int32 I=0;I<int32(UE_ARRAY_COUNT(Kits::Supplies));++I)
    {
        const uint8 Kind=Kits::Supplies[I];
        const int32 Amount=Kits::SupplyCount(Kind);
        const auto Item=KitCard(Kind,Amount);
        const float Start=X+116*I;
        Tile(B,V,L,{Start,Footer+38,110,66},Item,false,false,FString(),FString::FromInt(Amount));
        B.DrawLabel(PryorsText::Show(Item.Name),Start+55,Footer+119,14,White,110,1,EFace::Label,0);
    }
}

void Draw(const PryorsHUDCanvas::FHUDText& Board,const FView& View,float Width,float Height)
{
    if (Width<=0 || Height<=0) return;
    const FLayout Layout(View,Width,Height);
    const FHit Over=Hit(View,Width,Height,View.Cursor);
    static PryorsTide::FEntrance Entrance;
    const float Entry=Entrance.Update(View.PendingDelete ? View.PendingDelete : View.Split);
    if (View.Mode==EMode::Closed) DrawClosedBar(Board,View,Layout);
    else
    {
        Backdrop(Board,Width,Height);
        if (View.Mode==EMode::ArenaSafe) DrawArenaSafe(Board,View,Layout,Over);
        else
        {
            if (View.Mode==EMode::Home) DrawGrid(Board,View,Layout,EZone::Store,Over);
            else DrawEquipment(Board,View,Layout,Over);
            DrawGrid(Board,View,Layout,EZone::Pack,Over);
            if (View.Mode!=EMode::Player && View.PackAction.IsEmpty()) DrawGrid(Board,View,Layout,EZone::External,Over);
        }
        if (View.PendingDelete || View.Split)
        {
            const bool bSplit=!View.PendingDelete;
            const auto* Item=Visible(View,bSplit ? View.Split : View.PendingDelete);
            if (!Item) return;
            auto Modal=bSplit ? SplitDialog(Width,Height) : PryorsTide::Centered(Width,Height);
            Modal.Entry=Entry;
            const float X=Modal.X,Y=Modal.Y,S=Modal.Scale;
            const auto Box=[&](float Left,float Top,float W,float H,FLinearColor Color,float Radius)
            {
                Board.Panel(Left,Top,W,H,Color,Radius);
            };
            const auto Text=[&](float Center,float Middle,float Size,const FString& Label,FLinearColor Color,bool bTitle)
            {
                // The key and the object with its count keep the condensed letter.
                const bool bName=bTitle || (Size>15*S && Size<20*S);
                Board.DrawLabel(bName ? Label : PryorsType::Upper(Caps(Label)),Center,Middle,bTitle ? Size : bName ? Size*1.13f : Size,Color,
                    (bTitle ? 820.f : Size<20*S ? 86.f : 302.f)*S,1,bName ? EFace::Name : EFace::Label,0);
            };
            Board.Panel(0,0,Width,Height,PryorsTide::Dim,0);
            const FArea IconRoom{X-30*S,Y-94*S+17*S*(1-Entry),60*S,60*S};
            if (Item->Cutout) FitWeapon(Board,Item->Cutout,IconRoom,FLinearColor::White.CopyWithNewOpacity(Entry));
            else Art(Board,*Item,IconRoom,false);
            if (bSplit)
            {
                const auto Amount=[&](int32 Units){ return Item->bCash ? TEXT("$")+Thousands(Units) : FString::FromInt(Units); };
                PryorsTide::Heading(Modal,TEXT("Split stack"),Caps(Item->Name),false,Box,Text);
                const auto Bar=SplitBar(Width,Height);
                const float Mid=Bar.Y+Bar.H*.5f;
                const float Share=View.SplitTotal>2 ? float(View.SplitCount-1)/(View.SplitTotal-2) : .5f;
                const auto Tone=PryorsInk::Bone;
                Board.Panel(Bar.X,Mid-2*S,Bar.W,4*S,White.CopyWithNewOpacity(.22f*Entry),2*S);
                Board.Panel(Bar.X,Mid-2*S,Bar.W*Share,4*S,Tone.CopyWithNewOpacity(Entry),2*S);
                Board.Panel(Bar.X+Bar.W*Share-3*S,Mid-9*S,6*S,18*S,White.CopyWithNewOpacity(Entry),2*S);
                const float Line=Mid+22*S;
                const auto Side=[&](const TCHAR* Name,int32 Units,float X0,int32 Align,FLinearColor Ink)
                {
                    Board.DrawLabel(PryorsText::Show(Name)+TEXT(" ")+Amount(Units),X0,Line,17*S,Ink.CopyWithNewOpacity(Entry),
                        Bar.W*.48f,Align,EFace::Label,0);
                };
                Side(TEXT("Keep##units"),View.SplitTotal-View.SplitCount,Bar.X,0,White.CopyWithNewOpacity(.75f));
                Side(TEXT("Move##units"),View.SplitCount,Bar.X+Bar.W,2,White);
                PryorsTide::Action(Modal,TEXT("E  Split"),true,Modal.Button(true).Contains(View.Cursor),Box,Text);
                PryorsTide::Action(Modal,TEXT("Esc  Cancel"),false,Modal.Button(false).Contains(View.Cursor),Box,Text);
                return;
            }
            PryorsTide::Heading(Modal,TEXT("Permanently delete this item?"),
                Caps(Item->Name)+FString::Printf(TEXT(" × %d"),Item->Count),true,Box,Text);
            PryorsTide::Action(Modal,TEXT("E  Delete"),true,Modal.Button(true).Contains(View.Cursor),Box,Text);
            PryorsTide::Action(Modal,TEXT("Esc  Cancel"),false,Modal.Button(false).Contains(View.Cursor),Box,Text);
            return;
        }
        DrawTip(Board,View,Layout,Over,Width,Height);
        if (View.Dragged) DrawDrag(Board,View,Layout,Over);
    }
}

void DrawSeats(const PryorsHUDCanvas::FHUDText& B,const TArray<FSeat>& Seats,float X,float Y)
{
    // Pictures by seat: /Game/Pryors/Art/HUD/Seats, rendered by Assets/Interface/HUD/Seats/model_seats.py.
    static const TCHAR* const Names[]={TEXT("Wheel"),TEXT("Front"),TEXT("Back")};
    static TWeakObjectPtr<UTexture2D> Pictures[UE_ARRAY_COUNT(Names)];
    const float S=Study::Zoom, High=PryorsSeats::Height(Seats.Num());
    FLayout L{FView(),1600,900};
    L.S=S;
    L.FootY=Y+High-PryorsSeats::Foot;
    const FArea Panel{X,Y,PryorsSeats::Width,High};
    const float Left=X+PryorsSeats::Pad, Right=X+Panel.W-PryorsSeats::Pad;
    Veil(B,L,Panel);

    int32 Taken=0;
    for (const auto& Seat:Seats) Taken+=!Seat.bFree;
    const float HeadY=Y+PryorsSeats::Head*.5f;
    B.DrawLabel(TEXT("Change seat"),Left,HeadY,23*S,White,Panel.W*.7f,0,EFace::Name,0,Paint(0x060d18,.5f));
    B.DrawLabel(FString::Printf(TEXT("%d / %d"),Taken,Seats.Num()),Right,HeadY,19*S,Pale,0,2,EFace::Label,60);

    const int32 Under=PryorsSeats::Pointed(Seats.Num());
    const auto Shadow=Paint(0x060d18,.9f);
    for (int32 N=0;N<Seats.Num() && N<int32(UE_ARRAY_COUNT(Names));++N)
    {
        const auto& Seat=Seats[N];
        const FBox2D Box=PryorsSeats::Tile(N);
        const FArea A{X+float(Box.Min.X),Y+float(Box.Min.Y),float(Box.GetSize().X),float(Box.GetSize().Y)};
        const bool bOpen=Seat.bFree || Seat.bMine, bHover=Seat.bFree && Under==N;
        const auto C=Seat.bMine ? Gold : Lime;
        if (bOpen)
        {
            // As an inventory tile: the colour rises from the bottom edge.
            B.Panel(A.X,A.Y,A.W,A.H,C.CopyWithNewOpacity(.16f),3*S);
            FadePanel(B,{A.X,A.Y+A.H*.28f,A.W,A.H*.72f},C.CopyWithNewOpacity(0),C.CopyWithNewOpacity(.42f),3*S);
            Outline(B,A,C.CopyWithNewOpacity(.34f),1,3*S);
            B.Panel(A.X+1.5f*S,A.Y+A.H-2*S,A.W-3*S,2*S,C,S);
        }
        else EmptyCell(B,L,A,false);
        if (bHover)
        {
            B.Panel(A.X,A.Y,A.W,A.H,Paint(0xffffff,.07f),3*S);
            Outline(B,A,Gold,2*S,3*S);
        }

        if (!Pictures[N].IsValid())
        {
            const FString Asset=FString::Printf(TEXT("T_Seat_%s"),Names[N]);
            Pictures[N]=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/HUD/Seats/%s.%s"),*Asset,*Asset),
                nullptr,LOAD_NoWarn|LOAD_Quiet);
        }
        Fit(B,Pictures[N].Get(),{A.X+8*S,A.Y+A.H*.17f,A.W-16*S,A.H*.64f},FLinearColor(1,1,1,bOpen ? 1.f : .32f));

        const FArea Badge{A.X+5*S,A.Y+5*S,FMath::Max(19.f,8.f+Measure(Seat.Key,15))*S,19*S};
        B.Panel(Badge.X,Badge.Y,Badge.W,Badge.H,Paint(0x060d18,.69f),3*S);
        B.Label(Seat.Key,Badge.CX(),Badge.CY(),15*S,bOpen ? White : Pale,Badge.W,true);
        B.DrawLabel(Caps(Seat.Place),A.X+A.W-7*S,Badge.CY(),14*S,bOpen ? White : Pale,A.W-Badge.W-18*S,2,EFace::Label,60,Shadow);
        B.DrawLabel(bOpen ? Caps(Seat.Rider) : Seat.Rider,A.CX(),A.Y+A.H-12*S,16*S,bOpen ? C : White,A.W-12*S,1,EFace::Label,40,Shadow);
    }

    KeyCap(B,L,Left,PryorsKeys::Name(EPryorsAction::Swap),TEXT("Close"),false);
    const FString Pick=TEXT("Choose");
    KeyCap(B,L,Right-(26+9)*S-CaptionWidth(Pick,S)-4*S,TEXT("1×"),Pick,Under!=INDEX_NONE && Seats.IsValidIndex(Under) && Seats[Under].bFree);

    const FVector2D Cursor=PryorsSeats::Pointer();
    B.Shape(X+float(Cursor.X),Y+float(Cursor.Y),5.5f,false,Night);
    B.Shape(X+float(Cursor.X),Y+float(Cursor.Y),4,false,White);
}

UTexture2D* WeaponCard(int32 Design,uint8 Rarity)
{
    if (Design<0 || Design>=WeaponDesigns::Count) return nullptr;
    Rarity=PryorsFieldGrid::ClampRarity(Design,Rarity);
    static TMap<int32,TWeakObjectPtr<UTexture2D>> Cards;
    auto& Entry=Cards.FindOrAdd((Design<<8)|Rarity);
    if (!Entry.IsValid())
    {
        const FString Asset=FString::Printf(TEXT("T_Weapon_%s_%d"),WeaponDesigns::Designs[Design].Id,int32(Rarity));
        Entry=LoadObject<UTexture2D>(nullptr,
            *FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/Weapons/V3Adaptive/%s.%s"),*Asset,*Asset),nullptr,LOAD_NoWarn|LOAD_Quiet);
    }
    return Entry.Get();
}

UTexture2D* PouchPicture(int32 CardRarity)
{
    static TMap<int32,TWeakObjectPtr<UTexture2D>> Pictures;
    auto& Entry=Pictures.FindOrAdd(CardRarity);
    if (!Entry.IsValid())
    {
        const FString Asset=CardRarity==INDEX_NONE ? FString(TEXT("T_Pouch")) : FString::Printf(TEXT("T_Pouch_%d"),CardRarity);
        Entry=LoadObject<UTexture2D>(nullptr,
            *FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/Pouch/%s.%s"),*Asset,*Asset),
            nullptr,LOAD_NoWarn|LOAD_Quiet);
    }
    return Entry.Get();
}

UTexture2D* CashPicture(int32 Count)
{
    static const TCHAR* const Names[]={TEXT("5k"),TEXT("10k"),TEXT("25k")};
    static TWeakObjectPtr<UTexture2D> Pictures[UE_ARRAY_COUNT(Names)];
    const int32 Tier=PryorsFieldGrid::CashTier(Count);
    auto& Entry=Pictures[Tier];
    if (!Entry.IsValid())
    {
        const FString Asset=FString::Printf(TEXT("T_Cash_%s"),Names[Tier]);
        Entry=LoadObject<UTexture2D>(nullptr,
            *FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/Cash/%s.%s"),*Asset,*Asset),
            nullptr,LOAD_NoWarn|LOAD_Quiet);
    }
    return Entry.Get();
}

FString GrenadePicturePath(int32 Kind,bool bCard)
{
    const TCHAR* Name=nullptr;
    switch (Kind)
    {
        case Caldera::Mist: Name=TEXT("Mist"); break;
        case Caldera::Shock: Name=TEXT("Tremor"); break;
        case Caldera::Light: Name=TEXT("Glare"); break;
        case Caldera::Gas: Name=TEXT("Kelp"); break;
        default: return {};
    }
    const FString Asset=FString::Printf(TEXT("T_Grenade_%s%s"),Name,bCard ? TEXT("_Card") : TEXT(""));
    return FString::Printf(TEXT("/Game/Pryors/Caldera/Icons2D/%s.%s"),*Asset,*Asset);
}

UTexture2D* GrenadePicture(int32 Kind)
{
    if (!Caldera::IsActive(Kind)) return nullptr;
    static TWeakObjectPtr<UTexture2D> Pictures[Caldera::Count];
    auto& Entry=Pictures[Kind];
    if (!Entry.IsValid())
        Entry=LoadObject<UTexture2D>(nullptr,*GrenadePicturePath(Kind,false),nullptr,LOAD_NoWarn|LOAD_Quiet);
    return Entry.Get();
}

UTexture2D* AmmoPicture(int32 Ammo,bool bCard)
{
    static const TCHAR* const Names[]={TEXT("Pistol"),TEXT("SMG"),TEXT("Rifle"),TEXT("Sniper"),TEXT("Shotgun")};
    static_assert(UE_ARRAY_COUNT(Names)==PryorsFieldGrid::AmmoCount);
    static TWeakObjectPtr<UTexture2D> Pictures[UE_ARRAY_COUNT(Names)][2];
    if (Ammo<0 || Ammo>=PryorsFieldGrid::AmmoCount) return nullptr;
    auto& Entry=Pictures[Ammo][bCard];
    if (!Entry.IsValid())
    {
        const FString Asset=FString::Printf(TEXT("T_Ammo_%s%s"),Names[Ammo],bCard ? TEXT("_Card") : TEXT(""));
        Entry=LoadObject<UTexture2D>(nullptr,
            *FString::Printf(TEXT("/Game/Pryors/Equipment/Ammo/Icons2D/%s.%s"),*Asset,*Asset),
            nullptr,LOAD_NoWarn|LOAD_Quiet);
    }
    return Entry.Get();
}

UTexture2D* HotbarCutout(int32 Design,int32 Level)
{
    if (Design<0 || Design>=WeaponDesigns::Count) return nullptr;
    static TMap<int32,TWeakObjectPtr<UTexture2D>> Cutouts;
    Level=PryorsWeaponLevels::Has(Design) && Level>=0 ? FMath::Min(Level,PryorsWeaponLevels::Count-1) : INDEX_NONE;
    auto& Entry=Cutouts.FindOrAdd(Design*(PryorsWeaponLevels::Count+1)+Level+1);
    if (!Entry.IsValid())
    {
        if (Level==INDEX_NONE && WeaponDesigns::IsTrial(Design))
        {
            // Keep the transparent cutout on the hotbar. Ranked cards already include a backdrop.
            const FString Trial=FString::Printf(TEXT("T_Weapon_%s_Trial"),WeaponDesigns::Designs[Design].Id);
            Entry=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/Weapons/V3Adaptive/%s.%s"),*Trial,*Trial));
            return Entry.Get();
        }
        FString Asset=FString::Printf(TEXT("T_Hotbar_%s"),WeaponDesigns::Designs[Design].Id);
        if (Level!=INDEX_NONE) Asset+=FString::Printf(TEXT("_L%d"),Level);
        Entry=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/HUD/Hotbar/V3Adaptive/%s.%s"),*Asset,*Asset),
            nullptr,LOAD_NoWarn|LOAD_Quiet);
        // A level without its own picture shows the one of the weapon.
        if (Level!=INDEX_NONE && !Entry.IsValid())
        {
            UTexture2D* Common=HotbarCutout(Design);
            Cutouts.Add(Design*(PryorsWeaponLevels::Count+1)+Level+1,Common);
            return Common;
        }
    }
    return Entry.Get();
}
}
