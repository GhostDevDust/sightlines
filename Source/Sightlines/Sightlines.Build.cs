using UnrealBuildTool;

public class Sightlines : ModuleRules
{
	public Sightlines(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "Json", "JsonUtilities", "ProceduralMeshComponent", "RenderCore", "Slate", "SlateCore", "ApplicationCore"
		});
	}
}
