<div align="center">

<img src="assets/lethe.svg" width="104" alt="Lethe">

# Lethe

**A private session that leaves no memory.**

Lethe runs [Tails](https://tails.net) in a sealed, amnesic virtual machine inside one window,<br>
connects it to Tor, and erases every trace of it when you are done.

Made for journalists, and for anyone whose sources depend on what a computer forgets.

<br>

![Linux](https://img.shields.io/badge/Linux-Arch%20·%20Debian%20·%20Ubuntu%20·%20Fedora%20·%20openSUSE-1e2026?style=flat-square&labelColor=0b0b0c)
![Tails](https://img.shields.io/badge/Tails-signature%20verified%20on%20every%20start-1e2026?style=flat-square&labelColor=0b0b0c)
![Sandbox](https://img.shields.io/badge/sandbox-KVM%20%2B%20bubblewrap-1e2026?style=flat-square&labelColor=0b0b0c)
![Network](https://img.shields.io/badge/network-Tor%20·%20optional%20WireGuard-1e2026?style=flat-square&labelColor=0b0b0c)
![Memory](https://img.shields.io/badge/memory-wiped%20on%20exit-1e2026?style=flat-square&labelColor=0b0b0c)
![Hardened](https://img.shields.io/badge/hardened%20with-Claude%20Mythos%205.2-5b7db1?style=flat-square&labelColor=0b0b0c)

<br>

<img src="docs/session.png" width="840" alt="A Lethe session: Tails running inside the Lethe window">

</div>

## Quick start

```sh
gh repo clone cempack/lethe && ./lethe/install.sh
lethe
```

Press **Start Session**. About a minute later you are on a Tails desktop, connected to Tor.
Press **End Session** and its memory is overwritten with zeros.

<img align="right" src="docs/launcher.png" width="250" alt="The Lethe launcher">

| | |
|---|---|
| `lethe` | open the app |
| `lethe start` | open it and start a session at once |
| `lethe stop` | destroy the running session immediately |
| `lethe doctor` | check every protection on this machine |
| `lethe feather` | carry the Feather Monero wallet in every session |

Runs on Arch/Omarchy, Debian 12+, Ubuntu 24.04+, Fedora and openSUSE. Uninstall with `./install.sh --uninstall`.

## For journalists

- **Talk to a source, open a leak, research a story** in a workspace that exists only in memory. There is no virtual disk to seize or recover.
- **One click.** No USB stick, no reboot, no Welcome Screen, no Tor setup. Your own keyboard layout just works.
- **Bring things in, never out.** What you copy on your computer can be pasted in Tails (text and images). Nothing copied in Tails ever reaches your computer, and what a password manager marks as a secret is never shared.
- **Nobody sees it when you step away.** The session is destroyed the moment your computer locks its screen, or after 10 minutes nobody used it, and Tails is covered whenever its window is not in front. **Ctrl+Alt+Backspace** destroys it at once.
- **A tripwire while you work.** The session is destroyed at once if a debugger attaches, someone logs in remotely, or a new keyboard is plugged in. On Hyprland, it hides itself while your screen is being shared or recorded.

## A Monero wallet, if you need one

Tails has no Monero wallet. `lethe feather` adds [Feather](https://featherwallet.org) to every session:

- **Verified like Tails.** The official Linux build is checked against Feather's signing key, pinned by fingerprint
  (`8185 E158 A333 30C7 FD61 BC0D 1F76 E155 CEFB A71C`, shipped with Lethe), when it is downloaded and again before
  every session. The daily update keeps it current; `lethe feather remove` stops carrying it.
- **Nothing added to Tails.** It reaches the session on the read-only config disc and runs from memory, through Tails' own Tor.
- **Strict from the first start.** Onion services only (nodes, updates, everything), locked after 5 minutes unused,
  no logs, no price or news feeds.
- **Amnesic.** Wallets live in the session's memory: restore yours from its seed (a 16-word Polyseed knows its own
  restore height) and it is gone when the session ends. Write the seed on paper, never on the computer.

## What protects a session

| | |
|---|---|
| **Amnesia** | No disk. Guest memory is locked out of swap and crash dumps, zero-filled on exit, and wiped by a separate guard process even if Lethe is killed. The session dies before the computer sleeps. |
| **Integrity** | The Tails image is checked against the pinned Tails signing key before every start, then held so that nothing can change it while Tails runs from it. Lethe's own files are root-owned and compared with a manifest. |
| **Sandbox** | QEMU/KVM inside bubblewrap: no home folder, no desktop socket, no D-Bus, no capabilities, no nested namespaces. |
| **Memory privacy** | Lethe, the sandbox, the VM and the wipe guard are closed to your other programs from the first moment of a session: no debugger, no reading their memory, no taking their open files. Lethe checks this on every start and tells you if your system cannot do it. |
| **Network** | The VM has no network of its own. A separate relay carries its traffic behind a kernel firewall: public internet only, never your LAN or this computer. |
| **VPN before Tor** | Optional WireGuard profile, for the VM only. The tunnel is its only route: if it drops, nothing leaves. The same firewall applies inside it, so a home or office VPN does not open that network to the VM. |
| **Display** | The VM never touches your desktop. Its picture reaches Lethe over a private link; clipboard goes one way, on a read-only disc. |
| **Sentinel** | Watches the host during a session and destroys it at the first sign of tampering. |
| **Away** | The session ends when the screen locks (logind, or any screen locker) or after a while unused, so nobody who sits down at your computer finds it. Its window shows nothing while it is not in front. Panic key: **Ctrl+Alt+Backspace**, or `lethe stop` bound to a key of your desktop. |

Tails itself is hardened on the way in: Tor Browser at its Safest level, no usage history, no automounting, and a quiet Lethe desktop with GNOME's own dock.

<details>
<summary><b>What it cannot do</b></summary>

<br>

- **Protect you from a compromised computer.** If the host's kernel or firmware is controlled by someone else, they see everything. For that threat, boot Tails from a USB stick on a machine you trust.
- **Hide that you use it.** The Tails image and Lethe are on your disk. Session content is not. The network relay keeps the times of your sessions out of the system journal, but starting the app is logged like starting any other app.
- **Wipe everything.** Main guest memory is zero-filled. Small device buffers, and the copies of Tails' screen that Lethe and your graphics driver held to draw it, are freed, not wiped. Booting the host with `init_on_free=1` closes that gap.
- **Stop a program that already runs as you from using your desktop.** Lethe closes the session's memory and controls to your other programs. It cannot stop one of them from disturbing the session (it can always end it), nor from asking your desktop for a picture of the screen or sending it keystrokes, on desktops that allow this without asking you.
- **Hide Tor from your network**, unless you use the VPN option or Tor bridges.

</details>

<details>
<summary><b>How a session starts</b></summary>

<br>

1. The Tails image is verified, a sandbox is built, and Tails boots inside it.
2. Lethe passes the Welcome Screen, applies stricter settings and connects to Tor by pressing keys, like a person would: the image stays byte-for-byte the signed original.
3. Tails runs at your screen's real resolution and follows the window as you resize it. **Ctrl+Alt+F** is full screen; **Ctrl+Alt+V** types your clipboard where pasting cannot reach; **Ctrl+Alt+Backspace** destroys the session.
4. When the session ends, its memory is overwritten and the window tells you what was wiped.

</details>

Website: **[lethe.elliotmoreau.fr](https://lethe.elliotmoreau.fr)**. Its source is in [`site/`](site): a static page with the same moon, live.

---

<div align="center">
<sub>Security audit and hardening pass by <b>Claude Mythos 5.2</b>. Inter typeface under the SIL Open Font License (<code>assets/Inter-LICENSE.txt</code>). Feather icon © The Monero Project, BSD-3-Clause.</sub>
</div>
