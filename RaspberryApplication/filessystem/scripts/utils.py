import glob
import os
import sys
import subprocess
from config import IMAGE_FOLDER

def printLatestImagePath():
	folder_path = './' + IMAGE_FOLDER + '/*'
	list_of_files =glob.glob(folder_path)
	#print(folder_path)
	#print(list_of_files)
	latest_file = max(list_of_files, key=os.path.getctime)
	#print("--------------------------")
	print(latest_file[1:])

def rebootMainScript():
    print('REBOOTING')
    subprocess.call('./restart_camera_service.sh')

if __name__ == '__main__':
    globals()[sys.argv[1]]()
