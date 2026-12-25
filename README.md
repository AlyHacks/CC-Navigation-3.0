# CC-Navigation-3.0
This is the third iteration of the navigation device, following the second iteration (computer vision), and the first iteration. 

## Key Components
This device includes a 3 part wearable device: a sensor attachment and two haptic wristwatches.

## How it works
The sensor (VL53L5CX multipixel time of flight) takes ranges and returns them to the ESP32-C3 microcontroller, which communicates wirelessly to the other ESP32s connected to the wristwatches. In accordance to the distance the object is to the user, the wristwatch buzzes with increasing frequency.

## Try it out
Try the buzzer.ino and sensor.ino codes to see it work!
