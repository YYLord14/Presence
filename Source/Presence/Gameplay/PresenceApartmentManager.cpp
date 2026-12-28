#include "Gameplay/PresenceApartmentManager.h"

#include "AudioDevice.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/PointLight.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Gameplay/SPresenceSubtitleOverlay.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"
#include "Widgets/SWeakWidget.h"

APresenceApartmentManager::APresenceApartmentManager()
{
	PrimaryActorTick.bCanEverTick = true;

	PatrolSpline = CreateDefaultSubobject<USplineComponent>(TEXT("PatrolSpline"));
	SetRootComponent(PatrolSpline);
	PatrolSpline->SetClosedLoop(true);
	PatrolSpline->ClearSplinePoints(false);
	PatrolSpline->AddSplinePoint(FVector(250.0f, 237.0f, 240.0f), ESplineCoordinateSpace::World, false);
	PatrolSpline->AddSplinePoint(FVector(700.0f, 237.0f, 240.0f), ESplineCoordinateSpace::World, false);
	PatrolSpline->AddSplinePoint(FVector(1150.0f, 237.0f, 240.0f), ESplineCoordinateSpace::World, false);
	PatrolSpline->AddSplinePoint(FVector(700.0f, 237.0f, 240.0f), ESplineCoordinateSpace::World, false);
	PatrolSpline->UpdateSpline();
}

void APresenceApartmentManager::LoadAudioAssets()
{
	auto LoadSfx = [](const TCHAR* Path) -> USoundBase*
	{
		return LoadObject<USoundBase>(nullptr, Path);
	};

	SfxDoorCreak[0]  = LoadSfx(TEXT("/Game/Presence/Audio/SFX_DoorCreak_01.SFX_DoorCreak_01"));
	SfxDoorCreak[1]  = LoadSfx(TEXT("/Game/Presence/Audio/SFX_DoorCreak_02.SFX_DoorCreak_02"));
	SfxDoorCreak[2]  = LoadSfx(TEXT("/Game/Presence/Audio/SFX_DoorCreak_03.SFX_DoorCreak_03"));
	SfxStepWood[0]   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_StepWood_01.SFX_StepWood_01"));
	SfxStepWood[1]   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_StepWood_02.SFX_StepWood_02"));
	SfxStepWood[2]   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_StepWood_03.SFX_StepWood_03"));
	SfxStepWood[3]   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_StepWood_04.SFX_StepWood_04"));
	SfxStepTile[0]   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_StepTile_01.SFX_StepTile_01"));
	SfxStepTile[1]   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_StepTile_02.SFX_StepTile_02"));
	SfxStepTile[2]   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_StepTile_03.SFX_StepTile_03"));
	SfxDoorClose     = LoadSfx(TEXT("/Game/Presence/Audio/SFX_DoorClose.SFX_DoorClose"));
	SfxDoorLocked    = LoadSfx(TEXT("/Game/Presence/Audio/SFX_DoorLocked.SFX_DoorLocked"));
	SfxDoorUnlock    = LoadSfx(TEXT("/Game/Presence/Audio/SFX_DoorUnlock.SFX_DoorUnlock"));
	SfxPanDrop       = LoadSfx(TEXT("/Game/Presence/Audio/SFX_PanDrop.SFX_PanDrop"));
	SfxFallWood      = LoadSfx(TEXT("/Game/Presence/Audio/SFX_FallWood.SFX_FallWood"));
	SfxFallCeramic   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_FallCeramic.SFX_FallCeramic"));
	SfxFallBook      = LoadSfx(TEXT("/Game/Presence/Audio/SFX_FallBook.SFX_FallBook"));
	SfxCoatRustle    = LoadSfx(TEXT("/Game/Presence/Audio/SFX_CoatRustle.SFX_CoatRustle"));
	SfxBedRustle     = LoadSfx(TEXT("/Game/Presence/Audio/SFX_BedRustle.SFX_BedRustle"));
	SfxStinger       = LoadSfx(TEXT("/Game/Presence/Audio/SFX_Stinger.SFX_Stinger"));
	SfxSiren         = LoadSfx(TEXT("/Game/Presence/Audio/SFX_Siren.SFX_Siren"));
	SfxHeartbeat     = LoadSfx(TEXT("/Game/Presence/Audio/SFX_Heartbeat.SFX_Heartbeat"));
	SfxIntercomBuzz  = LoadSfx(TEXT("/Game/Presence/Audio/SFX_IntercomBuzz.SFX_IntercomBuzz"));
	SfxPeepholeClick = LoadSfx(TEXT("/Game/Presence/Audio/SFX_PeepholeClick.SFX_PeepholeClick"));
	SfxHeadWhisper   = LoadSfx(TEXT("/Game/Presence/Audio/SFX_HeadWhisper.SFX_HeadWhisper"));
	SfxBreathing     = LoadSfx(TEXT("/Game/Presence/Audio/SFX_Breathing.SFX_Breathing"));
	SfxNeckBreath    = LoadSfx(TEXT("/Game/Presence/Audio/SFX_NeckBreath.SFX_NeckBreath"));
	SfxTVStatic      = LoadSfx(TEXT("/Game/Presence/Audio/SFX_TVStatic.SFX_TVStatic"));
	AmbRoomTone      = LoadSfx(TEXT("/Game/Presence/Audio/AMB_RoomTone.AMB_RoomTone"));
	AmbClockTick     = LoadSfx(TEXT("/Game/Presence/Audio/AMB_ClockTick.AMB_ClockTick"));
	AmbKombi         = LoadSfx(TEXT("/Game/Presence/Audio/AMB_Kombi.AMB_Kombi"));
	AmbNightStreet   = LoadSfx(TEXT("/Game/Presence/Audio/AMB_NightStreet.AMB_NightStreet"));
	MusUserScare     = LoadSfx(TEXT("/Game/Presence/Audio/MUS_UserScare.MUS_UserScare"));
	MusTension       = LoadSfx(TEXT("/Game/Presence/Audio/MUS_Tension.MUS_Tension"));
	MusLoopDread     = LoadSfx(TEXT("/Game/Presence/Audio/MUS_LoopDread.MUS_LoopDread"));
}

void APresenceApartmentManager::BeginPlay()
{
	Super::BeginPlay();

	if (GEngine && GConfig)
	{
		float SavedVol = 1.0f;
		if (GConfig->GetFloat(TEXT("/Script/Presence.PresenceSettings"), TEXT("MasterVolume"), SavedVol, GGameUserSettingsIni))
		{
			if (FAudioDeviceHandle AudioDevice = GEngine->GetMainAudioDevice())
			{
				AudioDevice->SetTransientPrimaryVolume(FMath::Clamp(SavedVol, 0.0f, 1.0f));
			}
		}
	}

	LoadAudioAssets();
	CacheSceneActors();
	ConfigurePlayerPawn();

	SetLoopWallState(false);
	SetDoorState(TEXT("Door_Front"),    false, false, false);
	SetDoorState(TEXT("Door_Bathroom"), false, false, false);
	SetDoorState(TEXT("Door_Bedroom"),  false, false, false);
	SetDoorState(TEXT("Door_Kitchen"),  false, false, false);
	SetDoorState(TEXT("Door_Salon"),    false, false, false);
	SetDoorState(TEXT("Door_LoopEnd"),  false, true,  false);

	for (AActor* Slot : PlaceSlots)
	{
		if (!Slot) continue;
		Slot->SetActorHiddenInGame(true);
		Slot->SetActorEnableCollision(false);
	}

	if (HangingCoatActor)
	{
		HangingCoatActor->SetActorHiddenInGame(true);
		HangingCoatActor->SetActorEnableCollision(false);
	}

	if (LoopKeyActor)
	{
		LoopKeyActor->SetActorHiddenInGame(true);
		LoopKeyActor->SetActorEnableCollision(false);
	}

	if (TVStaticActor)
	{
		TVStaticActor->SetActorHiddenInGame(true);
		TVStaticActor->SetActorEnableCollision(false);
	}

	for (AActor* Shadow : { ShadowPeripheralActor.Get(), ShadowExteriorActor.Get(), ShadowKitchenActor.Get() })
	{
		if (Shadow)
		{
			Shadow->SetActorHiddenInGame(true);
			Shadow->SetActorEnableCollision(false);
		}
	}

	if (NewspaperActor)
	{
		NewspaperOrigLoc = NewspaperActor->GetActorLocation();
		NewspaperOrigRot = NewspaperActor->GetActorRotation();
	}

	if (SeveredHeadActor)
	{
		SeveredHeadActor->SetActorEnableCollision(false);
		HeadHiddenLoc = FVector(945.0f, 365.0f, 162.0f);
		HeadPeekLoc   = FVector(940.0f, 304.0f, 162.0f);
		SeveredHeadActor->SetActorLocation(HeadHiddenLoc);
		SeveredHeadActor->SetActorHiddenInGame(true);
	}
	if (ScareRimLight && ScareRimLight->PointLightComponent)
	{
		ScareRimLight->PointLightComponent->SetIntensity(0.0f);
	}

	if (GEngine && GEngine->GameViewport)
	{
		SubtitleWidget = SNew(SPresenceSubtitleOverlay);
		SubtitleContainer = SNew(SWeakWidget).PossiblyNullContent(SubtitleWidget);
		GEngine->GameViewport->AddViewportWidgetContent(SubtitleContainer.ToSharedRef(), 50);
	}

	if (AmbRoomTone) CompRoomTone = UGameplayStatics::SpawnSound2D(this, AmbRoomTone, 0.14f);
	if (AmbKombi) UGameplayStatics::SpawnSoundAtLocation(this, AmbKombi, FVector(215.0f, -180.0f, 155.0f), FRotator::ZeroRotator, 0.12f);

	if (CamCinematicExt && CamCinematicStair)
	{
		StartOpeningCinematic();
	}
	else
	{
		Phase = EPresenceStoryPhase::Prolog_Entry;
		ShowSubtitle(TEXT("Çok yorgunum... Ceketimi sol tarafa asıp yatak odasına geçeyim."), 5.5f);
	}
}

void APresenceApartmentManager::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (SubtitleContainer.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(SubtitleContainer.ToSharedRef());
		SubtitleContainer.Reset();
		SubtitleWidget.Reset();
	}
	Super::EndPlay(EndPlayReason);
}

void APresenceApartmentManager::ConfigurePlayerPawn()
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	ACharacter* Char = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!Char) return;

	TArray<USkeletalMeshComponent*> SkelComps;
	Char->GetComponents<USkeletalMeshComponent>(SkelComps);
	for (USkeletalMeshComponent* SMC : SkelComps)
	{
		if (SMC)
		{
			SMC->SetVisibility(false, true);
			SMC->SetHiddenInGame(true, true);
		}
	}

	if (UCameraComponent* Cam = Char->FindComponentByClass<UCameraComponent>())
	{
		BaseCamZ = Cam->GetRelativeLocation().Z;
	}
	if (UCapsuleComponent* Cap = Char->GetCapsuleComponent())
	{
		BaseCapsuleHalfHeight = Cap->GetUnscaledCapsuleHalfHeight();
	}
	if (UCharacterMovementComponent* CMC = Char->GetCharacterMovement())
	{
		CMC->MaxWalkSpeed = 200.0f;
		CMC->JumpZVelocity = 260.0f;
	}
	bPawnConfigured = true;
}

void APresenceApartmentManager::CacheSceneActors()
{
	UWorld* World = GetWorld();
	if (!World) return;

	static const FName DoorTags[] = {
		TEXT("Door_Front"), TEXT("Door_Bathroom"), TEXT("Door_Bedroom"),
		TEXT("Door_Kitchen"), TEXT("Door_Salon"), TEXT("Door_LoopEnd")
	};

	auto GetInwardYaw = [](const FName& Tag) -> float
	{
		if (Tag == TEXT("Door_Kitchen") || Tag == TEXT("Door_Bedroom") || Tag == TEXT("Door_LoopEnd"))
		{
			return -92.0f;
		}
		return 92.0f;
	};

	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* Actor = *It;
		if (!Actor) continue;

		for (const FName& Tag : DoorTags)
		{
			if (Actor->ActorHasTag(Tag))
			{
				FPresenceDoorState State;
				State.Actor = Actor;
				State.ClosedRot = Actor->GetActorRotation();
				State.OpenYawDelta = GetInwardYaw(Tag);
				Doors.Add(Tag, State);
			}
		}

		if (Actor->ActorHasTag(TEXT("KitchenTable")))         KitchenTableActor = Actor;
		else if (Actor->ActorHasTag(TEXT("KitchenCounter"))) KitchenCounterActor = Actor;

		if (Actor->ActorHasTag(TEXT("LoopWallCover")))       LoopWallCover = Actor;
		else if (Actor->ActorHasTag(TEXT("CoatRack")))       CoatRack = Actor;
		else if (Actor->ActorHasTag(TEXT("HangingCoat")))    HangingCoatActor = Actor;
		else if (Actor->ActorHasTag(TEXT("Bed")))            Bed = Actor;
		else if (Actor->ActorHasTag(TEXT("KitchenItem")))    KitchenDropItems.Add(Actor);
		else if (Actor->ActorHasTag(TEXT("PlaceSlot")))      PlaceSlots.Add(Actor);
		else if (Actor->ActorHasTag(TEXT("Newspaper")))      NewspaperActor = Actor;
		else if (Actor->ActorHasTag(TEXT("WallClock")))      WallClockActor = Actor;
		else if (Actor->ActorHasTag(TEXT("TVStatic")))       TVStaticActor = Actor;
		else if (Actor->ActorHasTag(TEXT("PaintingTilt")))   PaintingTiltActor = Actor;
		else if (Actor->ActorHasTag(TEXT("ShadowPeripheral"))) ShadowPeripheralActor = Actor;
		else if (Actor->ActorHasTag(TEXT("ShadowExterior")))   ShadowExteriorActor = Actor;
		else if (Actor->ActorHasTag(TEXT("ShadowKitchen")))    ShadowKitchenActor = Actor;
		else if (Actor->ActorHasTag(TEXT("BedroomDrawer")))
		{
			BedroomDrawerActor = Actor;
			DrawerClosedLoc = Actor->GetActorLocation();
		}
		else if (Actor->ActorHasTag(TEXT("LoopKey")))
		{
			LoopKeyActor = Actor;
		}
		else if (Actor->ActorHasTag(TEXT("Mirror")))         MirrorActor = Actor;
		else if (Actor->ActorHasTag(TEXT("Intercom")))       IntercomActor = Actor;
		else if (Actor->ActorHasTag(TEXT("SeveredHead")))    SeveredHeadActor = Actor;
		else if (Actor->ActorHasTag(TEXT("ScareRimLight")))  ScareRimLight = Cast<APointLight>(Actor);
		else if (Actor->ActorHasTag(TEXT("Cam_Peephole")))   CamPeephole = Actor;
		else if (Actor->ActorHasTag(TEXT("Cam_Intercom")))   CamIntercom = Actor;
		else if (Actor->ActorHasTag(TEXT("Cam_CinExt")))     CamCinematicExt = Actor;
		else if (Actor->ActorHasTag(TEXT("Cam_CinStair")))   CamCinematicStair = Actor;
		else if (Actor->ActorHasTag(TEXT("SplineFollower"))) SplineFollowerActor = Actor;
		else if (Actor->ActorHasTag(TEXT("ScatterProp")))    ScatterProps.Add(Actor);
		else if (Actor->ActorHasTag(TEXT("LoopScatter")))    LoopScatterProps.Add(Actor);

		if (APointLight* Light = Cast<APointLight>(Actor))
		{
			if (!Light->ActorHasTag(TEXT("ExteriorLight")) && !Light->ActorHasTag(TEXT("ScareRimLight")))
			{
				ApartmentLights.Add(Light);
				if (UPointLightComponent* PLC = Light->PointLightComponent)
				{
					BaseLightIntensities.Add(Light, PLC->Intensity);
					BaseLightColors.Add(Light, FLinearColor(PLC->LightColor));
				}
			}
		}
	}

	if (BedroomDrawerActor && LoopKeyActor)
	{
		KeyClosedOffset = LoopKeyActor->GetActorLocation() - DrawerClosedLoc;
	}
}

void APresenceApartmentManager::StartOpeningCinematic()
{
	Phase = EPresenceStoryPhase::Prolog_Cinematic;
	CinematicTimer = 0.0f;
	CinematicStage = 0;
	CinExtStartLoc = CamCinematicExt->GetActorLocation();
	CinStairStartLoc = CamCinematicStair->GetActorLocation();

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		PC->SetViewTargetWithBlend(CamCinematicExt, 0.0f);
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->StartCameraFade(1.0f, 0.0f, 1.0f, FLinearColor::Black, false, false);
		}
	}

	if (AmbNightStreet) UGameplayStatics::SpawnSound2D(this, AmbNightStreet, 0.14f);
	if (SfxSiren) CompSiren = UGameplayStatics::SpawnSound2D(this, SfxSiren, 0.14f);
	ShowSubtitle(TEXT("Birkaç gün önce... Üst kattaki 8 numaralı dairede polisler vardı.  [Space: Geç]"), 3.0f);
}

void APresenceApartmentManager::UpdateCinematic(float DeltaTime)
{
	CinematicTimer += DeltaTime;

	if (CinematicStage == 0)
	{
		if (CamCinematicExt)
		{
			const float T = FMath::Clamp(CinematicTimer / 3.0f, 0.0f, 1.0f);
			CamCinematicExt->SetActorLocation(CinExtStartLoc + FVector(T * 180.0f, T * 90.0f, -T * 15.0f));
		}
		if (CinematicTimer >= 3.0f && CamCinematicStair)
		{
			CinematicStage = 1;
			if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				PC->SetViewTargetWithBlend(CamCinematicStair, 0.45f);
			}
			ShowSubtitle(TEXT("Daire 8... Polis şeridi hala kapıda."), 3.0f);
		}
	}
	else if (CinematicStage == 1)
	{
		if (CamCinematicStair)
		{
			const float T = FMath::Clamp((CinematicTimer - 3.0f) / 2.4f, 0.0f, 1.0f);
			CamCinematicStair->SetActorLocation(CinStairStartLoc + FVector(T * 115.0f, 0.0f, -T * 10.0f));
		}
		if (CinematicTimer >= 5.3f)
		{
			CinematicStage = 2;
			if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				if (PC->PlayerCameraManager)
				{
					PC->PlayerCameraManager->StartCameraFade(0.0f, 1.0f, 0.7f, FLinearColor::Black, false, true);
				}
			}
		}
	}
	else if (CinematicStage == 2 && CinematicTimer >= 6.4f)
	{
		FinishOpeningCinematic();
	}
}

void APresenceApartmentManager::FinishOpeningCinematic()
{
	if (Phase != EPresenceStoryPhase::Prolog_Cinematic) return;

	Phase = EPresenceStoryPhase::Prolog_Entry;
	if (CompSiren) CompSiren->FadeOut(1.0f, 0.0f);

	PlaySFX2D(SfxDoorClose, 0.85f);

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->SetIgnoreMoveInput(false);
		PC->SetIgnoreLookInput(false);
		if (APawn* Pawn = PC->GetPawn()) PC->SetViewTargetWithBlend(Pawn, 0.0f);
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->StartCameraFade(1.0f, 0.0f, 1.0f, FLinearColor::Black, false, false);
		}
	}

	ShowSubtitle(TEXT("Bugün bitmek bilmedi... Ceketimi sol tarafa asıp yatak odasına geçeyim."), 5.5f);
}

void APresenceApartmentManager::StartEscapeTurnaround()
{
	Phase = EPresenceStoryPhase::Prolog_EscapeTurnaround;
	EscapeTurnTimer = 0.0f;
	EscapeTurnStage = 0;

	if (CompBreathing && bIsSprinting)
	{
		CompBreathing->FadeOut(0.3f, 0.0f);
		bIsSprinting = false;
	}

	SetDoorState(TEXT("Door_Front"), true, false, true);
	TeleportToEntry(false, -90.0f);

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
	}
	ShowSubtitle(TEXT("Dışarı çıkıyorum..."), 1.5f);
}

void APresenceApartmentManager::UpdateEscapeTurnaround(float DeltaTime)
{
	EscapeTurnTimer += DeltaTime;
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;

	if (EscapeTurnStage == 0)
	{
		const float Alpha = FMath::Clamp(EscapeTurnTimer / 1.5f, 0.0f, 1.0f);
		const float Smooth = FMath::SmoothStep(0.0f, 1.0f, Alpha);
		if (Pawn) Pawn->SetActorLocation(FVector(90.0f, FMath::Lerp(60.0f, -115.0f, Smooth), 102.0f));
		if (PC) PC->SetControlRotation(FRotator(-2.0f, FMath::Lerp(-90.0f, 90.0f, Smooth), 0.0f));

		if (Alpha >= 1.0f)
		{
			EscapeTurnStage = 1;
			SetDoorState(TEXT("Door_Front"), false, true, true);
			PlaySFX2D(SfxDoorLocked, 0.75f);
			ShowSubtitle(TEXT("Kapı kapandı?!"), 1.6f);
		}
	}
	else if (EscapeTurnStage == 1 && EscapeTurnTimer >= 2.3f)
	{
		EscapeTurnStage = 2;
		bPanicPulseActive = false;

		if (SeveredHeadActor) SeveredHeadActor->SetActorHiddenInGame(true);
		if (ScareRimLight && ScareRimLight->PointLightComponent) ScareRimLight->PointLightComponent->SetIntensity(0.0f);

		if (CompMusic) CompMusic->FadeOut(1.5f, 0.0f);
		if (CompSiren) CompSiren->FadeOut(1.2f, 0.0f);
		if (MusLoopDread) CompMusic = UGameplayStatics::SpawnSound2D(this, MusLoopDread, 0.25f);
		if (AmbClockTick)
		{
			CompClockTick = UGameplayStatics::SpawnSoundAtLocation(this, AmbClockTick, FVector(685, 304, 210), FRotator::ZeroRotator, 0.30f);
		}

		EnterLoopIteration();
		SetLightsColorAndScale(FLinearColor(1.0f, 0.68f, 0.36f), 0.70f);

		if (Pawn) Pawn->SetActorLocation(FVector(90.0f, 85.0f, 102.0f), false, nullptr, ETeleportType::TeleportPhysics);
		if (PC) PC->SetControlRotation(FRotator(-2.0f, -90.0f, 0.0f));

		ShowSubtitle(TEXT("Ne?! Dışarı çıkmıştım... Neden hala bu kapının önündeyim?!"), 5.5f);
	}
	else if (EscapeTurnStage == 2 && EscapeTurnTimer >= 3.5f)
	{
		Phase = EPresenceStoryPhase::Loop_Active;
		if (PC)
		{
			PC->SetIgnoreMoveInput(false);
			PC->SetIgnoreLookInput(false);
		}
	}
}

void APresenceApartmentManager::EnterLoopIteration()
{
	LoopCount++;
	SetLoopWallState(true);
	bNeckBreathPlayedThisLoop = false;
	bPeripheralShownThisLoop = false;
	PeripheralLookTimer = 0.0f;

	// Loop 2: TV turns on by itself in Salon!
	if (LoopCount == 2)
	{
		bTVStaticActive = true;
		if (TVStaticActor) TVStaticActor->SetActorHiddenInGame(false);
		if (SfxTVStatic) CompTVStatic = UGameplayStatics::SpawnSoundAtLocation(this, SfxTVStatic, FVector(795.0f, 560.0f, 100.0f), FRotator::ZeroRotator, 0.45f);
	}
	else
	{
		bTVStaticActive = false;
		if (TVStaticActor) TVStaticActor->SetActorHiddenInGame(true);
		if (CompTVStatic) CompTVStatic->Stop();
	}

	// Loop 2+: Peripheral silhouette appears at far end of corridor!
	if (LoopCount >= 2 && LoopCount <= 4 && ShadowPeripheralActor)
	{
		ShadowPeripheralActor->SetActorHiddenInGame(false);
	}
	else if (ShadowPeripheralActor)
	{
		ShadowPeripheralActor->SetActorHiddenInGame(true);
	}

	// Loop 3: Newspaper text changes, Bedroom unlocks, LoopEnd door locks until key!
	if (LoopCount == 3)
	{
		if (SubtitleWidget.IsValid())
		{
			SubtitleWidget->SetNewspaperContent(
				TEXT("6 Numaralı Dairedeki Komşu da Günlerdir Uyuyamıyor"),
				TEXT("Üst katta yaşanan trajedinin ardından alt kattaki daireden de gece saatlerinde sesler duyulduğu iddia edildi. 'Sıradaki kim?' yazılı notlar bulundu.")
			);
		}
		SetDoorState(TEXT("Door_Bedroom"), false, false, false);
		SetDoorState(TEXT("Door_LoopEnd"), false, true,  false);
		if (LoopKeyActor && !bHasLoopKey)
		{
			LoopKeyActor->SetActorHiddenInGame(false);
			LoopKeyActor->SetActorEnableCollision(true);
		}
	}
	// Loop 4: Home distortions + broken flickering lights + Intercom buzz -> Exterior figure lunges into building!
	else if (LoopCount == 4)
	{
		bLoop4FlickerActive = true;
		FlickerTime = 0.0f;
		if (PaintingTiltActor)
		{
			FRotator R = PaintingTiltActor->GetActorRotation();
			R.Roll = 18.0f;
			PaintingTiltActor->SetActorRotation(R);
		}
		if (ShadowExteriorActor)
		{
			ExtShadowStartLoc = FVector(2500.0f, 140.0f, 0.0f);
			ShadowExteriorActor->SetActorLocation(ExtShadowStartLoc);
			ShadowExteriorActor->SetActorHiddenInGame(false);
		}
		SetDoorState(TEXT("Door_Bedroom"), false, true, false);
		SetDoorState(TEXT("Door_LoopEnd"), false, true, false); // Wait for Intercom scare or escape!
		if (SfxIntercomBuzz) PlaySFXAt(SfxIntercomBuzz, FVector(170, 90, 148), 0.7f);
		ShowSubtitle(TEXT("Diafon çalıyor... Dışarıda biri mi var?"), 5.0f);
	}
	// Loop 5: "All of it was a dream" -> Sleep -> Wake up frozen time -> Kitchen shadow!
	else if (LoopCount >= 5)
	{
		bLoop4FlickerActive = false;
		bLoop5Slept = false;
		bLoop5KitchenShadowTriggered = false;
		bPanicPulseActive = false;
		if (CompMusic) CompMusic->FadeOut(1.5f, 0.0f);
		SetLightsColorAndScale(FLinearColor(1.0f, 0.68f, 0.36f), 0.65f);
		SetDoorState(TEXT("Door_Bedroom"), false, false, false);
		SetDoorState(TEXT("Door_LoopEnd"), false, true, false);
		ShowSubtitle(TEXT("Hepsi bir rüyaydı... Çok yorgunum, gidip uyuyayım."), 5.5f);
	}
	else
	{
		SetDoorState(TEXT("Door_Bedroom"), false, true,  false);
		SetDoorState(TEXT("Door_LoopEnd"), false, false, false);
	}
}

void APresenceApartmentManager::UpdateSprintAndCrouch(float DeltaTime)
{
	if (Phase == EPresenceStoryPhase::Prolog_Cinematic || Phase == EPresenceStoryPhase::Prolog_EscapeTurnaround || bInSpecialCamera || bReadingNewspaper)
	{
		if (CompBreathing && bIsSprinting)
		{
			CompBreathing->FadeOut(0.3f, 0.0f);
			bIsSprinting = false;
		}
		return;
	}

	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	ACharacter* Char = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!PC || !Char) return;

	// Left Ctrl -> Deep straight-down in-place crouch (no capsule sweep push sideways!)
	const bool bCtrlDown = PC->IsInputKeyDown(EKeys::LeftControl);
	CrouchAlpha = FMath::FInterpTo(CrouchAlpha, bCtrlDown ? 1.0f : 0.0f, DeltaTime, 10.0f);

	const bool bCrouching = (CrouchAlpha > 0.25f);
	const bool bShiftDown = PC->IsInputKeyDown(EKeys::LeftShift);
	const float Speed2D = Char->GetVelocity().Size2D();

	// Subtle organic headbob synced to walk / sprint
	float BobOffset = 0.0f;
	if (Speed2D > 25.0f && Char->GetCharacterMovement() && Char->GetCharacterMovement()->IsMovingOnGround())
	{
		const float Freq = bShiftDown ? 13.5f : 8.5f;
		const float Amp = bShiftDown ? 2.2f : 1.3f;
		HeadbobTime += DeltaTime * Freq;
		BobOffset = FMath::Sin(HeadbobTime) * Amp;
	}

	if (UCameraComponent* Cam = Char->FindComponentByClass<UCameraComponent>())
	{
		FVector Rel = Cam->GetRelativeLocation();
		Rel.Z = BaseCamZ - CrouchAlpha * 60.0f + BobOffset;
		Cam->SetRelativeLocation(Rel);
	}

	if (UCharacterMovementComponent* CMC = Char->GetCharacterMovement())
	{
		CMC->MaxWalkSpeed = bCrouching ? 115.0f : (bShiftDown ? 410.0f : 200.0f);
	}

	const bool bMovingFast = (bShiftDown && !bCrouching && Speed2D > 120.0f);
	if (bMovingFast && !bIsSprinting)
	{
		bIsSprinting = true;
		if (SfxBreathing) CompBreathing = UGameplayStatics::SpawnSound2D(this, SfxBreathing, 0.34f);
	}
	else if (!bMovingFast && bIsSprinting)
	{
		bIsSprinting = false;
		if (CompBreathing) CompBreathing->FadeOut(0.45f, 0.0f);
	}
}

void APresenceApartmentManager::UpdateDrawerAndKey(float DeltaTime)
{
	if (!BedroomDrawerActor) return;
	const float Target = bDrawerOpen ? 1.0f : 0.0f;
	if (!FMath::IsNearlyEqual(DrawerAlpha, Target, 0.005f))
	{
		DrawerAlpha = FMath::FInterpTo(DrawerAlpha, Target, DeltaTime, 6.0f);
		const FVector SlideOffset = FVector(34.0f * DrawerAlpha, 0.0f, 0.0f);
		BedroomDrawerActor->SetActorLocation(DrawerClosedLoc + SlideOffset);

		if (LoopKeyActor && !bHasLoopKey)
		{
			LoopKeyActor->SetActorLocation(DrawerClosedLoc + KeyClosedOffset + SlideOffset);
		}
	}
}

void APresenceApartmentManager::UpdateShadowsAndEvents(float DeltaTime)
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!PC || !Pawn) return;

	// 1. Peripheral Shadow disappears if looked at directly or approached
	if (ShadowPeripheralActor && !ShadowPeripheralActor->IsHidden())
	{
		FVector CamLoc; FRotator CamRot;
		PC->GetPlayerViewPoint(CamLoc, CamRot);
		const FVector ToShadow = ShadowPeripheralActor->GetActorLocation() + FVector(0, 0, 140) - CamLoc;
		const float Dist = ToShadow.Size();
		const float Dot = FVector::DotProduct(CamRot.Vector(), ToShadow.GetSafeNormal());

		if (Dot > 0.90f)
		{
			PeripheralLookTimer += DeltaTime;
		}
		if (Dist < 420.0f || PeripheralLookTimer > 0.38f)
		{
			ShadowPeripheralActor->SetActorHiddenInGame(true);
		}
	}

	// 2. Loop 4 Exterior Intercom Lunge into the apartment building!
	if (bExtShadowLunging && ShadowExteriorActor)
	{
		ExtShadowTimer += DeltaTime;
		if (ExtShadowTimer >= 1.1f)
		{
			const float T = FMath::Clamp((ExtShadowTimer - 1.1f) / 0.85f, 0.0f, 1.0f);
			// Sprints from exterior street (Y=140) straight into the building glass entrance (Y=460)
			ShadowExteriorActor->SetActorLocation(FMath::Lerp(ExtShadowStartLoc, FVector(2500.0f, 470.0f, 0.0f), T));
			if (T >= 1.0f)
			{
				bExtShadowLunging = false;
				ShadowExteriorActor->SetActorHiddenInGame(true);
				bInSpecialCamera = false;
				PC->SetIgnoreMoveInput(false);
				PC->SetIgnoreLookInput(false);
				PC->SetViewTargetWithBlend(Pawn, 0.2f);
				bPanicPulseActive = true;
				PlaySFX2D(SfxStinger, 0.70f);
				TriggerScareHeartbeat(18.0f);
				if (MusTension) CompMusic = UGameplayStatics::SpawnSound2D(this, MusTension, 0.50f);
				SetDoorState(TEXT("Door_LoopEnd"), false, false, false);
				ShowSubtitle(TEXT("BİNANIN İÇİNE GİRDİ! Çabuk koridor sonundaki kapıya koş!"), 5.5f);
			}
		}
	}

	// 3. Loop 5 Kitchen Shadow walking across the corridor into the Kitchen!
	if (bKitchenShadowWalking && ShadowKitchenActor)
	{
		KitchenShadowAlpha += DeltaTime * 1.1f;
		const FVector Start(520.0f, 237.0f, 0.0f);
		const FVector End(385.0f, 40.0f, 0.0f); // Slips right into the Kitchen doorway!
		ShadowKitchenActor->SetActorLocation(FMath::Lerp(Start, End, FMath::Clamp(KitchenShadowAlpha, 0.0f, 1.0f)));
		if (KitchenShadowAlpha >= 1.0f)
		{
			bKitchenShadowWalking = false;
			ShadowKitchenActor->SetActorHiddenInGame(true);
		}
	}
}

void APresenceApartmentManager::HandleInput()
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC) return;

	if (PC->WasInputKeyJustPressed(EKeys::SpaceBar) && Phase == EPresenceStoryPhase::Prolog_Cinematic)
	{
		FinishOpeningCinematic();
		return;
	}
	if (Phase == EPresenceStoryPhase::Prolog_Cinematic || Phase == EPresenceStoryPhase::Prolog_EscapeTurnaround)
	{
		return;
	}

	if (PC->WasInputKeyJustPressed(EKeys::E)) OnInteractPressed();
	if (PC->WasInputKeyJustPressed(EKeys::F)) OnPeepholePressed();
}

void APresenceApartmentManager::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!bPawnConfigured) ConfigurePlayerPawn();
	HandleInput();

	if (Phase == EPresenceStoryPhase::Prolog_Cinematic) UpdateCinematic(DeltaTime);
	else if (Phase == EPresenceStoryPhase::Prolog_EscapeTurnaround) UpdateEscapeTurnaround(DeltaTime);

	if (Phase == EPresenceStoryPhase::Prolog_KitchenPick && !bKitchenPhysicsSettled)
	{
		KitchenDropSettleTimer += DeltaTime;
		if (KitchenDropSettleTimer >= 1.1f)
		{
			bKitchenPhysicsSettled = true;
			for (AActor* Item : KitchenDropItems)
			{
				if (!Item || Item == HeldKitchenItem || PlacedKitchenSet.Contains(Item)) continue;
				if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Item->GetRootComponent())) SMC->SetSimulatePhysics(false);
				FVector Loc = Item->GetActorLocation();
				if (Loc.Z < 3.0f || Loc.Z > 45.0f) Loc.Z = 6.0f;
				Item->SetActorLocation(Loc);
			}
		}
	}

	UpdateHeldItem(DeltaTime);
	UpdateSprintAndCrouch(DeltaTime);
	UpdateDrawerAndKey(DeltaTime);
	UpdateShadowsAndEvents(DeltaTime);
	UpdateFootsteps(DeltaTime);
	UpdateDoors(DeltaTime);
	UpdateSplineAnimation(DeltaTime);
	UpdateSeveredHeadPeek(DeltaTime);
	UpdateFocusHint();
	CheckTriggers();

	if (bPanicPulseActive)
	{
		PanicTime += DeltaTime;
		const float Pulse = 0.45f + 0.55f * FMath::Abs(FMath::Sin(PanicTime * 5.2f));
		SetLightsColorAndScale(FLinearColor(0.95f, 0.06f, 0.06f), Pulse);
	}
	else if (bLoop4FlickerActive)
	{
		FlickerTime += DeltaTime;
		const float Wave = FMath::Sin(FlickerTime * 19.0f) * FMath::Sin(FlickerTime * 31.0f) + 0.4f * FMath::Sin(FlickerTime * 7.3f);
		const float Scale = (Wave < -0.25f) ? 0.04f : ((Wave > 0.35f) ? 1.10f : 0.45f);
		SetLightsColorAndScale(FLinearColor(1.0f, 0.68f, 0.36f), Scale);
	}

	if (LoopFallCooldown > 0.0f) LoopFallCooldown -= DeltaTime;
}

void APresenceApartmentManager::UpdateHeldItem(float DeltaTime)
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC) return;

	if (bReadingNewspaper && NewspaperActor)
	{
		FVector CamLoc; FRotator CamRot;
		PC->GetPlayerViewPoint(CamLoc, CamRot);
		NewspaperActor->SetActorLocationAndRotation(
			CamLoc + CamRot.RotateVector(FVector(38.0f, 0.0f, -4.0f)),
			FRotator(CamRot.Pitch + 65.0f, CamRot.Yaw + 180.0f, 0.0f)
		);
		return;
	}

	if (!HeldKitchenItem) return;

	FVector CamLoc; FRotator CamRot;
	PC->GetPlayerViewPoint(CamLoc, CamRot);
	HeldKitchenItem->SetActorLocationAndRotation(
		CamLoc + CamRot.RotateVector(FVector(58.0f, 22.0f, -16.0f)),
		FRotator(0.0f, CamRot.Yaw + 20.0f, 0.0f)
	);
}

void APresenceApartmentManager::UpdateFootsteps(float DeltaTime)
{
	if (Phase == EPresenceStoryPhase::Prolog_Cinematic || Phase == EPresenceStoryPhase::Prolog_EscapeTurnaround || bInSpecialCamera || bReadingNewspaper) return;

	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	ACharacter* Char = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!Char) return;

	UCharacterMovementComponent* CMC = Char->GetCharacterMovement();
	if (!CMC || !CMC->IsMovingOnGround())
	{
		bHasLastStepLoc = false;
		return;
	}

	const FVector Loc = Char->GetActorLocation();
	if (!bHasLastStepLoc)
	{
		LastStepCheckLoc = Loc;
		bHasLastStepLoc = true;
		return;
	}

	const float Dist2D = FVector::Dist2D(Loc, LastStepCheckLoc);
	LastStepCheckLoc = Loc;
	StepDistanceAcc += Dist2D;

	if (StepDistanceAcc >= 78.0f)
	{
		StepDistanceAcc = 0.0f;
		const bool bInKitchen = (Loc.X >= 185.0f && Loc.X <= 585.0f && Loc.Y < 160.0f);
		const bool bInBathroom = (Loc.X >= 825.0f && Loc.X <= 1145.0f && Loc.Y > 315.0f);
		const float Pitch = FMath::FRandRange(0.93f, 1.07f);

		if (bInKitchen || bInBathroom) PlaySFX2D(SfxStepTile[FMath::RandRange(0, 2)], 0.38f, Pitch);
		else PlaySFX2D(SfxStepWood[FMath::RandRange(0, 3)], 0.42f, Pitch);
	}
}

void APresenceApartmentManager::UpdateDoors(float DeltaTime)
{
	for (auto& Pair : Doors)
	{
		FPresenceDoorState& D = Pair.Value;
		if (!D.Actor) continue;
		if (!FMath::IsNearlyEqual(D.CurrentAngle, D.TargetAngle, 0.25f))
		{
			D.CurrentAngle = FMath::FInterpTo(D.CurrentAngle, D.TargetAngle, DeltaTime, 3.2f);
			FRotator NewRot = D.ClosedRot;
			NewRot.Yaw += D.CurrentAngle;
			D.Actor->SetActorRotation(NewRot);
		}
	}
}

void APresenceApartmentManager::UpdateSplineAnimation(float DeltaTime)
{
	if (!PatrolSpline || !SplineFollowerActor) return;
	const float SplineLen = PatrolSpline->GetSplineLength();
	if (SplineLen <= 1.0f) return;

	SplineDist = FMath::Fmod(SplineDist + 130.0f * DeltaTime, SplineLen);
	SplineFollowerActor->SetActorLocationAndRotation(
		PatrolSpline->GetLocationAtDistanceAlongSpline(SplineDist, ESplineCoordinateSpace::World),
		PatrolSpline->GetRotationAtDistanceAlongSpline(SplineDist, ESplineCoordinateSpace::World)
	);
}

void APresenceApartmentManager::UpdateSeveredHeadPeek(float DeltaTime)
{
	if (!bHeadPeeking || !SeveredHeadActor) return;
	HeadPeekAlpha = FMath::Min(1.0f, HeadPeekAlpha + DeltaTime * 4.5f);
	SeveredHeadActor->SetActorLocation(FMath::Lerp(HeadHiddenLoc, HeadPeekLoc, HeadPeekAlpha));
}

void APresenceApartmentManager::UpdateFocusHint()
{
	FocusedActor = nullptr;
	FocusedHint.Empty();

	if (Phase == EPresenceStoryPhase::Prolog_Cinematic || Phase == EPresenceStoryPhase::Prolog_EscapeTurnaround)
	{
		if (SubtitleWidget.IsValid()) SubtitleWidget->SetInteractHint(TEXT(""));
		return;
	}

	if (bReadingNewspaper)
	{
		if (SubtitleWidget.IsValid()) SubtitleWidget->SetInteractHint(TEXT("[E] Gazeteyi Yerine Koy"));
		return;
	}

	if (bInSpecialCamera)
	{
		if (SubtitleWidget.IsValid()) SubtitleWidget->SetInteractHint(bExtShadowLunging ? TEXT("") : TEXT("[E / F] Geri Çekil"));
		return;
	}

	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC) return;

	FVector CamLoc; FRotator CamRot;
	PC->GetPlayerViewPoint(CamLoc, CamRot);

	const FVector End = CamLoc + CamRot.Vector() * 310.0f;
	FHitResult Hit;
	FCollisionQueryParams Params;
	if (APawn* Pawn = PC->GetPawn()) Params.AddIgnoredActor(Pawn);
	if (HeldKitchenItem) Params.AddIgnoredActor(HeldKitchenItem);

	bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, CamLoc, End, ECC_Visibility, Params);
	if (!bHit)
	{
		bHit = GetWorld()->SweepSingleByChannel(Hit, CamLoc, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(18.0f), Params);
	}

	if (bHit)
	{
		AActor* HitActor = Hit.GetActor();
		if (HitActor)
		{
			if (HitActor == CoatRack && !bCoatHung && Phase == EPresenceStoryPhase::Prolog_Entry)
			{
				FocusedActor = HitActor;
				FocusedHint = TEXT("[E] Ceketi As");
			}
			else if (HitActor == Bed && (Phase == EPresenceStoryPhase::Prolog_Entry || (Phase == EPresenceStoryPhase::Loop_Active && LoopCount >= 5 && !bLoop5Slept)))
			{
				FocusedActor = HitActor;
				FocusedHint = TEXT("[E] Uyu");
			}
			else if (HitActor == IntercomActor)
			{
				FocusedActor = HitActor;
				FocusedHint = TEXT("[E] Diafona Bak");
			}
			else if (HitActor == NewspaperActor)
			{
				FocusedActor = HitActor;
				FocusedHint = TEXT("[E] Gazeteyi Oku");
			}
			else if (HitActor == BedroomDrawerActor)
			{
				FocusedActor = HitActor;
				FocusedHint = bDrawerOpen ? TEXT("[E] Çekmeceyi Kapat") : TEXT("[E] Çekmeceyi Aç");
			}
			else if (HitActor == LoopKeyActor && LoopCount >= 3 && !bHasLoopKey)
			{
				FocusedActor = HitActor;
				FocusedHint = TEXT("[E] Anahtarı Al");
			}
			else if (Phase == EPresenceStoryPhase::Prolog_KitchenPick && !HeldKitchenItem && KitchenDropItems.Contains(HitActor) && !PlacedKitchenSet.Contains(HitActor))
			{
				FocusedActor = HitActor;
				FocusedHint = TEXT("[E] Yerden Al");
			}
			else if (Phase == EPresenceStoryPhase::Prolog_KitchenPick && HeldKitchenItem != nullptr &&
				((PlaceSlots.Contains(HitActor) && !OccupiedSlots.Contains(HitActor)) || HitActor == KitchenTableActor || HitActor == KitchenCounterActor))
			{
				if (PlaceSlots.Contains(HitActor) && !OccupiedSlots.Contains(HitActor)) FocusedActor = HitActor;
				else
				{
					for (AActor* Slot : PlaceSlots)
					{
						if (Slot && !OccupiedSlots.Contains(Slot)) { FocusedActor = Slot; break; }
					}
					if (!FocusedActor.IsValid()) FocusedActor = HitActor;
				}
				FocusedHint = TEXT("[E] Masaya Yerleştir");
			}
			else
			{
				for (const auto& Pair : Doors)
				{
					if (Pair.Value.Actor == HitActor)
					{
						FocusedActor = HitActor;
						if (Pair.Key == TEXT("Door_Front"))
						{
							FocusedHint = Pair.Value.bLocked
								? TEXT("[E] Kilitli  |  [F] Dürbüne Bak")
								: TEXT("[E] Kapıyı Aç  |  [F] Dürbüne Bak");
						}
						else if (Pair.Key == TEXT("Door_LoopEnd") && Pair.Value.bLocked)
						{
							FocusedHint = bHasLoopKey ? TEXT("[E] Anahtarla Aç") : TEXT("[E] Kapı Kilitli");
						}
						else
						{
							FocusedHint = Pair.Value.bLocked ? TEXT("[E] Kapı (Kilitli)") : TEXT("[E] Kapıyı Aç / Kapat");
						}
						break;
					}
				}
			}
		}
	}

	if (SubtitleWidget.IsValid()) SubtitleWidget->SetInteractHint(FocusedHint);
}

void APresenceApartmentManager::CheckTriggers()
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn) return;

	const FVector PlayerLoc = Pawn->GetActorLocation();

	if (Phase == EPresenceStoryPhase::Prolog_Awake0100 && PlayerLoc.Y > 175.0f)
	{
		TriggerKitchenItemsDrop();
	}

	if (Phase == EPresenceStoryPhase::Prolog_GoBathroom && PlayerLoc.X > 520.0f && PlayerLoc.Y > 165.0f)
	{
		TriggerBathroomScare();
	}

	// Loop 2: TV static stops when player enters Salon
	if (Phase == EPresenceStoryPhase::Loop_Active && bTVStaticActive && PlayerLoc.Y > 380.0f)
	{
		bTVStaticActive = false;
		if (TVStaticActor) TVStaticActor->SetActorHiddenInGame(true);
		if (CompTVStatic) CompTVStatic->FadeOut(0.4f, 0.0f);
		ShowSubtitle(TEXT("Televizyon kendi kendine mi açıldı?!"), 3.5f);
	}

	// Psychological Neck-Breath Audio Trap right behind player in corridor!
	if (Phase == EPresenceStoryPhase::Loop_Active && !bNeckBreathPlayedThisLoop && PlayerLoc.X > 560.0f && PlayerLoc.Y > 160.0f && PlayerLoc.Y < 320.0f)
	{
		bNeckBreathPlayedThisLoop = true;
		const FVector BehindLoc = PlayerLoc - Pawn->GetActorForwardVector() * 75.0f;
		PlaySFXAt(SfxNeckBreath, BehindLoc, 0.85f);
	}

	// Loop 3: Wall clock drops off corridor wall
	if (Phase == EPresenceStoryPhase::Loop_Active && LoopCount >= 3 && !bClockDropped && PlayerLoc.X > 380.0f)
	{
		TriggerClockFall();
	}

	// Loop 5: After sleeping & waking up, leaving bedroom reveals dark figure entering Kitchen!
	if (Phase == EPresenceStoryPhase::Loop_Active && LoopCount >= 5 && bLoop5Slept && !bLoop5KitchenShadowTriggered && PlayerLoc.Y > 175.0f)
	{
		bLoop5KitchenShadowTriggered = true;
		SetDoorState(TEXT("Door_Kitchen"), true, false, true);
		if (ShadowKitchenActor)
		{
			ShadowKitchenActor->SetActorLocation(FVector(520.0f, 237.0f, 0.0f));
			ShadowKitchenActor->SetActorHiddenInGame(false);
			bKitchenShadowWalking = true;
			KitchenShadowAlpha = 0.0f;
		}
		PlaySFXAt(SfxHeadWhisper, FVector(450.0f, 160.0f, 150.0f), 0.70f);
		TriggerScareHeartbeat(18.0f);
		ShowSubtitle(TEXT("Az önce mutfağa giren kimdi?!"), 5.0f);
	}

	if (Phase == EPresenceStoryPhase::Loop_Active && LoopFallCooldown <= 0.0f && NextLoopPropIndex < LoopScatterProps.Num())
	{
		if (PlayerLoc.X > 360.0f)
		{
			TriggerRandomLoopFall();
			LoopFallCooldown = 6.0f;
		}
	}
}

void APresenceApartmentManager::TriggerClockFall()
{
	bClockDropped = true;
	if (CompClockTick) CompClockTick->Stop();
	if (WallClockActor)
	{
		if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(WallClockActor->GetRootComponent()))
		{
			SMC->SetSimulatePhysics(true);
			SMC->AddImpulse(FVector(20.0f, -60.0f, -40.0f), NAME_None, true);
		}
		PlaySFXAt(SfxFallWood, WallClockActor->GetActorLocation(), 0.75f);
		PlaySFXAt(SfxFallCeramic, WallClockActor->GetActorLocation(), 0.50f);
	}
	ShowSubtitle(TEXT("Saat... duvardan düştü?!"), 4.5f);
}

void APresenceApartmentManager::ToggleCameraView(AActor* TargetCam, bool bEnter, const FString& ExitHint)
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC) return;

	if (bEnter && TargetCam)
	{
		bInSpecialCamera = true;
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		PC->SetViewTargetWithBlend(TargetCam, 0.2f);
		ShowSubtitle(ExitHint, 4.0f);
	}
	else
	{
		bInSpecialCamera = false;
		PC->SetIgnoreMoveInput(false);
		PC->SetIgnoreLookInput(false);
		if (APawn* Pawn = PC->GetPawn()) PC->SetViewTargetWithBlend(Pawn, 0.2f);
	}
}

void APresenceApartmentManager::OnPeepholePressed()
{
	if (Phase == EPresenceStoryPhase::Prolog_Cinematic || Phase == EPresenceStoryPhase::Prolog_EscapeTurnaround || bReadingNewspaper || bExtShadowLunging) return;

	if (bInSpecialCamera)
	{
		PlaySFX2D(SfxPeepholeClick, 0.55f);
		ToggleCameraView(nullptr, false, TEXT(""));
		return;
	}

	if (FocusedActor.IsValid() && Doors.Contains(TEXT("Door_Front")) && FocusedActor.Get() == Doors[TEXT("Door_Front")].Actor)
	{
		PlaySFX2D(SfxPeepholeClick, 0.65f);
		ToggleCameraView(CamPeephole, true, TEXT("Merdiven boşluğu bomboş... Kimse yok."));
	}
}

void APresenceApartmentManager::OnInteractPressed()
{
	if (bReadingNewspaper && NewspaperActor)
	{
		bReadingNewspaper = false;
		NewspaperActor->SetActorLocationAndRotation(NewspaperOrigLoc, NewspaperOrigRot);
		NewspaperActor->SetActorEnableCollision(true);
		if (SubtitleWidget.IsValid()) SubtitleWidget->SetNewspaperVisible(false);
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetIgnoreMoveInput(false);
		PlaySFX2D(SfxFallBook, 0.35f);
		return;
	}

	if (bInSpecialCamera)
	{
		if (bExtShadowLunging) return;
		PlaySFX2D(SfxPeepholeClick, 0.50f);
		ToggleCameraView(nullptr, false, TEXT(""));
		return;
	}

	AActor* Target = FocusedActor.Get();
	if (!Target) return;

	if (Target == CoatRack && !bCoatHung)
	{
		bCoatHung = true;
		if (HangingCoatActor) HangingCoatActor->SetActorHiddenInGame(false);
		PlaySFXAt(SfxCoatRustle, CoatRack->GetActorLocation(), 0.70f);
		ShowSubtitle(TEXT("Ceketi astım. Şimdi yatak odasına gideyim, gözlerim kapanıyor."), 4.5f);
	}
	else if (Target == IntercomActor)
	{
		PlaySFXAt(SfxIntercomBuzz, IntercomActor->GetActorLocation(), 0.65f);
		if (LoopCount == 4 && !bLoop4IntercomChecked)
		{
			bLoop4IntercomChecked = true;
			bExtShadowLunging = true;
			ExtShadowTimer = 0.0f;
			ToggleCameraView(CamIntercom, true, TEXT("Dışarıda biri duruyor... BİNANIN İÇİNE KOŞUYOR!"));
		}
		else
		{
			ToggleCameraView(CamIntercom, true, TEXT("Dışarıda hala polis aracı bekliyor..."));
		}
	}
	else if (Target == NewspaperActor)
	{
		bReadingNewspaper = true;
		NewspaperOrigLoc = NewspaperActor->GetActorLocation();
		NewspaperOrigRot = NewspaperActor->GetActorRotation();
		NewspaperActor->SetActorEnableCollision(false);
		if (SubtitleWidget.IsValid()) SubtitleWidget->SetNewspaperVisible(true);
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetIgnoreMoveInput(true);
		PlaySFX2D(SfxFallBook, 0.40f);
	}
	else if (Target == BedroomDrawerActor)
	{
		bDrawerOpen = !bDrawerOpen;
		PlaySFXAt(SfxDoorCreak[0], BedroomDrawerActor->GetActorLocation(), 0.45f, 1.35f);
		if (bDrawerOpen && LoopCount >= 3 && !bHasLoopKey)
		{
			ShowSubtitle(TEXT("Çekmecenin içinde bir anahtar var!"), 4.0f);
		}
	}
	else if (Target == LoopKeyActor && LoopCount >= 3 && !bHasLoopKey)
	{
		bHasLoopKey = true;
		LoopKeyActor->SetActorHiddenInGame(true);
		LoopKeyActor->SetActorEnableCollision(false);
		PlaySFX2D(SfxDoorUnlock, 0.75f);
		ShowSubtitle(TEXT("Anahtarı aldım! Şimdi koridor sonundaki kilitli kapıyı açabilirim."), 5.0f);
	}
	else if (Target == Bed && (Phase == EPresenceStoryPhase::Prolog_Entry || (Phase == EPresenceStoryPhase::Loop_Active && LoopCount >= 5 && !bLoop5Slept)))
	{
		const bool bIsLoop5Sleep = (Phase == EPresenceStoryPhase::Loop_Active && LoopCount >= 5);
		PlaySFXAt(SfxBedRustle, Bed->GetActorLocation(), 0.75f);
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0.0f, 1.0f, 0.8f, FLinearColor::Black, false, true);
		}
		ShowSubtitle(TEXT("..."), 1.6f);

		GetWorldTimerManager().SetTimer(WakeTimerHandle, [this, bIsLoop5Sleep]()
		{
			if (bIsLoop5Sleep)
			{
				bLoop5Slept = true;
				ShowSubtitle(TEXT("Zaman hiç geçmemiş... Saat hala aynı. Koridora bakayım."), 5.0f);
			}
			else
			{
				Phase = EPresenceStoryPhase::Prolog_Awake0100;
				ShowSubtitle(TEXT("Saat 01:00... Lavaboya gitmem lazım."), 4.8f);
			}

			if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1.0f, 0.0f, 1.0f, FLinearColor::Black, false, false);
			}
		}, 1.5f, false);
	}
	else if (Phase == EPresenceStoryPhase::Prolog_KitchenPick && !HeldKitchenItem && KitchenDropItems.Contains(Target) && !PlacedKitchenSet.Contains(Target))
	{
		HeldKitchenItem = Target;
		if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(HeldKitchenItem->GetRootComponent())) SMC->SetSimulatePhysics(false);
		HeldKitchenItem->SetActorEnableCollision(false);
		for (AActor* Slot : PlaceSlots)
		{
			if (Slot && !OccupiedSlots.Contains(Slot))
			{
				Slot->SetActorHiddenInGame(false);
				Slot->SetActorEnableCollision(true);
			}
		}
		PlaySFX2D(SfxCoatRustle, 0.35f);
		ShowSubtitle(TEXT("Aldım. Masadaki parlayan alanlardan birine [E] ile yerleştireyim."), 4.0f);
	}
	else if (Phase == EPresenceStoryPhase::Prolog_KitchenPick && HeldKitchenItem != nullptr &&
		(PlaceSlots.Contains(Target) || Target == KitchenTableActor || Target == KitchenCounterActor))
	{
		AActor* TargetSlot = (PlaceSlots.Contains(Target) && !OccupiedSlots.Contains(Target)) ? Target : nullptr;
		if (!TargetSlot)
		{
			for (AActor* Slot : PlaceSlots)
			{
				if (Slot && !OccupiedSlots.Contains(Slot)) { TargetSlot = Slot; break; }
			}
		}

		const FVector SpotLoc = TargetSlot
			? TargetSlot->GetActorLocation()
			: (KitchenTableActor ? KitchenTableActor->GetActorLocation() + FVector((PlacedKitchenItems - 1) * 32.0f, 0.0f, 78.0f) : Target->GetActorLocation());

		HeldKitchenItem->SetActorLocation(SpotLoc + FVector(0.0f, 0.0f, 1.5f));
		HeldKitchenItem->SetActorRotation(FRotator::ZeroRotator);
		HeldKitchenItem->SetActorEnableCollision(true);
		PlacedKitchenSet.Add(HeldKitchenItem);
		HeldKitchenItem = nullptr;
		PlacedKitchenItems++;

		if (TargetSlot)
		{
			OccupiedSlots.Add(TargetSlot);
			TargetSlot->SetActorHiddenInGame(true);
			TargetSlot->SetActorEnableCollision(false);
		}
		for (AActor* Slot : PlaceSlots)
		{
			if (Slot) { Slot->SetActorHiddenInGame(true); Slot->SetActorEnableCollision(false); }
		}

		PlaySFXAt(SfxFallBook, SpotLoc, 0.40f);
		if (PlacedKitchenItems >= 3)
		{
			Phase = EPresenceStoryPhase::Prolog_GoBathroom;
			ShowSubtitle(TEXT("Hepsini masaya yerleştirdim (3/3)... Şimdi lavaboya gideyim."), 4.8f);
		}
		else
		{
			ShowSubtitle(FString::Printf(TEXT("Yerleştirildi (%d/3). Yerdeki diğer eşyayı da alayım."), PlacedKitchenItems), 4.0f);
		}
	}
	else
	{
		for (const auto& Pair : Doors)
		{
			if (Pair.Value.Actor != Target) continue;

			const FName Key = Pair.Key;
			if (Key == TEXT("Door_Front"))
			{
				if (Phase == EPresenceStoryPhase::Prolog_PanicEscape)
				{
					StartEscapeTurnaround();
				}
				else if (Pair.Value.bLocked)
				{
					PlaySFXAt(SfxDoorLocked, Target->GetActorLocation(), 0.75f);
					ShowSubtitle(TEXT("Kapı kilitli... Geri dönemiyorum. [F] ile dürbünden bakabilirim."), 4.5f);
				}
				else
				{
					PlaySFXAt(SfxDoorLocked, Target->GetActorLocation(), 0.65f);
					ShowSubtitle(TEXT("Bu saatte dışarı çıkacak halim yok."), 3.0f);
				}
				return;
			}
			else if (Key == TEXT("Door_LoopEnd") && Phase == EPresenceStoryPhase::Loop_Active)
			{
				if (Pair.Value.bLocked)
				{
					if (LoopCount == 3 && bHasLoopKey)
					{
						bHasLoopKey = false;
						SetDoorState(TEXT("Door_LoopEnd"), false, false, false);
						PlaySFXAt(SfxDoorUnlock, Target->GetActorLocation(), 0.85f);
						PlaySFXAt(SfxDoorCreak[0], Target->GetActorLocation(), 0.85f);
						EnterLoopIteration();
						TeleportToEntry(false, 90.0f);
					}
					else if (LoopCount == 4 && !bLoop4IntercomChecked)
					{
						PlaySFXAt(SfxDoorLocked, Target->GetActorLocation(), 0.80f);
						ShowSubtitle(TEXT("Önce girişteki diafona bakmalıyım..."), 4.0f);
					}
					else if (LoopCount >= 5)
					{
						PlaySFXAt(SfxDoorLocked, Target->GetActorLocation(), 0.80f);
						ShowSubtitle(TEXT("Önce yatak odasına gidip uyumalıyım..."), 4.0f);
					}
					else
					{
						PlaySFXAt(SfxDoorLocked, Target->GetActorLocation(), 0.80f);
						ShowSubtitle(TEXT("Kapı kilitli! Yatak odasındaki çekmecede anahtar olabilir..."), 4.8f);
					}
				}
				else
				{
					PlaySFXAt(SfxDoorCreak[0], Target->GetActorLocation(), 0.85f);
					EnterLoopIteration();
					TeleportToEntry(false, 90.0f);
					if (LoopCount == 2)
					{
						ShowSubtitle(TEXT("Döngü 2... Salondan bir cızırtı geliyor."), 4.5f);
					}
					else if (LoopCount == 3)
					{
						ShowSubtitle(TEXT("Döngü 3... Yine girişteyim. Sanki bir şeyler değişti."), 5.0f);
					}
					else if (LoopCount < 4)
					{
						ShowSubtitle(FString::Printf(TEXT("Döngü %d... Yine kendi evimin girişindeyim."), LoopCount), 4.5f);
					}
				}
				return;
			}
			else
			{
				if (Pair.Value.bLocked)
				{
					PlaySFXAt(SfxDoorLocked, Target->GetActorLocation(), 0.75f);
					ShowSubtitle(TEXT("Kapı kilitli..."), 3.5f);
				}
				else
				{
					ToggleDoor(Key);
				}
				return;
			}
		}
	}
}

void APresenceApartmentManager::ToggleDoor(FName DoorKey)
{
	FPresenceDoorState* D = Doors.Find(DoorKey);
	if (!D) return;
	SetDoorState(DoorKey, !D->bIsOpen, D->bLocked, true);
}

void APresenceApartmentManager::SetDoorState(FName DoorKey, bool bOpen, bool bLocked, bool bPlaySound)
{
	FPresenceDoorState* D = Doors.Find(DoorKey);
	if (!D || !D->Actor) return;

	const bool bChanged = (D->bIsOpen != bOpen);
	D->bIsOpen = bOpen;
	D->bLocked = bLocked;
	D->TargetAngle = bOpen ? D->OpenYawDelta : 0.0f;

	if (bPlaySound && bChanged)
	{
		if (bOpen) PlaySFXAt(SfxDoorCreak[FMath::RandRange(0, 2)], D->Actor->GetActorLocation(), 0.80f);
		else PlaySFXAt(SfxDoorClose, D->Actor->GetActorLocation(), 0.75f);
	}
}

void APresenceApartmentManager::TriggerKitchenItemsDrop()
{
	Phase = EPresenceStoryPhase::Prolog_KitchenPick;
	HeldKitchenItem = nullptr;
	PlacedKitchenSet.Empty();
	OccupiedSlots.Empty();
	PlacedKitchenItems = 0;
	KitchenDropSettleTimer = 0.0f;
	bKitchenPhysicsSettled = false;

	for (int32 i = 0; i < KitchenDropItems.Num(); ++i)
	{
		AActor* Item = KitchenDropItems[i];
		if (!Item) continue;
		Item->SetActorHiddenInGame(false);
		Item->SetActorEnableCollision(true);
		Item->SetActorLocation(FVector(335.0f + i * 52.0f, -85.0f + (i % 2) * 30.0f, 35.0f));
		if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Item->GetRootComponent()))
		{
			SMC->SetLinearDamping(3.0f);
			SMC->SetAngularDamping(3.0f);
			SMC->SetSimulatePhysics(true);
			SMC->AddImpulse(FVector(FMath::FRandRange(-20.0f, 30.0f), 45.0f, -40.0f), NAME_None, true);
		}
	}

	PlaySFXAt(SfxPanDrop, FVector(385.0f, -90.0f, 40.0f), 0.65f);
	PlaySFXAt(SfxFallCeramic, FVector(425.0f, -80.0f, 40.0f), 0.55f);
	ShowSubtitle(TEXT("Mutfaktan ses geldi! Bardak, tava, tencere yere düşmüş..."), 5.2f);
}

void APresenceApartmentManager::TriggerBathroomScare()
{
	Phase = EPresenceStoryPhase::Prolog_PanicEscape;
	bPanicPulseActive = true;
	PanicTime = 0.0f;

	SetDoorState(TEXT("Door_Bathroom"), true, false, true);

	if (SeveredHeadActor)
	{
		SeveredHeadActor->SetActorHiddenInGame(false);
		bHeadPeeking = true;
		HeadPeekAlpha = 0.0f;
	}
	if (ScareRimLight && ScareRimLight->PointLightComponent) ScareRimLight->PointLightComponent->SetIntensity(28.0f);

	PlaySFX2D(SfxStinger, 0.65f);
	TriggerScareHeartbeat(18.0f);
	if (SeveredHeadActor) PlaySFXAt(SfxHeadWhisper, SeveredHeadActor->GetActorLocation(), 0.55f);

	USoundBase* ScareTrack = MusUserScare ? MusUserScare.Get() : MusTension.Get();
	if (ScareTrack) CompMusic = UGameplayStatics::SpawnSound2D(this, ScareTrack, 0.58f);
	if (SfxSiren) CompSiren = UGameplayStatics::SpawnSound2D(this, SfxSiren, 0.14f);

	for (int32 i = 0; i < ScatterProps.Num(); ++i)
	{
		AActor* Prop = ScatterProps[i];
		if (!Prop) continue;
		if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Prop->GetRootComponent()))
		{
			SMC->SetSimulatePhysics(true);
			SMC->AddImpulse(FVector(FMath::FRandRange(-180.0f, 180.0f), FMath::FRandRange(-180.0f, 180.0f), 160.0f), NAME_None, true);
			PlaySFXAt(i % 2 == 0 ? SfxFallCeramic : SfxFallBook, Prop->GetActorLocation(), 0.65f);
		}
	}

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0.85f, 0.0f, 0.7f, FLinearColor(0.45f, 0.01f, 0.01f), false, false);
	}

	ShowSubtitle(TEXT("Banyodan... KOPMUŞ BİR KAFA FIRLADI! EVDEN KAÇ!"), 6.0f);
}

void APresenceApartmentManager::TriggerRandomLoopFall()
{
	if (NextLoopPropIndex >= LoopScatterProps.Num()) return;
	AActor* Prop = LoopScatterProps[NextLoopPropIndex++];
	if (!Prop) return;

	if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Prop->GetRootComponent()))
	{
		SMC->SetSimulatePhysics(true);
		SMC->AddImpulse(FVector(FMath::FRandRange(-120.0f, 120.0f), FMath::FRandRange(-120.0f, 120.0f), 80.0f), NAME_None, true);
		USoundBase* FallSfx = (NextLoopPropIndex % 3 == 0) ? SfxFallWood : ((NextLoopPropIndex % 2 == 0) ? SfxFallCeramic : SfxFallBook);
		PlaySFXAt(FallSfx, Prop->GetActorLocation(), 0.75f);
	}
}

void APresenceApartmentManager::TeleportToEntry(bool bIncrementLoop, float YawDeg)
{
	if (bIncrementLoop) LoopCount++;

	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC) return;

	const FRotator Rot(0.0f, YawDeg, 0.0f);
	if (APawn* Pawn = PC->GetPawn())
	{
		Pawn->SetActorLocationAndRotation(EntrySpawnLocation, Rot, false, nullptr, ETeleportType::TeleportPhysics);
		if (ACharacter* Char = Cast<ACharacter>(Pawn))
		{
			if (UCharacterMovementComponent* CMC = Char->GetCharacterMovement()) CMC->StopMovementImmediately();
		}
	}
	PC->SetControlRotation(Rot);
}

void APresenceApartmentManager::SetLoopWallState(bool bShowLoopDoor)
{
	if (LoopWallCover)
	{
		LoopWallCover->SetActorHiddenInGame(bShowLoopDoor);
		LoopWallCover->SetActorEnableCollision(!bShowLoopDoor);
	}
	if (auto* D = Doors.Find(TEXT("Door_LoopEnd")))
	{
		if (D->Actor)
		{
			D->Actor->SetActorHiddenInGame(!bShowLoopDoor);
			D->Actor->SetActorEnableCollision(bShowLoopDoor);
		}
	}
}

void APresenceApartmentManager::SetLightsColorAndScale(const FLinearColor& Color, float IntensityScale)
{
	for (APointLight* Light : ApartmentLights)
	{
		if (!Light || !Light->PointLightComponent) continue;
		const float* BaseIntensity = BaseLightIntensities.Find(Light);
		const float Intensity = BaseIntensity ? (*BaseIntensity * IntensityScale) : 10.0f;
		Light->PointLightComponent->SetIntensity(Intensity);
		Light->PointLightComponent->SetLightColor(Color);
	}
}

void APresenceApartmentManager::PlaySFX2D(USoundBase* Sound, float Volume, float Pitch)
{
	if (Sound) UGameplayStatics::PlaySound2D(this, Sound, Volume, Pitch);
}

void APresenceApartmentManager::PlaySFXAt(USoundBase* Sound, const FVector& Loc, float Volume, float Pitch)
{
	if (Sound) UGameplayStatics::PlaySoundAtLocation(this, Sound, Loc, Volume, Pitch);
}

void APresenceApartmentManager::TriggerScareHeartbeat(float Duration)
{
	if (!SfxHeartbeat) return;
	if (CompHeartbeat && CompHeartbeat->IsPlaying())
	{
		CompHeartbeat->Stop();
	}
	CompHeartbeat = UGameplayStatics::SpawnSound2D(this, SfxHeartbeat, 0.72f);
	GetWorldTimerManager().ClearTimer(HeartbeatStopTimerHandle);
	GetWorldTimerManager().SetTimer(HeartbeatStopTimerHandle, [this]()
	{
		if (CompHeartbeat && CompHeartbeat->IsPlaying())
		{
			CompHeartbeat->FadeOut(1.5f, 0.0f);
		}
	}, Duration, false);
}

void APresenceApartmentManager::ShowSubtitle(const FString& Text, float Duration)
{
	if (SubtitleWidget.IsValid()) SubtitleWidget->SetSubtitleText(Text);

	GetWorldTimerManager().ClearTimer(SubtitleTimerHandle);
	if (Duration > 0.0f)
	{
		GetWorldTimerManager().SetTimer(SubtitleTimerHandle, this, &APresenceApartmentManager::HideSubtitle, Duration, false);
	}
}

void APresenceApartmentManager::HideSubtitle()
{
	if (SubtitleWidget.IsValid()) SubtitleWidget->SetSubtitleText(TEXT(""));
}
