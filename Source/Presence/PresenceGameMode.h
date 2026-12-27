// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "PresenceGameMode.generated.h"

/**
 *  Simple GameMode for a first person game
 */
UCLASS(abstract)
class APresenceGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	APresenceGameMode();
};



