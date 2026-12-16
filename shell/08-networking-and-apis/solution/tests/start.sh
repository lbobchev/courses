unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY all_proxy
export NO_PROXY=127.0.0.1 no_proxy=127.0.0.1
export CURL_HOME="$work"
export API_TOKEN="example-token-123"
python3 -u "$here/tests/api_server.py" "$here/fixtures" "$work/port" >/dev/null 2>&1 &
SERVER_PID=$!
for _ in $(seq 1 50); do
  [ -s "$work/port" ] && break
  sleep 0.1
done
export PORT
PORT=$(cat "$work/port")
