#include "PryorsTrust.h"
#include "PryorsSavedLine.h"

namespace
{
    TPryorsSavedLine<PryorsTrust::FContact> Saved(TEXT("Trust-v1.txt"),TEXT("Trust"));
}

const PryorsTrust::FContact& PryorsTrust::Ksum() { return Saved.Get(); }
void PryorsTrust::Reload() { Saved.Reload(); }
bool PryorsTrust::Change(TFunctionRef<bool(FContact&)> Apply) { return Saved.Change(Apply); }
