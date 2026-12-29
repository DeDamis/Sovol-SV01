#!/bin/bash
# Run with sudo while idle. Keep jobs stopped until the script exits.
set -euo pipefail
[[ $EUID == 0 && $(hostname -s) == "${1:?expected short hostname required}" ]]
admin=${SUDO_USER:?run through sudo from the printer account}
client=${2:?SSH client address required}
[[ $client =~ ^[0-9a-fA-F:.]+$ ]]
source /etc/os-release
[[ $VERSION_CODENAME == trixie ]]
umask 077
backup=$(mktemp -d /root/sv01-before-updates.XXXXXX)
echo "Root configuration backup in $backup"
tar -C /etc -czf "$backup/etc.tgz" apt ssh nginx systemd/system nftables.conf
tar -tzf "$backup/etc.tgz" >/dev/null
audit() {
  /usr/sbin/sshd -T -C "user=$admin,host=$client,addr=$client" | grep -E '^(authenticationmethods|pubkeyauthentication|passwordauthentication|permitrootlogin|kbdinteractiveauthentication|allowtcpforwarding) '
  nft list ruleset
  ss -lntup
}
audit | tee "$backup/audit.txt"
umask 022
cat > "$backup/idle" <<'PY'
#!/usr/bin/python3 -I
import json, sys, urllib.request
def query(path):
    with urllib.request.urlopen("http://127.0.0.1:7125/" + path, timeout=5) as response:
        return json.load(response)["result"]
try:
    info = query("printer/info")
    if info["state"] != "ready":
        sys.exit(1)
    status = query("printer/objects/query?print_stats&idle_timeout&extruder=target&heater_bed=target")["status"]
    safe = (status["print_stats"]["state"] in ("standby", "complete", "cancelled")
            and status["idle_timeout"]["state"] == "Idle"
            and all(status[h]["target"] == 0 for h in ("extruder","heater_bed")))
    sys.exit(0 if safe else 1)
except Exception as exc:
    print("Printer status unavailable, skipping upgrades:", exc)
    sys.exit(1)
PY
install -m 755 "$backup/idle" /usr/local/sbin/sv01-idle
/usr/local/sbin/sv01-idle || { echo "Cannot confirm printer idle"; exit 1; }
apt-get update --error-on=any
apt-get -y --no-remove dist-upgrade
apt-get -y --no-remove install unattended-upgrades
mkdir -p /etc/systemd/system/apt-daily-upgrade.service.d
cat > /etc/systemd/system/apt-daily-upgrade.service.d/sv01.conf <<'EOF'
[Service]
ExecCondition=/usr/local/sbin/sv01-idle
EOF
cat > /etc/apt/apt.conf.d/99sv01-security <<'EOF'
APT::Periodic::Enable "1";
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
#clear Unattended-Upgrade::Origins-Pattern;
#clear Unattended-Upgrade::Allowed-Origins;
Unattended-Upgrade::Origins-Pattern {
  "origin=Debian,codename=trixie-security,label=Debian-Security";
};
Unattended-Upgrade::Automatic-Reboot "false";
EOF
systemctl daemon-reload
systemctl enable --now apt-daily.timer apt-daily-upgrade.timer
systemctl list-timers 'apt-*'
unattended-upgrade --dry-run --verbose
apt list --upgradable
echo "Running kernel $(uname -r). Check installed kernels and reboot manually while idle."
ls /lib/modules
audit
