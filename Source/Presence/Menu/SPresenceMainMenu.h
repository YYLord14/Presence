#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"

class SWidgetSwitcher;
class UTexture2D;

/**
 * Main menu & settings UI for PRESENCE using the official poster image as backdrop
 * and START / SETTINGS / EXIT buttons.
 */
class SPresenceMainMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPresenceMainMenu) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, OwningPlayer)
		SLATE_ARGUMENT(FName, ApartmentLevelName)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

private:
	FReply OnPlayClicked();
	FReply OnSettingsClicked();
	FReply OnQuitClicked();
	FReply OnBackClicked();

	FReply OnSelectSettingsTab(int32 TabIndex);
	FReply OnSelectGraphicsQuality(int32 QualityLevel);
	void OnMasterVolumeChanged(float NewValue);
	FReply OnSelectVolumePreset(float PresetVolume);

	FSlateColor GetGraphicsButtonColor(int32 QualityLevel) const;
	FSlateColor GetTabButtonColor(int32 TabIndex) const;
	FText GetActiveQualityStatusText() const;
	FText GetVolumeStatusText() const;
	float GetMasterVolumeValue() const { return MasterVolume; }

	void ApplyMasterVolume(float InVolume, bool bSave);

	TSharedRef<SWidget> BuildMainMenuView();
	TSharedRef<SWidget> BuildSettingsView();
	TSharedRef<SWidget> BuildAudioPanel();
	TSharedRef<SWidget> BuildGraphicsPanel();
	TSharedRef<SWidget> MakeMenuButton(const FString& Label, FOnClicked OnClicked, float Width = 240.0f);

	TWeakObjectPtr<APlayerController> OwningPlayer;
	FName ApartmentLevelName;

	TSharedPtr<SWidgetSwitcher> RootSwitcher;
	TSharedPtr<SWidgetSwitcher> SettingsSwitcher;
	TSharedPtr<FSlateBrush> PosterBrush;
	TWeakObjectPtr<UTexture2D> LoadedPosterTexture;

	int32 ActiveTabIndex = 0;
	int32 ActiveGraphicsQuality = 2;
	float MasterVolume = 1.0f;
};
