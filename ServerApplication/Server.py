import threading
import sys
import logging

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix


logging.basicConfig(filename="logs/ServerLogs.log",)

from ServerApplication import config
from ServerApplication.AnalyzerApplication.Data.Cleaner import Cleaner
from ServerApplication.AnalyzerApplication.Worker import Worker
from AnalyzerApplication.Data.RecieveImagesEndpoint import receive_images_blueprint
from ServerApplication.Api.FlaskAPI import result_view_blueprint

"""
Main entry point for the server application. Starts background threads and Flask API.

- Starts the image processing worker thread.
- Starts the image folder cleaner thread.
- Registers Flask blueprints for image reception and result viewing.
- Runs the Flask web server on 0.0.0.0:8080.
- Provides a command-line interface to shut down the server with 'exit'.
"""

# register working threads
if __name__ == '__main__':
    interrupt_flag = threading.Event()
    thread = threading.Thread(target=Worker.run, args=(interrupt_flag,))
    thread.start()

    cleaner = Cleaner(
        folder_path=config.IMG_UPLOAD_FOLDER,
        check_interval=config.MAX_FILES_CHECK_INTERVAL,
        max_files=config.MAX_FILES,
    )
    cleaner.start()

# register web app
app = Flask(__name__)
app.register_blueprint(receive_images_blueprint)
app.register_blueprint(result_view_blueprint)
app.run(debug=True, use_reloader=False, host='0.0.0.0', port=8080)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# run command line exit
cmd = ''
while cmd != 'exit':
    cmd = input("type 'exit' to exit")


print('Interrupting worker thread...')
interrupt_flag.set()
print('Waiting for worker to stop...')
thread.join()
cleaner.join()
print('Application shut down')
