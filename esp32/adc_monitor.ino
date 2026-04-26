#include <Arduino.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

#define adc_pin 0
#define LED_PIN_1 12
#define LED_PIN_2 13

// Task handles
TaskHandle_t adcTaskHandle = NULL;
TaskHandle_t blinkTaskHandle = NULL;

// ADC Task - Higher priority (priority 3)
void adcTask(void *pvParameters) {
  while(1) {
    // Read ADC
    int rawValue = analogRead(adc_pin);
    float voltage = rawValue * (3.3 / 4095.0);
    
    // Print voltage
    // ADC Task (High Priority)
    Serial.println(voltage, 3);
    
    // Delay to let lower priority tasks run
    vTaskDelay(pdMS_TO_TICKS(50));
  }
}

// Blink Task - Lower priority (priority 1)
void blinkTask(void *pvParameters) {
  while(1) {
    // Toggle both LEDs
    digitalWrite(LED_PIN_1, !digitalRead(LED_PIN_1));
    digitalWrite(LED_PIN_2, !digitalRead(LED_PIN_2));
    
    // Blink Task (Low Priority) - Toggling LEDs
    vTaskDelay(pdMS_TO_TICKS(500));
  }
}

void setup() {
  Serial.begin(115200);
  
  // Configure ADC
  analogReadResolution(12);
  pinMode(adc_pin, INPUT);
  
  // Configure LED pins
  pinMode(LED_PIN_1, OUTPUT);
  pinMode(LED_PIN_2, OUTPUT);
  
  // Create ADC Task with HIGHER priority (3)
  xTaskCreate(
    adcTask,           // Function to run
    "ADC Task",        // Task name
    3072,              // Stack size (bytes)
    NULL,              // Parameters
    3,                 // Priority (HIGHER - 3)
    &adcTaskHandle     // Task handle
  );
  
  // Create Blink Task with LOWER priority (1)
  xTaskCreate(
    blinkTask,         // Function to run
    "Blink Task",      // Task name
    1024,              // Stack size (bytes)
    NULL,              // Parameters
    1,                 // Priority (LOWER - 1)
    &blinkTaskHandle   // Task handle
  );
  
  // RTOS Started!
  // ADC Task (Priority 3) > Blink Task (Priority 1)
}

void loop() {
  // Empty - RTOS handles everything in tasks
  // Never put code here when using RTOS
  vTaskDelay(pdMS_TO_TICKS(1000));
}