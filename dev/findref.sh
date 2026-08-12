#!/bin/bash
cd ~/sm64/env/build/us_pc
find . -name '*.o' | while read -r o; do
  if nm "$o" 2>/dev/null | grep -q 'U gfx_dummy_renderer_api'; then
    echo "REF: $o"
  fi
done
