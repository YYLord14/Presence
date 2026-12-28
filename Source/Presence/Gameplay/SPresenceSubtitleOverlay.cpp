#include "Gameplay/SPresenceSubtitleOverlay.h"

#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

void SPresenceSubtitleOverlay::Construct(const FArguments& InArgs)
{
	NewspaperHeadline = FText::FromString(TEXT("Üst Kattaki Dairede Genç Adam Ölü Bulundu"));
	NewspaperBody = FText::FromString(TEXT("Apartmanın 8 numaralı dairesinde yaşayan 20'li yaşlardaki genç, geçtiğimiz gece evinde asılı halde bulundu. Komşular olaydan günler önce daireden garip sesler geldiğini bildirdi. Polis kapıyı mühürledi."));

	ChildSlot
	[
		SNew(SOverlay)
		// Center Aim / Interaction Dot
		+ SOverlay::Slot()
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SBox)
			.Visibility(this, &SPresenceSubtitleOverlay::GetCrosshairVisibility)
			.WidthOverride(6.0f)
			.HeightOverride(6.0f)
			[
				SNew(SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.BorderBackgroundColor(this, &SPresenceSubtitleOverlay::GetCrosshairColor)
			]
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SBox)
			.Visibility(this, &SPresenceSubtitleOverlay::GetNewspaperVisibility)
			.WidthOverride(520.0f)
			[
				SNew(SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.BorderBackgroundColor(FLinearColor(0.84f, 0.80f, 0.71f, 0.96f))
				.Padding(FMargin(32.0f, 26.0f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(0.0f, 0.0f, 0.0f, 10.0f)
					[
						SNew(STextBlock)
						.Text(FText::FromString(TEXT("GÜNDEM  —  GECE BÜLTENİ")))
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 20))
						.ColorAndOpacity(FLinearColor(0.08f, 0.08f, 0.08f, 1.0f))
					]
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(0.0f, 0.0f, 0.0f, 12.0f)
					[
						SNew(STextBlock)
						.Text(this, &SPresenceSubtitleOverlay::GetNewspaperHeadline)
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 15))
						.ColorAndOpacity(FLinearColor(0.35f, 0.06f, 0.06f, 1.0f))
						.AutoWrapText(true)
					]
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(0.0f, 0.0f, 0.0f, 14.0f)
					[
						SNew(STextBlock)
						.Text(this, &SPresenceSubtitleOverlay::GetNewspaperBody)
						.Font(FCoreStyle::GetDefaultFontStyle("Regular", 12))
						.ColorAndOpacity(FLinearColor(0.14f, 0.14f, 0.14f, 1.0f))
						.AutoWrapText(true)
					]
					+ SVerticalBox::Slot()
					.AutoHeight()
					.HAlign(HAlign_Right)
					[
						SNew(STextBlock)
						.Text(FText::FromString(TEXT("[E] Gazeteyi Yerine Koy")))
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 11))
						.ColorAndOpacity(FLinearColor(0.25f, 0.25f, 0.25f, 1.0f))
					]
				]
			]
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(40.0f, 0.0f, 40.0f, 56.0f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			.Padding(0.0f, 0.0f, 0.0f, 12.0f)
			[
				SNew(SBorder)
				.Visibility(this, &SPresenceSubtitleOverlay::GetInteractVisibility)
				.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.BorderBackgroundColor(FLinearColor(0.02f, 0.02f, 0.02f, 0.6f))
				.Padding(FMargin(14.0f, 6.0f))
				[
					SNew(STextBlock)
					.Text(this, &SPresenceSubtitleOverlay::GetInteractHint)
					.Font(FCoreStyle::GetDefaultFontStyle("Regular", 13))
					.ColorAndOpacity(FLinearColor(0.92f, 0.89f, 0.83f, 0.9f))
				]
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.HAlign(HAlign_Center)
			[
				SNew(SBorder)
				.Visibility(this, &SPresenceSubtitleOverlay::GetSubtitleVisibility)
				.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
				.BorderBackgroundColor(FLinearColor(0.02f, 0.02f, 0.02f, 0.72f))
				.Padding(FMargin(24.0f, 10.0f))
				[
					SNew(STextBlock)
					.Text(this, &SPresenceSubtitleOverlay::GetSubtitle)
					.Font(FCoreStyle::GetDefaultFontStyle("Regular", 17))
					.ColorAndOpacity(FLinearColor(0.95f, 0.92f, 0.86f, 1.0f))
					.Justification(ETextJustify::Center)
					.AutoWrapText(true)
				]
			]
		]
	];
}

void SPresenceSubtitleOverlay::SetSubtitleText(const FString& InText)
{
	SubtitleText = FText::FromString(InText);
}

void SPresenceSubtitleOverlay::SetInteractHint(const FString& InHint)
{
	InteractHintText = FText::FromString(InHint);
}

void SPresenceSubtitleOverlay::SetNewspaperVisible(bool bVisible)
{
	bShowNewspaper = bVisible;
}

void SPresenceSubtitleOverlay::SetNewspaperContent(const FString& InHeadline, const FString& InBody)
{
	NewspaperHeadline = FText::FromString(InHeadline);
	NewspaperBody = FText::FromString(InBody);
}

FSlateColor SPresenceSubtitleOverlay::GetCrosshairColor() const
{
	return InteractHintText.IsEmpty()
		? FLinearColor(0.92f, 0.90f, 0.85f, 0.55f)
		: FLinearColor(1.0f, 0.84f, 0.48f, 0.95f);
}

EVisibility SPresenceSubtitleOverlay::GetCrosshairVisibility() const
{
	return bShowNewspaper ? EVisibility::Collapsed : EVisibility::HitTestInvisible;
}
