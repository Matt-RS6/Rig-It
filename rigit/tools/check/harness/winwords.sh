#!/bin/bash
# words that windows.h turns into something else, used as names in our C++ changes since main
cd /home/claude/rig-it; git diff main -- 'source/main/*.cpp' 'source/main/*.h' | grep '^+' | sed 's#//.*##; s/"[^"]*"//g' | grep -nwE "IN|OUT|OPTIONAL|GROUP|SMALL|near|far|small|hyper|ERROR|DELETE|RGB|TRANSPARENT|OPAQUE|INFINITE|CONST|VOID|DrawText|GetObject|CreateFont|PlaySound|interface|min|max" | grep -vE "std::(min|max)|::(min|max)\b" | cut -c1-160
