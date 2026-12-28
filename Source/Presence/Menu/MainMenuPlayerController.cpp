#include "Menu/MainMenuPlayerController.h"

#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Menu/SPresenceMainMenu.h"
#include "Widgets/SWeakWidget.h"

AMainMenuPlayerController::AMainMenuPlayerController()
{
	bShowMouseCursor = true;
	bEnableClickEvents = true;
	bEnableMouseOverEvents = true;
}

void AMainMenuPlayerController::BeginPlay()
{
	Super::BeginPlay();

	if (IsLocalController() && GEngine && GEngine->GameViewport)
	{
		TSharedRef<SPresenceMainMenu> MenuWidget = SNew(SPresenceMainMenu)
			.OwningPlayer(this)
			.ApartmentLevelName(ApartmentLevelName);

		MenuWidgetContainer = SNew(SWeakWidget).PossiblyNullContent(MenuWidget);
		GEngine->GameViewport->AddViewportWidgetContent(MenuWidgetContainer.ToSharedRef(), 100);

		FInputModeUIOnly InputMode;
		InputMode.SetWidgetToFocus(MenuWidget);
		InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		SetInputMode(InputMode);
		bShowMouseCursor = true;
	}
}

void AMainMenuPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (MenuWidgetContainer.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(MenuWidgetContainer.ToSharedRef());
		MenuWidgetContainer.Reset();
	}

	Super::EndPlay(EndPlayReason);
}
