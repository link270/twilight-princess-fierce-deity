local config = require("dusklight.config")
local overlay = require("dusklight.overlay")
local ui = require("dusklight.ui")
local host = require("dusklight.host")
local log = require("dusklight.log")

local enabled = config.register({ name = "replaceSwords", type = "bool", default = true })
local targets = {
    { "/res/Object/Alink/archive/bmwr/al_swa.bmd", "res/al_swa.bmd" },
    { "/res/Object/Alink/archive/bmwe/al_swm.bmd", "res/al_swm.bmd" },
    { "/res/Object/Alink/archive/bmwr/al_poda.bmd", "res/al_poda.bmd" },
    { "/res/Object/Alink/archive/bmwe/al_podm.bmd", "res/al_podm.bmd" },
    { "/res/Layout/clctres/clctres/timg/tt_kokirinoken_s3_tc.bti", "res/icons/clctres/tt_kokirinoken_s3_tc.bti" },
    { "/res/Layout/clctres/clctres/timg/ni_mastersword_48.bti", "res/icons/clctres/ni_mastersword_48.bti" },
    { "/res/Layout/itemicon/archive/timg/tt_kokirinoken_s3_tc.bti", "res/icons/itemicon/tt_kokirinoken_s3_tc.bti" },
    { "/res/Layout/itemicon/archive/timg/ni_mastersword_48.bti", "res/icons/itemicon/ni_mastersword_48.bti" },
    { "/res/Msgus/bmgres/bmgres/zel_00.bmg", "res/text/zel_00.bmg" },
}
local handles = {}

local function remove()
    for _, handle in handles do
        handle:remove()
    end
    table.clear(handles)
end

local function apply(value)
    remove()
    if value then
        for _, target in targets do
            table.insert(handles, overlay.add_file(target[1], target[2]))
        end
    end
    log.info("Double helix swords: " .. (value and "ON; both swords, menu icons and English names replaced, scabbards removed" or "OFF; original swords, menu icons, names and scabbards restored") .. "; restart the game to reload equipment and text")
end

enabled:subscribe(apply)
apply(enabled:get())
host.on_shutdown(remove)

ui.register_mods_panel({
    build = function(panel)
        panel:add_control({
            kind = "toggle",
            label = "Double helix swords (no sheath)",
            help_rml = "Use Helix Sword and Master Helix Sword, matching menu icons and English text, with each blade sized to the original. Remove both scabbards. Turn off to restore the original equipment, icons and names. Restart the game after changing this option.",
            config_var = enabled,
        })
        panel:add_text("Restart the game after changing this option.")
        panel:add_text("Original sword lengths, attacks and damage are preserved.")
    end,
})
