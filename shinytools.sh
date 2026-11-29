#!/bin/bash
# Try to build all the tools

# Build pmake
cd ~/pcgeos/Tools/pmake/pmake
wmake install

# Build all the tools
cd ~/pcgeos/Installed/Tools
yes | clean
pmake -P -L 2 -J 2 install
