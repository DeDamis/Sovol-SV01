# SV01 host maintenance

The Pi runs MainsailOS 3.0.2 on 64-bit Debian 13 (Trixie). Plan a lifecycle review before [full Debian support ends on 9 August 2028](https://www.debian.org/releases/trixie/). Raspberry Pi kernels and Mainsail packages have their own release schedules.

## Scheduled checks

Times use the Pi's local clock. The SSH user's crontab runs both jobs. Missed runs while powered off wait until the next scheduled time.

- Daily at 03:17, `~/sv01-backups/snapshot.sh` archives printer configuration, the two linked macro files, Nginx, APT sources and selected SSH settings. It checks archive readability before pruning snapshots older than 30 days.
- Sundays at 09:30, `~/sv01-backups/review.sh` replaces `~/sv01-backups/latest-review.txt`. Read it over SSH with `cat ~/sv01-backups/latest-review.txt`. It uses cached update metadata. Check the archive date, failed services, listeners, free space and available versions.
- Monthly and after configuration changes, copy a fresh snapshot off the SD card. Store it privately because future configuration files can contain credentials. Keep off-device backups separate from this public repository.

## Administrator setup

Review [the setup script](../raspberry-pi/scripts/sv01-maintenance.sh) before copying it to the printer account on the Pi. Run it from a Bash SSH session as that account, replacing the example short hostname with the expected host. Keep the printer idle throughout. This public version requires a configured, ready Klipper instance. It skips upgrades during setup or errors.

```bash
sudo bash ~/sv01-maintenance.sh printer-host "${SSH_CONNECTION%% *}"
```

The script saves selected system settings and an audit under /root, prints effective SSH settings and firewall rules, updates APT packages without removals and installs unattended-upgrades. It limits automatic installation to Debian trixie-security, disables automatic reboots and checks printer state when the daily upgrade service starts. A job started after that check can overlap the upgrade. If the status check fails, investigate before manually patching. Recheck the guard after enabling Moonraker login.

## Moonraker login and updates

The update guard uses the [local Moonraker Unix socket](https://moonraker.readthedocs.io/en/latest/external_api/introduction/#unix-socket-connection) under the printer account's home directory. It needs no stored API key or password. Protect access to that account and socket.

The guard blocks upgrades while Klipper is unconfigured, disconnected or in an error state. During setup, review pending security patches manually while the machine is idle. After installation, run `sudo /usr/local/sbin/sv01-idle` and check the exit code. Zero permits updates. Any other status blocks them.

## Monthly maintenance

1. While idle, take a fresh backup and refresh Update Manager. Review Raspberry Pi kernel, Mainsail repository and application changes separately. Apply urgent fixes sooner.
2. Check `systemctl status apt-daily-upgrade.service` and `sudo tail /var/log/unattended-upgrades/unattended-upgrades.log`. Verify with `sudo unattended-upgrade --dry-run --verbose`.
3. Reboot after kernel updates when safe. Verify `uname -r`, `dpkg --audit`, `systemctl --failed` and the Mainsail dashboard.
4. Review `sudo nft list ruleset`, `sudo ss -lntup` and Moonraker authorization. Avoid forwarding printer ports to the internet. Confirm access from each intended client after any authentication changes.

## Recovery

See the [network recovery checklist](network.md) before changing addresses, SSH or TLS. The daily snapshot omits the firewall, custom service files and TLS private key. Keep a separate private recovery copy of those settings and plan to reissue certificates if the key is lost.

Use `tar -tzf ARCHIVE` to inspect a snapshot. Extract as an unprivileged user with `tar -xzf ARCHIVE -C EMPTY_DIRECTORY` into a fresh private directory. Compare files first. Restore selected files to their original paths and check the linked macros. Keep heaters off and verify the machine configuration before restarting Klipper. These are configuration snapshots only. They omit the operating system, Moonraker database, Wi-Fi credentials, SSH keys and print files.
