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
# Resolve the printer account at install time, without storing credentials.
{
  echo '#!/usr/bin/python3 -I'
  python3 -I -c 'import pwd,sys; print("SOCKET_PATH =", repr(pwd.getpwnam(sys.argv[1]).pw_dir + "/printer_data/comms/moonraker.sock"))' "$admin"
  cat <<'PY'
import json, socket, sys, time
def query(method, params=None):
    deadline=time.monotonic()+5
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(5)
        s.connect(SOCKET_PATH)
        s.sendall(json.dumps(dict(jsonrpc="2.0",method=method,params=params or {},id=1)).encode()+b'\x03')
        buf=b''
        while True:
            s.settimeout(max(0.01,deadline-time.monotonic()))
            chunk=s.recv(65536)
            if not chunk or time.monotonic()>deadline or len(buf)>2097152:
                raise RuntimeError("No valid response")
            buf+=chunk
            while b'\x03' in buf:
                raw,buf=buf.split(b'\x03',1)
                msg=json.loads(raw)
                if msg.get("id")==1:
                    return msg["result"]
def idle():
    if query("printer.info")["state"]!="ready":
        return False
    status=query("printer.objects.query",{"objects":{"print_stats":["state"],"idle_timeout":["state"],"extruder":["target"],"heater_bed":["target"]}})["status"]
    return (status["print_stats"]["state"] in ("standby","complete","cancelled")
            and status["idle_timeout"]["state"]=="Idle"
            and all(status[h]["target"]==0 for h in ("extruder","heater_bed")))
if __name__=="__main__":
    try:
        sys.exit(0 if idle() else 1)
    except Exception:
        print("Printer status unavailable, skipping upgrades",file=sys.stderr)
        sys.exit(1)
PY
} > "$backup/idle"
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
