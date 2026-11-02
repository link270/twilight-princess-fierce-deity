// Cosmetic controls for the tagged HW head only. Dusklight 2.0.3 pinned SDK.
#include "mods/service.hpp"
#include "mods/svc/hook.hpp"
#include "mods/svc/log.h"
#include "d/actor/d_a_alink.h"
#include "JSystem/JUtility/JUTNameTab.h"
#include <cstring>
DEFINE_MOD();
IMPORT_SERVICE(HookService, svc_hook);
IMPORT_SERVICE(LogService, svc_log);
DEFINE_HOOK(&daAlink_c::setHairAngle, FrontBackHair);
namespace {
constexpr float kPitchGain=0.10f;
constexpr int kPitchLimit=900; // 4.94 degrees before the 25% skin influence.
constexpr const char* kHeadTextureTag="hw_frontback_hair_v1";
bool reported=false;
void after_hair(ModContext*,void* args,void*,void*) {
    auto* link=mods::arg<daAlink_c*>(args,0);
    if(!link||!link->mpLinkHatModel)return;
    auto* model=link->mpLinkHatModel->getModelData();
    if(!model||model->getJointNum()!=10)return;
    auto* names=model->getTextureName();
    if(!names||!names->getName(0)||std::strcmp(names->getName(0),kHeadTextureTag))return;
    // Native callback conjugates world X pitch by its saved head yaw. Z is
    // lateral sway. Only the three front controls are changed; 4/5 are ears,
    // and >=6 drive the cap. No joint transforms or source animation change.
    for(int i=1;i<=3;++i) {
        int pitch=static_cast<int>(link->field_0x302c[i]*kPitchGain);
        if(pitch>kPitchLimit)pitch=kPitchLimit;
        if(pitch< -kPitchLimit)pitch= -kPitchLimit;
        link->field_0x302c[i]=static_cast<s16>(pitch);
        link->field_0x3040[i]=0;
    }
    if(!reported){svc_log->info(mod_ctx,"FD subtle hair active: front pitch gain 0.10, clamp +/-900, lateral=0; cap and ears unchanged");reported=true;}
}
}
extern "C" MOD_EXPORT ModResult mod_initialize(ModError* error) {
    auto result=mods::hook::add_post<FrontBackHair>(after_hair);
    if(result!=MOD_OK)return mods::set_error(error,result,"Cannot hook the tagged HW front hair controls");
    svc_log->info(mod_ctx,"FD subtle front/back hair hook installed");return MOD_OK;
}
extern "C" MOD_EXPORT ModResult mod_update(ModError*){return MOD_OK;}
extern "C" MOD_EXPORT ModResult mod_shutdown(ModError*){return mods::hook::uninstall<FrontBackHair>();}
