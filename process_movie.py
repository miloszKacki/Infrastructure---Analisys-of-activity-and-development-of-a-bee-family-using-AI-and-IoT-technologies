import cv2
import numpy as np
import matplotlib.pyplot as plt
from procedural_hive_detection import analyze_image
from skimage.metrics import structural_similarity

preview = False

cap = cv2.VideoCapture('assets/hive_2024_04_03__13_50_54.mp4')

ret, reference_frame = cap.read()
if not ret:
    print("Unable to read video.")
    exit()

reference_frame = np.float32(cv2.imread(
    "ServerApplication/AnalyzerApplication/Data/mock_data/mock_reference_frame.png"))
ref_frame_grayscale = cv2.cvtColor(reference_frame, cv2.COLOR_BGR2GRAY)

frame_width = 1280  # Replace with the actual width of your frames
frame_height = 720  # Replace with the actual height of your frames
fps = 20  # Frames per second

# Define the codec and create VideoWriter object
output_file = 'assets/output_video.avi'  # Replace with your desired file name
fourcc = cv2.VideoWriter_fourcc(*'XVID')  # Codec (e.g., XVID for .avi, MP4V for .mp4)
out = cv2.VideoWriter(output_file, fourcc, fps, (frame_width, frame_height))


results = []

# for i in range(10):
#     ret, frame = cap.read()

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame_float = np.float32(frame)

    difference = cv2.absdiff(np.uint8(reference_frame), np.uint8(frame_float))

    difference_gray = cv2.cvtColor(difference, cv2.COLOR_BGR2GRAY)
    difference_gray = 255 - difference_gray

    frame_grayscale = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    
    mean1 = np.mean(ref_frame_grayscale)
    mean2 = np.mean(frame_grayscale)

    image1_norm = ref_frame_grayscale + mean1
    image2_norm = frame_grayscale + mean2

    # cv2.imwrite('image1_norm.jpg', image1_norm)
    # cv2.imwrite('image2_norm.jpg', image2_norm)

    # Compute SSIM between the two images
    (score, diff) = structural_similarity(image1_norm, image2_norm, full=True, data_range=3500.0)

    diff = (diff * 255).astype("uint8")
    diff_box = cv2.merge([diff, diff, diff])

    # Threshold the difference image, followed by finding contours to
    # obtain the regions of the two input images that differ
    thresh = cv2.threshold(diff, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    contours = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = contours[0] if len(contours) == 2 else contours[1]

    mask = np.zeros(reference_frame.shape, dtype='uint8')
    filled_after = frame.copy()

    for c in contours:
        area = cv2.contourArea(c)
        if area > 500:
            x,y,w,h = cv2.boundingRect(c)
            cv2.rectangle(reference_frame, (x, y), (x + w, y + h), (36,255,12), 2)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (36,255,12), 2)
            cv2.rectangle(diff_box, (x, y), (x + w, y + h), (36,255,12), 2)
            cv2.drawContours(mask, [c], 0, (255,255,255), -1)
            cv2.drawContours(filled_after, [c], 0, (0,255,0), -1)

    if preview:
        plt.figure(figsize=(10, 5))
        plt.imshow(difference_gray, cmap='gray')
        plt.title("Frame Subtraction (Color)")
        plt.axis('off')
        plt.show()

    # for i in range(256):
    #     percentage = analyze_image(difference_gray,i,0.25,preview)
    #     results.append(percentage)
    cv2.imshow('filled after', filled_after)
    cv2.waitKey(3)
    frame_resized = cv2.resize(filled_after, (frame_width, frame_height))
    out.write(frame_resized)

out.release()
cap.release()

# plt.figure(figsize=(10, 6))
# plt.plot([i for i in range(len(results))], results, label='Occupied Percentage', color='blue', marker='o')
# plt.xlabel("Frame Number")
# plt.ylabel("Percentage of Occupied Pixels")
# plt.title("Pixel Occupancy Across Frames")
# plt.grid(True)
# plt.legend()
# plt.show()
