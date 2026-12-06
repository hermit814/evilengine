#ifndef ZNPCTYPESIN2_H
#define ZNPCTYPESIN2_H

#include "types.h"

#define zNPCTypeInfo zNPCTypeInfoIN2 // ALIAS (evilengine)

struct zNPCTypeInfo
{
    U32 id;
    void(*scene_init)();
    void(*scene_enter)();
    void(*setup)();
    void(*reset)();
    void(*scene_exit)();
};

const zNPCTypeInfo* zNPCTypesGetInfo();

#endif
