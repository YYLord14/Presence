#include "Menu/SPresenceMainMenu.h"

#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/ConfigCacheIni.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace PresenceMenuColors
{
	static const FLinearColor Background(0.0f, 0.0f, 0.0f, 1.0f);            // Pitch black (#000000)
	static const FLinearColor Panel(0.05f, 0.05f, 0.05f, 0.96f);             // #0D0D0D
	static const FLinearColor ButtonNormal(0.09f, 0.09f, 0.09f, 1.0f);       // #171717
	static const FLinearColor ButtonActive(0.43f, 0.11f, 0.11f, 1.0f);       // #6E1D1D
	static const FLinearColor TextPrimary(0.92f, 0.89f, 0.83f, 1.0f);        // #EAE2D3
	static const FLinearColor TextMuted(0.55f, 0.53f, 0.49f, 1.0f);          // #8C877D
	static const FLinearColor AccentCrimson(0.68f, 0.20f, 0.20f, 1.0f);      // #AE3333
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

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
		.BorderBackgroundColor(PresenceMenuColors::Background)
		.Padding(64.0f)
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
	];
}

TSharedRef<SWidget> SPresenceMainMenu::BuildMainMenuView()
{
	return SNew(SBox)
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 0.0f, 0.0f, 6.0f)
			[
				SNew(STextBlock)
				.Text(FText::FromString(TEXT("PRESENCE")))
				.Font(FCoreStyle::GetDefaultFontStyle("Bold", 62))
				.ColorAndOpacity(PresenceMenuColors::TextPrimary)
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 0.0f, 0.0f, 54.0f)
			[
				SNew(STextBlock)
				.Text(FText::FromString(TEXT("V  A  R  L  I  K")))
				.Font(FCoreStyle::GetDefaultFontStyle("Regular", 15))
				.ColorAndOpacity(PresenceMenuColors::AccentCrimson)
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 7.0f)
			[
				MakeMenuButton(TEXT("BAŞLAT"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnPlayClicked))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 7.0f)
			[
				MakeMenuButton(TEXT("AYARLAR"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnSettingsClicked))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 7.0f)
			[
				MakeMenuButton(TEXT("ÇIKIŞ"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnQuitClicked))
			]
		];
}

TSharedRef<SWidget> SPresenceMainMenu::BuildSettingsView()
{
	auto MakeTabButton = [this](const FString& Label, int32 TabIndex) -> TSharedRef<SWidget>
	{
		return SNew(SBox)
			.WidthOverride(240.0f)
			.HeightOverride(50.0f)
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

	return SNew(SBox)
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SBox)
			.WidthOverride(860.0f)
			.HeightOverride(440.0f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.0f, 0.0f, 0.0f, 24.0f)
				[
					SNew(STextBlock)
					.Text(FText::FromString(TEXT("AYARLAR")))
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 34))
					.ColorAndOpacity(PresenceMenuColors::TextPrimary)
				]
				+ SVerticalBox::Slot()
				.FillHeight(1.0f)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot()
					.AutoWidth()
					.Padding(0.0f, 0.0f, 28.0f, 0.0f)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f)
						[
							MakeTabButton(TEXT("SES AYARI"), 0)
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f)
						[
							MakeTabButton(TEXT("GRAFİK AYARI"), 1)
						]
						+ SVerticalBox::Slot().FillHeight(1.0f)
						[
							SNew(SSpacer)
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 12.0f, 0.0f, 0.0f)
						[
							MakeMenuButton(TEXT("GERİ"), FOnClicked::CreateSP(this, &SPresenceMainMenu::OnBackClicked), 240.0f)
						]
					]
					+ SHorizontalBox::Slot()
					.FillWidth(1.0f)
					[
						SNew(SBorder)
						.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
						.BorderBackgroundColor(PresenceMenuColors::Panel)
						.Padding(36.0f)
						[
							SAssignNew(SettingsSwitcher, SWidgetSwitcher)
							.WidgetIndex(ActiveTabIndex)
							+ SWidgetSwitcher::Slot()
							[
								BuildAudioPanel()
							]
							+ SWidgetSwitcher::Slot()
							[
								BuildGraphicsPanel()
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
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 10.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("SES AYARI")))
			.Font(FCoreStyle::GetDefaultFontStyle("Bold", 22))
			.ColorAndOpacity(PresenceMenuColors::TextPrimary)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 24.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("Genel oyun ses seviyesini ayarlayın.")))
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 13))
			.ColorAndOpacity(PresenceMenuColors::TextMuted)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 18.0f)
		[
			SNew(SBox)
			.WidthOverride(420.0f)
			[
				SNew(SSlider)
				.MinValue(0.0f)
				.MaxValue(1.0f)
				.Value(this, &SPresenceMainMenu::GetMasterVolumeValue)
				.OnValueChanged(this, &SPresenceMainMenu::OnMasterVolumeChanged)
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 20.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("%0"),   0.0f) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("%25"),  0.25f) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("%50"),  0.50f) ]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f) [ MakeVolBtn(TEXT("%75"),  0.75f) ]
			+ SHorizontalBox::Slot().AutoWidth()                                 [ MakeVolBtn(TEXT("%100"), 1.0f) ]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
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
			.WidthOverride(125.0f)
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
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 10.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("GRAFİK AYARI")))
			.Font(FCoreStyle::GetDefaultFontStyle("Bold", 22))
			.ColorAndOpacity(PresenceMenuColors::TextPrimary)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 28.0f)
		[
			SNew(STextBlock)
			.Text(FText::FromString(TEXT("Grafik kalite seviyesini seçin.")))
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 13))
			.ColorAndOpacity(PresenceMenuColors::TextMuted)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 24.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f)
			[
				MakeQualityButton(TEXT("LOW"), 0)
			]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f)
			[
				MakeQualityButton(TEXT("MEDIUM"), 1)
			]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f)
			[
				MakeQualityButton(TEXT("HIGH"), 2)
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				MakeQualityButton(TEXT("VERY HIGH"), 3)
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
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
		.HeightOverride(52.0f)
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
	if (RootSwitcher.IsValid())
	{
		RootSwitcher->SetActiveWidgetIndex(1);
	}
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
	if (RootSwitcher.IsValid())
	{
		RootSwitcher->SetActiveWidgetIndex(0);
	}
	return FReply::Handled();
}

FReply SPresenceMainMenu::OnSelectSettingsTab(int32 TabIndex)
{
	ActiveTabIndex = TabIndex;
	if (SettingsSwitcher.IsValid())
	{
		SettingsSwitcher->SetActiveWidgetIndex(TabIndex);
	}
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
	return (ActiveGraphicsQuality == QualityLevel)
		? PresenceMenuColors::ButtonActive
		: PresenceMenuColors::ButtonNormal;
}

FSlateColor SPresenceMainMenu::GetTabButtonColor(int32 TabIndex) const
{
	return (ActiveTabIndex == TabIndex)
		? PresenceMenuColors::ButtonActive
		: PresenceMenuColors::ButtonNormal;
}

FText SPresenceMainMenu::GetActiveQualityStatusText() const
{
	static const TCHAR* Labels[] = { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Very High") };
	const int32 Index = FMath::Clamp(ActiveGraphicsQuality, 0, 3);
	return FText::FromString(FString::Printf(TEXT("Seçili Grafik Kalitesi: %s"), Labels[Index]));
}

FText SPresenceMainMenu::GetVolumeStatusText() const
{
	const int32 Pct = FMath::RoundToInt(MasterVolume * 100.0f);
	return FText::FromString(FString::Printf(TEXT("Ses Seviyesi: %%%d"), Pct));
}
