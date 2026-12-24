#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)/$(uname)$(getconf LONG_BIT)_$(arch)"
if [ ! -d "$DIR" ]; then
  DIR="$(cd "$(dirname "$0")/Linux32_armv7l" && pwd)"
fi
cd "$DIR" || exit 1
chmod +x ./rtsp-simple-server 2>/dev/null
exec ./rtsp-simple-server
