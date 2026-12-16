#!/bin/sh
set -eu
dir=${1:?usage: certs.sh DIRECTORY}
mkdir -p "$dir"
cd "$dir"

new_ca() {
    name=$1
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
        -keyout "$name.key" -out "$name.pem" -days 30 -subj "/CN=$name" \
        -addext "basicConstraints=critical,CA:TRUE,pathlen:0" \
        -addext "keyUsage=critical,keyCertSign,cRLSign" 2>/dev/null
}

issue() {
    ca=$1 name=$2 subject=$3 usage=$4 san=$5 days=${6:-30}
    openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
        -keyout "$name.key" -out "$name.csr" -subj "$subject" 2>/dev/null
    {
        echo "basicConstraints=critical,CA:FALSE"
        echo "keyUsage=critical,digitalSignature"
        echo "extendedKeyUsage=$usage"
        [ -n "$san" ] && echo "subjectAltName=$san"
        echo "subjectKeyIdentifier=hash"
        echo "authorityKeyIdentifier=keyid"
    } > "$name.ext"
    openssl x509 -req -in "$name.csr" -CA "$ca.pem" -CAkey "$ca.key" -CAcreateserial \
        -out "$name.pem" -days "$days" -extfile "$name.ext" 2>/dev/null
    rm -f "$name.csr" "$name.ext"
}

new_ca ca
new_ca rogue-ca
issue ca server "/CN=localhost" serverAuth "DNS:localhost,IP:127.0.0.1"
issue ca client "/CN=alice" clientAuth ""
issue rogue-ca rogue-client "/CN=mallory" clientAuth ""
issue rogue-ca rogue-server "/CN=localhost" serverAuth "DNS:localhost,IP:127.0.0.1"
rm -f ./*.srl
chmod 600 ./*.key
