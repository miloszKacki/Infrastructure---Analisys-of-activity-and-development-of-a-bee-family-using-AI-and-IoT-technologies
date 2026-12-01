#!/bin/bash

photo_path=$(python utils.py printLatestImagePath)
from_path="$(whoami)@$(hostname):$(pwd)$photo_path"
to_path="."
echo "scp $from_path $to_path"
