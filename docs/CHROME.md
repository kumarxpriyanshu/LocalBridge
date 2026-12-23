# Share files with LocalBridge in Chrome

**Using a phone?** No installation needed. If the laptop already shows a QR code, [start at the phone step](#connect-your-phone).

**Setting up the laptop?** You’ll install a small helper that starts sharing on your laptop, then add a button to Chrome. You need internet for setup. After that, both devices can share files over the same Wi-Fi or phone hotspot with mobile data off.

> This is an early test version. Use a trusted private network and a nonsensitive test file. Transfers are unencrypted, and the laptop keeps a copy of every completed file.

## One-time laptop setup

### 1. Download LocalBridge

1. Use Google Chrome on a Windows or Ubuntu laptop. If you already have the latest project folder, skip the download.
2. [Download LocalBridge as a ZIP](https://github.com/kumarxpriyanshu/LocalBridge/archive/refs/heads/main.zip). If GitHub shows a 404, sign in with an account that has access to the project.
3. Right-click the ZIP and choose **Extract All** on Windows or **Extract Here** on Ubuntu. Move the extracted folder somewhere permanent, such as **Documents**.
4. Open the folder until you see **app.py**, **extension**, **native** and **scripts** together. Keep this folder open. Moving or deleting it later can break the extension.

### 2. Set up the helper

Choose **only your laptop’s operating system** below. Run each command separately, pressing Enter after each one. If a command fails, stop and check [Troubleshooting](#troubleshooting).

<details>
<summary><strong>Windows — click to expand</strong></summary>

Windows support is experimental.

1. In the folder from step 1, click the File Explorer address bar, type `powershell` and press Enter.
2. Check your Python version.

```powershell
py -3 --version
```

If the command is missing or the version is below 3.11, [install Python for Windows](https://www.python.org/downloads/windows/) and open PowerShell again in the same folder.

3. Run these three lines in order. The second downloads the required packages and may take a few minutes.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe native\register.py
```

</details>

<details>
<summary><strong>Ubuntu — click to expand</strong></summary>

1. In the folder from step 1, right-click an empty area and choose **Open in Terminal**.
2. Check that Python is version 3.11 or newer.

```bash
python3 --version
```

3. On Ubuntu 24.04, run the following commands. If Ubuntu asks for your password, type it and press Enter. Characters stay hidden while you type.

```bash
sudo apt update
sudo apt install python3-venv
bash scripts/install.sh
.venv/bin/python native/register.py
```

</details>

**Success looks like** a line starting with `Registered` followed by a file path. You can now close the terminal. You won’t need these commands each time you share.

### 3. Add the Chrome button

1. Paste `chrome://extensions` into Chrome’s address bar and press Enter.
2. Turn on **Developer mode** in the top-right corner.
3. Click **Load unpacked**. Inside the LocalBridge folder, select the **extension** folder containing `manifest.json`.
4. Look for **LocalBridge** in the list. Click the puzzle-piece icon in Chrome’s toolbar and pin **LocalBridge**.

## Share a file

### Start on the laptop

1. Connect both devices to the same private Wi-Fi. You can also turn on your phone’s hotspot and connect the laptop to it.
2. Click **LocalBridge → Start sharing** in Chrome. A new tab should show a QR code. Keep it open.

### Connect your phone

1. Open the phone’s camera, scan the laptop’s QR code within two minutes and tap the link.
2. On the laptop, click **Approve device** only if you recognize the device that just connected.
3. When both screens show **Ready to share**, try a small photo.

| Direction | What to do |
| --- | --- |
| Phone → laptop | On the phone, choose the photo and tap **Send**. Click **Accept** on the laptop. Find the photo in **Downloads → LocalBridge**. |
| Laptop → phone | On the laptop, choose the photo and click **Send**. Tap **Accept** on the phone. When you see **Saved on laptop**, tap **Download** on the phone to save your copy. |

**Finished?** Close the sharing tab or click **LocalBridge → Stop sharing**. **Disconnect** only ends the guest session.

## Troubleshooting

| What you see | What to try |
| --- | --- |
| A command says it cannot find a file | Reopen the terminal in the folder containing `app.py` and try again. |
| Chrome says the manifest is missing | Extract the ZIP first. Select the **extension** folder inside the extracted project. |
| **Check your helper** | Repeat step 2 until you see `Registered`, then restart Chrome. If you moved the folder, repeat step 3 too. |
| QR code expired | Click **New QR code** and scan again. |
| The phone can’t open the link | Check that both devices are on the same Wi-Fi or hotspot. If a VPN is active, check whether it allows local connections. |

<details>
<summary><strong>Remove LocalBridge</strong></summary>

Stop sharing. Open the terminal in the project folder as in step 2. Run the command for your system.

**Windows**

```powershell
.\.venv\Scripts\python.exe native\register.py --remove
```

**Ubuntu**

```bash
.venv/bin/python native/register.py --remove
```

Open `chrome://extensions` and click **Remove** on LocalBridge. Files you transferred stay on the laptop.

</details>

<details>
<summary><strong>Advanced setup and developer tests</strong></summary>

The expected extension ID is `ejhegmngckhbaccbgndangdmdmlldhcm`. For custom Linux Chrome profiles, append `--profile-root /absolute/path/to/user-data` to registration and removal. Choose the directory containing `Default`.

The helper listens on all IPv4 interfaces. Avoid public networks and port forwarding. See the [README](../README.md) for manual startup.

## Linux tests

Use Node.js and install Playwright and zxing-cpp into the project venv. The first test simulates Chrome events. The second runs the registered host directly. The last requires a full Chrome for Testing binary supporting extensions.

```bash
node tests/worker.test.cjs
CHROMIUM=/path/to/chromium .venv/bin/python tests/native_flow.py
CHROMIUM=/path/to/chrome-for-testing .venv/bin/python tests/extension_flow.py
```

Physical testing still needs to cover toolbar clicks, camera scans, Chrome restarts, shutdown and mobile downloads. HTTP transfers remain unencrypted.

</details>
