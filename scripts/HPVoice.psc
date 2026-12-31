Scriptname HPVoice extends Actor

Sound Property EncounterVoice Auto Const
Sound Property PainVoice Auto Const
Sound Property DeathVoice Auto Const
ActorValue Property VoiceHealth Auto Const

bool listening = false
bool dying = false
bool engaged = false
bool painPending = false
float nextCall = 0.0
float nextPain = 0.0
float lastHealth = 0.0
int voiceInstance = -1

Function Report(string detail)
    if !Debug.TraceUser("HP866", "HPVoice actor=" + Self + " " + detail)
        Debug.Trace("HPVoice actor=" + Self + " " + detail)
    endif
EndFunction

Function Silence()
    int oldInstance = voiceInstance
    voiceInstance = -1
    if oldInstance >= 0
        Sound.StopInstance(oldInstance)
    endif
EndFunction

Function Speak(Sound descriptor, string reason, bool finalCall = false)
    if !descriptor
        Report("VOICE_MISSING " + reason)
        return
    endif
    Silence()
    if !finalCall && (dying || !listening || IsDead())
        return
    endif
    voiceInstance = descriptor.Play(Self)
    Report("VOICE " + reason + " instance=" + voiceInstance + " sound=" + descriptor)
EndFunction

Function Encounter()
    if engaged || !listening || dying || IsDead()
        return
    endif
    engaged = true
    float now = Utility.GetCurrentRealTime()
    if now >= nextCall && now >= nextPain
        nextCall = now + 15.0
        Speak(EncounterVoice, "ENGAGE")
    endif
EndFunction

Function Listen()
    if listening || dying || !Is3DLoaded() || IsDead()
        return
    endif
    listening = true
    if VoiceHealth
        lastHealth = GetValue(VoiceHealth)
    endif
    RegisterForHitEvent(Self)
    Report("VOICE_BIND encounter=" + EncounterVoice + " pain=" + PainVoice + " death=" + DeathVoice + " health=" + VoiceHealth)
    if GetCombatState() == 1
        Encounter()
    endif
EndFunction

Event OnInit()
    Listen()
EndEvent

Event OnLoad()
    Listen()
EndEvent

Event OnCombatStateChanged(Actor akTarget, int aeCombatState)
    if aeCombatState == 1
        Listen()
        Encounter()
    elseif aeCombatState == 0
        engaged = false
    endif
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string asMaterialName)
    if akTarget != Self || !listening || dying
        return
    endif
    RegisterForHitEvent(Self)
    ; Coalesce pellets and let the engine apply damage before checking health.
    if !painPending
        painPending = true
        StartTimer(0.08, 901)
    endif
EndEvent

Event OnTimer(int aiTimerID)
    if aiTimerID != 901 || !listening || dying || IsDead() || !VoiceHealth
        return
    endif
    painPending = false
    float currentHP = GetValue(VoiceHealth)
    float previousHP = lastHealth
    lastHealth = currentHP
    float now = Utility.GetCurrentRealTime()
    if currentHP > 0.0 && currentHP < previousHP && now >= nextPain
        nextPain = now + 1.6
        Speak(PainVoice, "PAIN")
    endif
EndEvent

Function FinalVoice()
    if dying
        return
    endif
    dying = true
    listening = false
    painPending = false
    CancelTimer(901)
    UnregisterForAllHitEvents()
    Speak(DeathVoice, "DEATH", true)
EndFunction

Event OnDying(Actor akKiller)
    FinalVoice()
EndEvent

Event OnDeath(Actor akKiller)
    FinalVoice()
EndEvent

Event OnUnload()
    listening = false
    engaged = false
    painPending = false
    CancelTimer(901)
    UnregisterForAllHitEvents()
    Silence()
EndEvent
