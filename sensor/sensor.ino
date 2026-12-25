#include <esp_now.h>
#include <WiFi.h>
#include <Wire.h>
#include "esp_wifi.h"
#include <SparkFun_VL53L5CX_Library.h>
#include <math.h>
//#include <iostream>
//#include <algorithm>

unsigned long startRange;
unsigned long endRange;
unsigned long range;

String veryFar = "░";
String far = "▒";
String near = "▓";
String veryNear = "█";

#define I2C_SDA D4
#define I2C_SCL D5

SparkFun_VL53L5CX sensor;
VL53L5CX_ResultsData results;

int imageResolution = 0; 
int imageWidth = 0;
int minColumn = 0;

uint8_t broadcastAddress1[] = {0xAC, 0x27, 0x6E, 0x7E, 0xA3, 0xA8};
uint8_t broadcastAddress2[] = {0xAC, 0x27, 0x6E, 0xFA, 0xDB, 0xC8};

esp_now_peer_info_t peerInfo;

// callback when data is sent
void OnDataSent(const wifi_tx_info_t *tx_info, esp_now_send_status_t status) {
  /*
  //temporarily removed for heatmap printing
  Serial.print("\r\nLast Packet Send Status:\t");
  Serial.println(status == ESP_NOW_SEND_SUCCESS ? "Delivery Success" : "Delivery Fail");
  */
}
 
void setup() {
  // Init Serial Monitor
  Serial.begin(115200);
  delay(1000);
 
  // Set device as a Wi-Fi Station
  WiFi.mode(WIFI_STA);
  esp_wifi_set_ps(WIFI_PS_NONE);
  esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);

  Wire.begin();
  Wire.setClock(400000);

  //Serial.println('Range'+ range1);

  // Init ESP-NOW
  if (esp_now_init() != ESP_OK) {
    Serial.println("Error initializing ESP-NOW");
    return;
  }

  // Once ESPNow is successfully Init, we will register for Send CB to
  // get the status of Trasnmitted packet
  esp_now_register_send_cb(OnDataSent);
  
  // Register peer 1
  memset(&peerInfo, 0, sizeof(peerInfo));
  memcpy(peerInfo.peer_addr, broadcastAddress1, 6);
  peerInfo.channel = 1;  
  peerInfo.encrypt = false;
         
  if (esp_now_add_peer(&peerInfo) != ESP_OK){
    Serial.println("Failed to add peer 1");
    return;
  }
//register peer 2
  memset(&peerInfo, 0, sizeof(peerInfo));
  memcpy(peerInfo.peer_addr, broadcastAddress2, 6);
  peerInfo.channel = 1;
  peerInfo.encrypt = false;
  if (esp_now_add_peer(&peerInfo) != ESP_OK){
    Serial.println("Failed to add peer 2");
    return;
  }


  Serial.println(sensor.getAddress());

  Serial.println("Initializing sensor board. This can take up to 10s. Please wait.");

  if (sensor.begin() == false) {
    Serial.println(F("Sensor not found - check your wiring. Freezing"));
    return;
  }

  sensor.setResolution(8*8); //Enable all 64 pads

  //set measurement frequency
  if (sensor.setRangingFrequency(10)) {
    Serial.print("Ranging frequency: ");
    Serial.println(sensor.getRangingFrequency());
  } else {
    Serial.println("Failed to set ranging frequency.");
  }
  
  imageResolution = sensor.getResolution(); //Query sensor for current resolution - either 4x4 or 8x8
  imageWidth = int(sqrt(imageResolution)); //Calculate printing width

  sensor.startRanging();

  //Serial.print("sensor has started ranging.");


}
 
void loop() {
  //startRange = millis();

  //Poll sensor for new data
  if (sensor.isDataReady()) {

    int minColumn = -1; 

    int minimum = 1000000; //fake value to be replaced in the minimum logic
    
    if (sensor.getRangingData(&results)) {
      //Read distance data into array
      //The ST library returns the data transposed from zone mapping shown in datasheet
      //Pretty-print data with increasing y, decreasing x to reflect reality

      
        for (int y = 0 ; y <= imageWidth * (imageWidth - 1) ; y += imageWidth) {
          for (int x = imageWidth - 1 ; x >= 0 ; x--) {

            int idx = x + y;
            int distance = results.distance_mm[idx];
            int status = results.target_status[idx];

            if (status == 5 && distance > 0 && distance < minimum) {
              minimum = distance;
              minColumn = x;
            }
          }
        }
            //Serial.print(millis());
            //Serial.print(" minimum=");
            //Serial.println(minimum);
/*
            if (distance < 200) {
              Serial.print(veryNear);
            } else if (distance < 400) {
              Serial.print(near);
            } else if (distance < 600) {
              Serial.print(far);
            } else if (distance >= 600) {
              Serial.print(veryFar);
            } else {
              Serial.print("x");
            }
            
          }
          Serial.println();

        }
        Serial.println();
*/
      
    /*
      for (int i = 0; i < imageResolution; i++) {

        if (results.target_status[i] == 5 && results.distance_mm[i] > 0) {
          if (results.distance_mm[i] < minimum) {
            minimum = results.distance_mm[i];
            
          }
        }
      }
*/

        if (minColumn >= 0 && minColumn <= 3) {
          esp_err_t result = esp_now_send(broadcastAddress1, (uint8_t *)&minimum, sizeof(minimum));
        
        
        if (result != ESP_OK) {
          Serial.println("Error sending the data to 1");
        }
      }
        
        else if (minColumn >= 4 && minColumn <= 7) {
          esp_err_t result2 = esp_now_send(broadcastAddress2, (uint8_t *)&minimum, sizeof(minimum));
        
        if (result2 != ESP_OK) {
          Serial.println("Error sending the data to 2");
        }

    }
  }
}
