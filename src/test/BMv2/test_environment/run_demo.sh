#!/bin/bash
BMV2_PATH=/usr/bin
SWITCH_PATH=$BMV2_PATH/targets/simple_switch/simple_switch
echo '2580' | sudo -S $SWITCH_PATH >/dev/null 2>&1
sudo make clean
sudo PYTHONPATH=$PYTHONPATH:$BMV2_PATH/mininet/ python3 main.py --behavioral-exe $SWITCH_PATH
