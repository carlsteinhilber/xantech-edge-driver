# SmartThings Edge Driver — Xantech MRC88 Audio Amplifier
## Companion driver to the PyXantech Flask app controller

<table><tr>
<td valign="top">

A SmartThings Edge driver that exposes each enabled zone of a Xantech MRC88 multi-zone amplifier as a SmartThings device, with full control over power, volume, mute, and source selection.

The driver communicates with a Raspberry Pi or other system running the [PyXantech](https://github.com/carlsteinhilber/pyxantech) Flask app with updated REST API, which in turn interfaces with the Xantech hardware over serial connection. 


## Features
- Zone discovery is dynamic — the driver queries the PyXantech API at startup and creates a SmartThings device for each enabled zone, using the zone names defined in PyXantech app's config.json.
- A card is created in the SmartThings app for each zone, so it can be moved to the appropriate room in your locations
- Controls each zone's
   - Power
   - Volume
   - Source
   - Mute
- Each card is renamable within the app, and will respond to voice commands such as "Hey Google, turn on the Kitchen speakers". Write routines for more complex control.
- The Source selector is a custom capability, hardcoded with the names taken from PyXantech's config.json at build time.

---

## Requirements
- **RS-232 capable Xantech amp**
- **Raspberry Pi** running:
   - [**PyXantech**](https://github.com/carlsteinhilber/pyxantech) (see this project for more information)
- A separate **desktop or laptop** running:
   - **Windows** (I've only tested this process on Windows; other operating systems may work, but things like the included bash scripts would need to be edited)
   - **Python 3**
   - **requests**
   - **SmartThings CLI**
- **SmartThings Hub V2** (or later) on the same LAN as the PyXantech Pi
- **SmartThings app** running on a phone or other iOS or Android device
- **SmartThings developer account** with a channel created


</td>
<td valign="top" align="right">
<img width="330" src="xantech-driver-card-2026.gif" />
</td>
</tr></table>


---

## Setup

### 1. Set up the PyXantech installation

Set up your Raspberry Pi running PyXantech (complete instructions available [here](https://github.com/carlsteinhilber/pyxantech))
   - be sure that it's running properly, and can control your Xantech amplifier on it's own, first; if it can't then this Edge Driver won't be able to either.
   - the Pi and the PyXantech app need to be up and running while the Edge driver enters discovery phase, or it will not create devices or cards in the SmartThings app

### 2. Set up the development system

Next, you will want a desktop or laptop, we'll call this your "development machine". It should be something **other** than the Raspberry Pi above. The following steps assume it is running Windows. If you're using a different operating system, you will need to know how and when to adjust the process for that environment.

Open **Windows Command Prompt** (aka Terminal) as Administrator
- in the Windows Search box at the bottom left of your desktop, enter `cmd`
- from the right pane of the pop-up window, click on **Run as Administrator**
- navigate to the root of your file system
```bash
cd /
```   

Install **Git**
- using the Git CLI is generally the easiest, most straight-forward way to build this project.
- you can use other methods, such as downloading the .zip of the project directly from this page, but for this guide I will assume you are using Git
```bash
winget install --id Git.Git -e --source winget
```
- winget and Git require administrator rights, and will prompt for the administrator privileges if you did not already run the Windows Command Prompt as Administrator as described above

Create a directory for Git projects, if one does not exist
```bash
mkdir git
cd git
``` 

Check your **Python** version
```bash
python -V
```
   - if it returns `python: command not found` or if the version is less than 3.9, you'll want to install/update Python 3 (see online tutorials for "windows install python 3")
      - if you're running Windows, I highly recommend using the Python Install Manager (available for free in the Microsoft Store, or from the official Python website), it eases a lot of the frustrations you can have with Python and Windows

Check your Python **PIP** version
```bash
pip -V
```
  - if the system can not find PIP (`pip: command not found`), or the version reported is not 3.x or greater, install Python3 PIP (again, Google "windows install python pip 3", or read the documentation for Python Install Manager)

Install the `requests` package
```bash
pip install requests
```

Install and set-up the **SmartThings Command Line Interface** (or CLI)
   - installation instructions are here: [installation guide](https://github.com/SmartThingsCommunity/smartthings-cli)

Install or **clone this project** to your development machine
```bash
# Clone this repo
git clone https://github.com/carlsteinhilber/xantech-edge-driver.git
cd xantech-edge-driver
```

Open **Notepad**
- in the Windows Search box at the bottom left of your desktop, enter `notepad`, and hit ENTER or click **Open** in the right pane of the pop-up window
- you'll use Notepad to copy/paste some IDs you'll need throughout the process
- to start, paste the IP of the Raspberry Pi running PyXantech in the first row, as well as the port number you defined in config.json for `webuiport` in row 2


### 3. Create a SmartThings developer account and token

Point a web browser to https://developer.smartthings.com/
   - if you don't already have an account, create one and login

Now go to https://account.smartthings.com/tokens
   - if it requests you to login, use the same account as above
   - click `Generate Token`
   - enable everything in the **Capabilities** scope
   - click `Save`
   - copy the token ID to row 3 of your Notepad, it's the only time you will see it
   - these tokens are only viable for 24 hours, so if you start this process, leave in the middle, and come back to it later, you may need to generate a new token before continuing

### 4. Get your developer namespace

Use the SmartThings CLI to determine your unique namespace ID
```bash
smartthings capabilities --namespace
```
   - if this is the first time you're using a SmartThings CLI command, it will likely prompt you to login via a web browser. Once authenticated, it should not ask you to login again.
   - copy the namespace it reports back to row 4 of your Notepad page. It will look something like "quizicalardvark12345"

### 5. Configure and build the driver

I've created a script that prompts you for all the information you've collected so far, and builds the driver for you.

Ensure that the PyXantech Pi is running and accessible on your network (double-check that you can view the web UI in a web browser, ie: `http://<*ip_address*>:5000/`).

Then run the script on your development machine:
```bash
python setup_sources.py
```
- `Pi IP address`: enter the IP address of the PyXantech Pi (ex: 192.168.1.20). If you've been following these steps, you should be able to copy/paste the value from line 1 of your Notepad.
- `webuiport port`: enter the port number of the PyXantech Flask UI, as defined in the config.json (default 5000). Copy/Paste from line 2 of your Notepad.
- `Personal access token`: the token you generated at https://account.smartthings.com/tokens in step 3. Copy/Paste from line 3 of your Notepad.
- `Your namespace`: the namespace you found via the SmartThings CLI command `smartthings capabilities --namespace` command in step 4. Copy/Paste from line 4 of your Notepad.

#### What it's doing

<small>The script will prompt you first for the IP address and webuiport of the PyXantech Raspberry Pi. These values are saved to the `src/config.lua` file to allow the driver to find your Pi on the network.</small>

<small>The script will then also use that IP and port to connect to the PyXantech Pi and download the names of it's zones and sources as defined in it's config.json. Because of a limitation in SmartThings, the source names must be hard-coded into the driver as a "custom capability". So if you ever update the sources, you must rebuild and reupload the driver to your hub and rediscover the devices. The script will allow you to review the names it has discovered.</small>

<small>Next it will ask for your Personal Access Token that you generated at https://account.smartthings.com/tokens in step 3. This is used for generating the driver's custom capabilities and presentation. This value is NOT saved during the process. Again, for security, these tokens exist for only 24 hours once generated, so you will likely need to generate a new token if you come back to this process in the future.</small>

<small>Next it will ask for your developer namespace that you captured from the `smartthings capabilities --namespace` command in step 4. The namespace value is used to prepend the name of the custom capability, making it uniquely yours (ex: `<*your-namespace*>.audioSourceSelector`). This unique ID is saved to audiozone.yml, and used in building the driver.</small>

<small>Finally, the script will rebuild the `src/config.lua`, and `profiles/audiozone.yml` files, configure the presentation of the custom capability and to build the final package, and then save the driver as a .zip file.</small>


### 6. Uploading and Installing

We now need to install the driver package to your SmartThings hub. With the new driver package built, and the driver.zip created from step 5

Find your channel and hub ID
```
smartthings edge:channels
```
   - copy the Channel ID to line 5 of your Notepad
```
smartthings devices --type HUB
```
   - copy the Hub ID to line 6 of your Notepad


Upload the driver to your channel
```
smartthings edge:drivers:package driver.zip
```


Enroll your hub in your channel (first time only)
```
smartthings edge:channels:enroll
```

Install the driver on your hub, replace `<*your-channel-id*>` with the ID from line 5 of your Notepad, and `<*your-hub-id*>` with the ID from line 6.
```
smartthings edge:drivers:install -C <*your-channel-id*> -H <*your-hub-id*>
```

Restart the hub
   - The hub must be **power-cycled** (not just restarted via the app) to load a
newly installed driver. Typically this is done by unplugging the hub, waiting 20 seconds, and then plugging it back in.


### 7. Discovery

The PyXantech app has an SSDP broadcaster built in — it advertises the device on the LAN and responds to M-SEARCH requests automatically when it starts.

Once the SmartThings hub has restarted, again, ensure that the Raspberry Pi is on, and the PyXantech app is running (double-check that you can view the PyXantech web UI):

- Open the SmartThings app on your mobile device
- Tap the **+** upper right corner, then **Add device**
- Tap the **Scan for nearby devices** button toward the bottom of the screen

One device will be created per enabled zone of your PyXantech app.
Zone names are pulled directly from the PyXantech configuration.

That's it! You should now have one or more cards/devices added to your SmartThings Devices page. You can move them to their appropriate rooms, or add them to your favorites. Each card should control the zone that's labelled.

If you add or delete a ***zone*** in the PyXantech configuration, you shouldn't need to reupload the driver. Simply delete the existing zone devices in the app, then scan again to rediscover the new zones.

If you add or delete a ***source*** in the PyXantech configuration then that will require a rebuild and upload of the driver. (see [Updating the Driver](#updating-the-driver) below)

---

## Updating the Driver

After any change to driver's source files, or any changes to the audio sources in the PyXantech configuration, you will need to rebuild and repackage the driver, and reinstall it onto your hub:

1. Rebuild `driver.zip` (make any changes to the PyXantech configuration *first*, and make sure it is running properly, then re-run the script from [step 5](#5-configure-and-build-the-driver))
2. Upload: `smartthings edge:drivers:package driver.zip` (your hub should already be enrolled in your channel)
3. Install: `smartthings edge:drivers:install -C <channel-id> -H <hub-id>` (your channel and hub ID should remain the same as before, or you can find them again via the commands in [step 6](#6-uploading-and-installing))
4. **Power-cycle the hub** — the driver process does not restart automatically
   on upload/install
5. The devices already discovered in the SmartThings app *should* adopt the new driver (the first time you tap on a device card, it may show a notification that it needs to update capabilitues; simply return to the main screen, then tap the device card again). But if you experience any issues, or if you've made updates to the zones in your PyXantech configuration, you'll want to delete the existing devices and rescan as described in [step 7](#7-discovery).

---

## Utilities

### `setup_sources.py`

Creates or updates the `audioSourceSelector` custom capability and presentation,
updates `src/config.lua`, and rebuilds `driver.zip`. Run this whenever you
change your source list, as described in [step 5](#5-configure-and-build-the-driver)

```
pip install requests
python setup_sources.py
```

### `fix_presentation.py`

Patches the `audioSourceSelector` presentation to ensure the automation action
includes the required `setSource` command reference. This Run this if SmartThings
routines fail with "There was a problem connecting" when using source selection.  

```
python fix_presentation.py
```

---

## Capabilities

Each zone device exposes:

| Capability | Controls |
|---|---|
| `switch` | Zone power on/off |
| `audioVolume` | Volume (0–100 in ST, scaled to 0–38 on hardware) |
| `audioMute` | Mute/unmute |
| `<*your-namespace*>.audioSourceSelector` | Source selection |

State is polled from the PyXantech Flask API every 30 seconds.

---

## Project File structure

```
xantech-edge-driver/
├── .gitignore
├── README.md
├── config.yml                  # Driver manifest (name, packageKey, permissions)
├── fix_presentation.py         # script to fix presentation errors
├── package-app.py              # script to build driver.zip archive
├── search-parameters.yaml      # ssdp profile
├── setup_sources.py            # script to configure and build the driver
├── profiles/
│   └── audiozone.yml           # Device profile: capabilities and preferences
└── src/
    ├── api.lua                 # PyXantech REST API commands
    ├── config.lua              # PyXantech hardcoded configuration
    └── init.lua                # Main driver: lifecycle handlers + capability commands
```

---

## How It Works

1. The PyXantech app on the Pi exposes a REST API at `/api/zones` returning the
   state and name of each enabled zone.
2. When SmartThings triggers discovery (`Scan Nearby`), the hub sends an
   M-SEARCH multicast. The PyXantech app's built-in SSDP responder replies with the device location.
3. The Edge driver's discovery handler calls `/api/zones`, creates a SmartThings
   LAN device for each zone not already known, and names it from the API response.
4. Each device polls `/api/zones/<n>` every 30 seconds to stay in sync.
5. Commands from the ST app (power, volume, mute, source) are sent to the Pi
   via `PUT /api/zones/<n>`.

---

## Known Limitations

- **Host/port are hardcoded** in `src/config.lua`. If your Pi's IP changes,
  you must update config and redeploy the driver.
- **Voice commands** for volume and source do not work through SmartThings
  voice or Alexa. Power on/off works. Use SmartThings routines instead.
- **Routines with source selection**: when creating a new routine, add and save
  it without the source action first, then re-open and add the source action.
  This works around a SmartThings app bug with custom capabilities in new routines.
- **Zone 2 on MRC88**: the MRC88 treats zone 2 as an output-only zone in some
  configurations. Verify your hardware setup if zone 2 behaves unexpectedly.


---

## License

MIT
