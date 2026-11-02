// Dusklight 2.0.3 / 40457c6. One package owns all cosmetic hooks and options.
#include "mods/service.hpp"
#include "mods/svc/config.h"
#include "mods/svc/hook.hpp"
#include "mods/svc/log.h"
#include "mods/svc/overlay.h"
#include "mods/svc/texture.h"
#include "mods/svc/ui.h"
#include "d/actor/d_a_alink.h"
#include "JSystem/J3DGraphBase/J3DSys.h"
#include "JSystem/JUtility/JUTNameTab.h"
#include <array>
#include <cstring>
#include <iterator>
#include "optional-assets.hpp"

DEFINE_MOD();
IMPORT_SERVICE(HookService, svc_hook);
IMPORT_SERVICE(LogService, svc_log);
IMPORT_SERVICE(ConfigService, svc_config);
IMPORT_SERVICE(OverlayService, svc_overlay);
IMPORT_SERVICE(TextureService, svc_texture);
IMPORT_SERVICE(UiService, svc_ui);
DEFINE_HOOK(&daAlink_c::modelCallBack, HumanJointCallback);
DEFINE_HOOK(&daAlink_c::setHairAngle, FrontBackHair);

namespace {
ConfigVarHandle swords_option = 0, textures_option = 0;
std::array<OverlayHandle, std::size(kSwordAssets)> sword_handles{};
std::array<TextureReplacementHandle, std::size(kTextureAssets)> texture_handles{};
ModResult option_failure = MOD_OK;
bool attachment_reported = false, hair_reported = false;

// Preserve the accepted attachment transform; drawn weapons use their hand joints.
void after_joint(ModContext*, void* args, void*, void*) {
    if (mods::arg<int>(args, 1) != 5) return;
    auto* link = mods::arg<daAlink_c*>(args, 0);
    auto* model = j3dSys.getModel();
    if (!link || !model || model != link->mpLinkModel) return;
    auto* data = model->getModelData();
    if (!data || data->getJointNum() != 35) return;
    auto* names = data->getTextureName();
    if (!names || !names->getName(0) || std::strcmp(names->getName(0), "hw_diffuse")) return;
    MtxP joint = model->getAnmMtx(5);
    for (int row = 0; row < 3; ++row) {
        const float shift = joint[row][1] * 5.5f + joint[row][0] * 1.5f;
        joint[row][3] += shift;
        J3DSys::mCurrentMtx[row][3] += shift;
    }
    if (!attachment_reported) {
        svc_log->info(mod_ctx, "FD equipment attachment active: pod +Y 5.5, +X 1.5");
        attachment_reported = true;
    }
}

// Preserve the accepted front/back hair driver; cap and ear controls stay native.
void after_hair(ModContext*, void* args, void*, void*) {
    auto* link = mods::arg<daAlink_c*>(args, 0);
    if (!link || !link->mpLinkHatModel) return;
    auto* data = link->mpLinkHatModel->getModelData();
    if (!data || data->getJointNum() != 10) return;
    auto* names = data->getTextureName();
    if (!names || !names->getName(0) || std::strcmp(names->getName(0), "hw_frontback_hair_v1")) return;
    for (int i = 1; i <= 3; ++i) {
        int pitch = static_cast<int>(link->field_0x302c[i] * 0.10f);
        if (pitch > 900) pitch = 900;
        if (pitch < -900) pitch = -900;
        link->field_0x302c[i] = static_cast<s16>(pitch);
        link->field_0x3040[i] = 0;
    }
    if (!hair_reported) {
        svc_log->info(mod_ctx, "FD hair motion active: front/back gain 0.10, clamp +/-900, lateral=0");
        hair_reported = true;
    }
}

ModResult apply_swords(bool enabled) {
    for (auto& handle : sword_handles) {
        if (handle) {
            const auto result = svc_overlay->remove(mod_ctx, handle);
            if (result != MOD_OK) return result;
            handle = 0;
        }
    }
    if (enabled) {
        for (size_t i = 0; i < sword_handles.size(); ++i) {
            const auto result = svc_overlay->add_file(mod_ctx, kSwordAssets[i].target,
                kSwordAssets[i].resource, &sword_handles[i]);
            if (result != MOD_OK) return result;
        }
    }
    svc_log->info(mod_ctx, enabled ? "Helix swords ON: 9 optional overlays registered; restart to reload equipment and text"
                                  : "Helix swords OFF: original swords, sheaths, icons and English text; restart to reload");
    return MOD_OK;
}

ModResult apply_textures(bool enabled) {
    for (auto& handle : texture_handles) {
        if (handle) {
            const auto result = svc_texture->unregister(mod_ctx, handle);
            if (result != MOD_OK) return result;
            handle = 0;
        }
    }
    if (enabled) {
        for (size_t i = 0; i < texture_handles.size(); ++i) {
            const auto result = svc_texture->register_file(mod_ctx, kTextureAssets[i], &texture_handles[i]);
            if (result != MOD_OK) return result;
        }
    }
    svc_log->info(mod_ctx, enabled ? "2K textures ON: 2 exact-hash PNG replacements registered"
                                  : "2K textures OFF: embedded 1024 textures selected");
    return MOD_OK;
}

void option_changed(ModContext*, ConfigVarHandle var, const ConfigVarValue* value,
                    const ConfigVarValue*, void*) {
    // A failed partial registration fails the mod on update; the host then removes
    // every owned overlay, replacement, hook and subscription, including partial work.
    if (option_failure != MOD_OK) return;
    option_failure = var == swords_option ? apply_swords(value->bool_value) : apply_textures(value->bool_value);
    if (option_failure != MOD_OK) svc_log->error(mod_ctx, "Cannot apply Fierce Deity option; disabling mod");
}

ModResult register_option(const char* name, ConfigVarHandle* handle) {
    ConfigVarDesc desc = CONFIG_VAR_DESC_INIT;
    desc.name = name;
    desc.type = CONFIG_VAR_BOOL;
    desc.default_bool = true;
    auto result = svc_config->register_var(mod_ctx, &desc, handle);
    if (result == MOD_OK) result = svc_config->subscribe(mod_ctx, *handle, option_changed, nullptr, nullptr);
    return result;
}

ModResult build_panel(ModContext* ctx, UiElementHandle pane, void*, ModError* error) {
    UiControlDesc control = UI_CONTROL_DESC_INIT;
    control.kind = UI_CONTROL_TOGGLE;
    control.binding = UI_BINDING_CONFIG_VAR;
    control.label = "Double helix swords (no sheath)";
    control.help_rml = "Use Helix Sword and Master Helix Sword with matching icons and English names. Both keep their original lengths, attacks and damage. Turn off to restore the original swords and sheaths. Restart the game after changing this option.";
    control.config_var = swords_option;
    auto result = svc_ui->pane_add_control(ctx, pane, &control, nullptr);
    if (result != MOD_OK) return mods::set_error(error, result, "Cannot build sword option");
    control.label = "2K textures";
    control.help_rml = "Use the 2048 texture upscale. Turn off to use the embedded 1024 artwork with the same darker colors and detail. Restart the game after changing this option.";
    control.config_var = textures_option;
    result = svc_ui->pane_add_control(ctx, pane, &control, nullptr);
    if (result != MOD_OK) return mods::set_error(error, result, "Cannot build texture option");
    result = svc_ui->pane_add_text(ctx, pane, "Restart the game after changing options.", nullptr);
    return mods::set_error(error, result, result == MOD_OK ? nullptr : "Cannot build mod panel");
}
}

extern "C" MOD_EXPORT ModResult mod_initialize(ModError* error) {
    attachment_reported = hair_reported = false;
    option_failure = MOD_OK;
    auto result = register_option("replaceSwords", &swords_option);
    if (result == MOD_OK) result = register_option("use2KTextures", &textures_option);
    bool swords = true, textures = true;
    if (result == MOD_OK) result = svc_config->get_bool(mod_ctx, swords_option, &swords);
    if (result == MOD_OK) result = svc_config->get_bool(mod_ctx, textures_option, &textures);
    if (result == MOD_OK) result = apply_swords(swords);
    if (result == MOD_OK) result = apply_textures(textures);
    if (result == MOD_OK) result = mods::hook::add_post<HumanJointCallback>(after_joint);
    if (result == MOD_OK) result = mods::hook::add_post<FrontBackHair>(after_hair);
    if (result != MOD_OK) return mods::set_error(error, result, "Cannot initialize Fierce Deity package");
    UiModsPanelDesc panel = UI_MODS_PANEL_DESC_INIT;
    panel.build = build_panel;
    result = svc_ui->register_mods_panel(mod_ctx, &panel);
    if (result == MOD_OK) svc_log->info(mod_ctx, "Fierce Deity package ready: outfit, hair, attachment and two saved options; no Luau dependency");
    return mods::set_error(error, result, result == MOD_OK ? nullptr : "Cannot register Fierce Deity panel");
}

extern "C" MOD_EXPORT ModResult mod_update(ModError* error) {
    return mods::set_error(error, option_failure, option_failure == MOD_OK ? nullptr : "Cannot apply Fierce Deity option");
}

extern "C" MOD_EXPORT ModResult mod_shutdown(ModError*) {
    const auto hair = mods::hook::uninstall<FrontBackHair>();
    const auto attachment = mods::hook::uninstall<HumanJointCallback>();
    // Host teardown also removes all owned optional assets, config subscriptions and UI.
    return hair != MOD_OK ? hair : attachment;
}
