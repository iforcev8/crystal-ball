#!/bin/sh
# Start Flask backend in background, then nginx in foreground
python -m backend.main &
nginx -g "daemon off;"
