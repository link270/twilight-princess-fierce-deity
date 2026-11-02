// Pinned to Dusklight 2.0.3 / 40457c6. No animation or model files are modified.
#include "mods/service.hpp"
#include "mods/svc/hook.hpp"
#include "mods/svc/log.h"
#include "d/actor/d_a_alink.h"
#include "JSystem/J3DGraphBase/J3DSys.h"
#include "JSystem/JUtility/JUTNameTab.h"
#include <cstring>

DEFINE_MOD();
IMPORT_SERVICE(HookService, svc_hook);
IMPORT_SERVICE(LogService, svc_log);
DEFINE_HOOK(&daAlink_c::modelCallBack, HumanJointCallback);

namespace {
constexpr int kEquipmentJoint = 5;
constexpr float kOutwardOffset = 5.5f;
constexpr float kDownwardOffset = 1.5f;
bool reported = false;

void after_joint(ModContext*, void* args, void*, void*) {
    if (mods::arg<int>(args, 1) != kEquipmentJoint) return;
    auto* link = mods::arg<daAlink_c*>(args, 0);
    auto* model = j3dSys.getModel();
    if (!link || !model || model != link->mpLinkModel) return;
    auto* data = model->getModelData();
    if (!data || data->getJointNum() != 35) return;
    // Restrict the offset to our body overlay; other outfits and wolf stay stock.
    auto* names = data->getTextureName();
    if (!names || !names->getName(0) || std::strcmp(names->getName(0), "hw_diffuse") != 0) return;
    MtxP joint = model->getAnmMtx(kEquipmentJoint);
    // Translate in the already animated equipment axes. +Y points out of the
    // upper back; +X points down in the neutral pose. Preserve all rotation and animation data. This is recalculated
    // each frame, so the offset neither accumulates nor persists after disabling.
    for (int row = 0; row < 3; ++row) {
        const float shift = joint[row][1] * kOutwardOffset + joint[row][0] * kDownwardOffset;
        joint[row][3] += shift;
        J3DSys::mCurrentMtx[row][3] += shift;
    }
    // TP consumes this joint for the sheath, stowed sword and stowed shield.
    // Drawn equipment continues to use its original hand attachments.
    if (!reported) {
        svc_log->info(mod_ctx, "Applied HW equipment joint offset: pod +Y 5.5, +X 1.5 (closer and lower); body geometry unchanged");
        reported = true;
    }
}
}

extern "C" MOD_EXPORT ModResult mod_initialize(ModError* error) {
    const ModResult result = mods::hook::add_post<HumanJointCallback>(after_joint);
    if (result != MOD_OK) return mods::set_error(error, result, "Cannot hook the human equipment attachment callback");
    reported = false;
    svc_log->info(mod_ctx, "HW equipment attachment hook installed (Dusklight 2.0.3)");
    return MOD_OK;
}

extern "C" MOD_EXPORT ModResult mod_update(ModError*) { return MOD_OK; }

extern "C" MOD_EXPORT ModResult mod_shutdown(ModError*) {
    return mods::hook::uninstall<HumanJointCallback>();
}
