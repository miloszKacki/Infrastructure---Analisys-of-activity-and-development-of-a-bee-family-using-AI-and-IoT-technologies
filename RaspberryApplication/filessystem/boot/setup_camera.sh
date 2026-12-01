#!/bin/bash

set -euo pipefail

BOOT_DIRECTORY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIRECTORY="$HOME/Documents/connect_test"
SERVICE_NAME="camera_server.service"

if [[ $EUID -eq 0 ]]; then
    echo "Do not run this setup script with sudo."
    echo "The script will ask for sudo password only when installation needs it."
    exit 1
fi

read -r -p "Camera name: " CAMERA_NAME
if [[ -z "$CAMERA_NAME" || ! "$CAMERA_NAME" =~ ^[A-Za-z0-9_-]+$ ]]; then
    echo "Camera name must contain only letters, numbers, underscores, or hyphens."
    exit 1
fi

read -r -p "Server address (for example http://192.168.137.1:8080 or https://kask.eti.pg.edu.pl/pi-see-bee-server): " SERVER_ADDRESS
SERVER_ADDRESS="${SERVER_ADDRESS%/}"
if [[ -z "$SERVER_ADDRESS" ]]; then
    echo "Server address cannot be empty."
    exit 1
fi

read -r -s -p "Server API key: " API_KEY
echo
if [[ -z "$API_KEY" ]]; then
    echo "API key cannot be empty."
    exit 1
fi

echo "Installing required packages..."
sudo apt-get update
sudo apt-get install -y python3-picamera2 python3-requests curl

mkdir -p "$INSTALL_DIRECTORY"
mkdir -p "$INSTALL_DIRECTORY/captured_images"

for file in raspberry.py cameraSettings.py utils.py restart_camera_service.sh \
            echo_download_latest_photo_command.sh config.py; do
    if [[ -f "$BOOT_DIRECTORY/$file" ]]; then
        cp "$BOOT_DIRECTORY/$file" "$INSTALL_DIRECTORY/$file"
    fi
done

cat > "$INSTALL_DIRECTORY/cameraSettings.json" <<JSON
{
  "target_ip": "$SERVER_ADDRESS",
  "camera_name": "$CAMERA_NAME",
  "next_photo_delay": 30,
  "image_cleanup_rate": 4,
  "max_image_count": 1000,
  "image_folder": "captured_images",
  "image_resolution": [1280, 720]
}
JSON

printf '%s' "$API_KEY" > "$INSTALL_DIRECTORY/apiKey.txt"
chmod 600 "$INSTALL_DIRECTORY/apiKey.txt"

cp "$BOOT_DIRECTORY/restart_camera_service.sh" "$INSTALL_DIRECTORY/restart_camera_service.sh"
chmod +x "$INSTALL_DIRECTORY/restart_camera_service.sh"

if [[ -f "$BOOT_DIRECTORY/defaultCameraSettings.json" ]]; then
    cp "$BOOT_DIRECTORY/defaultCameraSettings.json" "$INSTALL_DIRECTORY/defaultCameraSettings.json"
fi

TEMP_SERVICE="$(mktemp)"
sed \
    -e "s|{{INSTALL_DIRECTORY}}|$INSTALL_DIRECTORY|g" \
    -e "s|{{USER}}|$USER|g" \
    "$BOOT_DIRECTORY/camera_server.service" > "$TEMP_SERVICE"

sudo install -m 0644 "$TEMP_SERVICE" "/etc/systemd/system/$SERVICE_NAME"
rm -f "$TEMP_SERVICE"

sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME"
sudo systemctl restart "$SERVICE_NAME"

echo "Checking server connection..."
HTTP_CODE="$(curl --silent --output /dev/null --write-out '%{http_code}' \
    --max-time 10 \
    -H "X-API-Key: $API_KEY" \
    "$SERVER_ADDRESS/camera-settings?camera_name=$CAMERA_NAME" || true)"

case "$HTTP_CODE" in
    200|204)
        echo "Server connection and API key are valid."
        ;;
    401)
        echo "Server rejected the API key (HTTP 401)."
        ;;
    *)
        echo "Could not validate the server connection (HTTP $HTTP_CODE)."
        echo "Check the server address, network connection, and API key."
        ;;
esac

echo "Camera service status:"
sudo systemctl status "$SERVICE_NAME" --no-pager -l || true

echo
echo "Setup complete."
echo "View logs with:"
echo "  journalctl -u $SERVICE_NAME -f"
