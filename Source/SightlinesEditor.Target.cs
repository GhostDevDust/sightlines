using UnrealBuildTool;
using System.Collections.Generic;

public class SightlinesEditorTarget : TargetRules
{
	public SightlinesEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("Sightlines");
	}
}
