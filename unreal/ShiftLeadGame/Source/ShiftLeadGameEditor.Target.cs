using UnrealBuildTool;

public class ShiftLeadGameEditorTarget : TargetRules
{
	public ShiftLeadGameEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("ShiftLeadGame");
	}
}
