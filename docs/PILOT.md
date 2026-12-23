# Try the portable LocalBridge build

These unsigned x64 builds are intended for private testing. Use only a trusted network and nonsensitive files. HTTP is the default. Do not disable browser or operating system protections to install a build.

## First use

1. Open the latest successful [LocalBridge checks run](https://github.com/kumarxpriyanshu/LocalBridge/actions/workflows/pilot.yml) for the branch under test. Sign in and download the artifact for your computer within seven days.
2. Extract the ZIP. On Linux, also extract the tar.gz archive inside. Move the complete application folder to its permanent location. Keep the extension and _internal folders alongside the executable.
3. On Windows, run LocalBridge.exe. On Ubuntu, open a terminal in that folder and run `./LocalBridge`. This registers the local helper for Google Chrome. No separate Python installation is required.
4. Open `chrome://extensions` in desktop Chrome. Enable **Developer mode**, click **Load unpacked**, and select the extracted **extension** folder. Pin LocalBridge.
5. Join the same private network on both devices. Select **Start sharing**, scan the QR on your phone and approve the device on your computer. Send a test photo, accept it, then try sending one back. Tap **Download** on the phone to save it.
6. Close the sharing tab or click **Stop sharing**. Completed files stay in Downloads/LocalBridge on the laptop.

To unregister, stop sharing and run `./LocalBridge --remove` on Linux or `.\LocalBridge.exe --remove` in Windows PowerShell. Remove the extension in Chrome before deleting the extracted folder.

## Managed HTTPS testing

The native helper reads LOCALBRIDGE_CERT and LOCALBRIDGE_KEY from the environment that starts Chrome. Supply absolute paths to a trusted certificate chain and matching private key, then fully exit and reopen Chrome with both settings. The certificate must cover 127.0.0.1 and the advertised LAN IP. Both clients need to trust its issuer. Keep private keys outside this project. Never bypass a certificate warning. Confirm both URLs use HTTPS before sending. Standard manual startup remains HTTP.

## Release gates

Automated checks use isolated browser profiles and loopback addresses. Physical-device testing still needs Ubuntu and Windows laptops, Android and iOS cameras, real hotspot routing, firewall prompts, offline restarts, interrupted transfers and sustained large files. Public rollout also needs a trusted default transport, signed distribution, privacy review, and platform-specific updates and removal testing.
