// Copyright Epic Games, Inc. All Rights Reserved.

using UnrealBuildTool;

public class Presence : ModuleRules
{
	public Presence(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"UMG",
			"Slate"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"SlateCore"
		});

		PublicIncludePaths.AddRange(new string[] {
			"Presence",
			"Presence/Gameplay",
			"Presence/Menu",
			"Presence/Variant_Horror",
			"Presence/Variant_Horror/UI",
			"Presence/Variant_Shooter",
			"Presence/Variant_Shooter/AI",
			"Presence/Variant_Shooter/UI",
			"Presence/Variant_Shooter/Weapons"
		});

		// Uncomment if you are using Slate UI
		// PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
