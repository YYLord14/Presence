#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PresenceApartmentManager.generated.h"

class APointLight;
class UAudioComponent;
class USoundBase;
class USplineComponent;
class SPresenceSubtitleOverlay;
class SWidget;

UENUM(BlueprintType)
enum class EPresenceStoryPhase : uint8
{
	Prolog_Cinematic,        // Police car -> Door #8 police tape -> zoom & fade + door slam -> inside apartment
	Prolog_Entry,            // Hang coat on empty rack & go to bedroom
	Prolog_Awake0100,        // Woke up at 01:00 -> leaving bedroom drops 3 kitchen items (cup, pan, pot)
	Prolog_KitchenPick,      // Pick up each item into hand & place into 3 table slots (3/3)
	Prolog_GoBathroom,       // Walking in corridor toward bathroom -> severed head peeks out + user music!
	Prolog_PanicEscape,      // Run to front door to escape
	Prolog_EscapeTurnaround, // Walk out into identical corridor turn -> door slams & locks -> snap inside looking at door!
	Loop_Active              // Loops 1-5: peripheral scare, neck breath, TV static, Loop 3 clock+key, Loop 4 intercom lunge, Loop 5 dream sleep -> kitchen shadow
};

USTRUCT()
struct FPresenceDoorState
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<AActor> Actor = nullptr;

	FRotator ClosedRot = FRotator::ZeroRotator;
	float OpenYawDelta = 92.0f;
	float TargetAngle = 0.0f;
	float CurrentAngle = 0.0f;
	bool bIsOpen = false;
	bool bLocked = false;
};

/**
 * Complete C++ story, footsteps, headbob, sprint/breathing, crouch, readable newspaper,
 * peripheral shadow, neck-breath trap, Loop 2 TV static, Loop 3 clock+key,
 * Loop 4 intercom exterior lunge, Loop 5 dream wake -> kitchen shadow, and loop manager.
 */
UCLASS()
class PRESENCE_API APresenceApartmentManager : public AActor
{
	GENERATED_BODY()

public:
	APresenceApartmentManager();

	virtual void Tick(float DeltaTime) override;

	UFUNCTION(BlueprintCallable, Category = "Presence")
	void ShowSubtitle(const FString& Text, float Duration = 4.5f);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Presence|Spline")
	TObjectPtr<USplineComponent> PatrolSpline;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void LoadAudioAssets();
	void CacheSceneActors();
	void ConfigurePlayerPawn();
	void HandleInput();
	void UpdateSprintAndCrouch(float DeltaTime);
	void UpdateDrawerAndKey(float DeltaTime);
	void UpdateShadowsAndEvents(float DeltaTime);
	void OnInteractPressed();
	void OnPeepholePressed();
	void UpdateFocusHint();
	void UpdateHeldItem(float DeltaTime);
	void UpdateFootsteps(float DeltaTime);
	void UpdateDoors(float DeltaTime);
	void UpdateSplineAnimation(float DeltaTime);
	void UpdateSeveredHeadPeek(float DeltaTime);
	void UpdateCinematic(float DeltaTime);
	void UpdateEscapeTurnaround(float DeltaTime);
	void CheckTriggers();

	void StartOpeningCinematic();
	void FinishOpeningCinematic();
	void StartEscapeTurnaround();
	void EnterLoopIteration();

	void ToggleDoor(FName DoorKey);
	void SetDoorState(FName DoorKey, bool bOpen, bool bLocked, bool bPlaySound = true);
	void SetLoopWallState(bool bShowLoopDoor);
	void TriggerKitchenItemsDrop();
	void TriggerBathroomScare();
	void TriggerClockFall();
	void TriggerRandomLoopFall();
	void TeleportToEntry(bool bIncrementLoop, float YawDeg = 90.0f);
	void SetLightsColorAndScale(const FLinearColor& Color, float IntensityScale);
	void ToggleCameraView(AActor* TargetCam, bool bEnter, const FString& ExitHint);

	void PlaySFX2D(USoundBase* Sound, float Volume = 1.0f, float Pitch = 1.0f);
	void PlaySFXAt(USoundBase* Sound, const FVector& Loc, float Volume = 1.0f, float Pitch = 1.0f);
	void TriggerScareHeartbeat(float Duration = 18.0f);
	void HideSubtitle();

	EPresenceStoryPhase Phase = EPresenceStoryPhase::Prolog_Entry;
	int32 LoopCount = 0;
	bool bCoatHung = false;
	bool bPanicPulseActive = false;
	bool bLoop4FlickerActive = false;
	float PanicTime = 0.0f;
	float FlickerTime = 0.0f;
	float SplineDist = 0.0f;
	float LoopFallCooldown = 0.0f;
	int32 NextLoopPropIndex = 0;
	bool bPawnConfigured = false;

	// Crouch, headbob & sprint state
	float BaseCamZ = 60.0f;
	float BaseCapsuleHalfHeight = 88.0f;
	float CrouchAlpha = 0.0f;
	float HeadbobTime = 0.0f;
	bool bIsSprinting = false;

	// Footsteps tracking
	FVector LastStepCheckLoc = FVector::ZeroVector;
	bool bHasLastStepLoc = false;
	float StepDistanceAcc = 0.0f;

	// 3 fallen kitchen items tracking
	UPROPERTY() TObjectPtr<AActor> HeldKitchenItem;
	TSet<AActor*> PlacedKitchenSet;
	TSet<AActor*> OccupiedSlots;
	int32 PlacedKitchenItems = 0;
	float KitchenDropSettleTimer = 0.0f;
	bool bKitchenPhysicsSettled = false;

	// Newspaper read state
	bool bReadingNewspaper = false;
	FVector NewspaperOrigLoc = FVector::ZeroVector;
	FRotator NewspaperOrigRot = FRotator::ZeroRotator;

	// Loop 1-5 Psychological Events
	bool bNeckBreathPlayedThisLoop = false;
	bool bPeripheralShownThisLoop = false;
	float PeripheralLookTimer = 0.0f;
	bool bTVStaticActive = false;

	bool bClockDropped = false;
	bool bDrawerOpen = false;
	float DrawerAlpha = 0.0f;
	FVector DrawerClosedLoc = FVector::ZeroVector;
	FVector KeyClosedOffset = FVector::ZeroVector;
	bool bHasLoopKey = false;

	// Loop 4 Intercom exterior lunge
	bool bLoop4IntercomChecked = false;
	bool bExtShadowLunging = false;
	float ExtShadowTimer = 0.0f;
	FVector ExtShadowStartLoc = FVector::ZeroVector;

	// Loop 5 Dream sleep -> Kitchen shadow
	bool bLoop5Slept = false;
	bool bLoop5KitchenShadowTriggered = false;
	bool bKitchenShadowWalking = false;
	float KitchenShadowAlpha = 0.0f;

	// Severed head peek animation
	bool bHeadPeeking = false;
	float HeadPeekAlpha = 0.0f;
	FVector HeadHiddenLoc = FVector::ZeroVector;
	FVector HeadPeekLoc = FVector::ZeroVector;

	// Special camera / opening cinematic / escape turnaround
	bool bInSpecialCamera = false;
	float CinematicTimer = 0.0f;
	int32 CinematicStage = 0;
	FVector CinExtStartLoc = FVector::ZeroVector;
	FVector CinStairStartLoc = FVector::ZeroVector;

	float EscapeTurnTimer = 0.0f;
	int32 EscapeTurnStage = 0;

	TMap<FName, FPresenceDoorState> Doors;

	// Cached actors
	UPROPERTY() TObjectPtr<AActor> LoopWallCover;
	UPROPERTY() TObjectPtr<AActor> CoatRack;
	UPROPERTY() TObjectPtr<AActor> HangingCoatActor;
	UPROPERTY() TObjectPtr<AActor> Bed;
	UPROPERTY() TArray<TObjectPtr<AActor>> KitchenDropItems;
	UPROPERTY() TArray<TObjectPtr<AActor>> PlaceSlots;
	UPROPERTY() TObjectPtr<AActor> KitchenTableActor;
	UPROPERTY() TObjectPtr<AActor> KitchenCounterActor;
	UPROPERTY() TObjectPtr<AActor> NewspaperActor;
	UPROPERTY() TObjectPtr<AActor> WallClockActor;
	UPROPERTY() TObjectPtr<AActor> BedroomDrawerActor;
	UPROPERTY() TObjectPtr<AActor> LoopKeyActor;
	UPROPERTY() TObjectPtr<AActor> TVStaticActor;
	UPROPERTY() TObjectPtr<AActor> PaintingTiltActor;
	UPROPERTY() TObjectPtr<AActor> ShadowPeripheralActor;
	UPROPERTY() TObjectPtr<AActor> ShadowExteriorActor;
	UPROPERTY() TObjectPtr<AActor> ShadowKitchenActor;
	UPROPERTY() TObjectPtr<AActor> MirrorActor;
	UPROPERTY() TObjectPtr<AActor> IntercomActor;
	UPROPERTY() TObjectPtr<AActor> SeveredHeadActor;
	UPROPERTY() TObjectPtr<APointLight> ScareRimLight;
	UPROPERTY() TObjectPtr<AActor> CamPeephole;
	UPROPERTY() TObjectPtr<AActor> CamIntercom;
	UPROPERTY() TObjectPtr<AActor> CamCinematicExt;
	UPROPERTY() TObjectPtr<AActor> CamCinematicStair;
	UPROPERTY() TObjectPtr<AActor> SplineFollowerActor;

	UPROPERTY() TArray<TObjectPtr<AActor>> ScatterProps;
	UPROPERTY() TArray<TObjectPtr<AActor>> LoopScatterProps;
	UPROPERTY() TArray<TObjectPtr<APointLight>> ApartmentLights;
	TMap<APointLight*, float> BaseLightIntensities;
	TMap<APointLight*, FLinearColor> BaseLightColors;

	FVector EntrySpawnLocation = FVector(90.0f, 95.0f, 102.0f);
	FRotator EntrySpawnRotation = FRotator(0.0f, 90.0f, 0.0f);

	TWeakObjectPtr<AActor> FocusedActor;
	FString FocusedHint;

	// Loaded SoundBases
	UPROPERTY() TObjectPtr<USoundBase> SfxDoorCreak[3];
	UPROPERTY() TObjectPtr<USoundBase> SfxStepWood[4];
	UPROPERTY() TObjectPtr<USoundBase> SfxStepTile[3];
	UPROPERTY() TObjectPtr<USoundBase> SfxDoorClose;
	UPROPERTY() TObjectPtr<USoundBase> SfxDoorLocked;
	UPROPERTY() TObjectPtr<USoundBase> SfxDoorUnlock;
	UPROPERTY() TObjectPtr<USoundBase> SfxPanDrop;
	UPROPERTY() TObjectPtr<USoundBase> SfxFallWood;
	UPROPERTY() TObjectPtr<USoundBase> SfxFallCeramic;
	UPROPERTY() TObjectPtr<USoundBase> SfxFallBook;
	UPROPERTY() TObjectPtr<USoundBase> SfxCoatRustle;
	UPROPERTY() TObjectPtr<USoundBase> SfxBedRustle;
	UPROPERTY() TObjectPtr<USoundBase> SfxStinger;
	UPROPERTY() TObjectPtr<USoundBase> SfxSiren;
	UPROPERTY() TObjectPtr<USoundBase> SfxHeartbeat;
	UPROPERTY() TObjectPtr<USoundBase> SfxIntercomBuzz;
	UPROPERTY() TObjectPtr<USoundBase> SfxPeepholeClick;
	UPROPERTY() TObjectPtr<USoundBase> SfxHeadWhisper;
	UPROPERTY() TObjectPtr<USoundBase> SfxBreathing;
	UPROPERTY() TObjectPtr<USoundBase> SfxNeckBreath;
	UPROPERTY() TObjectPtr<USoundBase> SfxTVStatic;
	UPROPERTY() TObjectPtr<USoundBase> AmbRoomTone;
	UPROPERTY() TObjectPtr<USoundBase> AmbClockTick;
	UPROPERTY() TObjectPtr<USoundBase> AmbKombi;
	UPROPERTY() TObjectPtr<USoundBase> AmbNightStreet;
	UPROPERTY() TObjectPtr<USoundBase> MusUserScare;
	UPROPERTY() TObjectPtr<USoundBase> MusTension;
	UPROPERTY() TObjectPtr<USoundBase> MusLoopDread;

	UPROPERTY() TObjectPtr<UAudioComponent> CompRoomTone;
	UPROPERTY() TObjectPtr<UAudioComponent> CompClockTick;
	UPROPERTY() TObjectPtr<UAudioComponent> CompMusic;
	UPROPERTY() TObjectPtr<UAudioComponent> CompSiren;
	UPROPERTY() TObjectPtr<UAudioComponent> CompHeartbeat;
	UPROPERTY() TObjectPtr<UAudioComponent> CompBreathing;
	UPROPERTY() TObjectPtr<UAudioComponent> CompTVStatic;

	TSharedPtr<SPresenceSubtitleOverlay> SubtitleWidget;
	TSharedPtr<SWidget> SubtitleContainer;
	FTimerHandle SubtitleTimerHandle;
	FTimerHandle WakeTimerHandle;
	FTimerHandle HeartbeatStopTimerHandle;
};
