import os.path
import zipfile
import io
import json

from flask import jsonify, request, render_template, Blueprint,send_from_directory,send_file

from ServerApplication import config

result_view_blueprint = Blueprint('result_view_blueprint', __name__, template_folder='templates')

@result_view_blueprint.route('/', methods=['GET'])
def __index():
    """
    Renders the index HTML page.

    Returns:
        tuple: Rendered HTML template and HTTP status code 200.
    """
    return render_template('index.html'), 200

@result_view_blueprint.route('/cam-names',methods=['GET'])
def __cam_names():
    '''
    Retrieves a list of all available Camera names

    Returns:
        JSON obj of indexes and camera names (strings)
    '''
    result = [dir.name for dir in filter(os.DirEntry.is_dir,os.scandir(config.RESULT_DIRECTORY))]
    return jsonify(result), 200


@result_view_blueprint.route('/cam-settings',methods=['GET'])
def __cam_settings():
    '''
        Retrieves a settings for a specific camera
    
        Returns:
            JSON obj of camera-settings
        If not present returns 201
    '''
    camName = request.args.get('camera_name',type=str)
    expectedFileName = f"{camName}Settings.json"

    filteringFunc = lambda a : a.name == expectedFileName
    matchingFilePaths = [file.path for file in filter(filteringFunc,os.scandir(config.CAM_SETTINGS_FOLDER))]

    if(len(matchingFilePaths) > 0):
        with open(os.path.abspath(matchingFilePaths[0]),"r") as f:
            foundSettings = json.loads(f.read())
        return jsonify(foundSettings),200
    else:
        #return '',204
        return jsonify({"status":"No settings file for this cam"}),204

@result_view_blueprint.route('/send-cam-settings',methods=['POST'])
def __send_cam_settings():
    '''
    Saves/overrides(!) camera settings file
    '''
    jsonData = request.get_json()

    camName = jsonData["camera_name"]
    with open(f'{config.CAM_SETTINGS_FOLDER}/{camName}Settings.json',"w") as f: #ŚCIERZKA
        f.write(json.dumps(jsonData))
    return jsonify({"status": "success"}), 200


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

    print(os.path.abspath(config.result_directory_for_camera(camera_name)))
    files = os.listdir(directory)
    files.sort(reverse=True)
    result = []
    for file in files:
        print("file"+ file)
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

    image_urls = [f"/images/{fname}" for fname in image_files]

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

CONFIG_JSON_PATH = os.path.join(os.path.dirname(__file__), 'admin_config.json')


def load_admin_config():
    """
    Loads the admin configuration from the JSON file.

    Returns:
        dict: Dictionary containing the admin configuration.
    """
    if os.path.exists(CONFIG_JSON_PATH):
        with open(CONFIG_JSON_PATH, 'r') as f:
            return json.load(f)
    return {}

def save_admin_config(data):
    """
    Saves the provided admin configuration to the JSON file.

    Args:
        data (dict): Dictionary with configuration keys and values to save.

    Returns:
        None
    """
    with open(CONFIG_JSON_PATH, 'w') as f:
        json.dump(data, f, indent=2)

@result_view_blueprint.route('/admin', methods=['GET'])
def __admin_panel():
    """
    Renders the admin panel HTML with editable configuration parameters.

    Returns:
        str: HTML content of the admin panel page with form inputs pre-filled
             with current configuration values.
    """
    print(config.get("NUM_OF_IMAGES_BEING_AVERAGED_TEST"))
    config_data = load_admin_config()
    html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Panel</title>
        <style>
            body { font-family: sans-serif; margin: 30px; }
            input, button { padding: 8px; margin: 5px; }
        </style>
    </head>
    <body>
        <h1>Admin Panel</h1>
        <form id="configForm">
            %s
            <button type="submit">Save</button>
        </form>
        <p id="status"></p>
        <script>
            const form = document.getElementById('configForm');
            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                const formData = new FormData(form);
                const data = {};
                for (const [key, val] of formData.entries()) {
                    data[key] = val;
                }
                const res = await fetch('/admin/update-config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                document.getElementById('status').innerText = res.ok ? "Saved!" : "Error";
            });
        </script>
    </body>
    </html>
    '''
    inputs = ''
    for key, value in config_data.items():
        inputs += f'<label>{key}: <input name="{key}" value="{value}"></label><br>'
    return html % inputs

    
# AUTHORIZED_KEY = 'pszczola123'

@result_view_blueprint.route('/admin/update-config', methods=['POST'])
def __update_admin_config():
    """
    Updates admin configuration both in `admin_config.json` and the runtime config.

    Request JSON:
        {
            "api_key": str,        # Required for authorization
            "param1": value1,      # Arbitrary configuration parameters
            "param2": value2,
            ...
        }

    Returns:
        Response: JSON with success message or error description.
                  HTTP 200 on success, 401 on unauthorized, 500 on failure.
    """
    try:
        new_data = request.json

        # Check for valid API key
        if new_data.get('api_key') != config.AUTHORIZED_KEY:
            return jsonify({"error": "Unauthorized"}), 401

        # Remove api_key from saved data
        new_data.pop('api_key', None)

        # Save to admin_config.json
        save_admin_config(new_data)

        # Also update config.json via config.set
        for key, val in new_data.items():
            # Try parsing numbers if they look numeric
            if isinstance(val, str) and val.isdigit():
                val = int(val)
            elif isinstance(val, str):
                try:
                    val = float(val)
                except ValueError:
                    pass
            config.set(key, val)

        return jsonify({"status": "success"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
