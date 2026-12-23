#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 1aStlY and contributors.
set -eu
app="$(dirname "$(readlink -f "$0")")"
cp="$(find "$app/lib/app" -type f -name '*.jar' -printf '%p:')"
cd "$HOME"
exec "$app/lib/runtime/bin/java" -Xms16m -Xmx1g -XX:+UseSerialGC -Dfile.encoding=UTF-8 \
  --add-opens=java.desktop/java.awt.event=ALL-UNNAMED \
  "-Dskiko.library.path=$app/lib/app" -Dcompose.application.configure.swing.globals=true \
  "-Dcompose.application.resources.dir=$app/lib/app/resources" \
  -cp "${cp%:}" melox.MainKt "$@"
