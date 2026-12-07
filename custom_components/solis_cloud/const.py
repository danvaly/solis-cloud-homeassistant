"""Constants for the Solis Cloud integration."""

DOMAIN = "solis_cloud"

# SolisCloud device control command ids (hybrid / energy storage inverters)
CID_STORAGE_MODE = 636   # bit field, see STORAGE_BIT_*
CID_BACKUP_SOC = 157     # "Batt Reserved SOC" used when battery reserve is on
CID_OVERDISCHARGE_SOC = 158
CID_FORCE_CHARGE_SOC = 160

CONTROL_CIDS = (CID_STORAGE_MODE, CID_BACKUP_SOC, CID_OVERDISCHARGE_SOC, CID_FORCE_CHARGE_SOC)

# Bits of the storage mode register (cid 636)
STORAGE_BIT_SELF_USE = 1 << 0
STORAGE_BIT_TOU = 1 << 1
STORAGE_BIT_OFF_GRID = 1 << 2
STORAGE_BIT_BATTERY_WAKEUP = 1 << 3
STORAGE_BIT_BATTERY_RESERVE = 1 << 4
STORAGE_BIT_GRID_CHARGE = 1 << 5
STORAGE_BIT_FEED_IN_PRIORITY = 1 << 6
