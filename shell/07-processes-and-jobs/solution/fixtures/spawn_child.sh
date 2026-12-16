#!/usr/bin/env bash
sleep 300 &
echo "$!" > child.pid
wait
