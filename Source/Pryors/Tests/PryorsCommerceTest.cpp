#include "../Commerce/PryorsLocalCommerce.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "../Commerce/PryorsPryorsBundle.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

using namespace PryorsSC;

namespace PryorsSC
{
    class FBundleFixture
    {
    public:
        static void Set(FCommerce& Wallet, bool bTester, bool bAvailable)
        {
            Wallet.bVerifiedAlphaTester = bTester;
            Wallet.bBundleAvailable = bAvailable;
        }

        static bool LegacyRoundTrip(FCommerce& Wallet, int32 Version)
        {
            TArray<uint8> Bytes;
            FMemoryWriter Writer(Bytes);
            FCommerce::Serialize(Writer, Wallet.State, Version);
            FMemoryReader Reader(Bytes);
            FCommerce::FState Restored;
            FCommerce::Serialize(Reader, Restored, Version);
            return !Reader.IsError() && Reader.AtEnd() && Restored.Owned == Wallet.State.Owned &&
                Restored.Level == Wallet.State.Level && Restored.NextId == Wallet.State.NextId &&
                Restored.Purchases[0].BoughtAtTicks == Wallet.State.Purchases[0].BoughtAtTicks &&
                Restored.Purchases[PryorsBundleId].BoughtAtTicks == 0;
        }
    };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsBundleTest, "Pryors.Commerce.PryorsBundle",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter)

bool FPryorsBundleTest::RunTest(const FString& Parameters)
{
    const int32 Id = PryorsBundleId;
    constexpr int32 Car = APryorsCar::TartanVariant;
    TestEqual(TEXT("Starter uses ordinary paint"), APryorsCar::StarterSkin, 0);
    TestEqual(TEXT("Stable Mulligan skin name"), FString(APryorsCar::Skins()[1].Name), FString(TEXT("PRYORS")));
    TestEqual(TEXT("Price in Pry"), Products()[Id].PriceSC, 2000);
    const int32 Sturm=APryorsCar::Skins().IndexOfByPredicate([](const auto& Entry) { return FString(Entry.Asset)==TEXT("pryorssturm"); });
    TestTrue(TEXT("Sturm appended to car finishes"), Sturm>2);
    FCommerce Legacy;
    Legacy.SetBalance(3000);
    Legacy.Buy(0);
    Legacy.AdvancePass();
    for (int32 Version : {1, 2}) TestTrue(TEXT("Previous purchase layout"), FBundleFixture::LegacyRoundTrip(Legacy, Version));
    const FString Root = FPaths::Combine(FPaths::ProjectDir(), TEXT("output"), TEXT("bundle-") + FGuid::NewGuid().ToString(EGuidFormats::Digits));
    const FString Path = FPaths::Combine(Root, TEXT("Wallet"));
    {
        FCommerce Wallet(Path);
        Wallet.SetBalance(2500);
        TestTrue(TEXT("Unknown account rejected"), Wallet.Buy(Id) == EResult::Ineligible);
        FBundleFixture::Set(Wallet, false, true);
        TestTrue(TEXT("Non-tester rejected"), Wallet.Buy(Id) == EResult::Ineligible);
        FBundleFixture::Set(Wallet, true, false);
        TestTrue(TEXT("Unpublished bundle rejected"), Wallet.Buy(Id) == EResult::Ineligible);
        TestTrue(TEXT("No admin grant"), Wallet.Unlock(Id) == EResult::Ineligible);
        Wallet.UnlockAll();
        TestFalse(TEXT("Unlock all excludes the bundle"), Wallet.Owns(Id));
        TestEqual(TEXT("Saved preference grants nothing"), WearableSkin(1, Car, true, &Wallet), 0);
        TestEqual(TEXT("Redhorn remains available"), WearableSkin(2, APryorsCar::LamboVariant, true, &Wallet), 2);
        FBundleFixture::Set(Wallet, true, true);
        TestTrue(TEXT("No gifts"), Wallet.Gift(Id) == EResult::Ineligible);
        Wallet.SetNextPayment(EResult::Pending);
        TestTrue(TEXT("Pending purchase"), Wallet.Buy(Id) == EResult::Pending);
        FBundleFixture::Set(Wallet, false, true);
        TestTrue(TEXT("Recheck eligibility on confirmation"), Wallet.ResolvePending(true) == EResult::Ineligible);
        TestEqual(TEXT("No charge on refusal"), Wallet.Balance(), 2500);
        FBundleFixture::Set(Wallet, true, true);
        TestEqual(TEXT("Unowned Sturm denied"), WearableSkin(Sturm, APryorsCar::LamboVariant, true, &Wallet), 0);
        TestTrue(TEXT("Tester buys once"), Wallet.Buy(Id) == EResult::Ok);
        TestEqual(TEXT("Both car finishes unlocked"), WearableSkin(Sturm, APryorsCar::LamboVariant, true, &Wallet), Sturm);
        TestTrue(TEXT("No duplicates"), Wallet.Buy(Id) == EResult::Owned);
        TestEqual(TEXT("Single debit"), Wallet.Balance(), 500);
        FString Destination;
        if (FApp::IsUnattended() && FParse::Param(FCommandLine::Get(), TEXT("PryorsGalleryFixture")) &&
            FParse::Value(FCommandLine::Get(), TEXT("SCProfile="), Destination))
        {
            Destination = FPaths::ConvertRelativePathToFull(Destination);
            const FString Output = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("output"));
            if (TestTrue(TEXT("Isolated profile"), FPaths::IsUnderDirectory(Destination, Output)))
            {
                for (const TCHAR* Suffix : { TEXT(".0"), TEXT(".1") })
                {
                    TestTrue(TEXT("Export purchased test wallet"), IFileManager::Get().Copy(
                        *(Destination + TEXT("-Bundle") + Suffix), *(Path + Suffix), false) == COPY_OK);
                }
            }
        }
        TestEqual(TEXT("Owner may use the finish"), WearableSkin(1, Car, true, &Wallet), 1);
        TestEqual(TEXT("Host cannot grant a remote player the finish"), WearableSkin(1, Car, false, &Wallet), 0);
    }
    {
        FCommerce Wallet(Path);
        TestFalse(TEXT("Purchase eligibility is not saved"), Wallet.CanBuyPryorsBundle());
        TestTrue(TEXT("Ownership survives restart"), Wallet.Owns(Id));
        TestTrue(TEXT("Refund remains available after sale closes"), Wallet.Refund(Id) == EResult::Ok);
        TestEqual(TEXT("Refund restores balance"), Wallet.Balance(), 2500);
        TestEqual(TEXT("Refund revokes access"), WearableSkin(1, Car, true, &Wallet), 0);
    }
    IFileManager::Get().Delete(*(Path + TEXT(".0")));
    IFileManager::Get().Delete(*(Path + TEXT(".1")));
    IFileManager::Get().DeleteDirectory(*Root);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsCommerceTest, "Pryors.Commerce.Flow",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter)

bool FPryorsCommerceTest::RunTest(const FString& Parameters)
{
    FCommerce Wallet;
    TestEqual(TEXT("Initial simulated balance"), Wallet.Balance(), 850);
    TestTrue(TEXT("Insufficient funds"), Wallet.Buy(0) == EResult::Insufficient);
    TestTrue(TEXT("A quoted exact load must match the shortfall"), Wallet.LoadExact(0, 349) == EResult::Invalid);
    TestTrue(TEXT("Exact load succeeds"), Wallet.LoadExact(0, 350) == EResult::Ok);
    TestEqual(TEXT("Loaded without buying"), Wallet.Balance(), 1200);
    TestFalse(TEXT("Loading did not grant the item"), Wallet.Owns(0));
    TestTrue(TEXT("Purchase succeeds"), Wallet.Buy(0) == EResult::Ok);
    TestTrue(TEXT("Duplicate rejected"), Wallet.Buy(0) == EResult::Owned);
    TestEqual(TEXT("Balance after purchase"), Wallet.Balance(), 0);
    TestTrue(TEXT("Equip owned item"), Wallet.SetEquipped(0, true) == EResult::Ok);
    TestTrue(TEXT("Refund eligible item"), Wallet.Refund(0) == EResult::Ok);
    TestFalse(TEXT("Refund revokes equipped state"), Wallet.Equipped(0));
    TestEqual(TEXT("Refund restores paid lot"), Wallet.Balance(EOrigin::Paid), 350);
    TestEqual(TEXT("Refund restores test lot"), Wallet.Balance(EOrigin::Test), 850);
    TestTrue(TEXT("Test balance cannot finance gifts"), Wallet.Gift(0) == EResult::Insufficient);

    Wallet.SetNextPayment(EResult::Failed);
    TestTrue(TEXT("Decline is simulated"), Wallet.LoadPack(1) == EResult::Failed);
    TestEqual(TEXT("Decline leaves balance unchanged"), Wallet.Balance(), 1200);
    TestTrue(TEXT("Pack top-up"), Wallet.LoadPack(2) == EResult::Ok);
    TestEqual(TEXT("Pack creates bonus lot"), Wallet.Balance(EOrigin::Bonus), 50);
    TestTrue(TEXT("Give a cosmetic to the test account"), Wallet.Gift(0) == EResult::Ok);
    TestTrue(TEXT("Recipient owns gift"), Wallet.RecipientOwns(0));
    TestFalse(TEXT("Sender does not receive gift"), Wallet.Owns(0));
    TestTrue(TEXT("Duplicated gifts are rejected"), Wallet.Gift(0) == EResult::Owned);
    TestTrue(TEXT("Unlock all cosmetics once"), Wallet.UnlockAll() == EResult::Ok);
    for (int32 Id = 0; Id < CosmeticCount; ++Id)
    {
        TestTrue(TEXT("Cosmetic unlocked"), Wallet.Owns(Id));
    }
    TestFalse(TEXT("Unlock all excludes the premium pass"), Wallet.Owns(PassId));

    Wallet.SetBalance(1000);
    for (int32 Step = 0; Step < PassLevels; ++Step)
    {
        TestTrue(TEXT("Advance pilot pass"), Wallet.AdvancePass() == EResult::Ok);
    }
    TestTrue(TEXT("Claim free track"), Wallet.ClaimPass() == EResult::Ok);
    TestEqual(TEXT("Free payout"), Wallet.Balance(), 1100);
    TestTrue(TEXT("Purchase pass after progressing"), Wallet.Buy(PassId) == EResult::Ok);
    TestTrue(TEXT("Claim premium track"), Wallet.ClaimPass() == EResult::Ok);
    TestEqual(TEXT("Both tracks yield 700 SC"), Wallet.Balance(), 700);
    TestTrue(TEXT("A reward is only issued once"), Wallet.ClaimPass() == EResult::Ineligible);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsCommercePersistenceTest, "Pryors.Commerce.Persistence",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter)

bool FPryorsCommercePersistenceTest::RunTest(const FString& Parameters)
{
    IFileManager& Files = IFileManager::Get();
    const FString Root = FPaths::Combine(FPaths::ProjectDir(), TEXT("output"),
        TEXT("commerce-") + FGuid::NewGuid().ToString(EGuidFormats::Digits));
    const FString Path = FPaths::Combine(Root, TEXT("TestProfile"));
    const FString AlphaPath = Path + TEXT("-alpha");
    {
        FCommerce Existing(AlphaPath);
        TestTrue(TEXT("Prior account purchase"), Existing.Buy(2) == EResult::Ok);
        Existing.SetEquipped(2,true);
        Existing.ToggleFavorite(2);
        FCommerce Reopened(AlphaPath,true);
        TestTrue(TEXT("Prior purchases survive alpha"), Reopened.Balance()==MaxBalance &&
            Reopened.Owns(2) && Reopened.Equipped(2) && Reopened.IsFavorite(2) && Reopened.History().Num()==1);
        TestTrue(TEXT("Prior purchase refundable"), Reopened.Refund(2)==EResult::Ok && Reopened.Balance()==MaxBalance);
    }
    Files.Delete(*(AlphaPath + TEXT(".0")));
    Files.Delete(*(AlphaPath + TEXT(".1")));
    enum class EQueued { Purchase, TopUp, Gift };
    for (EQueued Kind : {EQueued::Purchase, EQueued::TopUp, EQueued::Gift})
    {
        {
            FCommerce Old(AlphaPath);
            TestTrue(TEXT("Seed paid lot"), Old.LoadPack(1) == EResult::Ok);
            TestTrue(TEXT("Seed purchase"), Old.Buy(2) == EResult::Ok);
            Old.ToggleFavorite(2);
            Old.SetNextPayment(EResult::Pending);
            const EResult Queued = Kind == EQueued::Purchase ? Old.Buy(5) :
                Kind == EQueued::TopUp ? Old.LoadPack(1) : Old.Gift(5);
            TestTrue(TEXT("Simulated order queued"), Queued == EResult::Pending);
        }
        TestTrue(TEXT("Non-alpha keeps order"), FCommerce(AlphaPath).HasPending());
        {
            FCommerce First(AlphaPath, true);
            TestTrue(TEXT("Cancelled without granting"), !First.HasPending() && !First.Owns(5) &&
                !First.RecipientOwns(5) && First.Owns(2) && First.IsFavorite(2));
            TestEqual(TEXT("No cancellation receipt"), First.History().Num(), 2);
            const FCommerce Saved(AlphaPath);
            TestTrue(TEXT("Cancellation persisted without charge or credit"), !Saved.HasPending() && Saved.Balance() == 850);
            TestTrue(TEXT("Buy after cancellation"), First.Buy(0) == EResult::Ok);
            TestEqual(TEXT("One debit"), First.Balance(), MaxBalance - Products()[0].PriceSC);
        }
        const FCommerce Second(AlphaPath, true);
        TestTrue(TEXT("Clean second start"), !Second.HasPending() && Second.Owns(0) && Second.Owns(2) &&
            Second.IsFavorite(2) && Second.Balance() == MaxBalance && Second.History().Num() == 3);
        Files.Delete(*(AlphaPath + TEXT(".0")));
        Files.Delete(*(AlphaPath + TEXT(".1")));
    }
    int32 Receipts = 0;
    {
        FCommerce Alpha(AlphaPath, true);
        int32 Expected = MaxBalance;
        TestEqual(TEXT("Fresh alpha balance"), Alpha.Balance(), Expected);
        for (int32 Id = 0; Id < CosmeticCount; ++Id)
        {
            TestTrue(TEXT("Normal finish purchase"), Alpha.Buy(Id) == EResult::Ok);
            Expected -= Products()[Id].PriceSC;
            TestEqual(TEXT("Charged list price"), Alpha.Balance(), Expected);
        }
        Alpha.SetEquipped(0, true);
        Alpha.ToggleFavorite(0);
        for (int32 Id = 0; Id < 5; ++Id)
        {
            TestTrue(TEXT("Simulated gift"), Alpha.Gift(Id) == EResult::Ok);
            Expected -= Products()[Id].PriceSC;
            TestEqual(TEXT("Gift debit"), Alpha.Balance(), Expected);
        }
        TestTrue(TEXT("Daily gift cap"), Alpha.Gift(5) == EResult::Ineligible);
        TestTrue(TEXT("Bundle still protected"), Alpha.Buy(PryorsBundleId) == EResult::Ineligible);
        TestTrue(TEXT("Pass"), Alpha.Buy(PassId) == EResult::Ok);
        TestTrue(TEXT("Club"), Alpha.Buy(ClubId) == EResult::Ok);
        Alpha.SetNextPayment(EResult::Pending);
        TestTrue(TEXT("Queued pack"), Alpha.LoadPack(1) == EResult::Pending);
        Receipts = Alpha.History().Num();
    }
    for (int32 Start = 0; Start < 2; ++Start)
    {
        FCommerce Alpha(AlphaPath, true);
        TestEqual(TEXT("Refilled on restart"), Alpha.Balance(), MaxBalance);
        TestEqual(TEXT("No startup receipts"), Alpha.History().Num(), Receipts);
        TestTrue(TEXT("Preserved collection"), Alpha.Owns(0) && Alpha.Equipped(0) && Alpha.IsFavorite(0) &&
            Alpha.Owns(PassId) && Alpha.Owns(ClubId) && !Alpha.HasPending());
        if (Start == 1)
        {
            TestTrue(TEXT("No approval after cancellation"), Alpha.ResolvePending(true) == EResult::Invalid);
            TestTrue(TEXT("Refund at ceiling"), Alpha.Refund(1) == EResult::Ok);
            TestTrue(TEXT("Refund removes ownership"), !Alpha.Owns(1));
            TestEqual(TEXT("Still capped"), Alpha.Balance(), MaxBalance);
        }
    }
    Files.Delete(*(AlphaPath + TEXT(".0")));
    Files.Delete(*(AlphaPath + TEXT(".1")));
    {
        FCommerce Wallet(Path);
        Wallet.SetNextPayment(EResult::Pending);
        TestTrue(TEXT("Top-up is queued"), Wallet.LoadPack(1) == EResult::Pending);
        TestEqual(TEXT("Pending top-up does not credit the wallet"), Wallet.Balance(), 850);
    }
    {
        FCommerce Wallet(Path);
        TestTrue(TEXT("Pending order survives restart"), Wallet.HasPending());
        TestTrue(TEXT("Pending order blocks another payment"), Wallet.LoadPack(1) == EResult::Pending);
        TestTrue(TEXT("Pending order resolves once"), Wallet.ResolvePending(true) == EResult::Ok);
        TestTrue(TEXT("Duplicate approval is rejected"), Wallet.ResolvePending(true) == EResult::Invalid);
        TestEqual(TEXT("Resolved balance"), Wallet.Balance(), 1350);
        TestTrue(TEXT("Favorite was saved"), Wallet.ToggleFavorite(0) == EResult::Ok);
    }
    {
        const FCommerce Wallet(Path);
        TestFalse(TEXT("Resolved order is not pending after restart"), Wallet.HasPending());
        TestEqual(TEXT("Balance persists"), Wallet.Balance(), 1350);
        TestTrue(TEXT("Favorite persists"), Wallet.IsFavorite(0));
        TestEqual(TEXT("Single receipt persists"), Wallet.History().Num(), 1);
    }
    TestTrue(TEXT("Corrupt latest revision"), FFileHelper::SaveStringToFile(TEXT("truncated"), *(Path + TEXT(".1"))));
    {
        FCommerce Wallet(Path);
        TestFalse(TEXT("Previous revision loads without the new favorite"), Wallet.IsFavorite(0));
        TestEqual(TEXT("Previous valid balance is recovered"), Wallet.Balance(), 1350);
        TestTrue(TEXT("Reset restores initial state"), Wallet.Reset() == EResult::Ok);
        TestEqual(TEXT("Reset balance"), Wallet.Balance(), 850);
    }
    Files.Delete(*(Path + TEXT(".0")));
    Files.Delete(*(Path + TEXT(".1")));
    Files.DeleteDirectory(*Root);
    return true;
}

#endif
