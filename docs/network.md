# SV01 network access

The printer host uses a dedicated home Wi-Fi connection. Keep its DHCP reservation stable because the HTTPS certificate includes both the local hostname and the Pi's IPv4 address. A client PC can change address within the allowed subnet. DHCP reservations do not authenticate users.

## Access policy

| Service | Intended access |
|---|---|
| SSH | Home Wi-Fi IPv4 subnet, public key required. Root, password and keyboard-interactive logins disabled. |
| Mainsail | Home Wi-Fi over HTTPS. HTTP redirects GET and HEAD and rejects other methods. |
| Moonraker | Loopback only, mandatory user login, API keys disabled. |
| Discovery | Local mDNS. The reserved Pi address also works when discovery is unavailable. |
| Other incoming and routed traffic | Drop by default. Allow established traffic, loopback and necessary network control traffic. |

Use the [sign-in service](../raspberry-pi/session/README.md) with a Moonraker account. Never enter credentials on a certificate warning page. The firewall admits devices by network location. Any device on the allowed subnet can attempt SSH authentication. Keep the administration private key on the client and protect it with a passphrase. Keep guest and untrusted devices on an isolated network. No router port forwarding is required.

The SSH server uses `DisableForwarding yes` and `PermitTunnel no`. Shell, SCP and SFTP remain available. Native port, agent, Unix socket and X11 forwarding are disabled. This also prevents common remote IDE tunnels. A user with full shell access can still run network software. See the [OpenSSH server manual](https://manpages.debian.org/trixie/openssh-server/sshd_config.5.en.html).

## Change and recovery checklist

1. Keep exact IPs, hostnames, firewall files, backup archives, credentials and keys outside this repository. Before changes, save the current nftables rules, SSH configuration and drop-ins, Nginx site, session service and update guard privately. Keep a copy off the SD card.
2. Verify the Wi-Fi interface and subnet. If moving networks, arrange local console access first. Check the effective SSH settings with `sudo sshd -T` and the firewall with `sudo nft list ruleset`. Validate changes with `sudo sshd -t`, `sudo nft -c -f /etc/nftables.conf` and `sudo nginx -t`.
3. Keep the existing session open and arm an independent timed rollback before applying remote access changes. Test a new non-multiplexed SSH connection, SFTP, rejection of SSH forwarding, HTTPS sign-in and denial of anonymous API calls before committing the policy.
4. Reboot only while idle. Confirm the new boot ID, enabled services, login requirements and USB enumeration. Web sessions are held in memory and require a fresh sign-in. A missing printer configuration during migration keeps Klipper halted and blocks unattended upgrades.
5. If locked out after a persistent change, use the local console to restore the known-good firewall and SSH settings, validate them, then reload the affected services.

## Certificate maintenance

The local CA signing key was discarded after issuing one server certificate. Before expiry or a Pi address change, issue a replacement covering both names in use. Transfer only the verified public CA certificate to trusted clients. Install the new trust anchor, validate HTTPS by name and address, and remove the old anchor after migration. Keep the server private key restricted to the Pi. Some clients require online revocation checks that a private CA cannot provide.
