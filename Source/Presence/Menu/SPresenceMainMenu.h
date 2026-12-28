#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SWidgetSwitcher;

/**
 * Pure black minimalist main menu & settings UI for PRESENCE.
 * Supports BAŞLAT, AYARLAR (Ses Ayarı + Grafik Ayarı: Low/Medium/High/Very High), and ÇIKIŞ.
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
	TSharedRef<SWidget> MakeMenuButton(const FString& Label, FOnClicked OnClicked, float Width = 280.0f);

	TWeakObjectPtr<APlayerController> OwningPlayer;
	FName ApartmentLevelName;

	TSharedPtr<SWidgetSwitcher> RootSwitcher;
	TSharedPtr<SWidgetSwitcher> SettingsSwitcher;

	int32 ActiveTabIndex = 0; // 0 = Ses Ayarı, 1 = Grafik Ayarı
	int32 ActiveGraphicsQuality = 2;
	float MasterVolume = 1.0f;
};
