from flask import request, Blueprint
import os

from ServerApplication import config
from ServerApplication.Api.camera_auth import camera_api_key_required

os.makedirs(config.IMG_UPLOAD_FOLDER, exist_ok=True)

receive_images_blueprint = Blueprint('receive_images', __name__)

@receive_images_blueprint.route('/receive-image', methods=['POST'])
@camera_api_key_required
def receive_image():
    """
    Receives an image file from a POST request and saves it to the configured upload folder.
    Returns:
        dict: JSON response with status and message indicating success or failure.
    """
    if 'file' not in request.files:
        return {"status": "fail", "message": "No file received"}

    
    file = request.files['file']
    #save_path = os.path.join(config.IMG_UPLOAD_FOLDER, file.filename)
    #file.save(save_path)
    #print(f"Received image: {save_path}")

    camera_name = request.form.get('camera_name')
    os.makedirs(config.img_upload_folder_for_camera(camera_name), exist_ok=True)
    save_path = os.path.join(config.img_upload_folder_for_camera(camera_name),file.filename)
    file.save(save_path)
    print(f"Cam name: {camera_name}")
    print(f"Photo saved in: {save_path}")
    
    
    return {"status": "success", "message": f"Image saved to {save_path}", "camera_name" : camera_name}
