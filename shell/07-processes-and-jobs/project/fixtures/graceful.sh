#!/usr/bin/env bash
trap 'echo cleanup > cleanup.txt; exit 0' TERM
echo ready > ready.txt
while true; do sleep 0.1; done
