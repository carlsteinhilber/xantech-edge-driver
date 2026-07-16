-- ─── Flask API Client ─────────────────────────────────────────────────────────
local log    = require "log"
local cosock = require "cosock"
local json   = require "dkjson"

local M = {}

local function request(host, port, method, path, body)
  local sock, err = cosock.socket.tcp()
  if not sock then
    log.error("api: tcp() failed: " .. tostring(err))
    return nil, tostring(err)
  end
  sock:settimeout(10)

  local ok, err = sock:connect(host, port)
  if not ok then
    sock:close()
    log.error(("api: connect %s:%d failed: %s"):format(host, port, tostring(err)))
    return nil, tostring(err)
  end

  local req_body = body and json.encode(body) or ""
  local lines = {
    method .. " " .. path .. " HTTP/1.0",
    "Host: " .. host .. ":" .. tostring(port),
    "Accept: application/json",
    "Content-Type: application/json",
    "Content-Length: " .. tostring(#req_body),
    "",
    req_body,
  }
  local req_str = table.concat(lines, "\r\n")

  local ok, err = sock:send(req_str)
  if not ok then
    sock:close()
    log.error("api: send failed: " .. tostring(err))
    return nil, tostring(err)
  end

  local chunks = {}
  while true do
    local chunk, err, partial = sock:receive(4096)
    if chunk then
      chunks[#chunks + 1] = chunk
    elseif partial and #partial > 0 then
      chunks[#chunks + 1] = partial
      break
    else
      break
    end
  end
  sock:close()

  local response = table.concat(chunks)
  local status   = tonumber(response:match("^HTTP/%S+ (%d+)"))
  local body_str = response:match("\r\n\r\n(.-)%s*$") or ""

  if not status or status < 200 or status >= 300 then
    log.error(("api: %s %s:%d%s -> HTTP %s"):format(method, host, port, path, tostring(status)))
    return nil, "HTTP " .. tostring(status)
  end

  if #body_str == 0 then return {}, status end

  local data, _, decode_err = json.decode(body_str)
  if decode_err then
    log.error("api: JSON decode error: " .. tostring(decode_err))
    return nil, decode_err
  end
  return data, status
end

function M.get_zones(host, port)
  return request(host, port, "GET", "/api/zones", nil)
end

function M.get_zone(host, port, zone_num)
  return request(host, port, "GET", ("/api/zones/%d"):format(zone_num), nil)
end

function M.update_zone(host, port, zone_num, props)
  return request(host, port, "PUT", ("/api/zones/%d"):format(zone_num), props)
end

return M
