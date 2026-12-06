#!/usr/bin/env bash
sleep 1
cd "/home/zyad/Voice_Enhanced_Linux" || exit 1
export VEL_START_MINI=1
exec "/usr/bin/python3" main_flet.py >> /tmp/voice_linux_startup.log 2>&1
