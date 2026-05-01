#!/bin/bash

sudo rfkill unblock wifi
while true; do
    if ! iwconfig wlan0 | grep -q "ESSID:\".*\""; then
	sudo rfkill unblock wifi
        echo "Wi-Fi disconnected! Trying to reconnect..."
        
        sudo wpa_supplicant -i wlan0 -c /boot/wpa_supplicant.conf -B
        sleep 10

        sudo dhclient wlan0
    else
        echo "Wi-Fi is connected."
    fi
    
    sleep 5
done
