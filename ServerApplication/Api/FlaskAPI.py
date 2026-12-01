import os.path
import zipfile
import io
import json

from flask import (
    Blueprint,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)

from ServerApplication import config
from ServerApplication.Api.camera_auth import camera_api_key_required
from ServerApplication.Api.auth import authenticate, create_user, username_exists

SETTINGS_FORMAT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    'CamsData',
    'settingsFormat.json',
)

result_view_blueprint = Blueprint(
    'result_view_blueprint',
    __name__,
    template_folder='templates',
    static_folder='static',
    static_url_path='/result-static',
)

def __valid_camera_name(camera_name):
    return (
        isinstance(camera_name, str)
        and bool(camera_name.strip())
        and camera_name not in {'.', '..'}
        and os.path.basename(camera_name) == camera_name
        and '/' not in camera_name
        and '\\' not in camera_name
    )

def __login_required(view):
    def wrapped_view(*args, **kwargs):
        if "username" not in session:
            return redirect("login")
        return view(*args, **kwargs)

    wrapped_view.__name__ = view.__name__
    return wrapped_view

def __admin_required(view):
    def wrapped_view(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect("login")
        return view(*args, **kwargs)

    wrapped_view.__name__ = view.__name__
    return wrapped_view

@result_view_blueprint.route('/', methods=['GET'])
def __index():
    """
    Renders the index HTML page.

    Returns:
        tuple: Rendered HTML template and HTTP status code 200.
    """
    return render_template('index.html'), 200

@result_view_blueprint.route('/settings', methods=['GET'])
@__login_required
def __settings_page():
    return render_template('settings.html'), 200

@result_view_blueprint.route('/settings-format', methods=['GET'])
@__login_required
def __settings_format():
    with open(SETTINGS_FORMAT_PATH, "r", encoding="utf-8") as settings_file:
        settings_format = json.load(settings_file)
    if not isinstance(settings_format, dict) or "camera_name" not in settings_format:
        return jsonify({"status": "Settings format must be an object with a camera_name field"}), 500

    response = jsonify(settings_format)
    response.headers["Cache-Control"] = "no-store"
    return response, 200

@result_view_blueprint.route('/login', methods=['GET', 'POST'])
def __login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = authenticate(username, password)
        if user is None:
            error = "Invalid username or password."
        else:
            session.clear()
            session["username"] = user["username"]
            session["is_admin"] = user["is_admin"]
            return redirect("settings")
    return render_template("login.html", error=error), 200

@result_view_blueprint.route('/logout', methods=['POST'])
def __logout():
    session.clear()
    return redirect("./")

@result_view_blueprint.route('/register', methods=['GET', 'POST'])
@__admin_required
def __register():
    error = None
    success = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")
        if not username or not password:
            error = "Username and password are required."
        elif password != confirmation:
            error = "Passwords do not match."
        elif username_exists(username):
            error = "That username already exists."
        else:
            create_user(username, password)
            success = f"Account created for {username}."
    return render_template("register.html", error=error, success=success), 200

@result_view_blueprint.route('/cam-names',methods=['GET'])
def __cam_names():
    '''
    Retrieves a list of all available Camera names

    Returns:
        JSON obj of indexes and camera names (strings)
    '''
    if not os.path.isdir(config.RESULT_DIRECTORY):
        return jsonify([]), 204

    result = [dir.name for dir in filter(os.DirEntry.is_dir,os.scandir(config.RESULT_DIRECTORY))]
    return jsonify(result), 200


def __matches_settings_format(value, format_value):
    if format_value is None:
        return isinstance(value, str)
    if isinstance(format_value, dict):
        return (
            isinstance(value, dict)
            and value.keys() == format_value.keys()
            and all(
                __matches_settings_format(value[key], format_value[key])
                for key in format_value
            )
        )
    if isinstance(format_value, list):
        return (
            isinstance(value, list)
            and len(value) == len(format_value)
            and all(
                __matches_settings_format(item, format_item)
                for item, format_item in zip(value, format_value)
            )
        )
    if isinstance(format_value, bool):
        return isinstance(value, bool)
    if isinstance(format_value, int):
        return isinstance(value, int) and not isinstance(value, bool)
    if isinstance(format_value, float):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, type(format_value))

@result_view_blueprint.route('/cam-settings',methods=['GET'])
@__login_required
def __cam_settings():
    return __read_camera_settings()


def __read_camera_settings():
    '''
        Retrieves a settings for a specific camera
    
        Returns:
            JSON obj of camera-settings
        If not present returns 201
    '''
    camName = request.args.get('camera_name', type=str)
    if not __valid_camera_name(camName):
        return jsonify({"status": "Invalid camera_name"}), 400

    settings_path = os.path.join(
        config.CAM_SETTINGS_FOLDER,
        f"{camName}Settings.json",
    )
    if os.path.isfile(settings_path):
        with open(settings_path, "r", encoding="utf-8") as settings_file:
            foundSettings = json.load(settings_file)
        return jsonify(foundSettings),200
    else:
        return '', 204

@result_view_blueprint.route('/camera-settings', methods=['GET'])
@camera_api_key_required
def __camera_settings():
    return __read_camera_settings()

@result_view_blueprint.route('/send-cam-settings',methods=['POST'])
@__login_required
def __send_cam_settings():
    return __write_camera_settings()


def __write_camera_settings():
    '''
    Saves/overrides(!) camera settings file
    '''
    if not request.is_json:
        return jsonify({"status": "Request body must be JSON"}), 400

    jsonData = request.get_json()
    if not isinstance(jsonData, dict):
        return jsonify({"status": "Settings must be a JSON object"}), 400

    jsonData.pop("target_port", None) #used to use this field, but now its obsolete
    camName = jsonData.get("camera_name")
    if not __valid_camera_name(camName):
        return jsonify({"status": "Invalid camera_name"}), 400

    with open(SETTINGS_FORMAT_PATH, "r", encoding="utf-8") as settings_file:
        settings_format = json.load(settings_file)
    if not __matches_settings_format(jsonData, settings_format):
        return jsonify({"status": "Settings do not match the current settings format"}), 400

    os.makedirs(config.CAM_SETTINGS_FOLDER, exist_ok=True)
    settings_path = os.path.join(
        config.CAM_SETTINGS_FOLDER,
        f"{camName}Settings.json",
    )
    with open(settings_path, "w", encoding="utf-8") as settings_file:
        json.dump(jsonData, settings_file, indent=2)
    return jsonify({"status": "success"}), 200

@result_view_blueprint.route('/camera-settings', methods=['POST'])
@camera_api_key_required
def __send_camera_settings():
    return __write_camera_settings()


@result_view_blueprint.route('/all-dates', methods=['GET'])
def __all_dates():
    """
    Retrieves a list of all available result dates from the camera's result directory.

    Args:
        selectedCamera (str) : name of camera.

    Returns:
        tuple: JSON list of dates (as strings) and HTTP status code 200.
    """

    camera_name = request.args.get('selectedCamera',type=str)

    if camera_name == "default":
        directory = os.path.join(config.RESULT_DIRECTORY)
    else:
        directory = os.path.join(config.result_directory_for_camera(camera_name))

    if not os.path.isdir(directory):
        return jsonify([]), 204

    files = os.listdir(directory)
    files.sort(reverse=True)
    result = []
    for file in files:
        if '.' in file:
            result.append(file[:file.index('.')])
    return jsonify(result), 200

@result_view_blueprint.route('/daily', methods=['GET'])
def __daily():
    """
    Retrieves result data for a specific day passed as query parameters.

    Query Parameters:
        day (int): Day of the month.
        month (int): Month number.
        year (int): Full year.
        selectedCamera (str) : name of camera.

    Returns:
        tuple: JSON object with result data and HTTP status code,
               or error message and 400/404 code.
    """
    day = request.args.get('day', default=-1, type=int)
    month = request.args.get('month', default=-1, type=int)
    year = request.args.get('year', default=-1, type=int)
    camera_name = request.args.get('selectedCamera',type=str)

    if day == -1 or month == -1 or year == -1:
        return jsonify({"Error": "Day, month or year is not set"}), 400

    try:
        return __get_daily_data(day, month, year,camera_name)
    except FileNotFoundError:
        return jsonify({"Error": "Date not found"}), 404

def __get_daily_data(day, month, year,camera_name):
    """
    Loads and parses result data from a file for a specific date.

    Args:
        day (int): Day of the month.
        month (int): Month number.
        year (int): Full year.
        selectedCamera (str) : name of camera.

    Returns:
        dict: Parsed key-value result data from the corresponding file.

    Raises:
        FileNotFoundError: If the result file does not exist for the given date.
    """
    year_str = str(year)
    month_str = str(month) if month >= 10 else '0' + str(month)
    day_str = str(day) if day >= 10 else '0' + str(day)
    filepath = os.path.join(
        config.result_directory_for_camera(camera_name),
        year_str + '-' + month_str + '-' + day_str + '.txt')

    result = {}
    with open(filepath, 'r') as file:
        for line in file:
            line = line.strip()
            if line:
                key, value = line.split(":", 1)
                result[key.strip()] = value.strip()
    return result

@result_view_blueprint.route('/images', methods=['GET'])
def __images():
    """
    Retrieves a list of image file URLs for a specific date.

    Query Parameters:
        day (int): Day of the month.
        month (int): Month number.
        year (int): Full year.
        selectedCamera (str) : name of camera.

    Returns:
        tuple: JSON object with list of image URLs or error message and HTTP status code.
    """
    day = request.args.get('day', default=-1, type=int)
    month = request.args.get('month', default=-1, type=int)
    year = request.args.get('year', default=-1, type=int)
    camera_name = request.args.get('selectedCamera',type=str)

    if day == -1 or month == -1 or year == -1:
        return jsonify({"Error": "Day, month or year is not set"}), 400

    date_prefix = f"{year:04d}{month:02d}{day:02d}"
    directory = config.img_upload_folder_for_camera(camera_name)

    if not os.path.exists(directory):
        return jsonify({"Error": "Image directory does not exist"}), 500

    image_files = [
        f for f in os.listdir(directory)
        if f.startswith(date_prefix) and os.path.isfile(os.path.join(directory, f))
    ]

    image_urls = [
        url_for(
            "result_view_blueprint.__serve_image",
            filename=fname,
            selectedCamera=camera_name,
        ).removeprefix(request.script_root).lstrip("/")
        for fname in image_files
    ]

    return jsonify({"images": image_urls}), 200

@result_view_blueprint.route('/images/<path:filename>', methods=['GET'])
def __serve_image(filename):
    """
    Serves a single image file from the image upload directory.

    Args:
        filename (str): Name of the image file to serve.
        selectedCamera (str) : name of camera.

    Returns:
        Response: Flask response with the image file.
    """

    camera_name = request.args.get('selectedCamera',type=str)
    if not __valid_camera_name(camera_name):
        return jsonify({"status": "Invalid selectedCamera"}), 400

    return send_from_directory(config.img_upload_folder_for_camera(camera_name), filename)


@result_view_blueprint.route('/images/download', methods=['GET'])
def __download_images_zip():
    """
    Downloads all images for a specific date and camera as a ZIP archive.

    Query Parameters:
        day (int): Day of the month.
        month (int): Month number.
        year (int): Full year.
        selectedCamera (str) : name of camera.

    Returns:
        Response: Flask response with the ZIP archive of images,
                  or error message with HTTP status code.
    """
    day = request.args.get('day', default=-1, type=int)
    month = request.args.get('month', default=-1, type=int)
    year = request.args.get('year', default=-1, type=int)
    camera_name = request.args.get('selectedCamera',type=str)

    if day == -1 or month == -1 or year == -1:
        return jsonify({"Error": "Day, month or year is not set"}), 400

    date_prefix = f"{year:04d}{month:02d}{day:02d}"
    directory = config.img_upload_folder_for_camera(camera_name)

    if not os.path.exists(directory):
        return jsonify({"Error": "Image directory does not exist"}), 500

    image_files = [
        f for f in os.listdir(directory)
        if f.startswith(date_prefix) and os.path.isfile(os.path.join(directory, f))
    ]

    if not image_files:
        return jsonify({"Error": "No images found for the specified date"}), 404

    # Create a zip file in memory
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w') as zipf:
        for filename in image_files:
            filepath = os.path.join(directory, filename)
            zipf.write(filepath, arcname=filename)
    memory_file.seek(0)

    zip_filename = f"images_{date_prefix}.zip"
    return send_file(
        memory_file,
        download_name=zip_filename,
        as_attachment=True,
        mimetype='application/zip'
    )

@result_view_blueprint.route('/reference-frame/download', methods=['GET'])
def __download_reference_frame():
    """
    Downloads the reference frame file as an attachment.

    Args:
        selectedCamera (str) : name of camera.

    Returns:
        Response: Flask response with the reference frame file,
                  or error message with HTTP status code.
    """

    camera_name = request.args.get('selectedCamera',type=str)
    file = config.reference_frame_dir_for_camera(camera_name)

    if not os.path.exists(file):
        return jsonify({"Error": "Reference frame file does not exist"}), 500

    return send_file(
        file,
        as_attachment=True,
        download_name=os.path.basename(file)
    )

@result_view_blueprint.route('/results/download', methods=['GET'])
def __download_results_zip():
    """
    Downloads all result files for a specific date as a ZIP archive.

    Query Parameters:
        day (int): Day of the month.
        month (int): Month number.
        year (int): Full year.
        selectedCamera (str) : name of camera.

    Returns:
        Response: Flask response with the ZIP archive of result files,
                  or error message with HTTP status code.
    """
    day = request.args.get('day', default=-1, type=int)
    month = request.args.get('month', default=-1, type=int)
    year = request.args.get('year', default=-1, type=int)
    camera_name = request.args.get('selectedCamera',type=str)

    if day == -1 or month == -1 or year == -1:
        return jsonify({"Error": "Day, month or year is not set"}), 400

    date_prefix = f"{year:04d}-{month:02d}-{day:02d}"
    directory = config.result_directory_for_camera(camera_name)

    if not os.path.exists(directory):
        return jsonify({"Error": "Results directory does not exist"}), 500

    result_files = [
        f for f in os.listdir(directory)
        if f.startswith(date_prefix) and os.path.isfile(os.path.join(directory, f))
    ]

    if not result_files:
        return jsonify({"Error": "No results files found for the specified date"}), 404

    # Create a zip file in memory
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w') as zipf:
        for filename in result_files:
            filepath = os.path.join(directory, filename)
            zipf.write(filepath, arcname=filename)
    memory_file.seek(0)

    zip_filename = f"results_{date_prefix}.zip"
    return send_file(
        memory_file,
        download_name=zip_filename,
        as_attachment=True,
        mimetype='application/zip'
    )
