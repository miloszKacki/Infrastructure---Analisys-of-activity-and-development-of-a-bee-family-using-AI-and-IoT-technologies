import numpy as np
import matplotlib.pyplot as plt
import cv2
from math import tan,radians

def calc_bees_count(percentage_occupied,d=0.2):
    cam_x_angle = 70
    cam_y_angle = 40

    W = 2 *d*tan(radians(cam_x_angle/2))
    H = 2 *d*tan(radians(cam_y_angle/2))

    real_file_surface_area = W*H

    one_bee_area = 0.016 * 0.004

    hive_surface = percentage_occupied/100 * real_file_surface_area

    bees_count = hive_surface / one_bee_area
    return bees_count



def analyze_image(image,threshold = 140,d=0.2,preview=True):

    binary_image = (255-image) > threshold

    occupied_pixels = np.sum(binary_image)
    total_pixels = image.size
    percentage_occupied = (occupied_pixels/total_pixels) * 100

    if preview:
        plt.figure(figsize=(10, 5))
        plt.imshow(255-binary_image, cmap='gray')
        plt.axis('off')
        plt.title(f"occupation percent:{percentage_occupied}% Estimated bees count:{calc_bees_count(percentage_occupied)}")
        plt.show()

    denoised_image = cv2.GaussianBlur(image, (5, 5), 0)

    binary_image = (255-denoised_image) > threshold

    occupied_pixels = np.sum(binary_image)
    total_pixels = image.size
    percentage_occupied = (occupied_pixels/total_pixels) * 100

    if preview:
        plt.figure(figsize=(10, 5))
        plt.imshow(255-binary_image, cmap='gray')
        plt.axis('off')
        plt.title(f"Denoised image occupation percent:{percentage_occupied}% Estimated bees count:{calc_bees_count(percentage_occupied,d)}")
        plt.show()
    
    print(f"Denoised image occupation percent:{percentage_occupied}% Estimated bees count:{calc_bees_count(percentage_occupied,d)}")
    # return calc_bees_count(percentage_occupied,d)
    return percentage_occupied



def test_analyze():
    image = cv2.imread("test_hive.png", cv2.IMREAD_GRAYSCALE)

    analyze_image(image)