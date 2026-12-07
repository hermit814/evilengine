#ifndef ZPLAYERCONTAINER_H
#define ZPLAYERCONTAINER_H

#include "xDebug.h"
#include "xEnt.h"

struct zPlayer;

#if RAT
#define MAX_PLAYERS_PER_SCENE 4
#else
#define MAX_PLAYERS_PER_SCENE 2
#endif

class zPlayerContainer
{
public:
#if RAT
    zPlayerContainer()
    {
        empty();
    }
#else
    zPlayerContainer();
#endif

    zPlayer* operator[](S32 index)
    {
#if RAT
        xASSERT_L(23, index >= 0 && index < numPlayers);
#endif
        return playerArray[index];
    }

#if RAT
    S32 size() { return numPlayers; }

    void empty()
    {
        numPlayers = 0;
    }
#else
    S32 size() { return 2; }
#endif
#if ROTU
    zPlayer* GetMrI() { return playerArray[0]; }
    zPlayer* GetFrozone() { return playerArray[1]; }
#endif

    bool IsPlayer(xEnt* ptr);

#if RAT
    void PushBack(zPlayer* player)
    {
        xASSERT_FMT_L(39, numPlayers < MAX_PLAYERS_PER_SCENE, "You can only have %i players in the scene and you are trying to add more", MAX_PLAYERS_PER_SCENE);
        playerArray[numPlayers] = player;
        numPlayers++;
    }
#endif

private:
    zPlayer* playerArray[MAX_PLAYERS_PER_SCENE];
#if RAT
    S32 numPlayers;
#endif
};

#endif
