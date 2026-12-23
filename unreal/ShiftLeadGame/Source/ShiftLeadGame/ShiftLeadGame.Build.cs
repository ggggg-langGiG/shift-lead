using UnrealBuildTool;

// All lanes' .h and .cpp files go flat in this folder, next to SLShared.h / SLShared.cpp.
public class ShiftLeadGame : ModuleRules
{
	public ShiftLeadGame(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false;   // each file on its own: two lanes may use the same private names, and a missing #include shows up

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "UMG", "Slate", "SlateCore", "AssetRegistry", "AudioExtensions"
		});
	}
}
