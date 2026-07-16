-- Xantech Audio Edge Driver
local log    = require "log"
local Driver = require "st.driver"
local caps   = require "st.capabilities"
local cosock = require "cosock"

log.info("xantech: init.lua loading")

local api  = require "api"
local conf = require "config"

log.info("xantech: modules loaded")

local CAP_SOURCE = caps["your-namespace.audioSourceSelector"]

local function to_st_vol(v) return math.floor(v * 100 / conf.volume_max + 0.5) end
local function to_fl_vol(v) return math.floor(v * conf.volume_max / 100 + 0.5) end

local SRC_TO_ST = {}
local ST_TO_SRC = {}
for i = 1, 8 do
  local st = conf.sources[i]
  if st then
    SRC_TO_ST[i] = st
    ST_TO_SRC[st] = i
  end
end

local function zone_num(device)
  local n = device.device_network_id:match("^xantech%-zone%-(%d+)$")
  return n and tonumber(n) or nil
end

local function apply_state(device, s)
  if not s then return end
  device:emit_event(caps.switch.switch(s.power and "on" or "off"))
  if s.volume ~= nil then
    device:emit_event(caps.audioVolume.volume(to_st_vol(s.volume)))
  end
  device:emit_event(caps.audioMute.mute(s.mute and "muted" or "unmuted"))
  if s.source ~= nil then
    local st_src = SRC_TO_ST[s.source]
    if st_src then
      device:emit_event(CAP_SOURCE.source({ value = st_src }))
    end
  end
end

local function refresh(device)
  local n = zone_num(device)
  if not n then return end
  local s, err = api.get_zone(conf.host, conf.port, n)
  if s then apply_state(device, s)
  else log.warn(("Zone %d refresh failed: %s"):format(n, tostring(err))) end
end

local function send(tag, device, props)
  local n = zone_num(device)
  cosock.spawn(function()
    local data, err = api.update_zone(conf.host, conf.port, n, props)
    if data == nil then log.error(tag .. " failed: " .. tostring(err)) end
  end, tag .. "-" .. device.device_network_id)
end

local function make_device(driver, n, name)
  driver:try_create_device({
    type              = "LAN",
    device_network_id = ("xantech-zone-%d"):format(n),
    label             = name,
    profile           = "audiozone",
    manufacturer      = "Xantech",
    model             = "Audio Controller",
  })
end

local function discovery_handler(driver, _, _)
  log.info("xantech: discovery called")
  local known = {}
  for _, d in ipairs(driver:get_devices()) do known[d.device_network_id] = true end

  cosock.spawn(function()
    local zones, err = api.get_zones(conf.host, conf.port)
    if not zones then
      log.warn("xantech: get_zones failed: " .. tostring(err))
      return
    end
    for zone_str, zone_data in pairs(zones) do
      local n = tonumber(zone_str)
      if n then
        local dni = ("xantech-zone-%d"):format(n)
        if not known[dni] then
          local name = (zone_data.name and zone_data.name ~= "" and zone_data.name)
                       or conf.zones[n] or ("Zone " .. tostring(n))
          log.info("xantech: creating zone " .. n .. " (" .. name .. ")")
          make_device(driver, n, name)
        end
      end
    end
  end, "xantech-discovery")
end

local function device_init(driver, device)
  log.info("xantech: init " .. device.label)
  cosock.spawn(function() refresh(device) end, "init-" .. device.device_network_id)
end

local function device_added(driver, device)
  log.info("xantech: added " .. device.label)
  device_init(driver, device)
end

local function cmd_on(_, device, _)
  device:emit_event(caps.switch.switch("on"))
  send("cmd_on", device, { power = true })
end

local function cmd_off(_, device, _)
  device:emit_event(caps.switch.switch("off"))
  send("cmd_off", device, { power = false })
end

local function cmd_set_volume(_, device, cmd)
  local vol = cmd.args.volume
  device:emit_event(caps.audioVolume.volume(vol))
  send("cmd_vol", device, { volume = to_fl_vol(vol) })
end

local function cmd_vol_up(_, device, _)
  send("cmd_vup", device, { volume_delta = conf.volume_step })
  cosock.spawn(function() refresh(device) end, "vup-" .. device.device_network_id)
end

local function cmd_vol_down(_, device, _)
  send("cmd_vdn", device, { volume_delta = -conf.volume_step })
  cosock.spawn(function() refresh(device) end, "vdn-" .. device.device_network_id)
end

local function cmd_mute(_, device, _)
  device:emit_event(caps.audioMute.mute("muted"))
  send("cmd_mute", device, { muted = true })
end

local function cmd_unmute(_, device, _)
  device:emit_event(caps.audioMute.mute("unmuted"))
  send("cmd_unmute", device, { muted = false })
end

local function cmd_set_mute(driver, device, cmd)
  if cmd.args.state == "muted" then cmd_mute(driver, device, cmd)
  else cmd_unmute(driver, device, cmd) end
end

local function cmd_set_source(_, device, cmd)
  local st_src = cmd.args.source
  local src_num = ST_TO_SRC[st_src]
  if src_num then
    device:emit_event(CAP_SOURCE.source({ value = st_src }))
    send("cmd_src", device, { source = src_num })
  else
    log.warn("Unknown source: " .. tostring(st_src))
  end
end

local function start_poll(driver)
  cosock.spawn(function()
    while true do
      cosock.socket.sleep(conf.poll_interval)
      for _, device in ipairs(driver:get_devices()) do
        refresh(device)
      end
    end
  end, "xantech-poll")
end

local driver = Driver("Xantech Audio", {
  discovery = discovery_handler,
  lifecycle_handlers = { init = device_init, added = device_added },
  capability_handlers = {
    [caps.switch.ID] = {
      [caps.switch.commands.on.NAME]  = cmd_on,
      [caps.switch.commands.off.NAME] = cmd_off,
    },
    [caps.audioVolume.ID] = {
      [caps.audioVolume.commands.setVolume.NAME]  = cmd_set_volume,
      [caps.audioVolume.commands.volumeUp.NAME]   = cmd_vol_up,
      [caps.audioVolume.commands.volumeDown.NAME] = cmd_vol_down,
    },
    [caps.audioMute.ID] = {
      [caps.audioMute.commands.mute.NAME]    = cmd_mute,
      [caps.audioMute.commands.unmute.NAME]  = cmd_unmute,
      [caps.audioMute.commands.setMute.NAME] = cmd_set_mute,
    },
    [CAP_SOURCE.ID] = {
      [CAP_SOURCE.commands.setSource.NAME] = cmd_set_source,
    },
  },
})

start_poll(driver)
driver:run()
