Scriptname HPProbe866 extends Actor

int ticks = 0
bool running = false
bool armed = false
bool lastAttack = false
bool lastSprintSample = false

bool testActor = false
int attempts = 0
float nextRequest = 0.0
int requestHits = 0
bool awaitingResult = false
bool useIdle = true
Idle sweepIdle
Idle rushIdle
Sound Property SweepDescriptor Auto Const
Sound Property RushDescriptor Auto Const
Sound rushSound
Sound sweepSound
bool rushTurn = false
bool cuePending = false
bool rushUseIdle = true

Actor playerProbe
ActorValue healthProbe
float previousHP
bool sampling = false

Function StartDamageProbe()
    if sampling || !testActor
        return
    endif
    playerProbe = Game.GetPlayer()
    healthProbe = Game.GetFormFromFile(0x000002D4, "Fallout4.esm") as ActorValue
    if !playerProbe || !healthProbe
        Note("TASK9 missing health or player")
        return
    endif
    sampling = true
    previousHP = playerProbe.GetValue(healthProbe)
    RegisterForHitEvent(playerProbe)
    RegisterForHitEvent(Self, playerProbe)
    Note("TASK9 armed playerHP=" + previousHP + " actorHP=" + GetValue(healthProbe))
    StartTimer(0.05, 909)
EndFunction

Function EndDamageProbe()
    if sampling
        sampling = false
        CancelTimer(909)
        UnregisterForAllHitEvents()
        Note("TASK9 stopped playerHP=" + playerProbe.GetValue(healthProbe))
    endif
EndFunction

Function HealthPoint(string labelText)
    if sampling
        float hpNow = playerProbe.GetValue(healthProbe)
        Note("SNAP " + labelText + " attempt=" + attempts + " playerHP=" + hpNow + " actorHP=" + GetValue(healthProbe) + " range=" + GetDistance(playerProbe) + " angle=" + GetHeadingAngle(playerProbe))
    endif
EndFunction

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string asMaterialName)
    if !sampling
        return
    endif
    string directionText = "OTHER"
    if akTarget == playerProbe
        RegisterForHitEvent(playerProbe)
        if akAggressor == Self
            directionText = "SWEEP"
            if rushTurn
                directionText = "DOUBLE_RUSH"
            endif
        endif
    elseif akTarget == Self
        RegisterForHitEvent(Self, playerProbe)
        directionText = "COUNTER"
    endif
    Note("CONTACT " + directionText + " attempt=" + attempts + " playerHP=" + playerProbe.GetValue(healthProbe) + " actorHP=" + GetValue(healthProbe) + " blocked=" + abHitBlocked + " bash=" + abBashAttack + " source=" + akSource + " aggressor=" + akAggressor)
EndEvent

Function TrySweep()
    float stamp = Utility.GetCurrentRealTime()
    if stamp < nextRequest
        return
    endif
    if awaitingResult
        Note("RESULT attempt=" + attempts + " markers=" + requestHits)
        if requestHits == 0
            if rushTurn
                rushUseIdle = !rushUseIdle
            else
                useIdle = !useIdle
            endif
        endif
        awaitingResult = false
        cuePending = false
    endif
    if attempts >= 12 || GetCombatState() != 1 || IsInKillMove() || IsUnconscious()
        return
    endif
    Actor victim = GetCombatTarget()
    if victim == None || victim != Game.GetPlayer() || victim.IsDead() || !IsHostileToActor(victim)
        return
    endif
    float reach = GetDistance(victim)
    float heading = GetHeadingAngle(victim)
    if reach > 130.0 || heading < -65.0 || heading > 65.0 || !victim.IsDetectedBy(Self)
        return
    endif
    if !GetAnimationVariableBool("IsAttackReady") || GetAnimationVariableBool("IsAttacking")
        return
    endif
    if Utility.GetCurrentRealTime() < nextRequest || !running || IsDead()
        return
    endif
    attempts += 1
    rushTurn = attempts % 2 == 0
    cuePending = true
    Idle nextIdle = sweepIdle
    bool viaIdle = useIdle
    string nextEvent = "meleeStart_3"
    if rushTurn
        nextIdle = rushIdle
        viaIdle = rushUseIdle
        nextEvent = "meleeStart_1"
    endif
    requestHits = 0
    awaitingResult = true
    nextRequest = Utility.GetCurrentRealTime() + 3.3
    bool accepted = false
    HealthPoint("BEFORE")
    Note("REQUEST attempt=" + attempts + " event=" + nextEvent + " useIdle=" + viaIdle + " range=" + reach + " heading=" + heading)
    if viaIdle && nextIdle != None
        accepted = PlayIdle(nextIdle)
    else
        accepted = PlayAnimation(nextEvent)
    endif
    Note("RETURN attempt=" + attempts + " accepted=" + accepted)
EndFunction

Function Note(string asLine)
    string line = "HP866 t=" + Utility.GetCurrentRealTime() + " actor=" + Self + " " + asLine
    if !Debug.TraceUser("HP866", line)
        Debug.Trace(line)
    endif
EndFunction

Function Watch(string asKey)
    bool ok = RegisterForAnimationEvent(Self, asKey)
    Note("REGISTER " + asKey + " " + ok)
EndFunction

Function Arm()
    if !armed && Is3DLoaded()
        armed = true
        Watch("meleeStart_3")
        Watch("preHitFrame")
        Watch("weaponSwing")
        Watch("HitFrame")
        Watch("AttackEnd")
        Watch("attackStop")
        Watch("startAnimationDriven")
        Watch("startAllowRotation")
        Watch("meleeStart_1")
        Watch("HP_RushCue")
        Watch("HP_SweepCue")
        Watch("FootLeft")
        Watch("FootRight")
        Watch("HP668_Run0")
        Watch("HP668_Run1")
        Watch("HP668_Run2")
        Watch("HP668_Run3")
        Watch("_test")
        Watch("Run1TransitionInEvent")
        Watch("Run2TransitionInEvent")
        Watch("Run3TransitionInEvent")
        Watch("Run4TransitionInEvent")
        Watch("SprintStart")
        Watch("SprintStop")
    endif
EndFunction

Function BeginProbe()
    if !running && Is3DLoaded() && !IsDead()
        running = true
        ticks = 0
        Form trialBase = Game.GetFormFromFile(0x00000808, "HorrorPrototype.esp")
        Form prototype = Game.GetFormFromFile(0x00000800, "HorrorPrototype.esp")
        testActor = (trialBase != None && GetBaseObject() == trialBase) || (prototype != None && GetBaseObject() == prototype)
        if testActor
            sweepIdle = Game.GetFormFromFile(0x00000809, "HorrorPrototype.esp") as Idle
            rushIdle = Game.GetFormFromFile(0x0000080A, "HorrorPrototype.esp") as Idle
            sweepSound = SweepDescriptor
            rushSound = RushDescriptor
            Note("SFX_BIND sweep=" + sweepSound + " rush=" + rushSound)
            if !sweepSound
                sweepSound = Game.GetFormFromFile(0x0000080B, "HorrorPrototype.esp") as Sound
                Note("SFX_FALLBACK sweep=" + sweepSound)
            endif
            if !rushSound
                rushSound = Game.GetFormFromFile(0x0000080C, "HorrorPrototype.esp") as Sound
                Note("SFX_FALLBACK rush=" + rushSound)
            endif
            Note("INTEGRATION rush=" + rushIdle + " sweepSound=" + sweepSound + " rushSound=" + rushSound)
            nextRequest = Utility.GetCurrentRealTime() + 2.0
            StartDamageProbe()
            Note("DRIVER enabled idle=" + sweepIdle)
        endif
        StartTimer(0.1,866)
        Faction ghoulGroup = Game.GetFormFromFile(0x00077C6C,"Fallout4.esm") as Faction
        ActorValue sightAV = Game.GetFormFromFile(0x000002C3,"Fallout4.esm") as ActorValue
        Note("PROBE2 race=" + GetRace() + " ghoulMember=" + IsInFaction(ghoulGroup) + " rank=" + GetFactionRank(ghoulGroup) + " perception=" + GetValue(sightAV))
    endif
EndFunction

Event OnInit()
    Debug.OpenUserLog("HP866")
    Note("INIT")
    Arm()
    BeginProbe()
EndEvent

Event OnLoad()
    Debug.OpenUserLog("HP866")
    Note("LOAD")
    Arm()
    BeginProbe()
EndEvent

Event OnCombatStateChanged(Actor akTarget, int aeCombatState)
    Note("COMBAT " + aeCombatState + " target=" + akTarget)
    Arm()
    BeginProbe()
EndEvent

Event OnTimer(int aiTimerID)
    if aiTimerID == 909
        if sampling && running && Is3DLoaded() && !IsDead()
            float hpSample = playerProbe.GetValue(healthProbe)
            float prior = previousHP
            previousHP = hpSample
            if hpSample != prior
                Note("HPCHANGE attempt=" + attempts + " before=" + prior + " after=" + hpSample + " loss=" + (prior - hpSample))
            endif
            if sampling
                StartTimer(0.05,909)
            endif
        else
            EndDamageProbe()
        endif
        return
    endif
    if aiTimerID == 866 && running && Is3DLoaded() && !IsDead()
        bool active = GetAnimationVariableBool("IsAttacking")
        bool sprintSample = GetAnimationVariableBool("IsSprinting")
        if ticks == 0 || sprintSample != lastSprintSample
            Note("SPRINT sample tick=" + ticks + " IsSprinting=" + sprintSample)
        endif
        lastSprintSample = sprintSample
        if active != lastAttack || ticks % 5 == 0
            Actor pcRef = Game.GetPlayer()
            Actor focusRef = GetCombatTarget()
            string statusLine = "state=" + GetCombatState() + " target=" + focusRef + " playerTarget=" + (focusRef == pcRef)
            statusLine += " hostile=" + IsHostileToActor(pcRef) + " detectsPlayer=" + pcRef.IsDetectedBy(Self)
            statusLine += " distance=" + GetDistance(pcRef) + " playerSneaking=" + pcRef.IsSneaking()
            statusLine += " ready=" + GetAnimationVariableBool("IsAttackReady") + " enableMod=" + GetAnimationVariableBool("bEnableAttackMod")
            statusLine += " graphCombat=" + GetAnimationVariableBool("bInCombat") + " IsAttacking=" + active
            statusLine += " IsSprinting=" + sprintSample
            Note(statusLine)
        endif
        if testActor && ticks % 2 == 0
            TrySweep()
        endif
        lastAttack = active
        ticks += 1
        if ticks < 600 && running
            StartTimer(0.1,866)
        else
            running = false
        endif
    endif
EndEvent

Event OnAnimationEvent(ObjectReference akSource, string asEventName)
    if akSource == Self
        if testActor
            if cuePending && awaitingResult && running && (asEventName == "preHitFrame" || (rushTurn && (asEventName == "startAllowRotation" || asEventName == "HP_RushCue")))
                cuePending = false
                Sound effectToPlay = sweepSound
                if rushTurn
                    effectToPlay = rushSound
                endif
                if effectToPlay
                    int instanceID = effectToPlay.Play(Self)
                    Note("AUDIO attempt=" + attempts + " rush=" + rushTurn + " instance=" + instanceID + " cue=" + asEventName + " sound=" + effectToPlay)
                else
                    Note("SFX_MISSING attempt=" + attempts + " rush=" + rushTurn)
                endif
            endif
            if asEventName == "HitFrame" && awaitingResult
                requestHits += 1
            endif
            if asEventName == "preHitFrame" || asEventName == "weaponSwing" || asEventName == "HitFrame" || asEventName == "AttackEnd"
                float untilTime = Utility.GetCurrentRealTime() + 2.0
                if untilTime > nextRequest
                    nextRequest = untilTime
                endif
            endif
        endif
        Note("EVENT " + asEventName)
        if (asEventName == "SprintStart" || asEventName == "SprintStop") && Is3DLoaded()
            Note("SPRINT signal=" + asEventName + " IsSprinting=" + GetAnimationVariableBool("IsSprinting"))
        endif
        if asEventName == "HitFrame" || asEventName == "AttackEnd"
            HealthPoint(asEventName)
        endif
    endif
EndEvent

Event OnAnimationEventUnregistered(ObjectReference akSource, string asEventName)
    armed = false
    Note("UNREGISTER " + asEventName)
EndEvent

Event OnUnload()
    running = false
    armed = false
    CancelTimer(866)
    EndDamageProbe()
EndEvent

Event OnDeath(Actor akKiller)
    running = false
    CancelTimer(866)
    EndDamageProbe()
    Note("DEATH")
EndEvent
