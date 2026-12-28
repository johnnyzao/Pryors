#include "PryorsMenuScene.h"
#include "Camera/CameraActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Texture.h"
#include "Materials/MaterialInstanceDynamic.h"

// The folder of the POLICE FILE page on its bench by the right wall: the shot, the cover, the sheets and what is printed on them.
// The ransom has two benches of its own, approved on 2026-12-24: whoever has the file writes a note, and its owner finds it.
// The page itself is PryorsPoliceFile. Tests/file_page.py compares these measures with
// Assets/Interface/Menu/Basement/File/pose.json. Meshes: X right, Y towards the reader.
namespace MenuFile
{
    using namespace PryorsPoliceFile;

    // Same place as MenuScene::Origin.
    const FVector Base(0,60000,0);
    // Middle of the fold on the bench. The reader looks along +Y and the folder lies a little turned.
    const FVector Folder(-60,410,78.05);
    constexpr double Lean=2.5;
    const FVector Hinge(0,0,.98),Sheet(13.3,0,.94); // from the fold
    constexpr double SheetTurn=.35,Shut=180*.996;
    // The picture approved on 2026-12-22.
    const FVector Eye(-60,348,157),Aim(-59.7,412.2,78.5);
    constexpr double Angle=39.5;
    const FVector Press(-115,410,78.24),Reader(-115,387,156);
    // In the order of EFilePiece.
    const TCHAR* const Tags[]={TEXT("FileCover"),TEXT("FileLeft"),TEXT("FilePhoto"),TEXT("FileClips"),TEXT("FileStamp"),TEXT("FileRight"),TEXT("FileUnder"),
        TEXT("FileBack"),TEXT("FileLighter"),TEXT("FileNote"),TEXT("FileNews"),TEXT("FileScissors"),TEXT("FileInstant"),TEXT("FileInstantName")};
    enum EFilePiece : int32 { PieceCover,PieceLeft,PiecePhoto,PieceClips,PieceStamp,PieceRight,PieceUnder,
        PieceBack,PieceLighter,PieceNote,PieceNews,PieceScissors,PieceInstant,PieceInstantName,FilePieceCount };
    static_assert(UE_ARRAY_COUNT(Tags)==FilePieceCount);
    // The piece that shows each picture, in the order of EPicture.
    constexpr int32 Shows[]={PieceLeft,PieceRight,PieceUnder,PieceStamp,PiecePhoto,PieceNote,PieceInstantName};
    // The instant photograph shows the same folder, with the same print.
    constexpr int32 Inks=PictureCount+1;
    static_assert(UE_ARRAY_COUNT(Shows)==Inks);

    double Soft(double T) { return FMath::SmoothStep(0.,1.,T); }
    FTransform Bench() { return FTransform(FRotator(0,180+Lean,0),Base+Folder); }
    // The poses of the ransom come from the approved scenes, along the bench itself: X right, Y towards the reader.
    FTransform On(double X,double Y,double Z,double Turn,double Size=1)
    {
        return FTransform(FRotator(0,Turn,0),FVector(X,Y,Z),FVector(Size))*FTransform(FRotator(0,180,0),Base+Folder);
    }
    constexpr double Gone=72;   // towards the reader, out of the picture
}

void APryorsMenuScene::FindFile(AActor& Item,UStaticMeshComponent& Part)
{
    using namespace MenuFile;
    FilePart.SetNum(FilePieceCount);
    FileInk.SetNum(Inks);
    for (int32 I=0;I<FilePieceCount;++I)
        if (Item.ActorHasTag(MenuFile::Tags[I]))
        {
            FilePart[I]=&Part;
            if (I==PieceRight && !NewspaperInk)
            {
                // A second copy of the loose sheet on the free end of this bench.
                auto* Paper=NewObject<UStaticMeshComponent>(&Item);
                Paper->SetMobility(EComponentMobility::Movable);
                Paper->SetStaticMesh(Part.GetStaticMesh());
                Paper->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Paper->SetWorldTransform(FTransform(FRotator(0,180,0),Base+Press,FVector(37./23.2,25.3/31.15,1)));
                Paper->RegisterComponent();
                NewspaperInk=Paper->CreateDynamicMaterialInstance(0);
                FoldedPrint=LoadObject<UTexture>(nullptr,TEXT("/Game/Pryors/Art/Menu/Basement/T_FileNews.T_FileNews"));
                if (NewspaperInk && FoldedPrint) NewspaperInk->SetTextureParameterValue(TEXT("Page"),FoldedPrint);
            }
            for (int32 P=0;P<Inks;++P) if (Shows[P]==I) FileInk[P]=Part.CreateDynamicMaterialInstance(0);
        }
}

void APryorsMenuScene::FilePapers(const PryorsPoliceFile::FDossier& Page)
{
    for (int32 P=0;P<PryorsPoliceFile::PictureCount;++P)
        FilePaper[P]=Page.View.bNewspaper ? nullptr : Page.Paper(PryorsPoliceFile::EPicture(P));
    UTexture* Edition=Page.View.bNewspaper ? Page.Paper(PryorsPoliceFile::Right) : FoldedPrint.Get();
    if (NewspaperInk && Edition!=NewspaperShown.Get())
    {
        NewspaperInk->SetTextureParameterValue(TEXT("Page"),Edition);
        NewspaperShown=Edition;
    }
}

// The camera passes the character on the right and turns to the bench.
void APryorsMenuScene::FilmFile(FVector& Eye,FVector& Target,double& Angle,double Way) const
{
    if (Way<=0) return;
    const double Stay=1-Way;
    Eye=Eye*(Stay*Stay*Stay)+FVector(-330,70,124)*(3*Stay*Stay*Way)+FVector(-110,235,178)*(3*Stay*Way*Way)+(Dossier.bNewspaper ? MenuFile::Reader : MenuFile::Eye)*(Way*Way*Way);
    Target=FMath::Lerp(Target,Dossier.bNewspaper ? MenuFile::Press : MenuFile::Aim,FMath::SmoothStep(0.,1.,Way*1.12));
    Angle=FMath::Lerp(Angle,Dossier.bNewspaper ? 35.8 : MenuFile::Angle,Way);
}

void APryorsMenuScene::FocusFile(const FVector& Eye,FPostProcessSettings& Picture,double Way) const
{
    if (Way<=0) return;
    Picture.DepthOfFieldFocalDistance=FMath::Lerp(double(Picture.DepthOfFieldFocalDistance),FVector::Dist(Eye,Dossier.bNewspaper ? MenuFile::Press : MenuFile::Aim),FMath::Min(1.,Way*1.5));
    Picture.DepthOfFieldFstop=Picture.DepthOfFieldFstop*FMath::Pow(7.,Way);
}

// Cover, sheets and their pictures, always in the same frame. Nothing is touched while the camera is with the character.
void APryorsMenuScene::MoveFile()
{
    using namespace MenuFile;
    const bool bRests=Dossier.Fly<=0;
    if (bRests && bFileRests) return;
    // Tick can run before the basement has supplied the folder and its materials.
    if (FilePart.Num()!=FilePieceCount || FileInk.Num()!=Inks) return;
    bFileRests=bRests;
    const auto Show=[&](int32 Piece,bool bShow) { if (auto* Part=FilePart[Piece].Get();Part && Part->IsVisible()!=bShow) Part->SetVisibility(bShow); };
    const bool bAsk=Dossier.Bench==EBench::Ask,bPay=Dossier.Bench==EBench::Pay;
    // The folder of the reading page is the one of 2026-12-22. It comes and goes over the near edge.
    const double Far=Gone*FMath::Pow(1-double(Dossier.Here),3.),Props=Gone*FMath::Pow(1-double(Dossier.Props),3.);
    const double High=bPay ? .75*Soft(Dossier.Props) : 0;
    const FTransform Table=bAsk ? On(-29.2,-1.5+Far,0,-3) : On(3*Far/Gone,Far,High+2*Far/Gone,Lean);
    const auto Put=[&](int32 Piece,const FTransform& Place) { if (auto* Part=FilePart[Piece].Get()) Part->SetWorldTransform(Place*Table); };
    const FTransform Cover(FQuat(FVector::YAxisVector,FMath::DegreesToRadians(Shut*(1-Soft(Dossier.Open)))),Hinge);
    const bool bFolder=Dossier.Here>0;
    for (const int32 Piece : {PieceCover,PieceLeft,PiecePhoto,PieceClips,PieceStamp}) { Put(Piece,Cover); Show(Piece,bFolder); }
    Put(PieceBack,FTransform::Identity);
    Show(PieceBack,bFolder);
    Show(PieceRight,bFolder);
    const auto Lay=[&](int32 Piece,bool bShow,const FTransform& Place) { Show(Piece,bShow); if (auto* Part=FilePart[Piece].Get();Part && bShow) Part->SetWorldTransform(Place); };
    Lay(PieceLighter,Dossier.Light>0,On(0,Gone*FMath::Pow(1-double(Dossier.Light),3.),0,Lean));
    const bool bProps=Dossier.Props>0;
    const double Sent=Soft(Dossier.Sent),Up=.62+3*FMath::Sin(UE_HALF_PI*FMath::Min(1.,1.4*Dossier.Sent));
    Lay(PieceNote,bProps && (bPay || (bAsk && Dossier.Sent<1)),bAsk ? On(9.2+3*Sent,.2+62*Sent+Props,Up,3+8*Sent) : On(-11.8,.8+Props,.12,-3));
    Lay(PieceNews,bProps && bAsk,On(23.5,-4+Props,.12,9));
    Lay(PieceScissors,bProps && bAsk,On(23.8,8+Props,.45,-38));
    const FTransform Instant=On(9.8,-.6+Props,.08,7,1.4);
    Lay(PieceInstant,bProps && bPay,Instant);
    Lay(PieceInstantName,bProps && bPay,Instant);
    // The near edge curls up and the sheet comes towards the reader, out of the picture.
    const double K=Dossier.Turn,Lift=Soft(K/.3),Pull=FMath::Pow(FMath::Max(0.,(K-.1)/.9),1.8);
    Put(PieceRight,FTransform(FRotator(0,SheetTurn-7*Pull,0),MenuFile::Sheet+FVector(2*Pull,66*Pull,Lift+5*Pull)));
    Put(PieceUnder,FTransform(FRotator(0,SheetTurn,0),MenuFile::Sheet-FVector(0,0,.07*(1-Soft(K)))));
    Show(PieceUnder,bFolder && K>0);
    if (FileInk[Right]) FileInk[Right]->SetScalarParameterValue(TEXT("Lift"),Lift);
    for (int32 P=0;P<Inks;++P)
    {
        UTexture* Now=FilePaper[P<PictureCount ? P : int32(Stamp)].Get();
        if (!FileInk[P] || FileShown[P]==Now) continue;
        FileShown[P]=Now;
        if (Now) FileInk[P]->SetTextureParameterValue(TEXT("Page"),Now);
        else FileInk[P]->ClearParameterValues();
    }
}

bool APryorsMenuScene::FileEdge(FVector2D& At) const
{
    using namespace MenuFile;
    return Project(Bench().TransformPosition(FVector(MenuFile::Sheet.X,17.1,0))-Base,At);
}
