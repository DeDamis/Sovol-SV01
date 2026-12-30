#!/bin/bash
# Run as the printer user. No real Moonraker connection or credentials.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
python=${PYTHON:-$HOME/moonraker-env/bin/python}
d=$(mktemp -d)
trap 'if [[ -s "$d/test.pid" ]]; then kill -QUIT "$(cat "$d/test.pid")"; fi' EXIT
cp session.py session.html locations.conf test.py "$d/"
cd "$d"
mkdir public
echo '<title>Mainsail</title>' > public/index.html
openssl req -new -x509 -days 1 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 \
    -noenc -subj '/CN=printer.test' -addext 'subjectAltName=DNS:printer.test' \
    -keyout test.key -out test.pem
cat >test.conf <<EOF
pid $d/test.pid;
error_log stderr;
events {}
http {
    access_log off;
    limit_req_zone \$binary_remote_addr zone=sv01_login:1m rate=10r/m;
    upstream sv01_sessions { server unix:$d/test.sock; }
    upstream apiserver { server 127.0.0.1:17891; }
    server {
        listen 127.0.0.1:18444 ssl;
        ssl_certificate $d/test.pem;
        ssl_certificate_key $d/test.key;
        root $d/public;
EOF
cat locations.conf >>test.conf
echo '}' >>test.conf
/usr/sbin/nginx -p "$d/" -c "$d/test.conf" -e stderr
timeout 20 "$python" -I -B test.py
