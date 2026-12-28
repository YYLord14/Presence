#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

/**
 * Minimalist bottom-center subtitle, interact hint, and readable newspaper overlay.
 */
class SPresenceSubtitleOverlay : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPresenceSubtitleOverlay) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	void SetSubtitleText(const FString& InText);
	void SetInteractHint(const FString& InHint);
	void SetNewspaperVisible(bool bVisible);
	void SetNewspaperContent(const FString& InHeadline, const FString& InBody);

private:
	FText GetSubtitle() const { return SubtitleText; }
	EVisibility GetSubtitleVisibility() const { return SubtitleText.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible; }

	FText GetInteractHint() const { return InteractHintText; }
	EVisibility GetInteractVisibility() const { return InteractHintText.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible; }

	EVisibility GetNewspaperVisibility() const { return bShowNewspaper ? EVisibility::HitTestInvisible : EVisibility::Collapsed; }
	FText GetNewspaperHeadline() const { return NewspaperHeadline; }
	FText GetNewspaperBody() const { return NewspaperBody; }

	FSlateColor GetCrosshairColor() const;
	EVisibility GetCrosshairVisibility() const;

	FText SubtitleText;
	FText InteractHintText;
	FText NewspaperHeadline;
	FText NewspaperBody;
	bool bShowNewspaper = false;
};
