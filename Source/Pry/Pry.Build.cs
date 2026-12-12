using UnrealBuildTool;

public class Pry : ModuleRules
{
    public Pry(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.Add("RenderCore");
        PublicDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "NetCore", "Niagara",
            "AssetRegistry", "UMG", "Slate", "SlateCore", "MeshDescription", "StaticMeshDescription"
        });
    }
}
