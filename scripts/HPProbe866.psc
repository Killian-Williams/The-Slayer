Scriptname HPProbe866 extends Actor

int ticks = 0
bool running = false
bool armed = false
bool lastAttack = false

bool testActor = false
int attempts = 0
float nextRequest = 0.0
int requestHits = 0
bool awaitingResult = false
bool useIdle = true
Idle sweepIdle

Function TrySweep()
    float stamp = Utility.GetCurrentRealTime()
    if stamp < nextRequest
        return
    endif
    if awaitingResult
        Note("RESULT attempt=" + attempts + " markers=" + requestHits)
        if requestHits == 0
            useIdle = !useIdle
        endif
        awaitingResult = false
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
    requestHits = 0
    awaitingResult = true
    nextRequest = Utility.GetCurrentRealTime() + 3.3
    bool accepted = false
    Note("REQUEST attempt=" + attempts + " useIdle=" + useIdle + " range=" + reach + " heading=" + heading)
    if useIdle && sweepIdle != None
        accepted = PlayIdle(sweepIdle)
    else
        accepted = PlayAnimation("meleeStart_3")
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
        Watch("SoundPlay.NPCFeralGhoulAttackDoubleSwipe")
    endif
EndFunction

Function BeginProbe()
    if !running && Is3DLoaded() && !IsDead()
        running = true
        ticks = 0
        Form trialBase = Game.GetFormFromFile(0x00000808, "HorrorPrototype.esp")
        testActor = trialBase != None && GetBaseObject() == trialBase
        if testActor
            sweepIdle = Game.GetFormFromFile(0x00000809, "HorrorPrototype.esp") as Idle
            nextRequest = Utility.GetCurrentRealTime() + 2.0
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
    if aiTimerID == 866 && running && Is3DLoaded() && !IsDead()
        bool active = GetAnimationVariableBool("IsAttacking")
        if active != lastAttack || ticks % 5 == 0
            Actor pcRef = Game.GetPlayer()
            Actor focusRef = GetCombatTarget()
            string statusLine = "state=" + GetCombatState() + " target=" + focusRef + " playerTarget=" + (focusRef == pcRef)
            statusLine += " hostile=" + IsHostileToActor(pcRef) + " detectsPlayer=" + pcRef.IsDetectedBy(Self)
            statusLine += " distance=" + GetDistance(pcRef) + " playerSneaking=" + pcRef.IsSneaking()
            statusLine += " ready=" + GetAnimationVariableBool("IsAttackReady") + " enableMod=" + GetAnimationVariableBool("bEnableAttackMod")
            statusLine += " graphCombat=" + GetAnimationVariableBool("bInCombat") + " IsAttacking=" + active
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
EndEvent

Event OnDeath(Actor akKiller)
    running = false
    CancelTimer(866)
    Note("DEATH")
EndEvent
