#include "Menu/SPresenceMainMenu.h"

#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/ConfigCacheIni.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace PresenceMenuColors
{
	static const FLinearColor Background(0.0f, 0.0f, 0.0f, 1.0f);
	static const FLinearColor Panel(0.05f, 0.05f, 0.05f, 0.92f);
	static const FLinearColor ButtonNormal(0.06f, 0.06f, 0.06f, 0.84f);
	static const FLinearColor ButtonActive(0.43f, 0.11f, 0.11f, 0.92f);
	static const FLinearColor TextPrimary(0.94f, 0.91f, 0.85f, 1.0f);
	static const FLinearColor TextMuted(0.60f, 0.58f, 0.54f, 1.0f);
	static const FLinearColor AccentCrimson(0.75f, 0.22f, 0.22f, 1.0f);
}

void SPresenceMainMenu::Construct(const FArguments& InArgs)
{
	OwningPlayer = InArgs._OwningPlayer;
	ApartmentLevelName = InArgs._ApartmentLevelName;

	if (UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		const int32 Current = Settings->GetOverallScalabilityLevel();
		ActiveGraphicsQuality = (Current >= 0 && Current <= 3) ? Current : 2;
	}

	if (GConfig)
	{
		float SavedVol = 1.0f;
		if (GConfig->GetFloat(TEXT("/Script/Presence.PresenceSettings"), TEXT("MasterVolume"), SavedVol, GGameUserSettingsIni))
		{
			MasterVolume = FMath::Clamp(SavedVol, 0.0f, 1.0f);
		}
	}
	ApplyMasterVolume(MasterVolume, false);

	// Load the uploaded poster texture
	LoadedPosterTexture = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Presence/Textures/T_MainMenuPoster.T_MainMenuPoster"));
	if (LoadedPosterTexture.IsValid())
	{
		PosterBrush = MakeShareable(new FSlateBrush());
		PosterBrush->SetResourceObject(LoadedPosterTexture.Get());
		PosterBrush->ImageSize = FVector2D(LoadedPosterTexture->GetSizeX(), LoadedPosterTexture->GetSizeY());
		PosterBrush->DrawAs = ESlateBrushDrawType::Image;
	}

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
		.BorderBackgroundColor(PresenceMenuColors::Background)
		.Padding(0.0f)
		[
			SNew(SOverlay)
			// Full-screen poster backdrop
			+ SOverlay::Slot()
			.HAlign(HAlign_Fill)
			.VAlign(VAlign_Fill)
			[
				SNew(SScaleBox)
				.Stretch(EStretch::ScaleToFit)
				[
					PosterBrush.IsValid()
					? StaticCastSharedRef<SWidget>(SNew(SImage).Image(PosterBrush.Get()))
					: StaticCastSharedRef<SWidget>(SNew(SSpacer))
				]
			]
			// Interactive Menu / Settings Switcher
			+ SOverlay::Slot()
			.HAlign(HAlign_Fill)
			.VAlign(VAlign_Fill)
			[
				SAssignNew(RootSwitcher, SWidgetSwitcher)
				.WidgetIndex(0)
				+ SWidgetSwitcher::Slot()
				[
					BuildMainMenuView()
				]
				+ SWidgetSwitcher::Slot()
				[
					BuildSettingsView()
				]
			]
		]
	];
}

TSharedRef<SWidget> SPresenceMainMenu::BuildMainMenuView()
{
	return SNew(SBox)
		.HAlign(HAlign_Right)
		.VAlign(VAlign_Center)
		.Padding(FMargin(0.0f, 0.0f, 110.0f, 0.0f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 7.0f)
			[
				MakeMenuButton(TEXT("START"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnPlayClicked))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 7.0f)
			[
				MakeMenuButton(TEXT("SETTINGS"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnSettingsClicked))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 7.0f)
			[
				MakeMenuButton(TEXT("EXIT"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnQuitClicked))
			]
		];
}

TSharedRef<SWidget> SPresenceMainMenu::BuildSettingsView()
{
	auto MakeTabButton = [this](const FString& Label, int32 TabIndex) -> TSharedRef<SWidget>
	{
		return SNew(SBox)
			.WidthOverride(220.0f)
			.HeightOverride(48.0f)
			[
				SNew(SButton)
				.ButtonColorAndOpacity(this, &SPresenceMainMenu::GetTabButtonColor, TabIndex)
				.HAlign(HAlign_Left)
				.VAlign(VAlign_Center)
				.ContentPadding(FMargin(20.0f, 8.0f))
				.OnClicked(FOnClicked::CreateSP(this, &SPresenceMainMenu::OnSelectSettingsTab, TabIndex))
				[
					SNew(STextBlock)
					.Text(FText::FromString(Label))
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 14))
					.ColorAndOpacity(PresenceMenuColors::TextPrimary)
				]
			];
	};

	return SNew(SBorder)
		.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
		.BorderBackgroundColor(FLinearColor(0.0f, 0.0f, 0.0f, 0.78f))
		[
			SNew(SBox)
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			[
				SNew(SBox)
				.WidthOverride(840.0f)
				.HeightOverride(420.0f)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(0.0f, 0.0f, 0.0f, 22.0f)
					[
						SNew(STextBlock)
						.Text(FText::FromString(TEXT("SETTINGS")))
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 32))
						.ColorAndOpacity(PresenceMenuColors::TextPrimary)
					]
					+ SVerticalBox::Slot()
					.FillHeight(1.0f)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot()
						.AutoWidth()
						.Padding(0.0f, 0.0f, 24.0f, 0.0f)
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f) [ MakeTabButton(TEXT("AUDIO"), 0) ]
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f) [ MakeTabButton(TEXT("GRAPHICS"), 1) ]
							+ SVerticalBox::Slot().FillHeight(1.0f) [ SNew(SSpacer) ]
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 12.0f, 0.0f, 0.0f)
							[
								MakeMenuButton(TEXT("BACK"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnBackClicked), 220.0f)
							]
						]
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						[
							SNew(SBorder)
							.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
							.BorderBackgroundColor(PresenceMenuColors::Panel)
							.Padding(34.0f)
							[
								SAssignNew(SettingsSwitcher, SWidgetSwitcher)
								.WidgetIndex(ActiveTabIndex)
								+ SWidgetSwitcher::Slot() [ BuildAudioPanel() ]
								+ SWidgetSwitcher::Slot() [ BuildGraphicsPanel() ]
							]
						]
					]
				]
			]
		];
}

TSharedRef<SWidget> SPresenceMainMenu::BuildAudioPanel()
{
	auto MakeVolBtn = [this](const FString& Label, float PresetVol) -> TSharedRef<SWidget>
	{
		return SNew(SBox)
			.WidthOverride(92.0f)
			.HeightOverride(40.0f)
			[
				SNew(SButton)
				.ButtonColorAndOpacity(PresenceMenuColors::ButtonNormal)
				.HAlign(HAlign_Center)
				.VAlign(VAlign_Center)
				.OnClicked(FOnClicked::CreateSP(this, &SPresenceMainMenu::OnSelectVolumePreset, PresetVol))
				[
					SNew(STextBlock)
					.Text(FText::FromString(Label))
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 12))
					.ColorAndOpacity(PresenceMenuColors::TextPrimary)
				]
			];
	};

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 10.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("AUDIO")))
			.Font(FCoreStyle::GetDefaultFontStyle("Bold", 22))
			.ColorAndOpacity(PresenceMenuColors::TextPrimary)
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 22.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("Adjust master game volume.")))
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 13))
			.ColorAndOpacity(PresenceMenuColors::TextMuted)
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 18.0f)
		[
			SNew(SBox).WidthOverride(420.0f)
			[
				SNew(SSlider)
				.MinValue(0.0f)
				.MaxValue(1.0f)
				.Value(this, &SPresenceMainMenu::GetMasterVolumeValue)
				.OnValueChanged(this, &SPresenceMainMenu::OnMasterVolumeChanged)
			]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 20.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("0%"),   0.0f) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("25%"),  0.25f) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("50%"),  0.50f) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("75%"),  0.75f) ]
			+ SHorizontalBox::Slot().AutoWidth()                                 [ MakeVolBtn(TEXT("100%"), 1.0f) ]
		]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(STextBlock)
			.Text(this, &SPresenceMainMenu::GetVolumeStatusText)
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 13))
			.ColorAndOpacity(PresenceMenuColors::AccentCrimson)
		];
}

TSharedRef<SWidget> SPresenceMainMenu::BuildGraphicsPanel()
{
	auto MakeQualityButton = [this](const FString& Label, int32 QualityLevel) -> TSharedRef<SWidget>
	{
		return SNew(SBox)
			.WidthOverride(122.0f)
			.HeightOverride(48.0f)
			[
				SNew(SButton)
				.ButtonColorAndOpacity(this, &SPresenceMainMenu::GetGraphicsButtonColor, QualityLevel)
				.HAlign(HAlign_Center)
				.VAlign(VAlign_Center)
				.OnClicked(FOnClicked::CreateSP(this, &SPresenceMainMenu::OnSelectGraphicsQuality, QualityLevel))
				[
					SNew(STextBlock)
					.Text(FText::FromString(Label))
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 13))
					.ColorAndOpacity(PresenceMenuColors::TextPrimary)
				]
			];
	};

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 10.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("GRAPHICS")))
			.Font(FCoreStyle::GetDefaultFontStyle("Bold", 22))
			.ColorAndOpacity(PresenceMenuColors::TextPrimary)
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 26.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("Select graphics quality preset.")))
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 13))
			.ColorAndOpacity(PresenceMenuColors::TextMuted)
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 24.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f) [ MakeQualityButton(TEXT("LOW"), 0) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f) [ MakeQualityButton(TEXT("MEDIUM"), 1) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f) [ MakeQualityButton(TEXT("HIGH"), 2) ]
			+ SHorizontalBox::Slot().AutoWidth()                                  [ MakeQualityButton(TEXT("VERY HIGH"), 3) ]
		]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(STextBlock)
			.Text(this, &SPresenceMainMenu::GetActiveQualityStatusText)
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 13))
			.ColorAndOpacity(PresenceMenuColors::AccentCrimson)
		];
}

TSharedRef<SWidget> SPresenceMainMenu::MakeMenuButton(const FString& Label, FOnClicked OnClicked, float Width)
{
	return SNew(SBox)
		.WidthOverride(Width)
		.HeightOverride(48.0f)
		[
			SNew(SButton)
			.ButtonColorAndOpacity(PresenceMenuColors::ButtonNormal)
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			.OnClicked(OnClicked)
			[
				SNew(STextBlock)
				.Text(FText::FromString(Label))
				.Font(FCoreStyle::GetDefaultFontStyle("Bold", 15))
				.ColorAndOpacity(PresenceMenuColors::TextPrimary)
			]
		];
}

FReply SPresenceMainMenu::OnPlayClicked()
{
	if (APlayerController* PC = OwningPlayer.Get())
	{
		FInputModeGameOnly GameMode;
		PC->SetInputMode(GameMode);
		PC->bShowMouseCursor = false;
		UGameplayStatics::OpenLevel(PC, ApartmentLevelName);
	}
	return FReply::Handled();
}

FReply SPresenceMainMenu::OnSettingsClicked()
{
	if (RootSwitcher.IsValid()) RootSwitcher->SetActiveWidgetIndex(1);
	return FReply::Handled();
}

FReply SPresenceMainMenu::OnQuitClicked()
{
	if (APlayerController* PC = OwningPlayer.Get())
	{
		UKismetSystemLibrary::QuitGame(PC, PC, EQuitPreference::Quit, false);
	}
	if (!GIsEditor)
	{
		FGenericPlatformMisc::RequestExit(false);
	}
	return FReply::Handled();
}

FReply SPresenceMainMenu::OnBackClicked()
{
	if (RootSwitcher.IsValid()) RootSwitcher->SetActiveWidgetIndex(0);
	return FReply::Handled();
}

FReply SPresenceMainMenu::OnSelectSettingsTab(int32 TabIndex)
{
	ActiveTabIndex = TabIndex;
	if (SettingsSwitcher.IsValid()) SettingsSwitcher->SetActiveWidgetIndex(TabIndex);
	return FReply::Handled();
}

FReply SPresenceMainMenu::OnSelectGraphicsQuality(int32 QualityLevel)
{
	ActiveGraphicsQuality = FMath::Clamp(QualityLevel, 0, 3);
	if (UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		Settings->SetOverallScalabilityLevel(ActiveGraphicsQuality);
		Settings->ApplySettings(false);
		Settings->SaveSettings();
	}
	return FReply::Handled();
}

void SPresenceMainMenu::OnMasterVolumeChanged(float NewValue)
{
	ApplyMasterVolume(NewValue, true);
}

FReply SPresenceMainMenu::OnSelectVolumePreset(float PresetVolume)
{
	ApplyMasterVolume(PresetVolume, true);
	return FReply::Handled();
}

void SPresenceMainMenu::ApplyMasterVolume(float InVolume, bool bSave)
{
	MasterVolume = FMath::Clamp(InVolume, 0.0f, 1.0f);
	if (GEngine)
	{
		if (FAudioDeviceHandle AudioDevice = GEngine->GetMainAudioDevice())
		{
			AudioDevice->SetTransientPrimaryVolume(MasterVolume);
		}
	}
	if (bSave && GConfig)
	{
		GConfig->SetFloat(TEXT("/Script/Presence.PresenceSettings"), TEXT("MasterVolume"), MasterVolume, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}
}

FSlateColor SPresenceMainMenu::GetGraphicsButtonColor(int32 QualityLevel) const
{
	return (ActiveGraphicsQuality == QualityLevel) ? PresenceMenuColors::ButtonActive : PresenceMenuColors::ButtonNormal;
}

FSlateColor SPresenceMainMenu::GetTabButtonColor(int32 TabIndex) const
{
	return (ActiveTabIndex == TabIndex) ? PresenceMenuColors::ButtonActive : PresenceMenuColors::ButtonNormal;
}

FText SPresenceMainMenu::GetActiveQualityStatusText() const
{
	static const TCHAR* Labels[] = { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Very High") };
	return FText::FromString(FString::Printf(TEXT("Current Preset: %s"), Labels[FMath::Clamp(ActiveGraphicsQuality, 0, 3)]));
}

FText SPresenceMainMenu::GetVolumeStatusText() const
{
	return FText::FromString(FString::Printf(TEXT("Master Volume: %d%%"), FMath::RoundToInt(MasterVolume * 100.0f)));
}
