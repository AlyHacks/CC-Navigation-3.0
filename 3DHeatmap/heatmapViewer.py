import serial
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import griddata
import time

PORT = '/dev/cu.usbmodem1101'
BAUD = 115200
MAX_RANGE_MM = 1200

ser = serial.Serial(PORT, BAUD, timeout=1)

time.sleep(2)
ser.reset_input_buffer()

# Precompute ray angles for 8x8 grid (45 deg FoV)
step = np.deg2rad(45.0 / 8.0)
idx = np.arange(8) - 3.5
ax_grid, ay_grid = np.meshgrid(idx * step, -idx * step)

plt.ion()
fig = plt.figure(figsize=(9, 7))
ax = fig.add_subplot(111, projection='3d')

plt.show(block=False)
plt.pause(0.1)

frame_count = 0

try:

    while plt.fignum_exists(fig.number):
        line = ser.readline().decode('utf-8', errors='ignore').strip()
        if not line:
            continue

        parts = line.split(',')
        if len(parts) != 64:
            print(f"Ignoring incomplete frame: {len(parts)} values")
            continue

        try:
            dist = np.array([float(v) for v in parts]).reshape((8, 8))
        except ValueError:
            print("Invalid data received, skipping frame")
            continue

        frame_count += 1

        print(f"Received LiDAR frame #{frame_count}")

        # Replace invalid (-1) or out-of-range readings with MAX_RANGE_MM
        dist[(dist <= 0) | (dist > MAX_RANGE_MM)] = MAX_RANGE_MM

        # Convert perpendicular depth Z to 3D (X, Y, Z)
        Z = dist
        X = Z * np.tan(ax_grid)
        Y = Z * np.tan(ay_grid)

        # Interpolate onto a 40x40 grid for smooth topographic contours
        xi = np.linspace(X.min(), X.max(), 40)
        yi = np.linspace(Y.min(), Y.max(), 40)

        XI, YI = np.meshgrid(xi, yi)
        
        ZI = griddata((X.flatten(), Y.flatten()), Z.flatten(), (XI, YI), method='linear')

        ax.clear()
        # Invert Z visually so closer objects rise like hills/peaks
        elevation = MAX_RANGE_MM - ZI
        ax.plot_surface(XI, YI, elevation, cmap='terrain', edgecolor='none', antialiased=True)
        ax.contour(XI, YI, elevation, zdir='z', offset=0, cmap='terrain')

        ax.set_zlim(0, MAX_RANGE_MM)
        ax.set_xlabel('X (mm)')
        ax.set_ylabel('Y (mm)')
        ax.set_zlabel('Height / Proximity (mm)')
        plt.pause(0.01)

except KeyboardInterrupt:
    print("\nVisualization stopped by user.")

finally:
    ser.close()
    plt.close("all")
    print("Serial connection closed.")
