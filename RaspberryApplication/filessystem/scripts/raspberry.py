from datetime import datetime
import os
import time
import requests
import re
import config
from picamera2 import Picamera2

# Configuration
IMAGE_FOLDER = "captured_images"
os.makedirs(IMAGE_FOLDER, exist_ok=True)

TARGET_IP = config.TARGET_IP
# Alternate: TARGET_IP = "178.255.46.157"
TARGET_PORT = config.TARGET_PORT
CAMERA_NAME = config.CAMERA_NAME
TARGET_ENDPOINT = f"http://{TARGET_IP}:{TARGET_PORT}/receive-image"


NEXT_PHOTO_DELAY_S = 30          # Time between each capture (in seconds)
IMAGE_CLEANUP_RATE = 4           # Cleanup every 4 images
MAX_IMAGE_COUNT = 1000           # Max number of images to keep

# Initialize camera
camera = Picamera2()
camera_config = camera.create_still_configuration(main={"size": (640, 360)})
camera.configure(camera_config)
camera.start()

# Global path to latest image
latest_image_path = os.path.join(IMAGE_FOLDER, "sample.png")


def capture_and_save():
    """
    Captures an image using the PiCamera and saves it with a timestamp.
    Updates the global latest_image_path variable.
    """
    global latest_image_path
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    image_path = os.path.join(IMAGE_FOLDER, f"{timestamp}.png")

    print("Starting image capture...")
    camera.capture_file(image_path)
    print("Image captured:", image_path)

    latest_image_path = image_path


def cleanup_old_images():
    """
    Deletes old images if the total number of images exceeds MAX_IMAGE_COUNT.
    Only deletes images with names matching the timestamp format.
    """
    timestamp_pattern = re.compile(r"^\d{8}_\d{6}\.png$")
    valid_images = []

    for filename in os.listdir(IMAGE_FOLDER):
        file_path = os.path.join(IMAGE_FOLDER, filename)
        if not os.path.isfile(file_path) or not timestamp_pattern.match(filename):
            continue

        try:
            file_time = datetime.strptime(filename[:15], "%Y%m%d_%H%M%S")
            valid_images.append((file_time, file_path))
        except ValueError:
            print(f"Skipping {filename} - invalid format")

    valid_images.sort()

    excess = len(valid_images) - MAX_IMAGE_COUNT
    for i in range(excess):
        try:
            os.remove(valid_images[i][1])
            print(f"Deleted old image: {os.path.basename(valid_images[i][1])}")
        except Exception as e:
            print(f"Error deleting {valid_images[i][1]}: {e}")


def send_image():
    """
    Sends the latest captured image to the target server using a POST request.
    """
    if latest_image_path and os.path.exists(latest_image_path):
        try:
            with open(latest_image_path, 'rb') as f:
                files = {'file': f}
                print("Sending image to:", TARGET_ENDPOINT)
                #The "auth" parameter of requests.post() may prove useful in the future
                response = requests.post(TARGET_ENDPOINT,data={'camera_name' : CAMERA_NAME}, files=files, verify=False, timeout=10)
                print(f"Image sent ({latest_image_path}), response code: {response.status_code}")
        except Exception as e:
            print(f"Failed to send image: {e}")


# Main loop: capture, send, cleanup, wait
image_cleanup_counter = 0

while True:
    print("\n--- Cycle start ---")
    capture_and_save()
    send_image()

    if image_cleanup_counter % IMAGE_CLEANUP_RATE == 0:
        print("Running cleanup...")
        cleanup_old_images()
        print("Cleanup finished.")
        image_cleanup_counter = 0
    else:
        image_cleanup_counter += 1

    print(f"Waiting {NEXT_PHOTO_DELAY_S} seconds for next capture...")
    time.sleep(NEXT_PHOTO_DELAY_S)
