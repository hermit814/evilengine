#ifndef ZUICUSTOMUPGRADE_H
#define ZUICUSTOMUPGRADE_H

#include "zUICustom.h"

struct zPlayer;
class zUIText;

class zUICustomUpgrade : public zUICustom
{
public:
    void StaticSetup();

    zUICustomUpgrade(zUI* ui);

    virtual void Init();
    virtual void Reset();
    virtual void Setup();
    virtual void Exit();
    void SwapSides(S16 active, S16 inactive);
    void SelectActive();
    void DeselectActive();
    void RefreshAll();
#if GAME == ROTU
    void SetLockAll(bool lock);
#endif
    virtual void PreUpdate(F32 dt);
#if GAME == ROTU
    void SetContinueTextVisibility(bool visible);
    virtual bool IsSignalAllowed(U32 toEvent);
#endif
    virtual bool HandleEvent(xBase* from, U32 toEvent, const F32* toParam, xBase* toParamWidget, U32 toParamWidgetID);
#if GAME == ROTU
    void SetUpgradeDescriptionText();
    bool IsActive() { return activeItem > -1; }
#endif

    char temp[128];

private:
    S32 numItems;
    S32 activeItem;
    bool firstTime;
    S32 columnNum;
    S32 brainID;
    zPlayer* pPlayer;
    zUIText** upgrades;
    zUIText** counts;
#if GAME == ROTU
    zUIText* leftDescText;
    zUIText* rightDescText;
    zUIText* continueText;
#endif
    xBase* soundFXLeft;
    xBase* soundFXRight;
    xBase* soundFXUp;
    xBase* soundFXDown;
    xBase* soundFXDeny;
    xBase* soundFXConfirm;
};

extern zUICustomUpgrade* pUICustomUpgradeManager;

void zSystemMessageUpgradeCB(xBase* from, xBase* to, U32 toEvent, const F32* toParam, xBase* toParamWidget, U32 toParamWidgetID);
#if GAME == ROTU
bool zUICustomUpgradeScreenSwapEventsHack();
void zUICustomUpgradeScreenSwapEventsSetHack(bool value);
#endif

#endif
