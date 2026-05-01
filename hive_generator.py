import numpy as np
import matplotlib.pyplot as plt
import matplotlib
import cv2

height = 900
width = 1600
bees_count = 2000
noise_level = 0.5

bg = 1
image = np.full((height, width), bg, dtype=np.float32)

center_x, center_y = width // 2, height // 2

for _ in range(bees_count):
    # center of the screen
    x = int(np.random.normal(center_x,width // 6))
    y = int(np.random.normal(center_y,height // 6))
    x = np.clip(x,0,width-1)
    y = np.clip(y,0,height-1)
    
    # bee measures
    axes_x = np.random.randint(5,9)
    axes_y = np.random.randint(15,17)
    angle = np.random.randint(0,360)
    
    cv2.ellipse(image,(x,y),(axes_x,axes_y),angle,0,360,0,-1)
    

noise = np.random.normal(loc=0.0,scale=noise_level, size=(height,width))
image = image + noise

image = np.clip(image,0,1)

plt.figure(figsize=(6,6))
plt.imshow(image,cmap='gray')
plt.axis('off')
plt.title("Bees hive generator test")
plt.show()

cv2.imwrite("test_hive.png", (image * 255).astype(np.uint8))


