#include "PryorsPortoItems.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "PryorsAdminMenu.h"
#include "PryorsFieldGrid.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsHeistAdmin.h"
#include "PryorsHomeStore.h"
#include "PryorsPortoSales.h"
#include "Engine/Texture.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsPortoItemsTest,"Pryors.City.PortoCatalogue",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter)

bool FPryorsPortoItemsTest::RunTest(const FString&)
{
    namespace Grid=PryorsFieldGrid;
    namespace Admin=PryorsHeistAdmin;
    namespace UI=PryorsFieldInventoryUI;
    FPryorsAdminMenu Menu;
    Menu.RefreshCatalog();
    TSet<FString> Pictures;
    for (const auto& Row:PryorsPortoItems::Items)
    {
        const FString Label=FString::Printf(TEXT("%s (%d) "),Row.Ref,Row.Kind);
        const auto Matches=Menu.Items.FilterByPredicate([&Row](const FPryorsAdminMenu::FEntry& Entry)
        {
            return Entry.Kind==FPryorsAdminMenu::TestAction && Entry.Index==Admin::Item+Row.Kind;
        });
        TestEqual(Label+TEXT("one K entry"),Matches.Num(),1);
        if (Matches.Num()!=1) continue;
        const auto& Entry=Matches[0];
        TestTrue(Label+TEXT("available in Loot"),Entry.Category==Admin::Loot && FString(Admin::Verb(Entry.Index))==TEXT("Add"));
        FPryorsFieldItem Item{1,Row.Kind};
        const auto Card=UI::StoredCard(Item);
        TestTrue(Label+TEXT("field and home card"),Card.Name==Row.Name && Entry.Name==Card.Name &&
            Entry.Detail==Card.Detail && Card.Width==Row.Width && Card.Height==Row.Height && Card.Rarity==Row.Rarity);
        TestTrue(Label+TEXT("V3 icon"),Card.Icon && Card.Icon==Menu.Picture(Entry) &&
            Card.Icon->GetPathName()==UI::FieldIconPath(Row.Kind));
        if (Card.Icon) Pictures.Add(Card.Icon->GetPathName());
        TestEqual(Label+TEXT("display value"),Card.Estimate(),Row.Value);
        TestEqual(Label+TEXT("buyer value"),Grid::FencePrice(Item,PryorsPortoSales::Inventory),Row.Value);
        TestTrue(Label+TEXT("single physical unit"),Grid::StackLimit(Row.Kind)==1 && !Grid::FitsPouch(Row.Kind));
        TestTrue(Label+TEXT("credential or goods"),Grid::IsPortoCredential(Row.Kind)==(Row.Value==0) &&
            Grid::IsValuable(Row.Kind)==(Row.Value>0));
        if (Row.Lead)
            TestTrue(Label+TEXT("lead names a destination without granting access"),!Grid::IsPortoCredential(Row.Kind) &&
                Card.Detail==Grid::Describe(Row.Lead).Detail);

        PryorsCity::FBase Departing,Returning;
        TestTrue(Label+TEXT("extract and reload"),PryorsHomeStore::StoreCargo(Departing,Item) &&
            Returning.Decode(Departing.Encode()) && Grid::Units(Returning.Rooms[PryorsCity::FBase::Backpack],Row.Kind)==1);
        Item.bAdminSample=true;
        TestTrue(Label+TEXT("private K sample"),!Grid::FencePrice(Item,PryorsPortoSales::Inventory) &&
            !PryorsHomeStore::StoreCargo(Departing,Item) && !PryorsHomeStore::Arrive(Departing,Item));
    }
    TestEqual(TEXT("Distinct Porto inventory icons"),Pictures.Num(),60);
    return true;
}
#endif
