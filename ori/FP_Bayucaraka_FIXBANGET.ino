#include <AccelStepper.h>

const int STEP_PIN_X = 2; const int DIR_PIN_X = 3;
const int STEP_PIN_Y = 4; const int DIR_PIN_Y = 5;
const int STEP_PIN_Z = 6; const int DIR_PIN_Z = 7;
const int STEP_PIN_CLW =8; const int DIR_PIN_CLW = 9;

AccelStepper myStepperX(AccelStepper::DRIVER, STEP_PIN_X, DIR_PIN_X);
AccelStepper myStepperY(AccelStepper::DRIVER, STEP_PIN_Y, DIR_PIN_Y);
AccelStepper myStepperZ(AccelStepper::DRIVER, STEP_PIN_Z, DIR_PIN_Z);
AccelStepper myStepperCLW(AccelStepper::DRIVER, STEP_PIN_CLW, DIR_PIN_CLW);

float x_target, y_target;
unsigned long lastSendTime = 0;
const int sendInterval = 500; // Kirim state setiap 500ms

void setup() {
  Serial.begin(115200);
  myStepperX.setMaxSpeed(300); myStepperX.setAcceleration(100);
  myStepperY.setMaxSpeed(300); myStepperY.setAcceleration(100);
  myStepperZ.setMaxSpeed(300); myStepperZ.setAcceleration(100);
  myStepperCLW.setMaxSpeed(300); myStepperCLW.setAcceleration(100);
  delay(2000);
}

void loop() {
  // 1. Reset ke 0,0
  resetPos();

  // 2. Ambil Payload (State 1)
  // loop sampe dapat
  /*
  bool receivedState1 = false;
  while (!receivedState1) {
    if (millis() - lastSendTime > sendInterval) {
      Serial.println("STATE:1");
      lastSendTime = millis();
    }

    if (Serial.available() > 0) {
      x_target = Serial.parseFloat();
      y_target = Serial.parseFloat();
      while(Serial.available() > 0) Serial.read(); // Flush sisanya
      receivedState1 = true; 
    }
  }
  */

  x_target = 30;
  y_target = 30;

  move(x_target, y_target);
  pickUpPayload();
  
  // 3. Reset ke 0,0
  resetPos();

  // 4. Drop Payload (State 2)
  /*
  bool receivedState2 = false;
  while (!receivedState2) {
    if (millis() - lastSendTime > sendInterval) {
      Serial.println("STATE:2");
      lastSendTime = millis();
    }

    if (Serial.available() > 0) {
      x_target = Serial.parseFloat();
      y_target = Serial.parseFloat();
      while(Serial.available() > 0) Serial.read(); // Flush sisanya
      receivedState2 = true;
    }
  }
  */

  move(x_target, y_target);
  dropPayload();

  resetPos();
}

void resetPos() {
  myStepperX.move(-1500); // Pakai moveTo lebih aman
  myStepperY.move(-1500);
  while (myStepperX.distanceToGo() != 0 || myStepperY.distanceToGo() != 0) {
    myStepperX.run();
    myStepperY.run();
  }
  myStepperX.setCurrentPosition(0);
  myStepperY.setCurrentPosition(0);
  delay(500);
}

void move(float x, float y) {
  int x_move = (int)(x * (1300.0 / 46.0));
  int y_move = (int)(y * (1300.0 / 54.0));
  myStepperX.moveTo(x_move);
  myStepperY.moveTo(y_move);
  while(myStepperX.distanceToGo() != 0 || myStepperY.distanceToGo() != 0) {
    myStepperX.run();
    myStepperY.run();
  }
}

void pickUpPayload() {
  myStepperCLW.move(-1600);
  while(myStepperCLW.distanceToGo() != 0) myStepperCLW.run();
  myStepperZ.move(-1000);
  while (myStepperZ.distanceToGo() != 0) myStepperZ.run();
  myStepperCLW.move(800);
  while(myStepperCLW.distanceToGo() != 0) myStepperCLW.run();
  myStepperZ.move(1000); 
  while(myStepperZ.distanceToGo() != 0) myStepperZ.run();
}

void dropPayload() {
  myStepperZ.move(-400);
  while(myStepperZ.distanceToGo() != 0) myStepperZ.run();
  myStepperCLW.move(-1600);
  while(myStepperCLW.distanceToGo() != 0) myStepperCLW.run();
  myStepperCLW.move(1600);
  while(myStepperCLW.distanceToGo() != 0) myStepperCLW.run();
  myStepperZ.move(400);
  while(myStepperZ.distanceToGo() != 0) myStepperZ.run();
}