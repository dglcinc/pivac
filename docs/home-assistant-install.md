<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# Home Assistant install on the Intel Mac mini

Home Assistant OS 18.4 goes on the Late 2014 Mac mini (A1347, Macmini7,1) as its only system. The M2 prepares a boot stick and serves the image; the mini writes it to its own drive. The plan this serves is `home-assistant-plan.md`.

The install erases the mini's drive.

## What you need

| Item | Note |
|---|---|
| USB stick, 8 GB or larger | erased in part 2 |
| Ethernet cable to the mini | WiFi is not used |
| USB keyboard and a display | on the mini, for parts 1, 3 and 4 |
| The M2 at 10.0.0.83 | same LAN as the mini |

## Part 1: on the mini, in macOS

1. Copy off anything worth keeping.
2. In Terminal, set the mini to power on after an outage:

   ```
   sudo pmset -a autorestart 1
   ```

3. Shut the mini down.

## Part 2: on the M2

1. Download both images, about 6.5 GB together:

   ```
   mkdir -p ~/haos && cd ~/haos
   curl -LO https://releases.ubuntu.com/26.04.1/ubuntu-26.04.1-desktop-amd64.iso
   curl -L -o haos.img.xz https://github.com/home-assistant/operating-system/releases/download/18.4/haos_generic-x86-64-18.4.img.xz
   ```

2. Check both. The first line must print the hash shown under it; the second must print nothing:

   ```
   shasum -a 256 ubuntu-26.04.1-desktop-amd64.iso
   xz -t haos.img.xz
   ```

   ```
   601e30fbf5d97759367c632e2c33630665039b7e2158fd068403da3ccf1bda1f
   ```

   If `xz` is missing, `brew install xz`.

3. Plug in the USB stick and find its disk number:

   ```
   diskutil list external physical
   ```

4. Write the Ubuntu image to it. Replace `N` with the stick's number in both lines. The second line takes several minutes and prints nothing until it ends:

   ```
   diskutil unmountDisk /dev/diskN
   sudo dd if=ubuntu-26.04.1-desktop-amd64.iso of=/dev/rdiskN bs=4m
   ```

   macOS then says the disk is unreadable. Choose Eject.

5. Serve the Home Assistant image to the LAN, and leave this running:

   ```
   cd ~/haos && python3 -m http.server 8000
   ```

   Allow incoming connections if macOS asks.

## Part 3: on the mini, in Ubuntu

1. Plug in the stick and the Ethernet cable. Hold **Option** while pressing power, and choose **EFI Boot**.
2. Choose **Try Ubuntu**. Close the installer window when it opens.
3. Open Terminal (Ctrl-Alt-T) and list the drives:

   ```
   lsblk -d -o NAME,SIZE,MODEL
   ```

   Pick the internal drive by its size and model. A Fusion Drive shows as two drives; pick the small SSD. The USB stick is the 8 GB one; leave it alone.

4. Write the image. Replace `sdX` with the drive from step 3:

   ```
   curl http://10.0.0.83:8000/haos.img.xz | xz -dc | sudo dd of=/dev/sdX bs=4M status=progress
   sync
   ```

   It takes several minutes and must end with no error from `curl` or `xz`.

5. Shut down from the menu at the top right. Pull the stick.

## Part 4: first start

1. Power the mini on. A folder icon may show for up to 30 seconds before Home Assistant starts. If the folder stays, hold Option at power-on and choose EFI Boot.
2. Wait about five minutes, then open `http://homeassistant.local:8123` on the M2 and create the account.
3. On the M2, stop the server from part 2 with Ctrl-C.
4. Reserve a fixed address for the mini on the UCG. The AirMaster units will hold this address.
5. In Home Assistant, Settings, Add-ons, install **Mosquitto broker** and start it. Under Settings, People, add a user for the units.
6. On each AirMaster's Unit page, under Home Assistant (MQTT), enter the mini's address and that user. The unit appears under Settings, Devices.
7. Test the outage setting: pull the mini's power for ten seconds and restore it. The mini should start without a press of its button.
