#!/bin/bash
# Try to build all the source and set up the repo for our purposes

# Build pmake
cd ~/pcgeos/Tools/pmake/pmake
wmake install

# Build all the tools
cd ~/pcgeos/Installed/Tools
yes | clean
pmake install -P -L 2 -J 2

# Build all the geodes and the product
shinygeodes.sh
