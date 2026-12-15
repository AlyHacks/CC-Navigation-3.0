#include <esp_now.h>
#include <WiFi.h>
#include <Wire.h>
#include "esp_wifi.h"
#include <SparkFun_VL53L5CX_Library.h>
#include <math.h>

#define I2C_SDA D4
#define I2C_SCL D5

SparkFun_VL53L5CX sensor;
VL53L5CX_ResultsData results;

int imageResolution = 0; 
int imageWidth = 0;
 
void setup() {

  Serial.begin(115200);
  delay(1000);

  Wire.begin();
  Wire.setClock(400000);

  Serial.println("Initializing sensor board. This can take up to 10s. Please wait.");

  if (sensor.begin() == false) {
    Serial.println(F("Sensor not found - check your wiring. Freezing"));
    return;
  }

  sensor.setResolution(8*8); //Enable all 64 pads

  if (sensor.setRangingFrequency(10)) {
    Serial.print("Ranging frequency: ");
    Serial.println(sensor.getRangingFrequency());
  } else {
    Serial.println("Failed to set ranging frequency.");
  }
  
  imageResolution = sensor.getResolution(); //Query sensor for current resolution - either 4x4 or 8x8
  imageWidth = int(sqrt(imageResolution)); //Calculate printing width

  sensor.startRanging();

}
 
void loop() {
    if (sensor.isDataReady()) {
        if (sensor.getRangingData(&results)) {
            for (int i = 0; i < 64; i++) { //64 = imageResolution for 8x8
                if (results.target_status[i] == 5 && results.distance_mm[i] > 0) {
                    Serial.print(results.distance_mm[i]);
                } else {
                    Serial.print("-1");
                }
                if (i < 63) Serial.print(",");
            }
            Serial.println();
        
        }
    }
}
