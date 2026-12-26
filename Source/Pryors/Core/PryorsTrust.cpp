#include "PryorsTrust.h"
#include "PryorsOnline.h"
#include "PryorsSavedLine.h"

namespace
{
    TPryorsSavedLine<PryorsTrust::FContact> Practice(TEXT("Trust-v1.txt"),TEXT("Trust"));
    // Copy of the last answer of the service, so the pages have something to show while it answers.
    TPryorsSavedLine<PryorsTrust::FContact> Online(TEXT("Trust-online-v1.txt"),TEXT("TrustOnline"));
    TPryorsSavedLine<PryorsTrust::FContact>& Saved() { return PryorsOnline::On() ? Online : Practice; }
}

const PryorsTrust::FContact& PryorsTrust::Ksum() { return Saved().Get(); }
void PryorsTrust::Reload() { Saved().Reload(); }
bool PryorsTrust::Change(TFunctionRef<bool(FContact&)> Apply) { return Saved().Change(Apply); }
