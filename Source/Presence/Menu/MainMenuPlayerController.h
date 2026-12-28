#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "MainMenuPlayerController.generated.h"

class SWidget;

/**
 * PlayerController used on the main menu level.
 * Displays the Slate SPresenceMainMenu widget and unlocks the mouse cursor.
 */
UCLASS()
class PRESENCE_API AMainMenuPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AMainMenuPlayerController();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Map opened when pressing PLAY */
	UPROPERTY(EditDefaultsOnly, Category = "Menu")
	FName ApartmentLevelName = FName(TEXT("/Game/Presence/Maps/Lvl_Apartment"));

private:
	TSharedPtr<SWidget> MenuWidgetContainer;
};
