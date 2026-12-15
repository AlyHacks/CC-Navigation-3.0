import numpy as np
import matplotlib.pyplot as plt

print("Starting visualization test...")

fig = plt.figure(figsize=(9, 7))
ax = fig.add_subplot(111, projection='3d')

x = np.linspace(-5, 5, 50)
y = np.linspace(-5, 5, 50)

X, Y = np.meshgrid(x, y)
Z = np.sin(np.sqrt(X**2 + Y**2))

ax.plot_surface(X, Y, Z, cmap='terrain')

ax.set_title("3D Visualization Test")
ax.set_xlabel("X")
ax.set_ylabel("Y")
ax.set_zlabel("Z")

print("Opening window...")

plt.show()
