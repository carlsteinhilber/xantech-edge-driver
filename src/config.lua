-- ─── User Configuration ───────────────────────────────────────────────────────

return {
  host          = "192.168.1.X",   -- IP address of your Raspberry Pi
  port          = 5000,             -- Port the Flask app runs on
  poll_interval = 30,               -- Seconds between state refreshes
  volume_max    = 38,               -- Xantech MRC88 max volume value
  volume_step   = 2,                -- Steps for volume up/down commands

  -- Fallback zone names if Flask does not return a name for a zone.
  -- Keys are Xantech zone numbers (1-8).
  zones = {
    [1] = "Zone 1",
    [2] = "Zone 2",
    [3] = "Zone 3",
    [4] = "Zone 4",
    [5] = "Zone 5",
    [6] = "Zone 6",
    [7] = "Zone 7",
    [8] = "Zone 8",
  },

  -- Xantech source number -> custom capability enum value.
  -- Enum values must match your audioSourceSelector capability exactly.
  -- Run setup_sources.py to generate this automatically.
  sources = {
    [1] = "source1",
    [2] = "source2",
    [3] = "source3",
    [4] = "source4",
    [5] = "source5",
  },
}
