from flask import request, Blueprint
import os

from ServerApplication import config

os.makedirs(config.IMG_UPLOAD_FOLDER, exist_ok=True)

receive_images_blueprint = Blueprint('receive_images', __name__)

@receive_images_blueprint.route('/receive-image', methods=['POST'])
def receive_image():
    """
    Receives an image file from a POST request and saves it to the configured upload folder.
    Returns:
        dict: JSON response with status and message indicating success or failure.
    """
    if 'file' not in request.files:
        return {"status": "fail", "message": "No file received"}

    os.makedirs(config.IMG_UPLOAD_FOLDER_CAMERAS + request.data.cameraname, exist_ok=True)
    camera_name = request.form.get('camera_name')
    file = request.files['file']
    save_path = os.path.join(config.IMG_UPLOAD_FOLDER, file.filename)
    file.save(save_path)
    file.save(os.path.join(os.path.join(config.IMG_UPLOAD_FOLDER, camera_name),file.filename))
    
    print(f"Received image: {save_path}")
    return {"status": "success", "message": f"Image saved to {save_path}", "camera_name" : camera_name}

